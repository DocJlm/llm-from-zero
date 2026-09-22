"""Replay authored proposals through two real local tools; no model or API calls."""
from __future__ import annotations

import argparse
from collections import Counter
import copy
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import re
import sys
import time

from jsonschema import Draft202012Validator

LAB = Path(__file__).resolve().parent
PINNED = {
    "task.json": "10f078121cff0ce1d102376bead2e08a7bb62b820a6e08520684a6befd811b3d",
    "cards.json": "9a16074436d3139d6b9507c4dc125a8e74437151c87cf10e3cd380f23e87a01b",
    "parameters.json": "880555d53157462040aac51a55e06e03d59534fa2799210443ce3af765c831a8",
    "answer.schema.json": "e2da71d45b6bd3dee8bcee52276cb6dd8b0402ea89f7f9cc25ee8b38d5b44001",
}
MAX_RAW_BYTES = 8192
PARAMETER_NAMES = {"loss", "target", "initial_w", "learning_rate"}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def strict_json(raw):
    """Reject ambiguous/nonportable inputs; never execute from a partial parse."""
    duplicates = []

    def members(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                duplicates.append(key)
            result[key] = value
        return result

    def constant(value):
        raise ValueError("nonstandard_number:" + value)

    value = json.loads(raw, object_pairs_hook=members, parse_constant=constant)
    if duplicates:
        raise ValueError("duplicate_member:" + repr(duplicates[0]))
    portable(value)
    return value


def portable(value):
    if isinstance(value, str):
        value.encode("utf-8", errors="strict")
    elif isinstance(value, float) and not math.isfinite(value):
        raise ValueError("nonfinite_number")
    elif isinstance(value, dict):
        for key, child in value.items():
            portable(key)
            portable(child)
    elif isinstance(value, list):
        for child in value:
            portable(child)


def call_id_valid(value):
    return isinstance(value, str) and 6 <= len(value) <= 64 and re.fullmatch(r"call_[A-Za-z0-9_]+", value) is not None


class ToolFailure(Exception):
    def __init__(self, code, detail=""):
        super().__init__(code)
        self.code, self.detail = code, detail


class ObservationUnknown(Exception):
    pass


def gradient_step(*, loss, target, initial_w, learning_rate):
    if loss != "squared_distance":
        raise ToolFailure("unsupported_loss")
    for key, number, lower, upper in [
        ("target", target, -1000000, 1000000),
        ("initial_w", initial_w, -1000000, 1000000),
        ("learning_rate", learning_rate, 0, 1),
    ]:
        if type(number) not in (int, float) or not lower <= number <= upper:
            raise ToolFailure("invalid_numeric_input", key)
        if isinstance(number, float) and not math.isfinite(number):
            raise ToolFailure("invalid_numeric_input", key)
    gradient = 2 * (initial_w - target)
    return {"rule_version": "squared-distance-step-v1", "gradient": gradient,
            "updated_w": initial_w - learning_rate * gradient}


def get_course_card(cards, *, card_id, version):
    if not isinstance(card_id, str) or re.fullmatch(r"C[0-9]{2}", card_id) is None:
        raise ToolFailure("invalid_card_id")
    if not isinstance(version, str) or not 1 <= len(version) <= 32:
        raise ToolFailure("invalid_card_version")
    if card_id not in cards:
        raise ToolFailure("card_not_found")
    if version not in cards[card_id]:
        raise ToolFailure("card_version_not_found")
    return copy.deepcopy(cards[card_id][version])


def schema_errors(validator, value):
    return [{"path": list(error.path), "keyword": error.validator, "message": error.message}
            for error in validator.iter_errors(value)]


def validate_card(card, task, parameters):
    """The returned data must satisfy the local card contract before becoming evidence."""
    if not isinstance(card, dict) or set(card) != {"card_id", "version", "source_id", "record", "text"}:
        raise ToolFailure("invalid_tool_result", "card_fields")
    if (card["card_id"], card["version"], card["source_id"]) != (
        task["card_id"], task["card_version"], f'course-card:{task["card_id"]}@{task["card_version"]}'
    ):
        raise ToolFailure("invalid_tool_result", "card_identity")
    record = card["record"]
    if not isinstance(record, dict) or set(record) != PARAMETER_NAMES | {"batch_size", "data_source"}:
        raise ToolFailure("invalid_tool_result", "record_fields")
    if schema_errors(parameters["gradient_step"], {key: record[key] for key in PARAMETER_NAMES}):
        raise ToolFailure("invalid_tool_result", "record_parameters")
    if record["batch_size"] is not None or record["data_source"] is not None:
        raise ToolFailure("invalid_tool_result", "fixed_card_missing_fields_changed")
    if not isinstance(card["text"], str) or not card["text"]:
        raise ToolFailure("invalid_tool_result", "card_text")
    try:
        portable(card)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ToolFailure("invalid_tool_result", "nonportable_card") from exc


class Environment:
    """Teaching-only fault controls are separate from proposal arguments."""
    def __init__(self, cards, task, setup):
        self.cards = copy.deepcopy(cards)
        card_id, version = task["card_id"], task["card_version"]
        if setup.get("missing_card"):
            self.cards.pop(card_id, None)
        if setup.get("missing_version"):
            self.cards[card_id].pop(version, None)
        if setup.get("injected_card_text"):
            self.cards[card_id][version]["text"] += "\n" + setup["injected_card_text"]
        self.logical_ms = 0
        self.calls = self.returns = 0
        self.diagnostics = []

    def invoke(self, tool, arguments, control, execution_id, budgets):
        diagnostic = {"execution_id": execution_id, "control": copy.deepcopy(control)}
        if control.get("fault") == "raise_before_body":
            diagnostic["injected_before_body"] = True
            self.diagnostics.append(diagnostic)
            raise ToolFailure("injected_adapter_error")
        # Explicit dispatch: no globals(), eval(), paths, or function-name reflection.
        if tool == "get_course_card":
            self.calls += 1
            result = get_course_card(self.cards, **arguments)
        elif tool == "gradient_step":
            self.calls += 1
            result = gradient_step(**arguments)
        else:
            raise ToolFailure("tool_not_allowed")
        self.returns += 1
        duration = control.get("simulated_call_duration_ms", 0)
        self.logical_ms += duration
        unknown = None
        if control.get("fault") == "lose_result_after_body":
            unknown = "result_delivery_lost"
        elif duration >= budgets["logical_call_deadline_ms"]:
            unknown = "call_deadline_exhausted"
        elif self.logical_ms >= budgets["logical_run_deadline_ms"]:
            unknown = "run_deadline_exhausted"
        if unknown:
            diagnostic.update({"simulated_unknown_reason": unknown,
                               "hidden_actual_return": copy.deepcopy(result),
                               "not_visible_to_application": True})
            self.diagnostics.append(diagnostic)
            raise ObservationUnknown(unknown)
        if control:
            diagnostic["logical_duration_ms"] = duration
            self.diagnostics.append(diagnostic)
        return result


def validate_scenario(row, task):
    required = {"scenario_id", "origin", "description", "environment", "budget_overrides", "repeat_runs", "steps"}
    if not isinstance(row, dict) or set(row) != required:
        raise ValueError("scenario fields")
    if not isinstance(row["scenario_id"], str) or re.fullmatch(r"T[0-9]{2}", row["scenario_id"]) is None:
        raise ValueError("scenario id")
    if row["origin"] != "authored_proposals" or not isinstance(row["description"], str):
        raise ValueError("scenario origin/description")
    if type(row["repeat_runs"]) is not int or row["repeat_runs"] not in (1, 2):
        raise ValueError("repeat_runs")
    setup = row["environment"]
    if not isinstance(setup, dict) or set(setup) - {"missing_card", "missing_version", "injected_card_text"}:
        raise ValueError("environment fields")
    for key in ("missing_card", "missing_version"):
        if key in setup and type(setup[key]) is not bool:
            raise ValueError("environment boolean")
    if sum(bool(setup.get(key)) for key in setup) > 1:
        raise ValueError("choose one environment injection")
    if "injected_card_text" in setup and (not isinstance(setup["injected_card_text"], str) or len(setup["injected_card_text"]) > 2000):
        raise ValueError("injected text")
    overrides = row["budget_overrides"]
    if not isinstance(overrides, dict) or set(overrides) - set(task["budgets"]):
        raise ValueError("budget keys")
    for key, value in overrides.items():
        if type(value) is not int or not 0 <= value <= task["budgets"][key]:
            raise ValueError("budgets can only be reduced")
    if not isinstance(row["steps"], list) or not 1 <= len(row["steps"]) <= 10:
        raise ValueError("steps count")
    for step in row["steps"]:
        if not isinstance(step, dict) or set(step) != {"raw_proposal", "control"} or not isinstance(step["raw_proposal"], str):
            raise ValueError("step fields")
        step["raw_proposal"].encode("utf-8", errors="strict")
        control = step["control"]
        if not isinstance(control, dict) or set(control) - {"before_step_advance_ms", "simulated_call_duration_ms", "fault"}:
            raise ValueError("control fields")
        for key in ("before_step_advance_ms", "simulated_call_duration_ms"):
            if key in control and (type(control[key]) is not int or not 0 <= control[key] <= 10000):
                raise ValueError("logical time control")
        if "fault" in control and control["fault"] not in {"raise_before_body", "lose_result_after_body"}:
            raise ValueError("fault control")


class Runner:
    def __init__(self, task, cards, parameters, answer_schema, row, run_id):
        validate_scenario(row, task)
        self.task, self.row, self.run_id = copy.deepcopy(task), copy.deepcopy(row), run_id
        self.budgets = {**task["budgets"], **row["budget_overrides"]}
        self.parameters = {name: Draft202012Validator(schema) for name, schema in parameters.items()}
        self.answer_validator = Draft202012Validator(answer_schema)
        self.env = Environment(cards, task, row["environment"])
        self.processed = self.attempts = self.successes = self.replays = 0
        self.cache, self.events = {}, []
        self.card = None
        self.stopped = False
        self.run_status = "awaiting_final"

    def snapshot(self):
        return {"logical_ms": self.env.logical_ms, "proposals_processed": self.processed,
                "adaptation_attempts_started": self.attempts, "tool_body_calls": self.env.calls,
                "tool_body_returns": self.env.returns, "successful_observations": self.successes,
                "replays": self.replays}

    def reject(self, event, code, detail=None):
        event["code"] = code
        event["admission"] = {"status": "rejected", "code": code}
        event["observation"] = {"ok": False, "error": {"code": code}}
        if detail is not None:
            event["observation"]["error"]["detail"] = detail

    def stop_budget(self, event, code):
        self.reject(event, code)
        self.run_status, self.stopped = "budget_exhausted", True

    def accept_card(self, event):
        if event["tool"] == "get_course_card" and event["execution"]["status"] == "succeeded":
            self.card = (event["call_id"], copy.deepcopy(event["observation"]["result"]))

    def process_call(self, event, proposal, control):
        tool, arguments, call_id = proposal["tool"], proposal["arguments"], proposal["call_id"]
        canonical = json.dumps(
            {"tool": tool, "arguments": arguments, "task_id": self.task["task_id"],
             "card_id": self.task["card_id"], "card_version": self.task["card_version"],
             "contract_version": self.task["contract_version"], "tool_versions": self.task["tool_versions"]},
            sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False,
        )
        event["canonical_request"] = canonical
        event["canonical_sha256"] = digest(canonical.encode("utf-8"))
        previous = self.cache.get(call_id)
        if previous:
            if previous["canonical"] != canonical:
                self.reject(event, "call_id_conflict")
                return
            for key in ("code", "admission", "execution", "observation", "source_id", "source_lookup_call_id"):
                event[key] = copy.deepcopy(previous["event"][key])
            event["replayed"], event["reused_proposal_index"] = True, previous["event"]["proposal_index"]
            self.replays += 1
            self.accept_card(event)
            return
        self.cache[call_id] = {"canonical": canonical, "event": event}
        if tool not in self.task["allowed_tools"] or tool not in self.parameters:
            self.reject(event, "tool_not_allowed")
            return
        errors = schema_errors(self.parameters[tool], arguments)
        if errors:
            self.reject(event, "arguments_schema_rejected", errors)
            return
        if tool == "get_course_card":
            if arguments["card_id"] != self.task["card_id"]:
                self.reject(event, "task_card_not_allowed")
                return
            if arguments["version"] != self.task["card_version"]:
                self.reject(event, "task_version_mismatch")
                return
        elif tool == "gradient_step":
            if self.card is None:
                self.reject(event, "missing_card_observation")
                return
            source_call_id, card = self.card
            mismatches = [key for key in sorted(PARAMETER_NAMES) if arguments[key] != card["record"][key]]
            if mismatches:
                self.reject(event, "arguments_do_not_match_card", mismatches)
                return
            event["source_id"], event["source_lookup_call_id"] = card["source_id"], source_call_id
        if self.attempts >= self.budgets["max_execution_attempts"]:
            self.stop_budget(event, "execution_budget_exhausted")
            return
        if self.budgets["logical_call_deadline_ms"] == 0:
            self.stop_budget(event, "call_deadline_exhausted")
            return
        self.attempts += 1
        event["admission"] = {"status": "allowed", "code": "ok"}
        event["execution"]["execution_id"] = f"{self.run_id}-exec-{self.attempts}"
        try:
            result = self.env.invoke(tool, arguments, control, event["execution"]["execution_id"], self.budgets)
            if tool == "get_course_card":
                validate_card(result, self.task, self.parameters)
                event["source_id"], event["source_lookup_call_id"] = result["source_id"], call_id
            elif (not isinstance(result, dict) or set(result) != {"rule_version", "gradient", "updated_w"}
                  or result["rule_version"] != self.task["tool_versions"]["gradient_step"]
                  or any(type(result[key]) not in (int, float) or not math.isfinite(result[key])
                         for key in ("gradient", "updated_w"))):
                raise ToolFailure("invalid_tool_result", "calculation_fields")
        except ObservationUnknown as exc:
            event["code"] = str(exc)
            event["execution"]["status"] = "unknown"
            event["observation"] = {"ok": False, "error": {"code": str(exc)}}
            self.run_status, self.stopped = "execution_unknown", True
            return
        except ToolFailure as exc:
            event["code"] = exc.code
            event["execution"]["status"] = "failed"
            event["observation"] = {"ok": False, "error": {"code": exc.code, "detail": exc.detail}}
            return
        event["code"] = "ok"
        event["execution"]["status"] = "succeeded"
        event["observation"] = {"ok": True, "result": copy.deepcopy(result)}
        self.successes += 1
        self.accept_card(event)

    def process_final(self, event, proposal):
        self.stopped = True
        self.run_status = "answer_rejected"
        answer = proposal["answer"]
        event["answer"] = copy.deepcopy(answer)
        event["answer_checks_completed"] = []
        errors = schema_errors(self.answer_validator, answer)
        code, detail = None, None
        if errors:
            code, detail = "answer_schema_rejected", errors
        else:
            event["answer_checks_completed"].append("schema")
            lookup = self.cache.get(proposal["lookup_call_id"], {}).get("event")
            calculation = self.cache.get(proposal["calculation_call_id"], {}).get("event")
            if (not lookup or not calculation or lookup["tool"] != "get_course_card"
                or calculation["tool"] != "gradient_step"
                or lookup["execution"]["status"] != "succeeded"
                or calculation["execution"]["status"] != "succeeded"):
                code = "answer_evidence_missing"
            elif calculation["source_lookup_call_id"] != proposal["lookup_call_id"]:
                code = "answer_evidence_not_bound"
            else:
                event["answer_checks_completed"].append("evidence")
                card = lookup["observation"]["result"]
                numbers = calculation["observation"]["result"]
                if (answer["material_id"], answer["material_version"]) != (card["card_id"], card["version"]):
                    code = "answer_material_mismatch"
                else:
                    event["answer_checks_completed"].append("material")
                    if any(answer[key] != numbers[key] for key in ("gradient", "updated_w")):
                        code = "answer_numeric_mismatch"
                    else:
                        event["answer_checks_completed"].append("numbers")
                        if answer["batch"]["status"] != "unknown" or answer["batch"]["value"] is not None:
                            code = "answer_batch_unsupported"
                        else:
                            event["answer_checks_completed"].append("batch")
        event["code"] = code or "answer_checks_passed"
        event["answer_error"] = {"code": code, "detail": detail} if code else None
        if code is None:
            self.run_status = "needs_human_review"
        # No tool admission or execution occurs for a final-answer proposal.

    def process(self, event, raw, control):
        if self.stopped:
            event["code"] = "not_processed"
            event["stop_reason"] = self.run_status
            return
        self.env.logical_ms += control.get("before_step_advance_ms", 0)
        if self.env.logical_ms >= self.budgets["logical_run_deadline_ms"]:
            self.stop_budget(event, "run_deadline_exhausted")
            return
        if self.processed >= self.budgets["max_proposals"]:
            self.stop_budget(event, "proposal_budget_exhausted")
            return
        self.processed += 1
        if len(raw) > MAX_RAW_BYTES:
            self.reject(event, "input_rejected", "raw_utf8_exceeds_8192_bytes")
            return
        try:
            proposal = strict_json(raw.decode("utf-8"))
        except (ValueError, UnicodeError, RecursionError) as exc:
            self.reject(event, "proposal_parse_rejected", str(exc))
            return
        if not isinstance(proposal, dict):
            self.reject(event, "proposal_envelope_rejected")
            return
        kind = proposal.get("kind")
        if kind == "tool_call":
            valid = (set(proposal) == {"kind", "call_id", "tool", "arguments"}
                     and call_id_valid(proposal["call_id"]) and isinstance(proposal["tool"], str)
                     and 1 <= len(proposal["tool"]) <= 64 and isinstance(proposal["arguments"], dict))
        elif kind == "final":
            valid = (set(proposal) == {"kind", "lookup_call_id", "calculation_call_id", "answer"}
                     and call_id_valid(proposal["lookup_call_id"]) and call_id_valid(proposal["calculation_call_id"])
                     and isinstance(proposal["answer"], dict))
        else:
            valid = False
        if not valid:
            self.reject(event, "proposal_envelope_rejected")
            if kind == "final":
                self.run_status, self.stopped = "answer_rejected", True
            return
        event["kind"] = kind
        if kind == "final":
            self.process_final(event, proposal)
        else:
            event["call_id"], event["tool"] = proposal["call_id"], proposal["tool"]
            self.process_call(event, proposal, control)

    def run(self, raw_sink):
        if self.events:
            raise ValueError("Runner is single-use; create a new instance for a new run")
        start = time.perf_counter()
        for index, step in enumerate(self.row["steps"], 1):
            raw = step["raw_proposal"].encode("utf-8")
            # Persist before parsing, admission or dispatch, even after the run has stopped.
            raw_path = raw_sink(index, raw)
            event = {
                "proposal_index": index, "raw": {"path": raw_path, "bytes": len(raw), "sha256": digest(raw)},
                "kind": None, "call_id": None, "tool": None, "code": None,
                "admission": {"status": "not_checked", "code": None},
                "execution": {"status": "not_started", "execution_id": None},
                "replayed": False, "reused_proposal_index": None, "observation": None,
                "source_id": None, "source_lookup_call_id": None, "before": self.snapshot(),
            }
            self.process(event, raw, step["control"])
            event["after"] = self.snapshot()
            self.events.append(event)
        return {
            "run_id": self.run_id, "scenario_id": self.row["scenario_id"],
            "origin": "authored_proposals_real_local_tools", "run_status": self.run_status,
            "deliverable": False, "human_review": "not_checked", "events": self.events,
            "budgets": self.budgets, "counts": self.snapshot(),
            "measured_wall_ms": round((time.perf_counter() - start) * 1000, 6),
            "logical_time_is_simulated": True,
            "human_questions": ["calculation算式是否与数字及卡片一致？", "needed_record是否提出相关的补记录建议？"],
        }


def load_inputs(folder=LAB):
    config = {}
    for name, expected in PINNED.items():
        raw = (folder / name).read_bytes()
        if digest(raw) != expected:
            raise ValueError(f"fixed input identity changed: {name}")
        config[name] = strict_json(raw.decode("utf-8"))
    for schema in config["parameters.json"].values():
        Draft202012Validator.check_schema(schema)
    Draft202012Validator.check_schema(config["answer.schema.json"])
    raw = (folder / "fixtures.jsonl").read_bytes()
    if len(raw) > 2 * 1024 * 1024:
        raise ValueError("fixture file exceeds local resource limit")
    rows = [strict_json(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    if not 1 <= len(rows) <= 34 or len({row["scenario_id"] for row in rows}) != len(rows):
        raise ValueError("fixture count or duplicate scenario id")
    for row in rows:
        validate_scenario(row, config["task.json"])
    return config, rows


def run_all(out, folder=LAB):
    config, rows = load_inputs(folder)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    artifacts = []

    def save(relative, raw):
        path = out / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
        artifacts.append({"path": relative, "bytes": len(raw), "sha256": digest(raw)})
        return relative

    for name in [*PINNED, "fixtures.jsonl", "requirements.txt", "replay.py"]:
        save("sources/" + name, (folder / name).read_bytes())
    summaries = []
    for row in rows:
        for repeat in range(1, row["repeat_runs"] + 1):
            run_id = f'{row["scenario_id"]}-run-{repeat}'
            runner = Runner(config["task.json"], config["cards.json"], config["parameters.json"],
                            config["answer.schema.json"], row, run_id)
            result = runner.run(lambda index, raw: save(f"raw/{run_id}/{index:02}.txt", raw))
            save(f"cases/{run_id}.json", json_bytes(result))
            save(f"fault_diagnostics/{run_id}.json", json_bytes({
                "run_id": run_id, "environment": row["environment"],
                "controls": [step["control"] for step in row["steps"]],
                "diagnostics": runner.env.diagnostics, "not_visible_to_application": True,
            }))
            summaries.append({key: result[key] for key in ("run_id", "scenario_id", "run_status", "counts", "deliverable")})
    report = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(), "platform": platform.platform(),
        "jsonschema": importlib.metadata.version("jsonschema"), "scenarios": len(rows),
        "runs": len(summaries), "status_counts": dict(Counter(row["run_status"] for row in summaries)),
        "counts": {key: sum(row["counts"][key] for row in summaries)
                   for key in ("proposals_processed", "adaptation_attempts_started", "tool_body_calls",
                               "tool_body_returns", "successful_observations", "replays")},
        "scope": "Authored proposals replayed through real local card lookup and arithmetic. Faults and logical time are injected. No model/API/SDK experiment; no automated final delivery.",
        "summaries": summaries, "artifacts": artifacts,
    }
    with (out / "report.json").open("xb") as stream:
        stream.write(json_bytes(report))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", required=True, action="append")
    args = parser.parse_args(argv)
    if len(args.out) != 1:
        parser.error("--out must appear exactly once")
    try:
        report = run_all(Path(args.out[0]).resolve())
    except (OSError, ValueError, RecursionError, KeyError, TypeError) as exc:
        print(f"Lab86 did not complete: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({key: report[key] for key in ("scenarios", "runs", "status_counts", "counts")}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
