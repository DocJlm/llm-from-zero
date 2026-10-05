"""Load trusted frozen input bytes; expose no review/golden labels to policy."""
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
import json
import re

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError, SchemaError

from protocol import byte_identity, canonical, parse_response, ResponseError

ROOT = Path(__file__).resolve().parents[2]
LAB = Path(__file__).resolve().parent
FREEZE = "research/application-agent-control-lab-freeze.json"
RUNTIME_FILES = (
    "config.json", "corpus.json", "actors.json", "tasks.json", "parameters.json",
    "proposal.schema.json", "answer.schema.json", "tool-return.schema.json",
    "inputs.schema.json", "template.json", "source-bindings.json", "scenarios.json",
    "workflow-cases.json", "workflow-policy.json",
)
RAW_PATTERN = r"raw/[SW][0-9]{2}/d[0-9]{2}\.txt"


class InputError(ValueError):
    def __init__(self, code, detail=""):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail = code, detail


def require(condition, code, detail=""):
    if not condition:
        raise InputError(code, detail)


def schema_check(validator, value, code, detail=""):
    try:
        validator.validate(value)
    except (ValidationError, SchemaError) as exc:
        raise InputError(code, detail or str(list(exc.path))) from exc


def read_bytes(path, code):
    try:
        return path.read_bytes()
    except OSError as exc:
        raise InputError(code, str(path)) from exc


@dataclass
class Bundle:
    data: dict
    raw: dict
    source_bytes: dict
    input_bytes: dict
    freeze_bytes: bytes
    freeze_files: list

    def runtime_context(self):
        # Evaluation labels and raw proposals are absent from this context.
        context = {name: deepcopy(self.data[name]) for name in RUNTIME_FILES
                   if name not in {"scenarios.json", "workflow-cases.json", "source-bindings.json"}}
        context["corpus_file_identity"] = byte_identity(self.input_bytes["corpus.json"])
        context["original_corpus_identity"] = deepcopy(next(
            r for r in self.data["source-bindings.json"]["files"]
            if r["path"] == "labs/90-fusion-reranking/corpus.json"))
        return context


def validate_bundle(data, raw, source_bytes):
    """Content validation, also usable on isolated diagnostic mutations.

    Production load_bundle additionally verifies the immutable freeze first.
    """
    cfg = data["config.json"]
    schemas = data["inputs.schema.json"]
    try:
        for name in ["inputs.schema.json", "proposal.schema.json", "answer.schema.json", "tool-return.schema.json"]:
            Draft202012Validator.check_schema(data[name])
        for schema in data["parameters.json"].values():
            Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        raise InputError("schema_invalid") from exc
    budget_validator = Draft202012Validator({**schemas, "$ref": "#/$defs/budgets"})
    scenario_validator = Draft202012Validator({**schemas, "$ref": "#/$defs/scenarios"})
    proposal_validator = Draft202012Validator(data["proposal.schema.json"])
    schema_check(budget_validator, cfg.get("budgets"), "config_invalid")
    require(all(type(n) is int for n in cfg["budgets"].values()), "config_invalid", "strict integer budgets")
    require(cfg.get("contract_version") == "agent-control-v1", "config_invalid", "contract version")
    for key in ["max_json_depth", "max_fixture_raw_bytes", "max_scenarios", "max_events_per_scenario", "max_total_fixture_bytes"]:
        require(type(cfg.get(key)) is int and cfg[key] > 0, "config_invalid", key)
    require(cfg["allowed_tools"] == ["find_next", "read_record"], "config_invalid", "tool set")

    source_specs = data["source-bindings.json"]["files"]
    for spec in source_specs:
        value = source_bytes.get(spec["path"])
        require(value is not None, "source_identity", spec["path"])
        require(byte_identity(value) == {k: spec[k] for k in ("bytes", "sha256")}, "source_identity", spec["path"])
    # Read only source fields needed to validate projection, then discard labels.
    source_corpus = json.loads(source_bytes["labs/90-fusion-reranking/corpus.json"])
    source_actors = json.loads(source_bytes["labs/90-fusion-reranking/actors.json"])
    source_queries = json.loads(source_bytes["labs/90-fusion-reranking/queries.json"])
    require(data["actors.json"] == source_actors, "actor_projection")
    projected = data["corpus.json"]
    require(projected.get("collection_id") == source_corpus["collection_id"]
            and projected.get("revision") == source_corpus["revision"], "corpus_projection")
    require(len(projected.get("documents", [])) == 11, "corpus_projection")
    for n, document in enumerate(projected["documents"]):
        original = source_corpus["documents"][n]
        expected = {**original, "source_pointer": f"/documents/{n}",
                    "text_sha256": byte_identity(original["text"].encode("utf-8"))["sha256"]}
        require(document == expected, "corpus_projection", original["doc_id"])
    require([r["doc_id"] for r in projected.get("excluded", [])] == ["T12", "T13", "T14"], "corpus_projection")
    by_query = {q["id"]: q["text"] for q in source_queries}
    tasks = data["tasks.json"]
    require(len(tasks) == 3, "task_projection")
    for task, tid, qid, hint in zip(tasks, ["AC01", "AC02", "AC03"], ["Q01", "Q03", "Q08"], ["甲组", "丙组", "番茄"]):
        expected = {"task_id": tid, "source_query_id": qid, "question": by_query[qid],
                    "query_hint": hint, "source_scope": cfg["source_scope"]}
        require(task == expected, "task_projection", tid)
    original_answer = json.loads(source_bytes["labs/91-grounded-answers/response-schema.json"])
    require(data["answer.schema.json"] == original_answer
            and data["proposal.schema.json"]["$defs"]["answer"] == original_answer, "answer_projection")

    scenarios, workflows = data["scenarios.json"], data["workflow-cases.json"]
    schema_check(scenario_validator, scenarios, "scenario_invalid")
    require(len(scenarios) <= cfg["max_scenarios"], "scenario_invalid", "scenario count")
    all_ids = [s["scenario_id"] for s in scenarios] + [w.get("scenario_id") for w in workflows]
    require(len(all_ids) == len(set(all_ids)), "duplicate_run_id")
    actor_ids = set(data["actors.json"]["actors"])
    task_ids = {t["task_id"] for t in tasks}
    for scenario in scenarios:
        sid = scenario["scenario_id"]
        require(scenario["actor_id"] in actor_ids and scenario["task_id"] in task_ids, "scenario_invalid", sid)
        budgets = {**cfg["budgets"], **scenario["budget_overrides"]}
        schema_check(budget_validator, budgets, "scenario_invalid", sid)
        require(all(type(v) is int for v in budgets.values()), "scenario_invalid", "strict integer override")
        require(len(scenario["events"]) <= cfg["max_events_per_scenario"], "scenario_invalid", "event count")
        for n, event in enumerate(scenario["events"], 1):
            require(type(event["decision_index"]) is int and event["decision_index"] == n, "event_index", sid)
            require(all(type(v) is int for k, v in event["controls"].items() if k != "fault"), "scenario_invalid", "strict integer time")
            spec = event["raw_file"]
            require(re.fullmatch(RAW_PATTERN, spec["path"]) is not None
                    and spec["path"] == f"raw/{sid}/d{n:02d}.txt", "raw_path", sid)
            require(spec["path"] in raw, "raw_missing", spec["path"])
            blob = raw[spec["path"]]
            require(byte_identity(blob) == {k: spec[k] for k in ("bytes", "sha256")}, "raw_identity", spec["path"])
            require(len(blob) <= cfg["max_fixture_raw_bytes"], "raw_identity", "fixture byte limit")
            fault = event["controls"]["fault"]
            if fault != "none":
                try:
                    value = parse_response(blob, budgets["max_response_bytes"], cfg["max_json_depth"])
                except ResponseError as exc:
                    raise InputError("fault_target", sid) from exc
                require(proposal_validator.is_valid(value) and event["finish"] == "stop"
                        and value["kind"] == "tool_call", "fault_target", sid)
                if fault in {"wrong_record_revision", "wrong_record_text"}:
                    require(value["tool"] == "read_record", "fault_target", sid)
    require(sum(len(v) for v in raw.values()) <= cfg["max_total_fixture_bytes"], "raw_identity", "total bytes")
    policy_id = data["workflow-policy.json"]["policy_id"]
    for workflow in workflows:
        require(set(workflow) == {"scenario_id", "task_id", "actor_id", "origin", "policy_id", "budget_overrides"},
                "workflow_invalid", "fields")
        require(isinstance(workflow["scenario_id"], str) and re.fullmatch(r"W[0-9]{2}", workflow["scenario_id"])
                and workflow["origin"] == "code_workflow"
                and workflow["policy_id"] == policy_id == "first-match-extractive-v1"
                and workflow["task_id"] in task_ids and workflow["actor_id"] in actor_ids,
                "workflow_invalid", "identity")
        merged = {**cfg["budgets"], **workflow["budget_overrides"]}
        schema_check(budget_validator, merged, "workflow_invalid")
        require(all(type(v) is int for v in merged.values()), "workflow_invalid", "budgets")
    return {"source_bindings": len(source_specs), "authored_scenarios": len(scenarios),
            "workflow_cases": len(workflows), "raw_files": len(raw)}


