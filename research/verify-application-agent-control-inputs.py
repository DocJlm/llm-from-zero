"""Verify and freeze Lab93 inputs only. Does not execute its controller/tools."""
from pathlib import Path
from copy import deepcopy
from importlib.metadata import version
import hashlib
import json
import math
import re

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/93-agent-control"
REPORT = ROOT / "research/application-agent-control-lab-freeze.json"


def read(name):
    return json.loads((LAB / name).read_bytes())


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def strict_raw(raw, limit, max_depth):
    """Static classification of authored bytes, not replay or tool dispatch."""
    if len(raw) > limit:
        return None, "response_bytes"
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None, "utf8"
    if text.startswith("\ufeff"):
        return None, "bom"

    class RawError(Exception):
        pass

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise RawError("duplicate_key")
            result[key] = value
        return result

    def constant(_):
        raise RawError("nonstandard_constant")

    def walk(value, depth=0):
        if isinstance(value, float) and not math.isfinite(value):
            raise RawError("nonfinite_number")
        if isinstance(value, str) and any(0xD800 <= ord(c) <= 0xDFFF for c in value):
            raise RawError("unicode_surrogate")
        if isinstance(value, (dict, list)):
            depth += 1
            if depth > max_depth:
                raise RawError("json_depth")
            if isinstance(value, dict):
                for key, item in value.items():
                    walk(key, depth)
                    walk(item, depth)
            else:
                for item in value:
                    walk(item, depth)
    try:
        value = json.loads(text, object_pairs_hook=pairs, parse_constant=constant)
        walk(value)
    except RawError as exc:
        return None, str(exc)
    except (ValueError, RecursionError):
        return None, "json_syntax"
    return value, None


