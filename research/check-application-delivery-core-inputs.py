"""Verify authored Lab96 input shapes/provenance. This is not the application."""
from pathlib import Path
import ast
import base64
import copy
import hashlib
import json
import math
import re
import sys

from jsonschema import Draft202012Validator

ROOT = Path("labs/96-assistant-delivery")
PKG = ROOT / "src/llm_study_assistant"
APP = json.loads((PKG / "schemas/app.schema.json").read_bytes())
Draft202012Validator.check_schema(APP)


def validator(name):
    return Draft202012Validator({"$schema": APP["$schema"], "$defs": APP["$defs"], "$ref": "#/$defs/" + name})


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def identity(path):
    raw = path.read_bytes()
    return {"path": path.as_posix(), "bytes": len(raw), "sha256": sha(raw)}


for name in APP["$defs"]:
    Draft202012Validator.check_schema({"$schema": APP["$schema"], "$defs": APP["$defs"], "$ref": "#/$defs/" + name})
data_defs = {
    "course-pack.json": "CorpusPack", "default-policy.json": "Policy", "default-config.json": "RuntimeConfig",
    "retrieval-config.json": "RetrievalConfig", "limits.json": "Limits", "prompt-template.json": "PromptTemplate",
    "replay-fixtures.json": "ReplayLibrary",
    "vllm-profile.example.json": "GenerationProfile",
}
data = {}
for filename, name in data_defs.items():
    data[filename] = json.loads((PKG / "data" / filename).read_bytes())
    validator(name).validate(data[filename])
pack = data["course-pack.json"]
assert len({d["doc_id"] for d in pack["documents"]}) == len(pack["documents"])
policy = data["default-policy.json"]
assert set(policy["allowed_collections"]) <= set(policy["registered_collections"])
assert data["default-config.json"]["actor_id"] == policy["actor_id"]
assert data["default-config.json"]["generation_profile"] is None
chunks = {}
for document in pack["documents"]:
    assert Path(document["course_path"]).is_file()
    assert document["collection_id"] in policy["registered_collections"]
    body = document["text"]
    assert len(body) <= 16384 and len(body.encode("utf-8")) <= 65536
    start = 0
    chunk_index = 0
    # This enumerates specified source offsets, not a search/ranking or a saved app index.
    for part in body.split("\n\n"):
        if part:
            for offset in range(0, len(part), 600):
                text = part[offset:offset + 600]
                absolute = start + offset
                assert body[absolute:absolute + len(text)] == text
                evidence_id = document["doc_id"] + ":r1:c" + str(chunk_index)
                chunks[evidence_id] = {"text": text, "start": absolute, "end": absolute + len(text)}
                chunk_index += 1
        start += len(part) + 2
assert sum(len(d["text"].encode("utf-8")) for d in pack["documents"]) <= 1048576
lexicon = data["retrieval-config.json"]["analyzer"]["lexicon"]
assert len(set(lexicon)) == len(lexicon)


class RawControlError(Exception):
    pass


def pairs(items):
    out = {}
    for key, value in items:
        if key in out:
            raise RawControlError("duplicate_json_key")
        out[key] = value
    return out


def nonfinite(value):
    raise RawControlError("nonfinite_json")


