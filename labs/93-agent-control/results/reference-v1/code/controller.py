"""Bounded local control loop. No model, tokenizer, network, or review oracle."""
from copy import deepcopy
import json
import re
import time

from jsonschema import Draft202012Validator

from protocol import canonical, authored_encoding, byte_identity, parse_response, ResponseError

NO_FAULT = {"before_decision_advance_ms": 0, "decision_duration_ms": 0,
            "tool_duration_ms": 0, "fault": "none"}


def counter_state():
    return dict.fromkeys([
        "decisions_started", "tool_attempts_started", "tool_body_calls", "tool_body_returns",
        "observations_accepted", "retry_attempts_started", "replays",
        "consecutive_no_progress", "logical_elapsed_ms", "model_requests_started"], 0)


class RecordTools:
    """Actual finite in-memory functions; their cursors are not accepted evidence."""
    def __init__(self, documents, groups):
        self.documents = {d["doc_id"]: deepcopy(d) for d in documents}
        self.groups = set(groups)
        self.cursors = {}
        self.last_diagnostic = {}

    def visible(self, document):
        return bool(self.groups.intersection(document["allow_groups"]))

    def matches(self, query):
        return sorted((d for d in self.documents.values()
                       if self.visible(d) and query in d["text"]), key=lambda d: d["doc_id"])

    def find_next(self, query):
        matches = self.matches(query)
        cursor = self.cursors.get(query, 0)
        self.last_diagnostic = {}
        if cursor >= len(matches):
            return {"status": "end", "query": query, "cursor_before": cursor, "cursor_after": cursor}
        document = matches[cursor]
        self.cursors[query] = cursor + 1
        return {"status": "found", "query": query, "cursor_before": cursor, "cursor_after": cursor + 1,
                "doc_id": document["doc_id"], "revision": document["revision"]}

    def read_record(self, doc_id, revision):
        document = self.documents.get(doc_id)
        reason = ("not_found" if document is None else
                  "version_mismatch" if document["revision"] != revision else
                  "not_authorized" if not self.visible(document) else None)
        self.last_diagnostic = {"availability_reason": reason}
        if reason:
            return {"status": "unavailable"}
        return {key: document[key] for key in ("doc_id", "revision", "text", "text_sha256")} | {"status": "record"}


class FixedWorkflow:
    """Choose from the accepted public view, never from authored golden files."""
    def __init__(self, policy):
        self.policy = deepcopy(policy)

    def __call__(self, request):
        view = json.loads(request["messages"][1]["content"])
        task, observations = view["task"], view["observations"]
        if not observations and not view["feedback"]:
            value = {"kind": "tool_call", "call_id": self.policy["step1"]["call_id"], "tool": "find_next",
                     "arguments": {"query": task["query_hint"]}, "retry_of": None}
        else:
            result = observations[-1]["return"]["result"] if observations else None
            if result and result["status"] == "found":
                value = {"kind": "tool_call", "call_id": self.policy["on_found"]["call_id"], "tool": "read_record",
                         "arguments": {"doc_id": result["doc_id"], "revision": result["revision"]}, "retry_of": None}
            elif result and result["status"] == "record":
                evidence = next(e for e in view["evidence"] if e["doc_id"] == result["doc_id"]
                                and e["revision"] == result["revision"] and e["text"] == result["text"])
                value = {"kind": "final", "answer": {"status": "partial", "claims": [{
                    "text": result["text"], "citations": [{"evidence_id": evidence["evidence_id"],
                    "quote": result["text"], "occurrence": 1}]}],
                    "limitations": deepcopy(self.policy["on_record"]["limitations"])}}
            else:
                limitations = ([self.policy["on_end"]["limitation_template"].format(query_hint=task["query_hint"])]
                               if result and result["status"] == "end"
                               else deepcopy(self.policy["on_known_failure_or_unavailable"]["limitations"]))
                value = {"kind": "final", "answer": {"status": "insufficient", "claims": [], "limitations": limitations}}
        return {"raw": authored_encoding(value), "finish": "stop", "response_to": request["request_id"]}


