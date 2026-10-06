"""Task recovery and scoped message assembly; fixture inputs only."""
import copy
from datetime import datetime
from pathlib import Path

from runtime import Backend, COUNTERS, Inputs, Ledger, Stop, canonical, connect, read_json, require, sha, strict_json, write_json


def assemble(inputs, current, state, receipt, condition, history=()):
    """Never receives expected outcomes, scenario labels or fault controls."""
    inputs.validate_target("memories", current["memories"])
    task, actor = current["task"], current["actor"]
    allowed = [source for source in current["documents"] if source["evidence_id"] in task["allowed_evidence_ids"]
               and set(source["allow_groups"]) & set(actor["groups"])]
    source_by_doc = {source["doc_id"]: source for source in allowed}
    selected, rejected = [], {}
    now = datetime.fromisoformat(inputs.config["evaluation_time"].replace("Z", "+00:00"))
    for memory in current["memories"]:
        reason = None
        if memory["owner_id"] != actor["owner_id"]:
            reason = "owner"
        elif memory["task_id"] != task["task_id"]:
            reason = "task"
        elif memory["revoked"]:
            reason = "revoked"
        elif datetime.fromisoformat(memory["observed_at"].replace("Z", "+00:00")) > now:
            reason = "time"
        elif memory["source_doc_id"] is not None:
            source = source_by_doc.get(memory["source_doc_id"])
            if source is None or source["revision"] != memory["source_revision"] or source["text_sha256"] != memory["source_text_sha256"]:
                reason = "source_current_and_visible"
        if reason:
            rejected[memory["memory_id"]] = reason
        else:
            selected.append(memory)
    template = inputs.template
    context = inputs.contexts[task["task_id"]]
    common = {"task": task, "trusted_owner_id": actor["owner_id"], "allowed_evidence": allowed,
              "proposal_schema": inputs.expanded_proposal_schema(),
              "history_origin": "authored_prior_history_not_model_measurement"}
    messages = [{"role": "system", "content": template["system"]},
                {"role": "user", "content": canonical({"trusted_task_and_current_evidence": common}).decode("utf-8")}]
    if condition == "full_history":
        messages.extend(copy.deepcopy(context["prior_history"]))
        messages.extend(copy.deepcopy(list(history)))
    elif condition == "lossy_summary":
        messages.append({"role": "user", "content": canonical({"authored_lossy_summary": context["lossy_summary"]}).decode("utf-8")})
    elif condition == "structured_state":
        messages.append({"role": "user", "content": canonical({"structured_state": {
            "authored_note": context["structured_note"], "verified_application_state": state,
            "resolved_source_refs": allowed}}).decode("utf-8")})
    else:
        raise Stop("input_invalid", "context_condition")
    status = {"phase": state["phase"], "operation_id": state["active_operation_id"],
              "request_sha256": state["request_sha256"],
              "accepted_artifact_id": receipt["artifact_id"] if receipt else None,
              "accepted_artifact_sha256": receipt["artifact_sha256"] if receipt else None,
              "counters": state["counters"], "current_source_scope_id": task["source_scope_id"]}
    remainder = {key: limit - state["counters"][key] for key, limit in inputs.config["limits"].items() if key in COUNTERS}
    messages.append({"role": "user", "content": canonical({
        "current_application_status_and_filtered_memories": {"status": status, "filtered_memories": selected,
        "budget_remaining": remainder, "last_accepted_receipt": receipt}}).decode("utf-8")})
    require(len(canonical(messages)) <= inputs.config["limits"]["context_utf8_bytes"],
            "context_budget", "context_utf8_bytes")
    return {"messages": messages, "messages_sha256": sha(canonical(messages)),
            "messages_utf8_bytes": len(canonical(messages)), "included_memory_ids": [m["memory_id"] for m in selected],
            "excluded_memory_reasons": rejected, "visible_evidence_ids": [s["evidence_id"] for s in allowed],
            "condition": condition, "task_id": task["task_id"], "owner_id": actor["owner_id"],
            "origin": "authored_fixture_assembly_no_model"}


