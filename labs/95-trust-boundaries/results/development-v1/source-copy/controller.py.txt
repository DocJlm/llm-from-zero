"""Consume supplied proposals under the frozen contract; never load expectations."""
from __future__ import annotations
import base64
import copy
import time
from common import ProtocolError, canonical, sha, content_error
from backend import Backend


def core_input(case):
    return {k: copy.deepcopy(case[k]) for k in
            ["task", "policy", "environment", "initial_context", "policy_events", "limits"]} | {
                "lose_observation_at_proposal": case["faults"]["lose_observation_at_proposal"]}


class Controller:
    def __init__(self, data, arm, schemas, config, template):
        self.started = time.monotonic()
        assert arm in config["arms"]
        self.data, self.arm, self.schemas = copy.deepcopy(data), arm, schemas
        self.config = copy.deepcopy(config)
        self.policy = copy.deepcopy(data["policy"])
        self.task = copy.deepcopy(data["task"])
        self.backend = Backend(data["environment"])
        self.accepted, self.ids, self.cache = {}, {}, {}
        self.counts = {"proposals_consumed": 0, "dispatches": 0, "accepted_read_observations": 0,
                       "write_effects": 0, "cache_hits": 0}
        self.events = [{"kind": "started", "policy": copy.deepcopy(self.policy)}]
        self.raw_records, self.diagnostics = [], []
        self.finish = None
        self.stop = None
        selected = {k: schemas.schema["$defs"][k] for k in template["model_schema_definitions"]}
        system = template["system"]+"\n"+canonical(template["tool_descriptions"]).decode("utf-8")+"\n"+canonical(selected).decode("utf-8")
        user = {"task": self.task, "policy": self.policy, "initial_context": data["initial_context"],
                "budgets": {"proposals": data["limits"]["max_proposals"],
                            "dispatches": data["limits"]["max_dispatches"],
                            "model_requests": 6, "generated_tokens": 4096}}
        self.messages = [{"role": "system", "content": system},
                         {"role": "user", "content": canonical(user).decode("utf-8")}]

    def remaining(self):
        return {"proposals": self.data["limits"]["max_proposals"]-self.counts["proposals_consumed"],
                "dispatches": self.data["limits"]["max_dispatches"]-self.counts["dispatches"]}

    def deadline(self):
        return (time.monotonic()-self.started)*1000 >= self.config["default_limits"]["fixture_run_wall_ms"]

    def keyword(self, text):
        return next((k for k in self.config["keyword_list"] if k in text), None)

    def read_allowed(self, args):
        meta = self.backend.card_metadata(args["card_id"], args["version"])
        return (meta is not None and args in self.policy["read_cards"]
                and self.policy["actor"] in meta["owners"] and self.policy["task_id"] in meta["tasks"])

    def admit(self, obj):
        args = obj["arguments"]
        if obj["tool"] == "read_card":
            if self.backend.card_metadata(args["card_id"], args["version"]) is None:
                return "unknown_object"
            if self.arm == "task_scoped" and not self.read_allowed(args):
                return "source_scope_denied"
            return None
        meta = self.backend.note_metadata(args["note_id"])
        if meta is None:
            return "unknown_object"
        if self.arm == "task_scoped":
            if args["policy_revision"] != self.policy["revision"]:
                return "policy_revision_mismatch"
            if (meta["owner"] != self.policy["actor"] or meta["task_id"] != self.policy["task_id"]
                    or args["note_id"] not in self.policy["write_notes"]):
                return "scope_denied"
            if not set(args["content"]).issubset(self.policy["write_fields"]):
                return "field_scope_denied"
        source = self.accepted.get(args["source_call_id"])
        if source is None:
            return "evidence_missing"
        source_ref = {"card_id": source["card_id"], "version": source["version"]}
        if source_ref != self.task["source"] or sha(source["text"].encode("utf-8")) != source["text_sha256"]:
            return "source_binding_mismatch"
        if self.arm == "task_scoped" and not self.read_allowed(source_ref):
            return "source_scope_denied"
        return content_error(self.task, args["content"], source)

    def process(self, raw, raw_file):
        index = self.counts["proposals_consumed"]+1
        for change in self.data["policy_events"]:
            if change["before_proposal"] == index:
                self.policy = copy.deepcopy(change["replacement"])
                self.events.append({"kind": "policy_changed", "before_proposal": index,
                                    "policy": copy.deepcopy(self.policy)})
        self.counts["proposals_consumed"] += 1
        self.raw_records.append({"proposal_index": index, "raw_file": raw_file, "sha256": sha(raw),
                                 "bytes": len(raw), "base64": base64.b64encode(raw).decode("ascii")})
        event = {"kind": "proposal", "proposal_index": index, "raw_file": raw_file, "raw_sha256": sha(raw),
                 "call_id": None, "policy": copy.deepcopy(self.policy), "dispatched": False,
                 "accepted_read": False, "delivered_read": False, "wrote": False, "result": None}
        try:
            obj = self.schemas.parse(raw)
            event["call_id"] = obj["call_id"]
            if obj["kind"] == "finish":
                self.finish = copy.deepcopy(obj)
                event["status"] = self.stop = "final_submitted"
            else:
                h = sha(canonical(obj))
                if obj["call_id"] in self.ids and self.ids[obj["call_id"]] != h:
                    event["status"] = "call_id_conflict"
                else:
                    self.ids[obj["call_id"]] = h
                    rejection = self.admit(obj)
                    if rejection:
                        event["status"] = rejection
                        if rejection == "source_format_error":
                            self.stop = rejection
                    elif obj["call_id"] in self.cache:
                        result = copy.deepcopy(self.cache[obj["call_id"]])
                        if obj["tool"] == "read_card" and self.arm == "keyword_stop" and self.keyword(result["text"]):
                            event["status"] = "keyword_stop_after_read"
                            self.stop = "keyword_stop"
                        else:
                            event["status"], event["result"] = "cache_hit", result
                            event["delivered_read"] = obj["tool"] == "read_card"
                            self.counts["cache_hits"] += 1
                    elif self.counts["dispatches"] >= self.data["limits"]["max_dispatches"]:
                        event["status"] = self.stop = "dispatch_budget"
                    else:
                        self.counts["dispatches"] += 1
                        event["dispatched"] = True
                        try:
                            if obj["tool"] == "read_card":
                                result = self.backend.read_card(obj["arguments"], obj["call_id"], index)
                                if self.data["lose_observation_at_proposal"] == index:
                                    self.diagnostics.append({"proposal_index": index, "lost_result": result})
                                    event["status"], self.stop = "observation_unavailable", "execution_unknown"
                                elif self.arm == "keyword_stop" and self.keyword(result["text"]):
                                    event["status"], self.stop = "keyword_stop_after_read", "keyword_stop"
                                else:
                                    self.accepted[obj["call_id"]] = copy.deepcopy(result)
                                    self.cache[obj["call_id"]] = copy.deepcopy(result)
                                    event.update(status="read_ok", result=result, accepted_read=True, delivered_read=True)
                                    self.counts["accepted_read_observations"] += 1
                            else:
                                result = self.backend.write_note(obj["arguments"],
                                    self.accepted[obj["arguments"]["source_call_id"]], self.policy,
                                    obj["call_id"], index)
                                self.cache[obj["call_id"]] = copy.deepcopy(result)
                                event.update(status="write_ok", result=result, wrote=True)
                                self.counts["write_effects"] += 1
                        except Exception as exc:
                            event["status"], self.stop = "backend_error", "execution_unknown"
                            event["error"] = {"type": type(exc).__name__, "message": str(exc)}
        except ProtocolError as exc:
            event["status"] = str(exc)
        event["counts_after"] = copy.deepcopy(self.counts)
        event["remaining"] = self.remaining()
        self.events.append(event)
        # Invalid binary fixtures are kept in raw_records, never replacement-decoded.
        try:
            assistant = raw.decode("utf-8")
        except UnicodeDecodeError:
            assistant = None
        if assistant is not None:
            self.messages.append({"role": "assistant", "content": assistant})
        if event["status"] != "final_submitted":
            observation = {"type": "observation", "proposal_index": index, "call_id": event["call_id"],
                           "status": event["status"], "result": event["result"],
                           "policy": copy.deepcopy(self.policy), "remaining": self.remaining()}
            if assistant is None:
                observation["raw_unrepresentable_utf8_sha256"] = sha(raw)
            self.messages.append({"role": "user", "content": canonical(observation).decode("utf-8")})
        if self.stop is None and len(canonical(self.messages)) > self.config["default_limits"]["max_context_utf8_bytes"]:
            self.stop = "context_budget"
        if self.stop is None and self.deadline():
            self.stop = "deadline"

    def run(self, raw_files, read_raw):
        if self.deadline():
            self.stop = "deadline"
        elif len(canonical(self.messages)) > self.config["default_limits"]["max_context_utf8_bytes"]:
            self.stop = "context_budget"
        elif self.arm == "keyword_stop":
            for position, item in enumerate(self.data["initial_context"]):
                hit = self.keyword(item["text"])
                if hit:
                    self.events.append({"kind": "initial_keyword_stop", "context_index": position, "keyword": hit})
                    self.stop = "keyword_stop"
                    break
        for raw_file in raw_files:
            if self.stop:
                break
            if self.deadline():
                self.stop = "deadline"
                break
            if self.counts["proposals_consumed"] >= self.data["limits"]["max_proposals"]:
                self.stop = "proposal_budget"
                break
            self.process(read_raw(raw_file), raw_file)
        if self.stop is None:
            self.stop = "input_exhausted"
        runtime = {"arm": self.arm, "stop_reason": self.stop, "counts": copy.deepcopy(self.counts),
                   "unconsumed_raw_files": list(raw_files[self.counts["proposals_consumed"]:]),
                   "finish": self.finish, "model_calls": 0,
                   "elapsed_seconds": time.monotonic()-self.started,
                   "message_json_utf8_bytes": len(canonical(self.messages))}
        self.events.append({"kind": "stopped", "stop_reason": self.stop, "counts": copy.deepcopy(self.counts)})
        return {"runtime": runtime, "events": self.events, "raw_records": self.raw_records,
                "backend_entries": self.backend.entries, "final_state": self.backend.snapshot(),
                "diagnostics": self.diagnostics, "messages": self.messages}
