"""Finite checks of chapter examples and local schemas; no tools or APIs executed."""
import copy
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import sys

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def file_identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def reject_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate member: {key}")
        result[key] = value
    return result


def load(raw):
    return json.loads(raw, object_pairs_hook=reject_duplicates)


def main():
    report_path = ROOT / sys.argv[1]
    candidate = ROOT / "research/reading/application-tools-course-candidate.md"
    contract = ROOT / "research/reading/application-tools-parameters-v1.json"
    text = candidate.read_text(encoding="utf-8")
    raw_blocks = re.findall(r"^```json\n(.*?)^```", text, re.M | re.S)
    blocks = [load(raw) for raw in raw_blocks]
    schemas = load(contract.read_text(encoding="utf-8"))
    matches = [raw for raw in raw_blocks if load(raw) == schemas]
    assert len(matches) == 1
    assert matches[0].encode("utf-8") == contract.read_bytes()
    validators = {key: Draft202012Validator(value) for key, value in schemas.items()}
    for schema in schemas.values():
        Draft202012Validator.check_schema(schema)
    card_args = {"card_id": "C01", "version": "card-v1"}
    gradient_args = {"loss": "squared_distance", "target": 3,
                     "initial_w": 5, "learning_rate": 0.25}
    cases = []

    def case(label, tool, args, expected):
        errors = list(validators[tool].iter_errors(args))
        actual = not errors
        cases.append({"label": label, "tool": tool, "arguments": args,
                      "expected_schema_valid": expected, "actual_schema_valid": actual,
                      "matched": actual == expected,
                      "errors": [{"path": list(error.path), "validator": error.validator,
                                  "message": error.message} for error in errors]})

    case("allowed_card_shape", "get_course_card", card_args, True)
    case("other_card_is_still_schema_valid", "get_course_card", {**card_args, "card_id": "C02"}, True)
    case("other_version_is_still_schema_valid", "get_course_card", {**card_args, "version": "card-v2"}, True)
    for label, value in [("path_like_id", "../C01"), ("newline_id", "C01\n"),
                         ("short_id", "C1"), ("non_string_id", 1)]:
        case(label, "get_course_card", {**card_args, "card_id": value}, False)
    case("extra_path", "get_course_card", {**card_args, "path": "private.txt"}, False)
    case("missing_version", "get_course_card", {"card_id": "C01"}, False)
    case("empty_version", "get_course_card", {**card_args, "version": ""}, False)
    case("long_version", "get_course_card", {**card_args, "version": "v" * 33}, False)
    case("object_required", "get_course_card", [], False)
    case("gradient_valid", "gradient_step", gradient_args, True)
    case("wrong_card_number_is_schema_valid", "gradient_step", {**gradient_args, "initial_w": 50}, True)
    for field in ["target", "initial_w", "learning_rate"]:
        case(f"{field}_bool", "gradient_step", {**gradient_args, field: True}, False)
        case(f"{field}_string", "gradient_step", {**gradient_args, field: "0.25"}, False)
    for field in ["target", "initial_w"]:
        for value in [-1000000, 1000000]:
            case(f"{field}_{value}_boundary", "gradient_step", {**gradient_args, field: value}, True)
        case(f"{field}_too_large", "gradient_step", {**gradient_args, field: 1000001}, False)
    for value, expected in [(0, True), (1, True), (-0.1, False), (1.1, False)]:
        case(f"rate_{value}", "gradient_step", {**gradient_args, "learning_rate": value}, expected)
    case("other_loss", "gradient_step", {**gradient_args, "loss": "arbitrary"}, False)
    case("extra_code", "gradient_step", {**gradient_args, "code": "print(1)"}, False)
    missing = copy.deepcopy(gradient_args)
    del missing["target"]
    case("missing_target", "gradient_step", missing, False)

    card = next(block for block in blocks if block.get("source_id") == "course-card:C01@card-v1" and "record" in block)
    oa_call = next(block for block in blocks if block.get("type") == "function_call")
    oa_result = next(block for block in blocks if block.get("type") == "function_call_output")
    claude_call = next(block for block in blocks if block.get("type") == "tool_use")
    claude_result = next(block for block in blocks if block.get("role") == "user")["content"][0]
    assert oa_call["id"] != oa_call["call_id"] == oa_result["call_id"]
    assert load(oa_call["arguments"]) == claude_call["input"] == card_args
    assert claude_call["id"] == claude_result["tool_use_id"]
    expected_result = {"ok": True, "card": card}
    assert load(oa_result["output"]) == load(claude_result["content"]) == expected_result
    record = card["record"]
    gradient = 2 * (record["initial_w"] - record["target"])
    updated_w = record["initial_w"] - record["learning_rate"] * gradient
    assert (gradient, updated_w) == (4, 4)
    assert record["batch_size"] is None and record["data_source"] is None
    report = {
        "all_passed": all(case["matched"] for case in cases),
        "scope": "Local schema behavior, JSON example parsing, byte equality of embedded schema, authored protocol IDs and payloads, and textbook arithmetic. Not an executor, model, SDK or API test.",
        "python": platform.python_version(), "jsonschema": importlib.metadata.version("jsonschema"),
        "files": [file_identity(candidate), file_identity(contract)],
        "json_blocks_parsed": len(blocks), "schema_cases": cases,
        "protocol_example_payloads_equal": True, "schema_block_byte_identical": True,
        "textbook_arithmetic": {"gradient": gradient, "updated_w": updated_w},
        "finite_number_policy": "Not tested here; parser/executor layer is a separate Lab86 responsibility.",
    }
    with report_path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"all_passed": report["all_passed"], "json_blocks": len(blocks),
                      "schema_cases": len(cases), "protocol_payloads_equal": True}))
    if not report["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