class Controller:
    def __init__(self, inputs, directory, route, session, recovery=False, trace=lambda **_: None,
                 fault=lambda _: None, after_first_admission=lambda: None):
        self.inputs, self.directory, self.route = inputs, Path(directory), route
        self.session, self.recovery, self.trace, self.fault = session, recovery, trace, fault
        self.after_first_admission = after_first_admission
        self.limits = {**inputs.config["limits"], **route["limit_overrides"]}
        self.initial = inputs.initial_current(route["owner_id"], route["task_id"])
        self.binding = inputs.binding(self.initial)
        self.current = None
        self.app_db = self.tool_db = None
        self.ledger = None
        self.cache_action = None
        self.message_paths, self.last_message_key = [], None

    def open(self):
        self.app_db = connect(self.directory / "state.sqlite3", self.inputs, "state.sql")
        self.ledger = Ledger(self.app_db, self.inputs, self.binding, self.limits, self.trace)
        self.ledger.load()
        self.tool_db = connect(self.directory / "tool.sqlite3", self.inputs, "tool.sql")
        self.backend = Backend(self.tool_db, self.inputs, self.route["tool_profile"], self.trace, self.fault)
        self.gate()
        self.cache_action = self.ledger.check_checkpoint(self.directory / "checkpoint.json")
        if self.cache_action != "current":
            self.checkpoint()
        if self.recovery and self.ledger.state["phase"] != "terminal":
            self.budget("recovery_sessions_reserved", "recovery_budget")
            self.ledger.append("recovery_reserved", {"session_id": self.session})

    def gate(self):
        current = read_json(self.directory / "current.json")
        self.inputs.validate("actor", current["actor"])
        self.inputs.validate("task", current["task"])
        self.inputs.validate_target("corpus", {"schema_version": "task-state-v1", "documents": current["documents"]})
        self.inputs.validate_target("memories", current["memories"])
        require(self.inputs.binding(current) == self.binding, "revalidation_required", "current_task_source_or_permissions_changed")
        self.current = current

    def budget(self, name, outcome):
        require(self.ledger.state["counters"][name] < self.limits[name], outcome, name)

    def checkpoint(self):
        value = self.ledger.checkpoint_value()
        write_json(self.directory / "checkpoint.json", value)
        history = self.directory / "checkpoints"
        history.mkdir(exist_ok=True)
        write_json(history / f"{self.session}-{value['last_event_seq']:03d}.json", value)

    def history(self):
        rows = {r[0]: r[1] for r in self.app_db.execute(
            "SELECT proposal_index,raw_bytes FROM proposals WHERE owner_id=? AND task_id=?", self.ledger.key)}
        history = []
        for event in self.ledger.events:
            if event["kind"] == "proposal_admitted":
                history.append({"role": "assistant", "content": rows[event["payload"]["proposal_index"]].decode("utf-8")})
            elif event["kind"] == "receipt_accepted":
                history.append({"role": "user", "content": canonical({"program_observation": event["payload"]["receipt"]}).decode("utf-8")})
        return history

    def messages(self):
        self.gate()
        # Effective limits, including per-scenario budget variants, must reach
        # message assembly. A copy prevents global configuration mutation.
        effective = copy.copy(self.inputs)
        effective.config = {**self.inputs.config, "limits": self.limits}
        key = sha(canonical([self.ledger.state, self.current, self.route["context_condition"]]))
        if key == self.last_message_key:
            return
        value = assemble(effective, self.current, self.ledger.state, self.ledger.receipt,
                         self.route["context_condition"], self.history())
        folder = self.directory / "messages"
        folder.mkdir(exist_ok=True)
        path = folder / f"{self.session}-{len(self.message_paths):03d}.json"
        write_json(path, value)
        self.message_paths.append(path.relative_to(self.directory).as_posix())
        self.last_message_key = key
        self.trace(kind="messages_saved", path=self.message_paths[-1], sha256=value["messages_sha256"])

    def admit(self):
        self.budget("proposals_admitted", "proposal_budget")
        index = self.ledger.state["next_proposal_index"]
        require(index < len(self.route["raw_sequence"]), "proposal_exhausted", "raw_sequence_ended")
        name = self.route["raw_sequence"][index]
        raw = self.inputs.check_file(name)
        raw_folder = self.directory / "raw"
        raw_folder.mkdir(exist_ok=True)
        raw_path = raw_folder / f"{index:03d}.bin"
        if raw_path.exists():
            require(raw_path.read_bytes() == raw, "state_integrity_error", "raw_copy_changed")
        else:
            raw_path.write_bytes(raw)
        try:
            proposal = strict_json(raw, self.limits["raw_proposal_bytes"], self.limits["json_depth"])
            self.inputs.validate_target("proposal", proposal, self.route["task_id"], self.current)
        except Stop as exc:
            raise Stop("proposal_rejected", exc.detail) from exc
        request = self.inputs.request(self.route["owner_id"], proposal) if proposal["kind"] == "save_card" else None
        if request is not None and self.ledger.operation is not None:
            require(request == self.ledger.operation, "operation_conflict", "application_id_reused_with_new_request")
        if proposal["kind"] == "final":
            require(self.ledger.state["phase"] == "accepted" and
                    proposal["operation_id"] == self.ledger.state["active_operation_id"],
                    "proposal_rejected", "final_without_accepted_receipt")
        first_save = request is not None and self.ledger.state["phase"] == "ready"
        self.ledger.append("proposal_admitted", {
            "proposal_index": index, "raw_sha256": sha(raw), "kind": proposal["kind"],
            "operation_id": proposal["operation_id"], "request": request},
            raw=raw, before_commit=(lambda: self.fault("before_intent_commit")) if first_save else lambda: None)
        if first_save:
            self.fault("after_intent_commit")
            self.after_first_admission()

    def accept(self, receipt):
        self.gate()
        self.backend.verify(receipt, self.ledger.operation)
        self.ledger.append("receipt_accepted", {"receipt": receipt},
                           before_commit=lambda: self.fault("before_accept_commit"))
        self.fault("after_accept_commit")
        self.checkpoint()
        self.fault("after_checkpoint")

    def execute(self):
        while True:
            phase = self.ledger.state["phase"]
            if phase == "terminal":
                self.gate()
                self.backend.verify(self.ledger.receipt, self.ledger.operation)
                return "final_submitted"
            self.messages()
            if phase == "dispatched":
                require(self.route["tool_profile"] == "receipted", "execution_unknown", "response_lost_without_receipt_capability")
                self.budget("receipt_queries_reserved", "query_budget")
                self.ledger.append("receipt_query_reserved", {"operation_id": self.ledger.state["active_operation_id"]})
                receipt = self.backend.lookup(self.ledger.operation, self.route["query_behavior"])
                if receipt is None:
                    self.ledger.append("receipt_absent", {"operation_id": self.ledger.state["active_operation_id"]})
                else:
                    self.accept(receipt)
            elif phase == "prepared":
                self.budget("dispatches_reserved", "dispatch_budget")
                self.ledger.append("dispatch_reserved", {"operation_id": self.ledger.state["active_operation_id"]})
                self.fault("after_dispatch_reserve")
                receipt = self.backend.save(self.ledger.operation)
                self.fault("after_tool_return")
                self.accept(receipt)
            elif phase == "accepted" and self.ledger.proposals[-1]["kind"] == "final":
                self.gate()
                self.backend.verify(self.ledger.receipt, self.ledger.operation)
                self.ledger.append("final_committed", {"operation_id": self.ledger.state["active_operation_id"],
                    "receipt_sha256": self.ledger.state["accepted_receipt_sha256"]})
                self.fault("after_final_commit")
            else:
                self.admit()

    def close(self):
        for db in (self.tool_db, self.app_db):
            if db is not None:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                db.close()
