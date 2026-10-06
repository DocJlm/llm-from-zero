"""Lab94 authored-fixture runtime. No model/API client and no expectation reader."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

VERSION = "task-state-v1"
COUNTERS = ("proposals_admitted", "dispatches_reserved", "recovery_sessions_reserved",
            "receipt_queries_reserved", "observations_accepted", "validation_commits",
            "model_requests_started")
WORKER_FILES = ("config.json", "schemas.json", "tasks.json", "actors.json", "corpus.json",
                "memories.json", "contexts.json", "template.json", "raw-manifest.json",
                "state.sql", "tool.sql", "answer.schema.json")


class Stop(Exception):
    def __init__(self, outcome, detail=""):
        super().__init__(detail or outcome)
        self.outcome = outcome
        self.detail = detail or outcome


def require(condition, outcome, detail):
    if not condition:
        raise Stop(outcome, detail)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def sha(value):
    return hashlib.sha256(value).hexdigest()


def write_json(path, value):
    path = Path(path)
    temp = path.with_name(path.name + ".tmp")
    with temp.open("wb") as handle:
        handle.write(canonical(value) + b"\n")
        handle.flush()
    os.replace(temp, path)


def strict_json(raw, byte_limit=None, depth_limit=16):
    require(isinstance(raw, bytes), "input_invalid", "bytes_required")
    require(byte_limit is None or len(raw) <= byte_limit, "input_invalid", "byte_limit")
    try:
        text = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Stop("input_invalid", "utf8") from exc

    def pairs(items):
        value = {}
        for key, item in items:
            require(key not in value, "input_invalid", "duplicate_key")
            value[key] = item
        return value

    def nonfinite(_):
        raise Stop("input_invalid", "non_finite")

    try:
        value = json.loads(text, object_pairs_hook=pairs, parse_constant=nonfinite)
    except (ValueError, RecursionError) as exc:
        raise Stop("input_invalid", "json") from exc

    def walk(item, depth):
        require(not isinstance(item, float) or math.isfinite(item), "input_invalid", "non_finite")
        if isinstance(item, str):
            require(not any(0xD800 <= ord(c) <= 0xDFFF for c in item),
                    "input_invalid", "unicode_scalar")
        if isinstance(item, (dict, list)):
            require(depth <= depth_limit, "input_invalid", "depth")
            if isinstance(item, dict):
                for key in item:
                    walk(key, depth + 1)
            for child in item.values() if isinstance(item, dict) else item:
                walk(child, depth + 1)
    walk(value, 1)
    return value


def read_json(path, byte_limit=None):
    return strict_json(Path(path).read_bytes(), byte_limit)


class Inputs:
    """Only the explicit runtime whitelist is read, never expected/review files."""
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.freeze = read_json(self.directory / "input-freeze.json")
        require(sha(canonical(self.freeze["files"])) == self.freeze["manifest_sha256"],
                "input_invalid", "manifest_hash")
        self.identities = {f["path"]: f for f in self.freeze["files"]}
        for name in WORKER_FILES:
            self.check_file(name)
        self.config = read_json(self.directory / "config.json")
        # The frozen meta-schema nests18 levels; the16-level policy applies to
        # incoming proposals, not to this SHA-verified validator definition.
        self.schemas = strict_json(self.check_file("schemas.json"), depth_limit=64)
        Draft202012Validator.check_schema(self.schemas)
        self.validators = {}
        self.tasks = {x["task_id"]: x for x in read_json(self.directory / "tasks.json")}
        self.actors = {x["owner_id"]: x for x in read_json(self.directory / "actors.json")}
        self.sources = read_json(self.directory / "corpus.json")["documents"]
        self.memories = read_json(self.directory / "memories.json")
        self.contexts = {x["task_id"]: x for x in read_json(self.directory / "contexts.json")}
        self.template = read_json(self.directory / "template.json")
        self.raw_paths = {x["path"] for x in read_json(self.directory / "raw-manifest.json")}
        for name in self.raw_paths:
            self.check_file(name)
        self.validate("config", self.config)
        self.validate_target("memories", self.memories)
        self.validate_target("corpus", {"schema_version": VERSION, "documents": self.sources})

    def check_file(self, name):
        path = (self.directory / name).resolve()
        require(path.is_relative_to(self.directory) and name in self.identities,
                "input_invalid", "path")
        raw = path.read_bytes()
        identity = self.identities[name]
        require(len(raw) == identity["bytes"] and sha(raw) == identity["sha256"],
                "input_invalid", "hash:" + name)
        return raw

    def validate(self, name, value):
        validator = self.validators.get(name)
        if validator is None:
            validator = Draft202012Validator(
                {**self.schemas, "$ref": "#/$defs/" + name}, format_checker=FormatChecker())
            self.validators[name] = validator
        try:
            validator.validate(value)
        except Exception as exc:
            raise Stop("input_invalid", "schema") from exc

    def validate_target(self, target, value, task_id="TS01", current=None):
        if target == "proposal":
            self.validate("proposal", value)
            current = current or self.initial_current("owner-A", task_id)
            task = current["task"]
            require(all(value[k] == task[k] for k in ("task_id", "task_revision", "source_scope_id")),
                    "input_invalid", "binding")
            if value["kind"] == "save_card":
                sources = {x["evidence_id"]: x for x in current["documents"]}
                for claim in value["answer"]["claims"]:
                    for citation in claim["citations"]:
                        evidence = sources.get(citation["evidence_id"])
                        require(evidence is not None and citation["evidence_id"] in task["allowed_evidence_ids"]
                                and bool(set(evidence["allow_groups"]) & set(current["actor"]["groups"])),
                                "input_invalid", "scope")
                        text, quote = evidence["text"], citation["quote"]
                        hits = sum(text.startswith(quote, at) for at in range(len(text)))
                        require(hits >= citation["occurrence"], "input_invalid", "quote")
        elif target in ("memories", "corpus"):
            self.validate("memory_list" if target == "memories" else "corpus", value)
            rows = value if target == "memories" else value["documents"]
            id_key = "memory_id" if target == "memories" else "doc_id"
            for row in rows:
                require(sha(row["text"].encode("utf-8")) == row["text_sha256"], "input_invalid", "hash")
            require(len({row[id_key] for row in rows}) == len(rows), "input_invalid", "unique")
            if target == "memories":
                require(len(rows) <= self.config["limits"]["memory_records"], "input_invalid", "memory_limit")
                for row in rows:
                    try:
                        datetime.fromisoformat(row["observed_at"].replace("Z", "+00:00"))
                    except ValueError as exc:
                        raise Stop("input_invalid", "schema") from exc
                    nulls = [row[k] is None for k in ("source_doc_id", "source_revision", "source_text_sha256")]
                    require(all(nulls) or not any(nulls), "input_invalid", "source_tuple")
            else:
                for row in rows:
                    require(len(row["text"].encode("utf-8")) <= self.config["limits"]["source_document_bytes"],
                            "input_invalid", "source_document_bytes")
        elif target == "scenarios":
            self.validate("scenario_list", value)
            for row in value:
                for name in row["raw_sequence"]:
                    path = (self.directory / name).resolve()
                    require(path.is_relative_to(self.directory) and name in self.raw_paths, "input_invalid", "path")
        elif target == "config":
            self.validate("config", value)
            try:
                datetime.fromisoformat(value["evaluation_time"].replace("Z", "+00:00"))
            except ValueError as exc:
                raise Stop("input_invalid", "schema") from exc
        else:
            raise Stop("input_invalid", "unknown_target")

    def initial_current(self, owner, task):
        return copy.deepcopy({"actor": self.actors[owner], "task": self.tasks[task],
                              "documents": self.sources, "memories": self.memories})

    def binding(self, current):
        task = current["task"]
        source_scope = [{k: row[k] for k in ("evidence_id", "doc_id", "revision", "text_sha256", "allow_groups")}
                        for row in current["documents"] if row["evidence_id"] in task["allowed_evidence_ids"]]
        value = {"contract_version": VERSION, "owner_id": current["actor"]["owner_id"],
                 "groups": current["actor"]["groups"], "task": task,
                 "source_scope": sorted(source_scope, key=lambda row: row["evidence_id"]),
                 "input_manifest_sha256": self.freeze["manifest_sha256"]}
        self.validate("binding", value)
        return value

    def request(self, owner, proposal):
        value = {"contract_version": VERSION, "owner_id": owner,
                 **{k: v for k, v in proposal.items() if k != "kind"}}
        self.validate("request", value)
        return value

    def expanded_proposal_schema(self):
        def expand(value):
            if isinstance(value, dict):
                if "$ref" in value:
                    return expand(self.schemas["$defs"][value["$ref"].split("/")[-1]])
                return {k: expand(v) for k, v in value.items()}
            if isinstance(value, list):
                return [expand(v) for v in value]
            return value
        return expand(self.schemas["$defs"]["proposal"])


def zero_state():
    return {"phase": "ready", "counters": {k: 0 for k in COUNTERS}, "next_proposal_index": 0,
            "active_operation_id": None, "request_sha256": None, "accepted_receipt_sha256": None,
            "terminal_outcome": None}


def schema_signature(connection):
    return connection.execute(
        "SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name").fetchall()


def connect(path, inputs, ddl_name, create=False):
    path = Path(path)
    require(create or path.is_file(), "state_integrity_error", "missing_database")
    config = inputs.config["sqlite"]
    connection = sqlite3.connect(path, timeout=config["connect_timeout_ms"] / 1000, autocommit=True)
    try:
        require(connection.execute("PRAGMA journal_mode=DELETE").fetchone()[0].lower() == "delete",
                "state_integrity_error", "journal_mode")
        connection.execute("PRAGMA synchronous=EXTRA")
        connection.execute("PRAGMA foreign_keys=ON")
        require(connection.execute("PRAGMA synchronous").fetchone()[0] == 3 and
                connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1,
                "state_integrity_error", "connection_pragmas")
        ddl = inputs.check_file(ddl_name).decode("utf-8")
        if create:
            require(not schema_signature(connection), "state_integrity_error", "database_not_empty")
            connection.executescript(ddl)
        reference = sqlite3.connect(":memory:", autocommit=True)
        try:
            reference.executescript(ddl)
            require(schema_signature(connection) == schema_signature(reference),
                    "state_integrity_error", "database_schema")
        finally:
            reference.close()
        return connection
    except BaseException:
        connection.close()
        raise


class Ledger:
    def __init__(self, connection, inputs, binding, limits, trace=lambda **_: None):
        self.db, self.inputs, self.binding, self.limits, self.trace = connection, inputs, binding, limits, trace
        self.key = (binding["owner_id"], binding["task"]["task_id"])
        self.events, self.state, self.proposals = [], None, []
        self.operation, self.receipt = None, None

    def reduce(self, previous, kind, payload, prior_proposals):
        error = "state_integrity_error"
        if kind == "created":
            require(previous is None and payload["binding"] == self.binding, error, "created_binding")
            return zero_state()
        require(previous is not None and previous["phase"] != "terminal", error, "event_after_terminal")
        state = copy.deepcopy(previous)
        counters, phase = state["counters"], state["phase"]

        def bump(counter):
            require(counters[counter] < self.limits.get(counter, 1), error, "event_budget:" + counter)
            counters[counter] += 1
        if kind == "proposal_admitted":
            require(payload["proposal_index"] == state["next_proposal_index"], error, "proposal_sequence")
            require(not prior_proposals or prior_proposals[-1]["kind"] != "final", error, "proposal_after_final_admission")
            if payload["kind"] == "save_card":
                request = payload["request"]
                require(request is not None, error, "missing_request")
                self.inputs.validate("request", request)
                require(request["owner_id"] == self.key[0] and request["task_id"] == self.key[1] and
                        request["task_revision"] == self.binding["task"]["task_revision"] and
                        request["source_scope_id"] == self.binding["task"]["source_scope_id"] and
                        request["operation_id"] == payload["operation_id"], error, "request_binding")
                digest = sha(canonical(request))
                if phase == "ready":
                    state.update(phase="prepared", active_operation_id=request["operation_id"], request_sha256=digest)
                else:
                    require(phase == "accepted" and request["operation_id"] == state["active_operation_id"]
                            and digest == state["request_sha256"], error, "duplicate_request")
            else:
                require(phase == "accepted" and payload["request"] is None
                        and payload["operation_id"] == state["active_operation_id"], error, "final_precondition")
            bump("proposals_admitted")
            state["next_proposal_index"] += 1
        elif kind == "recovery_reserved":
            bump("recovery_sessions_reserved")
        elif kind in ("dispatch_reserved", "receipt_query_reserved", "receipt_absent"):
            require(payload["operation_id"] == state["active_operation_id"], error, "operation_binding")
            if kind == "dispatch_reserved":
                require(phase == "prepared", error, "dispatch_phase")
                bump("dispatches_reserved")
                state["phase"] = "dispatched"
            elif kind == "receipt_query_reserved":
                require(phase == "dispatched", error, "query_phase")
                bump("receipt_queries_reserved")
            else:
                require(phase == "dispatched" and self.events and
                        self.events[-1]["kind"] == "receipt_query_reserved", error, "absence_without_query")
                state["phase"] = "prepared"
        elif kind == "receipt_accepted":
            receipt = payload["receipt"]
            self.inputs.validate("receipt", receipt)
            require(phase == "dispatched" and receipt["owner_id"] == self.key[0]
                    and receipt["task_id"] == self.key[1] and receipt["operation_id"] == state["active_operation_id"]
                    and receipt["request_sha256"] == state["request_sha256"] and
                    receipt["artifact_sha256"] == state["request_sha256"] and
                    receipt["task_revision"] == self.binding["task"]["task_revision"] and
                    receipt["source_scope_id"] == self.binding["task"]["source_scope_id"],
                    error, "receipt_transition")
            bump("observations_accepted")
            state.update(phase="accepted", accepted_receipt_sha256=sha(canonical(receipt)))
        elif kind == "final_committed":
            require(phase == "accepted" and prior_proposals and prior_proposals[-1]["kind"] == "final"
                    and payload["operation_id"] == state["active_operation_id"] and
                    payload["receipt_sha256"] == state["accepted_receipt_sha256"], error, "final_transition")
            bump("validation_commits")
            state.update(phase="terminal", terminal_outcome="final_submitted")
        else:
            raise Stop(error, "unknown_event")
        self.inputs.validate("state", state)
        return state

    def load(self):
        self.events, self.state, self.proposals = [], None, []
        self.operation, self.receipt = None, None
        try:
            task = self.db.execute("SELECT binding_json,binding_sha256,last_event_seq,state_json,state_sha256 "
                                   "FROM tasks WHERE owner_id=? AND task_id=?", self.key).fetchone()
            require(task is not None and task[0] == canonical(self.binding) and sha(task[0]) == task[1],
                    "state_integrity_error", "task_binding")
            rows = self.db.execute("SELECT seq,kind,event_json,event_sha256 FROM events "
                                   "WHERE owner_id=? AND task_id=? ORDER BY seq", self.key).fetchall()
            require(1 <= len(rows) <= self.limits["events"], "state_integrity_error", "event_count")
            proposal_rows = self.db.execute("SELECT proposal_index,raw_bytes,raw_sha256,kind,operation_id "
                "FROM proposals WHERE owner_id=? AND task_id=? ORDER BY proposal_index", self.key).fetchall()
            for seq, kind, raw, digest in rows:
                event = strict_json(raw)
                self.inputs.validate("event", event)
                unhashed = {k: v for k, v in event.items() if k != "event_sha256"}
                require(seq == len(self.events) + 1 and event["seq"] == seq and event["kind"] == kind
                        and event["owner_id"] == self.key[0] and event["task_id"] == self.key[1]
                        and event["event_sha256"] == digest == sha(canonical(unhashed))
                        and raw == canonical(event)
                        and event["previous_event_sha256"] == (self.events[-1]["event_sha256"] if self.events else None),
                        "state_integrity_error", "event_chain")
                next_state = self.reduce(self.state, kind, event["payload"], self.proposals)
                require(next_state == event["state_after"], "state_integrity_error", "state_transition")
                if kind == "proposal_admitted":
                    payload = event["payload"]
                    index = payload["proposal_index"]
                    require(index < len(proposal_rows), "state_integrity_error", "missing_proposal")
                    row = proposal_rows[index]
                    require(row[0] == index and row[2] == payload["raw_sha256"] == sha(row[1]) and
                            row[3] == payload["kind"] and row[4] == payload["operation_id"],
                            "state_integrity_error", "proposal_projection")
                    proposal = strict_json(row[1], self.limits["raw_proposal_bytes"])
                    self.inputs.validate_target("proposal", proposal, self.key[1],
                                               self.inputs.initial_current(*self.key))
                    request = self.inputs.request(self.key[0], proposal) if proposal["kind"] == "save_card" else None
                    require(proposal["kind"] == payload["kind"] and proposal["operation_id"] == payload["operation_id"]
                            and request == payload["request"], "state_integrity_error", "proposal_request")
                    self.proposals.append(proposal)
                    if request is not None:
                        self.operation = request
                if kind == "receipt_accepted":
                    self.receipt = event["payload"]["receipt"]
                self.state = next_state
                self.events.append(event)
            require(len(self.proposals) == len(proposal_rows) and task[2] == len(self.events)
                    and task[3] == canonical(self.state) and sha(task[3]) == task[4],
                    "state_integrity_error", "task_projection")
            operations = self.db.execute("SELECT operation_id,request_json,request_sha256 FROM operations "
                                         "WHERE owner_id=? AND task_id=?", self.key).fetchall()
            receipts = self.db.execute("SELECT operation_id,receipt_json,receipt_sha256 FROM accepted_receipts "
                                       "WHERE owner_id=? AND task_id=?", self.key).fetchall()
            require(operations == ([(self.operation["operation_id"], canonical(self.operation), sha(canonical(self.operation)))]
                                   if self.operation else []), "state_integrity_error", "operation_projection")
            require(receipts == ([(self.receipt["operation_id"], canonical(self.receipt), sha(canonical(self.receipt)))]
                                 if self.receipt else []), "state_integrity_error", "receipt_projection")
            return self.state
        except (Stop, ValueError, KeyError, IndexError, TypeError, sqlite3.DatabaseError) as exc:
            self.state = None
            raise Stop("state_integrity_error", "authority:" + str(exc)) from exc

    def append(self, kind, payload, raw=None, expected_seq=None, before_commit=lambda: None):
        old_seq = len(self.events) if expected_seq is None else expected_seq
        state = self.reduce(self.state, kind, payload, self.proposals)
        require(old_seq < self.limits["events"], "event_budget", "event_budget")
        event = {"contract_version": VERSION, "owner_id": self.key[0], "task_id": self.key[1],
                 "seq": old_seq + 1, "kind": kind, "payload": payload, "state_after": state,
                 "previous_event_sha256": self.events[-1]["event_sha256"] if self.events else None}
        event["event_sha256"] = sha(canonical(event))
        self.inputs.validate("event", event)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if kind == "created":
                self.db.execute("INSERT INTO tasks VALUES(?,?,?,?,?,?,?)",
                                (*self.key, canonical(self.binding), sha(canonical(self.binding)),
                                 1, canonical(state), sha(canonical(state))))
            else:
                cursor = self.db.execute("UPDATE tasks SET last_event_seq=?,state_json=?,state_sha256=? "
                    "WHERE owner_id=? AND task_id=? AND last_event_seq=?",
                    (old_seq + 1, canonical(state), sha(canonical(state)), *self.key, old_seq))
                require(cursor.rowcount == 1, "stale_writer", "revision_changed")
            self.db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)",
                            (*self.key, event["seq"], kind, canonical(event), event["event_sha256"]))
            if kind == "proposal_admitted":
                require(raw is not None and sha(raw) == payload["raw_sha256"],
                        "state_integrity_error", "raw_admission")
                self.db.execute("INSERT INTO proposals VALUES(?,?,?,?,?,?,?)",
                                (*self.key, payload["proposal_index"], raw, sha(raw),
                                 payload["kind"], payload["operation_id"]))
                if payload["request"] is not None and self.operation is None:
                    self.db.execute("INSERT INTO operations VALUES(?,?,?,?,?)",
                                    (*self.key, payload["operation_id"], canonical(payload["request"]),
                                     sha(canonical(payload["request"]))))
            if kind == "receipt_accepted":
                receipt = payload["receipt"]
                self.db.execute("INSERT INTO accepted_receipts VALUES(?,?,?,?,?)",
                                (*self.key, receipt["operation_id"], canonical(receipt), sha(canonical(receipt))))
            before_commit()
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise
        self.events.append(event)
        self.state = state
        if kind == "proposal_admitted":
            self.proposals.append(strict_json(raw))
            if payload["request"] is not None:
                self.operation = payload["request"]
        if kind == "receipt_accepted":
            self.receipt = payload["receipt"]
        self.trace(kind="application_commit", event_kind=kind, seq=event["seq"], counters=state["counters"])
        return event

    def checkpoint_value(self, event=None):
        event = event or self.events[-1]
        return {"contract_version": VERSION, "owner_id": self.key[0], "task_id": self.key[1],
                "task_revision": self.binding["task"]["task_revision"],
                "source_scope_id": self.binding["task"]["source_scope_id"],
                "last_event_seq": event["seq"], "last_event_sha256": event["event_sha256"],
                "state": event["state_after"], "state_sha256": sha(canonical(event["state_after"]))}

    def check_checkpoint(self, path):
        seq = 0
        try:
            value = read_json(path, self.limits["checkpoint_bytes"])
            self.inputs.validate("checkpoint", value)
            seq = value["last_event_seq"]
            require(1 <= seq <= len(self.events) and value == self.checkpoint_value(self.events[seq - 1]),
                    "cache_invalid", "checkpoint_binding")
            action = "current" if seq == len(self.events) else "replay_tail"
        except (Stop, OSError, ValueError, IndexError):
            action = "rebuild"
        reduced = []
        if action != "rebuild":
            # load() already audited the complete authority. Now actually
            # restore from the verified cache and reduce just its tail. This
            # second pass illustrates recovery, not an I/O/performance saving.
            restored = Ledger(self.db, self.inputs, self.binding, self.limits)
            restored.state = copy.deepcopy(value["state"])
            restored.events = list(self.events[:seq])
            restored.proposals = copy.deepcopy(self.proposals[:restored.state["next_proposal_index"]])
            for event in self.events[seq:]:
                restored.state = restored.reduce(restored.state, event["kind"], event["payload"], restored.proposals)
                require(restored.state == event["state_after"], "state_integrity_error", "checkpoint_tail_transition")
                if event["kind"] == "proposal_admitted":
                    restored.proposals.append(copy.deepcopy(self.proposals[event["payload"]["proposal_index"]]))
                restored.events.append(event)
                reduced.append(event["seq"])
            require(restored.state == self.state, "state_integrity_error", "checkpoint_restored_projection")
            self.state = restored.state
        self.trace(kind="checkpoint_restored", action=action,
                   full_authority_events_verified=len(self.events), restore_from_seq=seq if action != "rebuild" else 0,
                   tail_events_reduced=len(reduced), reduced_event_seqs=reduced,
                   full_events_used_for_rebuild=len(self.events) if action == "rebuild" else 0,
                   restored_state_sha256=sha(canonical(self.state)))
        self.trace(kind="checkpoint_check", action=action)
        return action


class Backend:
    def __init__(self, connection, inputs, profile="receipted", trace=lambda **_: None, fault=lambda _: None):
        self.db, self.inputs, self.profile, self.trace, self.fault = connection, inputs, profile, trace, fault

    def verify(self, receipt, request):
        try:
            self.inputs.validate("receipt", receipt)
            require(all(receipt[k] == request[k] for k in ("contract_version", "owner_id", "task_id",
                    "task_revision", "source_scope_id", "operation_id")) and
                    receipt["request_sha256"] == sha(canonical(request)) and
                    receipt["artifact_sha256"] == sha(canonical(request)) and
                    receipt["kind"] == ("durable_receipt" if self.profile == "receipted" else "live_ack"),
                    "receipt_binding_error", "receipt_binding")
        except Stop as exc:
            raise Stop("receipt_binding_error", exc.detail) from exc
        expected_id = "card-" + sha(canonical(request))
        require(receipt["artifact_id"] == expected_id if self.profile == "receipted"
                else receipt["artifact_id"].startswith(expected_id + "-"),
                "receipt_binding_error", "artifact_id_binding")
        row = self.db.execute("SELECT owner_id,task_id,operation_id,content_bytes,content_sha256 "
                              "FROM artifacts WHERE artifact_id=?", (receipt["artifact_id"],)).fetchone()
        require(row is not None and row[:3] == tuple(request[k] for k in ("owner_id", "task_id", "operation_id"))
                and row[3] == canonical(request) and row[4] == sha(row[3]) == receipt["artifact_sha256"],
                "artifact_integrity_error", "artifact_missing_or_changed")
        return receipt

    def lookup(self, request, behavior="normal"):
        require(self.profile == "receipted", "execution_unknown", "no_receipt_capability")
        self.trace(kind="receipt_query", operation_id=request["operation_id"])
        if behavior == "unavailable":
            raise Stop("execution_unknown", "receipt_query_unavailable")
        row = self.db.execute("SELECT request_sha256,artifact_id,receipt_json,receipt_sha256 "
            "FROM receipts WHERE owner_id=? AND task_id=? AND operation_id=?",
            tuple(request[k] for k in ("owner_id", "task_id", "operation_id"))).fetchone()
        if row is None:
            return None
        receipt = strict_json(row[2])
        require(row[0] == receipt["request_sha256"] and row[1] == receipt["artifact_id"]
                and row[3] == sha(row[2]) and row[2] == canonical(receipt),
                "receipt_binding_error", "receipt_storage")
        if behavior == "wrong_request":
            receipt["request_sha256"] = "0" * 64
        if behavior == "wrong_owner":
            receipt["owner_id"] = "owner-B" if request["owner_id"] == "owner-A" else "owner-A"
        return self.verify(receipt, request)

    def save(self, request):
        self.inputs.validate("request", request)
        self.trace(kind="tool_body_entry", operation_id=request["operation_id"])
        key = tuple(request[k] for k in ("owner_id", "task_id", "operation_id"))
        digest, content = sha(canonical(request)), canonical(request)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            old = self.db.execute("SELECT request_sha256,receipt_json FROM receipts "
                                 "WHERE owner_id=? AND task_id=? AND operation_id=?", key).fetchone() if self.profile == "receipted" else None
            if old is not None:
                require(old[0] == digest, "operation_conflict", "backend_id_reused_with_new_request")
                receipt = self.lookup(request)
                require(receipt is not None, "receipt_binding_error", "receipt_disappeared")
                self.db.execute("COMMIT")
                return receipt
            artifact_id = "card-" + digest
            if self.profile == "opaque":
                count = self.db.execute("SELECT count(*) FROM artifacts WHERE owner_id=? AND task_id=? AND operation_id=?", key).fetchone()[0]
                artifact_id += f"-{count + 1:04d}"
            receipt = {k: request[k] for k in ("contract_version", "owner_id", "task_id", "task_revision", "source_scope_id", "operation_id")}
            receipt.update(request_sha256=digest, artifact_id=artifact_id, artifact_sha256=digest,
                           kind="durable_receipt" if self.profile == "receipted" else "live_ack")
            self.inputs.validate("receipt", receipt)
            self.db.execute("INSERT INTO artifacts VALUES(?,?,?,?,?,?)", (artifact_id, *key, content, digest))
            if self.profile == "receipted":
                self.db.execute("INSERT INTO receipts VALUES(?,?,?,?,?,?,?)",
                                (*key, digest, artifact_id, canonical(receipt), sha(canonical(receipt))))
            self.fault("before_tool_commit")
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise
        self.trace(kind="tool_commit", artifact_id=artifact_id, receipt_kind=receipt["kind"])
        self.fault("after_tool_commit")
        return receipt