def load_bundle(root=ROOT, lab=LAB):
    freeze_bytes = read_bytes(root / FREEZE, "freeze_missing")
    freeze = json.loads(freeze_bytes)
    require(freeze.get("schema_version") == "agent-control-input-freeze-v2", "freeze_invalid")
    input_bytes = {}
    for spec in freeze["files"]:
        prefix = "labs/93-agent-control/"
        path = spec["path"]
        require(path.startswith(prefix), "freeze_invalid", "input prefix")
        relative = path[len(prefix):]
        require(relative and not Path(relative).is_absolute() and ".." not in Path(relative).parts
                and ":" not in relative and "\\" not in relative, "freeze_invalid", "input path")
        require(relative not in input_bytes, "freeze_invalid", "duplicate input")
        blob = read_bytes(lab / relative, "input_identity")
        require(byte_identity(blob) == {k: spec[k] for k in ("bytes", "sha256")}, "input_identity", relative)
        input_bytes[relative] = blob
    data = {name: json.loads(input_bytes[name]) for name in RUNTIME_FILES}
    raw = {name: blob for name, blob in input_bytes.items() if re.fullmatch(RAW_PATTERN, name)}
    source_bytes = {}
    for spec in data["source-bindings.json"]["files"]:
        relative = spec["path"]
        require(not Path(relative).is_absolute() and ".." not in Path(relative).parts
                and ":" not in relative and "\\" not in relative, "source_identity", "path")
        source_bytes[relative] = read_bytes(root / relative, "source_missing")
    validate_bundle(data, raw, source_bytes)
    return Bundle(data, raw, source_bytes, input_bytes, freeze_bytes, freeze["files"])


def apply_diagnostic(bundle, spec):
    data, raw = deepcopy(bundle.data), deepcopy(bundle.raw)
    if spec["operation"] == "remove_raw":
        raw.pop(spec["target"], None)
    else:
        target = data[spec["target"]]
        if spec["operation"] == "append_copy":
            target.append(deepcopy(target[spec["value"]]))
        else:
            parent = target
            for key in spec["path"][:-1]:
                parent = parent[key]
            parent[spec["path"][-1]] = deepcopy(spec["value"])
    return validate_bundle(data, raw, bundle.source_bytes)