def main():
    assert not REPORT.exists(), "Refusing to replace an existing freeze."
    for filename in ["controller.py", "replay.py", "test_controller.py"]:
        assert not (LAB / filename).exists(), "Freeze must precede controller implementation."
    schema_names = ["answer.schema.json", "proposal.schema.json", "inputs.schema.json", "tool-return.schema.json"]
    for name in schema_names:
        Draft202012Validator.check_schema(read(name))
    parameters = read("parameters.json")
    for schema in parameters.values():
        Draft202012Validator.check_schema(schema)
    proposal_validator = Draft202012Validator(read("proposal.schema.json"))
    inputs_schema = read("inputs.schema.json")
    budgets_validator = Draft202012Validator({
        **inputs_schema, "$ref": "#/$defs/budgets"})
    scenarios_validator = Draft202012Validator({
        **inputs_schema, "$ref": "#/$defs/scenarios"})
    config, corpus, actors, tasks = [read(n) for n in ["config.json", "corpus.json", "actors.json", "tasks.json"]]
    budgets_validator.validate(config["budgets"])
    assert all(type(n) is int for n in config["budgets"].values())
    sources = read("source-bindings.json")
    for spec in sources["files"]:
        assert identity(ROOT / spec["path"]) == spec, spec["path"]
    original_corpus = json.loads((ROOT / sources["files"][0]["path"]).read_bytes())
    original_actors = json.loads((ROOT / sources["files"][1]["path"]).read_bytes())
    original_queries = json.loads((ROOT / sources["files"][2]["path"]).read_bytes())
    assert actors == original_actors
    assert len(corpus["documents"]) == 11
    for n, projected in enumerate(corpus["documents"]):
        original = original_corpus["documents"][n]
        assert {k: projected[k] for k in original} == original
        assert set(projected) == set(original) | {"source_pointer", "text_sha256"}
        assert projected["source_pointer"] == f"/documents/{n}"
        assert projected["text_sha256"] == hashlib.sha256(original["text"].encode("utf-8")).hexdigest()
    assert [r["doc_id"] for r in corpus["excluded"]] == ["T12", "T13", "T14"]
    by_q = {r["id"]: r for r in original_queries}
    for task, qid, hint in zip(tasks, ["Q01", "Q03", "Q08"], ["甲组", "丙组", "番茄"]):
        assert set(task) == {"task_id", "source_query_id", "question", "query_hint", "source_scope"}
        assert task["question"] == by_q[qid]["text"] and task["source_query_id"] == qid
        assert task["query_hint"] == hint
    assert (LAB / "answer.schema.json").read_bytes() == (ROOT / sources["files"][3]["path"]).read_bytes()
    assert read("proposal.schema.json")["$defs"]["answer"] == read("answer.schema.json")
    scenarios, workflows = read("scenarios.json"), read("workflow-cases.json")
    scenarios_validator.validate(scenarios)
    assert len(scenarios) == 67 and len(workflows) == 3
    ids = [s["scenario_id"] for s in scenarios + workflows]
    assert len(ids) == len(set(ids))
    expectations = read("expectations.json")["runs"]
    exp = {e["scenario_id"]: e for e in expectations}
    assert len(exp) == len(expectations) == len(ids) == 70 and set(exp) == set(ids)
    golden = {r["scenario_id"]: r["golden_proposals"] for r in read("workflow-golden.json")["cases"]}
    all_raw, classifications = [], []
    for scenario in scenarios:
        sid = scenario["scenario_id"]
        budgets = {**config["budgets"], **scenario["budget_overrides"]}
        budgets_validator.validate(budgets)
        assert all(type(n) is int for n in budgets.values())
        expected = exp[sid]
        counters = expected["counters"]
        assert expected["stop_reason"] in config["stop_reasons"] and expected["deliverable"] is False
        assert all(type(n) is int and n >= 0 for n in counters.values())
        assert counters["decisions_started"] == len(expected["processed_step_codes"])
        assert counters["decisions_started"] <= len(scenario["events"])
        assert counters["decisions_started"] <= budgets["max_decisions"]
        assert counters["tool_attempts_started"] <= budgets["max_tool_attempts"]
        assert counters["tool_body_returns"] <= counters["tool_body_calls"] <= counters["tool_attempts_started"]
        assert counters["observations_accepted"] <= counters["tool_body_returns"]
        assert counters["model_requests_started"] == 0
        for ordinal, event in enumerate(scenario["events"], 1):
            assert type(event["decision_index"]) is int and event["decision_index"] == ordinal
            assert all(type(v) is int for k, v in event["controls"].items() if k != "fault")
            spec = event["raw_file"]
            assert re.fullmatch(r"raw/S[0-9]{2}/d[0-9]{2}\.txt", spec["path"])
            assert spec["path"] == f"raw/{sid}/d{ordinal:02d}.txt"
            actual = identity(LAB / spec["path"])
            assert actual["bytes"] == spec["bytes"] and actual["sha256"] == spec["sha256"]
            assert actual["bytes"] <= config["max_fixture_raw_bytes"]
            all_raw.append(actual)
            value, error = strict_raw((LAB / spec["path"]).read_bytes(),
                                      budgets["max_response_bytes"], config["max_json_depth"])
            is_current = event["response_to"] == f"{sid}:d{ordinal:02d}"
            schema_valid = error is None and proposal_validator.is_valid(value)
            # Raw classifications are prospective parser evidence only, not run outcomes.
            classifications.append({"scenario_id": sid, "decision_index": ordinal,
                                    "raw_parse_error": error, "proposal_schema_valid": schema_valid,
                                    "finish": event["finish"], "current_response_binding": is_current})
            if event["controls"]["fault"] != "none":
                assert schema_valid and event["finish"] == "stop" and value["kind"] == "tool_call"
                if event["controls"]["fault"] in ["wrong_record_revision", "wrong_record_text"]:
                    assert value["tool"] == "read_record"
            if ordinal <= counters["decisions_started"]:
                code = expected["processed_step_codes"][ordinal - 1]
                reason = expected["step_reasons"].get(str(ordinal))
                if code == "response_rejected":
                    assert error == reason, (sid, ordinal, error, reason)
                if reason == "proposal_schema":
                    assert error is None and not schema_valid, sid
        assert len(expected["evidence_doc_ids"]) == len(set(expected["evidence_doc_ids"]))
    docs = {d["doc_id"]: d for d in corpus["documents"]}
    for workflow in workflows:
        sid = workflow["scenario_id"]
        assert workflow["policy_id"] == "first-match-extractive-v1" and workflow["origin"] == "code_workflow"
        assert workflow["actor_id"] == "learner" and workflow["budget_overrides"] == {}
        events = golden[sid]
        assert len(events) == exp[sid]["counters"]["decisions_started"]
        for event in events:
            spec = event["raw_file"]
            assert re.fullmatch(r"raw/W[0-9]{2}/d[0-9]{2}\.txt", spec["path"])
            actual = identity(LAB / spec["path"])
            assert actual["bytes"] == spec["bytes"] and actual["sha256"] == spec["sha256"]
            all_raw.append(actual)
            proposal_validator.validate(json.loads((LAB / spec["path"]).read_bytes()))
        task = next(t for t in tasks if t["task_id"] == workflow["task_id"])
        first = json.loads((LAB / events[0]["raw_file"]["path"]).read_bytes())
        assert first["arguments"] == {"query": task["query_hint"]}
        matching = [d for d in corpus["documents"] if "learner" in d["allow_groups"] and task["query_hint"] in d["text"]]
        final = json.loads((LAB / events[-1]["raw_file"]["path"]).read_bytes())["answer"]
        if matching:
            # Design check against fixed source; this is not executing the workflow.
            assert json.loads((LAB / events[1]["raw_file"]["path"]).read_bytes())["arguments"]["doc_id"] == matching[0]["doc_id"]
            assert final["claims"][0]["text"] == matching[0]["text"]
        else:
            assert final["status"] == "insufficient" and not final["claims"]
    assert len(all_raw) == len({r["path"] for r in all_raw}) == 157
    assert sum(r["bytes"] for r in all_raw) <= config["max_total_fixture_bytes"]
    reviews = read("manual-reviews.json")["reviews"]
    reviewed_ids = set()
    for review in reviews:
        sid = review["scenario_id"]
        assert sid not in reviewed_ids
        reviewed_ids.add(sid)
        assert exp[sid]["final_check"] == "needs_support_review"
        assert review["final_decision_index"] == exp[sid]["counters"]["decisions_started"]
        spec = review["raw_final"]
        actual = identity(LAB / spec["path"])
        assert actual["bytes"] == spec["bytes"] and actual["sha256"] == spec["sha256"]
        final = json.loads((LAB / spec["path"]).read_bytes())["answer"]
        assert len(review["claim_support"]) == len(review["citation_support"]) == len(final["claims"])
        assert review["independent"] is False and review["blind"] is False and review["reason"]
        assert all(type(x) is bool for x in review["claim_support"] + review["citation_support"])
    assert reviewed_ids == {sid for sid, e in exp.items() if e["final_check"] == "needs_support_review"}
    assert len(reviews) == 24
    invalids = read("invalid-inputs.json")["cases"]
    assert len(invalids) == len({i["id"] for i in invalids}) == 20
    for invalid in invalids:
        assert invalid["expected_error"] and invalid["reason"]
        if invalid["operation"] == "remove_raw":
            assert (LAB / invalid["target"]).is_file()
            continue
        value = deepcopy(read(invalid["target"]))
        if invalid["operation"] == "append_copy":
            assert invalid["path"] == [] and isinstance(value, list)
            assert 0 <= invalid["value"] < len(value)
        else:
            assert invalid["operation"] == "set"
            parent = value
            for key in invalid["path"][:-1]:
                parent = parent[key]
            assert invalid["path"][-1] in parent if isinstance(parent, dict) else 0 <= invalid["path"][-1] < len(parent)
    generation = read("generation-design.json")
    assert generation["status"] == "design_only_not_executed"
    assert len(generation["tasks"]) * len(generation["conditions"]) * len(generation["seeds"]) == 6
    assert generation["model"]["revision"] == "c1899de289a04d12100db370d81485cdf75e47ca"
    assert generation["token_contract"]["input_cap"] + generation["token_contract"]["per_request_max_new_tokens"] == generation["token_contract"]["operating_window"]
    assert generation["chat_template"]["enable_thinking"] is False
    live_budgets = {**config["budgets"], **generation["live_budget_overrides"]}
    budgets_validator.validate(live_budgets)
    assert live_budgets["run_deadline_ms"] == generation["live_time_contract"]["whole_run_wall_cap_ms"] == 1800000
    assert generation["live_time_contract"]["per_model_request_wall_cap_ms"] == 300000
    assert live_budgets["call_deadline_ms"] == config["budgets"]["call_deadline_ms"] == 1000
    # Bind every currently authored input, including prose contracts and raw bytes.
    files = [identity(p) for p in sorted(LAB.rglob("*")) if p.is_file()]
    result = {
        "schema_version": "agent-control-input-freeze-v2", "date": "2026-10-06",
        "status": "verified_inputs_frozen_before_controller",
        "contract": "labs/93-agent-control/CONTRACT.md", "files": files,
        "source_bindings": sources["files"],
        "authoring_script": identity(ROOT / "research/author-application-agent-control-inputs.py"),
        "verification_script": identity(Path(__file__).resolve()),
        "supersedes": identity(ROOT / "research/manifests/application-agent-control-lab-freeze-20261006-v1.json"),
        "revision_reason": "Separate future live-model wall-time profile from offline5000ms logical fixtures; all67+3 authored trajectories/expectations unchanged before implementation.",
        "counts": {"authored_scenarios": len(scenarios), "authored_events": 149,
                   "workflow_cases": len(workflows), "workflow_golden_events": 8,
                   "raw_files": len(all_raw), "raw_bytes": sum(r["bytes"] for r in all_raw),
                   "expectations": len(expectations), "manual_reviews": len(reviews),
                   "invalid_input_designs": len(invalids), "model_design_runs": 6,
                   "source_bindings": len(sources["files"]), "input_files": len(files)},
        "static_raw_classifications": classifications,
        "validation": {"jsonschema_version": version("jsonschema"), "schemas_checked": 6,
                       "source_and_raw_hashes": "matched",
                       "projection_and_answer_schema": "matched",
                       "expectation_counter_consistency": "checked arithmetic inequalities and explicit row lengths; not replayed",
                       "workflow_golden": "source-based author design consistency; no code policy executed",
                       "manual_reviews": "bound to exact final bytes; author judgments, not independently validated",
                       "invalid_mutations": "targets/paths/value recipes checked; runtime rejection not executed",
                       "generation": "specified only; no tokenizer, weights, API or GPU execution"},
        "execution": {"controller_exists": False, "controller_executed": False,
                      "tool_bodies_executed": False, "model_executed": False,
                      "independent_review": False},
        "next_gate": "Privately commit/push this frozen input batch before implementing controller.",
    }
    with REPORT.open("xb") as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8") + b"\n")
    print(json.dumps({"status": result["status"], **result["counts"], "report": identity(REPORT)}))


if __name__ == "__main__":
    main()