class Controller:
    def __init__(self, context, run_spec, response_mode="action_or_final"):
        self.context = deepcopy(context)
        self.spec = {k: deepcopy(v) for k, v in run_spec.items() if k != "events"}
        self.config = self.context["config.json"]
        self.budgets = {**self.config["budgets"], **run_spec["budget_overrides"]}
        self.task = next(t for t in self.context["tasks.json"] if t["task_id"] == run_spec["task_id"])
        self.groups = self.context["actors.json"]["actors"][run_spec["actor_id"]]["groups"]
        self.scope_data = {"corpus_sha256": self.context["corpus_file_identity"]["sha256"],
                           "actor_id": run_spec["actor_id"], "groups": self.groups,
                           "contract_version": self.config["contract_version"]}
        self.scope_id = byte_identity(canonical(self.scope_data))["sha256"]
        self.backend = RecordTools(self.context["corpus.json"]["documents"], self.groups)
        self.proposal_validator = Draft202012Validator(self.context["proposal.schema.json"])
        self.return_validator = Draft202012Validator(self.context["tool-return.schema.json"])
        self.parameter_validators = {k: Draft202012Validator(v) for k, v in self.context["parameters.json"].items()}
        self.response_mode = response_mode
        self.counters = counter_state()
        self.phase, self.stop_reason, self.final_check = "running", None, "not_checked"
        self.evidence, self.observations, self.feedback = [], [], []
        self.discovered, self.ended_queries = set(), set()
        self.accepted_cursors, self.calls, self.retry_counts = {}, {}, {}
        self.requests, self.events, self.tool_attempts, self.issued = [], [], [], {}
        self.raw_responses = {}
        self.answer, self.citation_checks = None, []

    def stop(self, reason):
        assert reason in self.config["stop_reasons"]
        self.phase, self.stop_reason = "stopped", reason

    def public_view(self):
        c, b = self.counters, self.budgets
        template = self.context["template.json"]
        return {
            "task": {k: self.task[k] for k in template["task_keys"]},
            "response_mode": self.response_mode,
            "budget": {"limits": deepcopy(b),
                       "used": {k: c[k] for k in ["decisions_started", "tool_attempts_started",
                                "retry_attempts_started", "logical_elapsed_ms", "consecutive_no_progress"]},
                       "remaining": {"decisions": max(0, b["max_decisions"] - c["decisions_started"]),
                                     "tool_attempts": max(0, b["max_tool_attempts"] - c["tool_attempts_started"]),
                                     "run_ms": max(0, b["run_deadline_ms"] - c["logical_elapsed_ms"])}},
            "observations": deepcopy(self.observations), "feedback": deepcopy(self.feedback),
            "evidence": [{k: e[k] for k in ["evidence_id", "doc_id", "revision", "text",
                                          "text_sha256", "source_call_id"]} for e in self.evidence],
        }

    def make_request(self, ordinal):
        template = self.context["template.json"]
        system = template["system_text"]
        for appendix in template["contract_appendices"]:
            system += template["appendix_format"].format(
                label=appendix["label"], canonical_file_json=canonical(self.context[appendix["file"]]).decode("utf-8"))
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": canonical(self.public_view()).decode("utf-8")}]
        request = {"request_id": template["request_id_format"].format(
            scenario_id=self.spec["scenario_id"], decision_index=ordinal),
            "source_scope_id": self.scope_id, "messages": messages,
            "counter_snapshot": deepcopy(self.counters)}
        request["message_identity"] = byte_identity(canonical(messages))
        request["state_id"] = byte_identity(canonical({k: request[k] for k in [
            "request_id", "source_scope_id", "messages"]}))["sha256"]
        return request

    def advance(self, ordinal, provider, controls=None, authored_raw=None, outer_event=None):
        """Admit one request before asking provider. After stop only retain raw bytes."""
        controls = deepcopy(controls or NO_FAULT)
        trace = {"decision_index": ordinal, "processed": False,
                 "counters_before": deepcopy(self.counters), "controls": controls}
        if outer_event is not None:
            trace["authored_outer_event"] = deepcopy(outer_event)
        if authored_raw is not None:
            self.raw_responses[ordinal] = authored_raw
            trace["raw_identity"] = byte_identity(authored_raw)
        self.events.append(trace)
        if self.phase == "stopped":
            trace.update(code="not_processed", reason=self.stop_reason, counters_after=deepcopy(self.counters))
            return
        self.counters["logical_elapsed_ms"] += controls["before_decision_advance_ms"]
        if self.counters["logical_elapsed_ms"] >= self.budgets["run_deadline_ms"]:
            self.stop("logical_deadline")
        elif self.counters["decisions_started"] >= self.budgets["max_decisions"]:
            self.stop("decision_budget")
        if self.phase == "stopped":
            trace.update(code="not_processed", reason=self.stop_reason, counters_after=deepcopy(self.counters))
            return
        request = self.make_request(ordinal)
        if request["message_identity"]["bytes"] > self.budgets["max_request_bytes"]:
            trace["unsent_request"] = request
            self.stop("request_bytes")
            trace.update(code="not_processed", reason=self.stop_reason, counters_after=deepcopy(self.counters))
            return
        if request["request_id"] in self.issued:
            raise RuntimeError("A run cannot reissue the same request identity.")
        self.issued[request["request_id"]] = deepcopy(request)
        self.requests.append(request)
        trace["request_id"] = request["request_id"]
        self.counters["decisions_started"] += 1
        trace["processed"] = True
        response = provider(deepcopy(request))
        raw = response["raw"]
        if authored_raw is not None and raw != authored_raw:
            raise RuntimeError("Authored response provider changed original bytes.")
        self.raw_responses[ordinal] = raw
        trace.update(raw_identity=byte_identity(raw), finish=response["finish"], response_to=response["response_to"])
        self.counters["logical_elapsed_ms"] += controls["decision_duration_ms"]
        if self.counters["logical_elapsed_ms"] >= self.budgets["run_deadline_ms"]:
            self.stop("logical_deadline")
            outcome = {"code": "logical_deadline", "reason": "decision_deadline"}
        elif response["response_to"] != request["request_id"]:
            self.stop("response_binding_error")
            outcome = {"code": "response_binding_error"}
        elif response["finish"] != "stop":
            self.stop("response_terminal_error")
            outcome = {"code": "response_terminal_error", "reason": response["finish"]}
        else:
            outcome = self.process_raw(raw, controls)
        progress = outcome.pop("progress", False)
        trace.update(outcome)
        trace["progress"] = progress
        public_feedback = {k: outcome[k] for k in ["code", "reason", "call_id", "retryable"] if k in outcome}
        self.feedback.append({"decision_index": ordinal, **public_feedback})
        if self.phase == "running":
            self.counters["consecutive_no_progress"] = 0 if progress else self.counters["consecutive_no_progress"] + 1
            if self.counters["consecutive_no_progress"] >= self.budgets["max_consecutive_no_progress"]:
                self.stop("no_progress")
            elif self.counters["decisions_started"] >= self.budgets["max_decisions"]:
                self.stop("decision_budget")
        trace["counters_after"] = deepcopy(self.counters)

    def process_raw(self, raw, controls):
        try:
            value = parse_response(raw, self.budgets["max_response_bytes"], self.config["max_json_depth"])
        except ResponseError as exc:
            return {"code": "response_rejected", "reason": exc.code}
        is_final = isinstance(value, dict) and value.get("kind") == "final"
        if not self.proposal_validator.is_valid(value):
            if is_final:
                return self.reject_final("proposal_schema")
            return {"code": "proposal_rejected", "reason": "proposal_schema"}
        if self.response_mode == "final_only" and not is_final:
            return self.reject_final("mode_requires_final")
        if is_final:
            return self.check_final(value["answer"])
        for key in ["call_id", "retry_of"]:
            if value[key] is not None and re.fullmatch(r"call_[A-Za-z0-9_]{1,59}", value[key]) is None:
                return {"code": "proposal_rejected", "reason": "call_id_format"}
        return self.process_tool(value, controls)

    def reject_final(self, reason):
        self.final_check = "rejected"
        self.stop("final_rejected")
        return {"code": "final_rejected", "reason": reason}

    def check_final(self, answer):
        self.answer = deepcopy(answer)
        if not any(r["attempt_started"] and r["determinate"] for r in self.calls.values()):
            return self.reject_final("final_before_tool_outcome")
        strings = answer["limitations"] + [c["text"] for c in answer["claims"]]
        strings += [cit["quote"] for c in answer["claims"] for cit in c["citations"]]
        if any(not text.strip() for text in strings):
            return self.reject_final("blank_text")
        registry = {e["evidence_id"]: e for e in self.evidence}
        checks = []
        for ci, claim in enumerate(answer["claims"]):
            for qi, citation in enumerate(claim["citations"]):
                evidence = registry.get(citation["evidence_id"])
                if evidence is None:
                    return self.reject_final("evidence_not_read")
                text, quote = evidence["text"], citation["quote"]
                positions, pos = [], 0
                while True:
                    found = text.find(quote, pos)
                    if found < 0:
                        break
                    positions.append(found)
                    pos = found + 1
                if not positions:
                    return self.reject_final("quote_not_found")
                occurrence = int(citation["occurrence"])
                if occurrence > len(positions):
                    return self.reject_final("occurrence_not_found")
                start, end = positions[occurrence - 1], positions[occurrence - 1] + len(quote)
                checks.append({"claim_index": ci, "citation_index": qi, "evidence_id": evidence["evidence_id"],
                               "quote": quote, "occurrence": occurrence, "codepoint_range": [start, end],
                               "utf8_field_range": [len(text[:start].encode("utf-8")), len(text[:end].encode("utf-8"))],
                               "original_source": {**self.context["original_corpus_identity"],
                                                   "json_pointer": evidence["source_pointer"] + "/text"},
                               "coordinate_scope": "decoded original JSON text field; not whole-file byte offset",
                               "support_review": "not_checked"})
        self.citation_checks = checks
        self.final_check = "needs_support_review"
        self.stop("final_submitted")
        return {"code": "final_submitted"}

    def process_tool(self, proposal, controls):
        cid, tool, args, retry_of = [proposal[k] for k in ("call_id", "tool", "arguments", "retry_of")]
        request = {"task_id": self.task["task_id"], "contract_version": self.config["contract_version"],
                   "source_scope_id": self.scope_id, "tool": tool, "arguments": deepcopy(args), "retry_of": retry_of}
        encoded = canonical(request)
        existing = self.calls.get(cid)
        if existing:
            if existing["canonical_request_utf8"].encode("utf-8") != encoded:
                return {"code": "call_id_conflict", "call_id": cid}
            if not existing["determinate"]:
                raise RuntimeError("Unknown outcomes must already have stopped this run.")
            self.counters["replays"] += 1
            if existing.get("observation") is not None:
                self.observations.append({"replayed": True, "reused_call_id": cid, "return": deepcopy(existing["observation"])})
            return {"code": "replayed", "call_id": cid, "reused_outcome": deepcopy(existing["outcome"]),
                    "retryable": existing["retryable"]}
        entry = {"call_id": cid, "request": request, "canonical_request_utf8": encoded.decode("utf-8"),
                 "request_identity": byte_identity(encoded), "attempt_started": False, "determinate": True,
                 "retryable": False, "root_operation_id": cid, "observation": None, "outcome": None}
        self.calls[cid] = entry
        def reject(reason):
            entry["outcome"] = {"code": "admission_rejected", "reason": reason, "call_id": cid}
            return deepcopy(entry["outcome"])
        if tool not in self.config["allowed_tools"]:
            return reject("tool_not_allowed")
        if not self.parameter_validators[tool].is_valid(args):
            return reject("parameters_schema")
        if tool == "find_next" and (not args["query"].strip() or args["query"] != args["query"].strip()):
            return reject("query_whitespace")
        if tool == "read_record" and re.fullmatch(r"T[0-9]{2}", args["doc_id"]) is None:
            return reject("record_id_format")
        if retry_of is not None:
            target = self.calls.get(retry_of)
            if target is None:
                return reject("retry_target_missing")
            signature_keys = ["task_id", "contract_version", "source_scope_id", "tool", "arguments"]
            if canonical({k: request[k] for k in signature_keys}) != canonical({k: target["request"][k] for k in signature_keys}):
                return reject("retry_request_mismatch")
            if not (target["attempt_started"] and target["determinate"] and target["retryable"]):
                return reject("retry_not_allowed")
            root_id = target["root_operation_id"]
            if self.retry_counts.get(root_id, 0) >= self.budgets["max_retries_per_operation"]:
                return reject("retry_limit")
            entry["root_operation_id"] = root_id
        if self.counters["tool_attempts_started"] >= self.budgets["max_tool_attempts"]:
            entry["outcome"] = {"code": "tool_budget", "call_id": cid}
            self.stop("tool_budget")
            return deepcopy(entry["outcome"])
        self.counters["tool_attempts_started"] += 1
        entry["attempt_started"] = True
        if retry_of is not None:
            self.counters["retry_attempts_started"] += 1
            root_id = entry["root_operation_id"]
            self.retry_counts[root_id] = self.retry_counts.get(root_id, 0) + 1
        attempt = {"execution_id": f"exec_{self.counters['tool_attempts_started']:03d}", "call_id": cid,
                   "tool": tool, "arguments": deepcopy(args), "body_called": False, "body_returned": False,
                   "accepted": False, "fault_diagnostics": {"fault": controls["fault"]}}
        self.tool_attempts.append(attempt)
        entry["execution_id"] = attempt["execution_id"]
        fault = controls["fault"]
        if fault in {"transient_before_body", "exception_before_body"}:
            entry["retryable"] = fault == "transient_before_body"
            entry["outcome"] = {"code": "tool_failed", "reason": fault, "call_id": cid, "retryable": entry["retryable"]}
            attempt["status"] = "known_failure_before_body"
            return deepcopy(entry["outcome"])
        self.counters["tool_body_calls"] += 1
        attempt["body_called"] = True
        try:
            result = (self.backend.find_next(args["query"]) if tool == "find_next"
                      else self.backend.read_record(args["doc_id"], args["revision"]))
        except Exception as exc:
            attempt["fault_diagnostics"]["exception_type"] = type(exc).__name__
            return self.unknown(entry, attempt, "backend_exception")
        self.counters["tool_body_returns"] += 1
        attempt["body_returned"] = True
        envelope = {"call_id": cid, "tool": tool, "source_scope_id": self.scope_id, "result": result}
        attempt["fault_diagnostics"].update(backend_return=deepcopy(envelope),
            backend_cursors=deepcopy(self.backend.cursors), **deepcopy(self.backend.last_diagnostic))
        self.counters["logical_elapsed_ms"] += controls["tool_duration_ms"]
        if self.counters["logical_elapsed_ms"] >= self.budgets["run_deadline_ms"]:
            return self.unknown(entry, attempt, "run_deadline")
        if controls["tool_duration_ms"] >= self.budgets["call_deadline_ms"]:
            return self.unknown(entry, attempt, "call_deadline")
        if fault == "lost_result_after_body":
            return self.unknown(entry, attempt, fault)
        if fault == "wrong_return_call_id":
            envelope["call_id"] = "call_wrong"
        elif fault == "wrong_record_revision":
            envelope["result"]["revision"] = "v999"
        elif fault == "wrong_record_text":
            envelope["result"]["text"] = "损坏的教学返回。"
        attempt["delivered_return"] = deepcopy(envelope)
        raw_return = canonical(envelope)
        attempt["return_identity"] = byte_identity(raw_return)
        if len(raw_return) > self.budgets["max_observation_bytes"]:
            return self.unknown(entry, attempt, "observation_bytes")
        reason = self.validate_return(envelope, cid, tool, args)
        if reason:
            return self.unknown(entry, attempt, reason)
        attempt.update(accepted=True, status="accepted")
        self.counters["observations_accepted"] += 1
        entry["observation"] = deepcopy(envelope)
        self.observations.append({"replayed": False, "return": deepcopy(envelope)})
        progress = self.accept_result(result, cid)
        entry["outcome"] = {"code": result["status"], "call_id": cid}
        return {**deepcopy(entry["outcome"]), "progress": progress}

    def unknown(self, entry, attempt, reason):
        entry["determinate"] = False
        entry["outcome"] = {"code": "execution_unknown", "reason": reason, "call_id": entry["call_id"]}
        attempt.update(status="unknown", reason=reason)
        self.stop("execution_unknown")
        return deepcopy(entry["outcome"])

    def validate_return(self, envelope, cid, tool, args):
        if not self.return_validator.is_valid(envelope):
            return "observation_schema"
        if envelope["call_id"] != cid:
            return "observation_call_id"
        if envelope["tool"] != tool or envelope["source_scope_id"] != self.scope_id:
            return "observation_scope"
        result = envelope["result"]
        if tool == "read_record":
            document = self.backend.documents.get(args["doc_id"])
            if document is None or document["revision"] != args["revision"] or not self.backend.visible(document):
                expected = {"status": "unavailable"}
            else:
                expected = {k: document[k] for k in ["doc_id", "revision", "text", "text_sha256"]} | {"status": "record"}
            return None if result == expected else "observation_record_mismatch"
        query = args["query"]
        matches = self.backend.matches(query)
        before = self.accepted_cursors.get(query, 0)
        expected = {"status": "end", "query": query, "cursor_before": before, "cursor_after": before}
        if before < len(matches):
            expected.update(status="found", cursor_after=before + 1,
                            doc_id=matches[before]["doc_id"], revision=matches[before]["revision"])
        return None if result == expected else "observation_cursor_mismatch"

    def accept_result(self, result, cid):
        status = result["status"]
        if status in {"found", "end"}:
            self.accepted_cursors[result["query"]] = result["cursor_after"]
        if status == "end":
            progress = result["query"] not in self.ended_queries
            self.ended_queries.add(result["query"])
            return progress
        if status == "found":
            key = (result["doc_id"], result["revision"])
            progress = key not in self.discovered
            self.discovered.add(key)
            return progress
        if status == "record":
            self.discovered.add((result["doc_id"], result["revision"]))
            if any(all(e[k] == result[k] for k in ["doc_id", "revision", "text"]) for e in self.evidence):
                return False
            self.evidence.append({"evidence_id": f"E{len(self.evidence) + 1:02d}",
                **{k: result[k] for k in ["doc_id", "revision", "text", "text_sha256"]},
                "source_call_id": cid, "source_pointer": self.backend.documents[result["doc_id"]]["source_pointer"]})
            return True
        return False

    def finish(self, wall_seconds):
        if self.phase == "running":
            self.stop("input_exhausted")
        return {
            "scenario_id": self.spec["scenario_id"], "task_id": self.task["task_id"],
            "actor_id": self.spec["actor_id"], "origin": self.spec["origin"],
            "source_scope": "offline_fixed_course_records", "source_scope_id": self.scope_id,
            "phase": self.phase, "stop_reason": self.stop_reason, "final_check": self.final_check,
            "deliverable": False, "counters": deepcopy(self.counters), "evidence": deepcopy(self.evidence),
            "evidence_doc_ids": [e["doc_id"] for e in self.evidence], "accepted_cursors": deepcopy(self.accepted_cursors),
            "ended_queries": sorted(self.ended_queries), "calls": deepcopy(self.calls),
            "requests": deepcopy(self.requests), "events": deepcopy(self.events),
            "tool_attempts": deepcopy(self.tool_attempts), "answer": deepcopy(self.answer),
            "citation_checks": deepcopy(self.citation_checks), "manual_review": "not_checked",
            "processed_step_codes": [e["code"] for e in self.events if e["processed"]],
            "step_reasons": {str(e["decision_index"]): e["reason"] for e in self.events if e["processed"] and "reason" in e},
            "wall_seconds": wall_seconds, "wall_scope": "actual local controller execution; excludes model/network and is separate from logical_elapsed_ms",
        }


def run_authored(bundle, scenario):
    engine = Controller(bundle.runtime_context(), scenario)
    start = time.perf_counter()
    for event in scenario["events"]:
        raw = bundle.raw[event["raw_file"]["path"]]
        def provider(request, raw=raw, event=event):
            return {"raw": raw, "finish": event["finish"], "response_to": event["response_to"]}
        engine.advance(event["decision_index"], provider, event["controls"], raw, event)
    return engine.finish(time.perf_counter() - start), engine.raw_responses


def run_workflow(bundle, spec):
    engine = Controller(bundle.runtime_context(), spec)
    provider = FixedWorkflow(bundle.data["workflow-policy.json"])
    start = time.perf_counter()
    ordinal = 1
    while engine.phase == "running":
        engine.advance(ordinal, provider)
        ordinal += 1
    return engine.finish(time.perf_counter() - start), engine.raw_responses