def finite_tree(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise RawControlError("nonfinite_json")
    if isinstance(value, list):
        for item in value:
            finite_tree(item)
    elif isinstance(value, dict):
        for item in value.values():
            finite_tree(item)


raw_results = []
for fixture in data["replay-fixtures.json"]["fixtures"]:
    raw = base64.b64decode(fixture["raw_base64"], validate=True)
    assert len(raw) == fixture["raw_bytes"] and sha(raw) == fixture["raw_sha256"]
    assert all(eid in chunks for eid in fixture["required_evidence_ids"])
    state = "shape_valid"
    parsed = None
    try:
        decoded = raw.decode("utf-8")
        parsed = json.loads(decoded, object_pairs_hook=pairs, parse_constant=nonfinite)
        finite_tree(parsed)
    except UnicodeDecodeError:
        state = "invalid_utf8"
    except RawControlError as error:
        state = str(error)
    except json.JSONDecodeError:
        state = "invalid_json"
    if state == "shape_valid":
        if list(validator("ModelAnswer").iter_errors(parsed)):
            state = "candidate_schema"
    expected = {
        "receipt-malformed-json": "invalid_json", "receipt-duplicate-key": "duplicate_json_key",
        "receipt-nonfinite": "nonfinite_json", "receipt-two-objects": "invalid_json",
        "receipt-invalid-utf8": "invalid_utf8", "receipt-extra-command": "candidate_schema",
        "receipt-too-many-claims": "candidate_schema",
    }.get(fixture["fixture_id"], "shape_valid")
    assert state == expected, (fixture["fixture_id"], state, expected)
    locations = []
    if state == "shape_valid":
        for claim in parsed["claims"]:
            for citation in claim["citations"]:
                passage = chunks.get(citation["evidence_id"])
                locations.append(passage is not None and citation["quote"] in passage["text"])
    raw_results.append({"fixture_id": fixture["fixture_id"], "static_raw_state": state,
                        "source_quote_membership": locations,
                        "application_citation_check_executed": False, "semantic_check_executed": False})

actions = {
    "create_task": "TaskCreate", "ask_wait": "AskRequest", "save_note": "SaveRequest",
    "review": "ReviewRequest", "import_documents": "CorpusImport", "update_policy": "PolicyUpdate",
    "recompute_wait": "RecomputeRequest", "submit_invalid_request": "AskRequest",
}
ref_fields = {"draft_id", "attempt_id", "source_attempt_id", "candidate_sha256", "expected_index_sha256", "artifact_id"}
case_index = json.loads((ROOT / "fixtures/core-index.json").read_bytes())
input_count = invalid_count = ref_count = 0
for item in case_index["cases"]:
    path = ROOT / "fixtures" / item["path"]
    raw = path.read_bytes()
    assert len(raw) == item["bytes"] and sha(raw) == item["sha256"]
    case = json.loads(raw)
    assert case["status"] == "author_input_not_executed"
    corpus_path = (path.parent / case["initial"]["corpus"]).resolve()
    assert corpus_path == (PKG / "data/course-pack.json").resolve()
    validator("Policy").validate(case["initial"]["policy"])
    validator("RuntimeConfig").validate(case["initial"]["config"])
    seen = {"initial"}

    def resolve_shape(value, field=None):
        global ref_count
        if isinstance(value, dict) and "$from" in value:
            assert set(value) == {"$from"} and field in ref_fields
            source = value["$from"]
            assert re.fullmatch(r"[a-z][a-z0-9_]*(?:[.][a-z][a-z0-9_]*)+", source)
            assert source.split(".", 1)[0] in seen
            ref_count += 1
            # Placeholders are for schema shape only, not asserted runtime identities.
            return "a" * 64 if field.endswith("sha256") else "shape-placeholder"
        if isinstance(value, dict):
            return {k: resolve_shape(v, k) for k, v in value.items()}
        if isinstance(value, list):
            return [resolve_shape(v, field) for v in value]
        return value

    for step in case["steps"]:
        assert step["name"] not in seen
        resolved = resolve_shape(step["input"])
        if step["action"] in actions:
            errors = list(validator(actions[step["action"]]).iter_errors(resolved))
            if step["action"] == "submit_invalid_request":
                assert errors
                invalid_count += 1
            else:
                assert not errors, (case["case_id"], step["name"], [e.message for e in errors])
            input_count += 1
        else:
            assert step["action"] in {"read_note", "read_attempt", "close_and_reopen", "inspect_effect_counts"}
        seen.add(step["name"])
    assert case["expected"] and case["author_reason"]
assert case_index["case_count"] == len(case_index["cases"]) == 29

# Focused shape counterexamples: these are authored schema controls, not app records.
six_claims = {
    "answer_type": "answer",
    "claims": [{"text": value["text"], "citations": [{"evidence_id": key, "quote": value["text"]}]}
               for key, value in list(chunks.items())[:6]],
    "follow_up": "",
}
validator("Answer").validate(six_claims)
assert list(validator("ModelAnswer").iter_errors(six_claims))
assert list(validator("Answer").iter_errors({"answer_type": "insufficient", "claims": [], "follow_up": ""}))
check = {
    "schema_version": "lab96.v1", "kind": "check", "check_id": "shape-check", "attempt_id": "shape-attempt",
    "packet_id": "shape-packet", "candidate_artifact_id": "shape-artifact", "candidate_sha256": "a" * 64,
    "mechanical_pass": True,
    "layers": [{"layer": name, "status": "passed", "code": None, "detail": "Authored shape control"}
               for name in ["backend", "parse", "schema", "binding", "citations", "current_sources"]],
    "quote_locations": [], "checked_policy_sha256": "b" * 64, "checked_index_sha256": "c" * 64, "created_at_us": 0,
}
validator("Check").validate(check)
bad = copy.deepcopy(check)
bad["layers"][4].update(status="rejected", code="citation_quote_missing")
assert list(validator("Check").iter_errors(bad))
for script in ["research/prepare-application-delivery-core.py", "research/prepare-application-delivery-core-cases.py", __file__]:
    ast.parse(Path(script).read_text(encoding="utf-8"))

files = [identity(p) for p in sorted(ROOT.rglob("*")) if p.is_file()]
report = {
    "date": "2026-10-06", "status": "pass", "scope": "Unfrozen author inputs/schema/provenance only, not an application test.",
    "schema_definitions_checked": len(APP["$defs"]), "typed_root_alternatives": len(APP["oneOf"]),
    "packaged_data_files_shape_checked": len(data_defs), "original_documents": len(pack["documents"]),
    "source_chunks_enumerated_not_retrieved": len(chunks), "source_course_paths_exist": True,
    "core_cases_authored": len(case_index["cases"]), "core_cases_executed": 0,
    "step_inputs_shape_checked_including_intentional_invalid": input_count,
    "intentional_invalid_request_shapes_confirmed": invalid_count, "dynamic_result_references_checked": ref_count,
    "replay_raw_controls": raw_results, "six_extract_claims_allowed_but_model_rejected": True,
    "empty_insufficient_reason_rejected": True, "mechanical_pass_with_rejected_layer_rejected": True,
    "application_code_implemented": False, "retrieval_ranking_executed": False,
    "HTTP_or_SQLite_lifecycle_executed": False, "model_calls": 0, "freeze_complete": False,
    "pending": case_index["pending_groups"] + ["full API wrapper/CLI contract consistency and package manifest", "author/independent review before implementation"],
    "files": files,
}
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else Path("research/application-delivery-core-input-validation.json")
assert not out.exists(), "Preserve previous checks; use a new report for repairs."
out.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({k: v for k, v in report.items() if k not in {"files", "replay_raw_controls"}}, ensure_ascii=False, indent=2))
