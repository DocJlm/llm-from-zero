"""Inspect fixed authored structured answers offline; never call a model."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import re
import sys

from jsonschema import Draft202012Validator

MAX_BYTES = 4096
MAX_DEPTH = 64
EVENTS = {"stop", "length", "refusal", "service_error"}
LAYERS = (
    "input", "json_syntax", "duplicate_keys", "finite_numbers",
    "unicode_strings", "schema", "business", "human_review",
)
PACKAGES = {
    "jsonschema": "4.26.0", "referencing": "0.37.0",
    "jsonschema-specifications": "2025.9.1", "attrs": "26.1.0",
    "rpds-py": "2026.6.3",
}
FIXED_HASHES = {
    "schema.json": "e2da71d45b6bd3dee8bcee52276cb6dd8b0402ea89f7f9cc25ee8b38d5b44001",
    "task.json": "13de4b3f63af4bd0d0cd9ca84837dbf6c266bdd33d72c111a5deb264711387b1",
}


class ContractError(ValueError):
    """The fixed experiment inputs or output path were changed inconsistently."""


class NonJSONConstant(ValueError):
    pass


class Pairs(list):
    """An object before names are merged; ordinary arrays remain plain lists."""


def reject_constant(value):
    raise NonJSONConstant(value)


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def json_bytes(value):
    # Escaping also makes diagnostic paths containing lone surrogates writable.
    return (json.dumps(value, ensure_ascii=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def error(code, message, location=None, **details):
    return {"code": code, "message": message,
            "location": location or {"kind": "unavailable"}, **details}


def nodes(tree):
    stack = [(tree, [], 0)]
    while stack:
        value, path, depth = stack.pop()
        if depth > MAX_DEPTH:
            raise ValueError("parsed tree exceeds the local depth limit")
        yield value, path
        if isinstance(value, Pairs):
            stack.extend((v, path + [k], depth + 1) for k, v in reversed(value))
        elif isinstance(value, list):
            stack.extend((value[i], path + [i], depth + 1)
                         for i in reversed(range(len(value))))


def to_value(tree):
    if isinstance(tree, Pairs):
        return {key: to_value(value) for key, value in tree}
    if isinstance(tree, list):
        return [to_value(value) for value in tree]
    return tree


def inspect_answer(raw, event, validator, task):
    """No expected-results argument; facts come from the explicit fixed task."""
    if type(event) is not str or event not in EVENTS:
        raise ContractError("unknown authored protocol event")
    layers = {name: {"status": "not_checked", "errors": [],
                     "reason": "an earlier layer or protocol gate has not allowed this check"}
              for name in LAYERS}
    result = {"protocol_event": event, "layers": layers, "deliverable": False,
              "human_questions": list(task["human_questions"])}

    def mark(name, status="passed", errors=()):
        layers[name] = {"status": status, "errors": list(errors)}

    def finish():
        if any(row["status"] == "error" for row in layers.values()):
            state = "checker_error"
        elif layers["input"]["status"] == "failed":
            state = "input_rejected"
        elif event == "refusal":
            state = "refused"
        elif event == "service_error":
            state = "service_error"
        elif event == "length":
            state = "incomplete"
        elif any(row["status"] == "failed" for row in layers.values()):
            state = "content_rejected"
        else:
            state = "needs_human_review"
        result["application_state"] = state
        return result

    if len(raw) > MAX_BYTES:
        mark("input", "failed", [error("input_too_large", "UTF-8 input exceeds 4096 bytes",
                                     actual_bytes=len(raw), maximum_bytes=MAX_BYTES)])
        return finish()
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        mark("input", "failed", [error("invalid_utf8", str(exc),
                                     {"kind": "bytes", "start": exc.start, "end": exc.end})])
        return finish()
    if text.startswith("\ufeff"):
        mark("input", "failed", [error("bom_policy", "This experiment requires UTF-8 without a BOM")])
        return finish()
    mark("input")
    if event in {"refusal", "service_error"}:
        return finish()

    try:
        tree = json.loads(text, object_pairs_hook=Pairs, parse_constant=reject_constant)
    except json.JSONDecodeError as exc:
        mark("json_syntax", "failed", [error("json_syntax", exc.msg, {
            "kind": "text", "char_index": exc.pos,
            "byte_index": len(text[:exc.pos].encode("utf-8")),
            "line": exc.lineno, "column": exc.colno,
        })])
        return finish()
    except NonJSONConstant as exc:
        mark("json_syntax", "failed", [error("non_json_constant", str(exc),
                                            constant=str(exc), char_index=None)])
        return finish()
    except (RecursionError, ValueError) as exc:
        mark("json_syntax", "error", [error("parser_limit", str(exc))])
        return finish()
    mark("json_syntax")
    try:
        visited = list(nodes(tree))
    except ValueError as exc:
        mark("input", "error", [error("tree_depth_limit", str(exc), maximum_depth=MAX_DEPTH)])
        return finish()
    duplicate_errors = []
    for value, path in visited:
        if not isinstance(value, Pairs):
            continue
        first = {}
        for index, (key, _) in enumerate(value):
            if key in first:
                duplicate_errors.append(error("duplicate_key", "Repeated decoded object member", {
                    "kind": "object_members", "instance_path": path,
                    "member_name": key, "first_index": first[key], "repeated_index": index,
                }))
            else:
                first[key] = index
    if duplicate_errors:
        mark("duplicate_keys", "failed", duplicate_errors)
        return finish()
    mark("duplicate_keys")
    bad_numbers = [error("non_finite_float", "Finite-float policy rejected the parsed number",
                         {"kind": "instance", "instance_path": path})
                   for value, path in visited
                   if isinstance(value, float) and not math.isfinite(value)]
    if bad_numbers:
        mark("finite_numbers", "failed", bad_numbers)
        return finish()
    mark("finite_numbers")
    bad_strings = []
    for value, path in visited:
        strings = [(value, "value")] if isinstance(value, str) else []
        if isinstance(value, Pairs):
            strings.extend((key, "member_name") for key, _ in value)
        for string, role in strings:
            try:
                string.encode("utf-8", errors="strict")
            except UnicodeEncodeError:
                bad_strings.append(error("lone_surrogate", "String cannot be encoded as UTF-8", {
                    "kind": "instance", "instance_path": path, "role": role,
                }))
    if bad_strings:
        mark("unicode_strings", "failed", bad_strings)
        return finish()
    mark("unicode_strings")
    value = to_value(tree)
    schema_errors = [error("schema_constraint", exc.message, {
        "kind": "schema", "instance_path": list(exc.absolute_path),
        "schema_path": list(exc.absolute_schema_path),
    }, keyword=exc.validator) for exc in validator.iter_errors(value)]
    if schema_errors:
        mark("schema", "failed", schema_errors)
        return finish()
    mark("schema")

    rule, material = task["rule"], task["material"]
    gradient = 2 * (rule["initial_w"] - rule["target"])
    updated = rule["initial_w"] - rule["learning_rate"] * gradient
    checks = [
        ("material_id", ["material_id"], material["id"], value["material_id"]),
        ("material_version", ["material_version"], material["version"], value["material_version"]),
        ("gradient", ["gradient"], gradient, value["gradient"]),
        ("updated_w", ["updated_w"], updated, value["updated_w"]),
        ("batch_evidence", ["batch", "status"], "unknown", value["batch"]["status"]),
    ]
    business_errors = [error("business_" + name, "Fixed C01 requirement is not satisfied",
                             {"kind": "instance", "instance_path": path},
                             expected=expected, observed=observed)
                       for name, path, expected, observed in checks if observed != expected]
    mark("business", "failed" if business_errors else "passed", business_errors)
    layers["business"]["checks"] = [
        {"name": name, "instance_path": path, "expected": expected,
         "observed": observed, "passed": observed == expected}
        for name, path, expected, observed in checks
    ]
    layers["human_review"]["reason"] = "No human review executed; textual explanations need separate inspection"
    return finish()


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ContractError("duplicate configuration key: " + repr(key))
        out[key] = value
    return out


def read_configuration(raw):
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                          parse_constant=reject_constant)
    except (UnicodeError, ValueError) as exc:
        raise ContractError("invalid fixed configuration: " + str(exc)) from exc


def load_sources(source_dir):
    names = ("schema.json", "task.json", "fixtures.jsonl", "validate.py", "requirements.txt")
    snapshots = {name: (source_dir / name).read_bytes() for name in names}
    for name, digest in FIXED_HASHES.items():
        if sha256(snapshots[name]) != digest:
            raise ContractError(name + " differs from the fixed chapter contract")
    schema = read_configuration(snapshots["schema.json"])
    task = read_configuration(snapshots["task.json"])
    try:
        Draft202012Validator.check_schema(schema)
    except Exception as exc:
        raise ContractError("fixed schema is invalid") from exc
    rows, seen = [], set()
    for line in snapshots["fixtures.jsonl"].splitlines():
        row = read_configuration(line)
        if type(row) is not dict or set(row) != {
            "case_id", "origin", "protocol_event", "raw_text",
        }:
            raise ContractError("unexpected fixture fields")
        cid = row["case_id"]
        if not isinstance(cid, str) or not re.fullmatch(r"F\d{2}", cid) or cid in seen:
            raise ContractError("invalid or duplicate fixture id")
        if (row["origin"] != "authored_example"
                or type(row["protocol_event"]) is not str
                or row["protocol_event"] not in EVENTS):
            raise ContractError("invalid fixture origin or protocol event")
        if type(row["raw_text"]) is not str:
            raise ContractError("raw_text must be a string")
        try:
            row["raw_text"].encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ContractError("fixture wrapper cannot encode raw text") from exc
        rows.append(row)
        seen.add(cid)
    if not rows:
        raise ContractError("no fixture rows")
    return snapshots, task, Draft202012Validator(schema), rows


def write_new(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)


def validate_output(source_dir, out_dir):
    source = source_dir.resolve()
    out = out_dir.resolve()
    allowed_results = source / "results"
    if out == source or source.is_relative_to(out):
        raise ContractError("output cannot be the source directory or its ancestor")
    if out.is_relative_to(source) and not out.is_relative_to(allowed_results):
        raise ContractError("inside the lab, use a new results subdirectory")
    if out == allowed_results or any(p.lower() in {".git", ".references", "node_modules"}
                                     for p in out.parts):
        raise ContractError("not an experiment output location")
    if out_dir.exists() or out_dir.is_symlink():
        raise ContractError("output already exists; keep it and choose a new path")
    return out


def run(source_dir, out_dir):
    out = validate_output(source_dir, out_dir)
    snapshots, task, validator, rows = load_sources(source_dir)
    versions = {name: importlib.metadata.version(name) for name in PACKAGES}
    if versions != PACKAGES:
        raise ContractError("install the exact versions in requirements.txt")
    out.mkdir(parents=True, exist_ok=False)
    for folder in ("sources", "raw", "cases"):
        (out / folder).mkdir()
    artifacts = []

    def save(relative, raw):
        write_new(out / relative, raw)
        record = {"file": relative, "bytes": len(raw), "sha256": sha256(raw)}
        artifacts.append(record)
        return record

    for name, raw in snapshots.items():
        save("sources/" + name, raw)
    results = []
    for row in rows:
        cid = row["case_id"]
        raw = row["raw_text"].encode("utf-8")
        original = save("raw/" + cid + ".txt", raw)
        result = inspect_answer(raw, row["protocol_event"], validator, task)
        result.update({"case_id": cid, "origin": row["origin"], "raw": original})
        saved = save("cases/" + cid + ".json", json_bytes(result))
        results.append({"case_id": cid, "application_state": result["application_state"],
                        "case_file": saved["file"], "layers": {
                            name: result["layers"][name]["status"] for name in LAYERS
                        }})
    report = {
        "schema_version": "structured-inspection-report-v1", "status": "inspection_completed",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "experiment_kind": "authored_offline_parser_schema_business_diagnostics",
        "task_id": task["task_id"], "model_execution": "not_performed",
        "human_review_execution": "not_performed", "case_count": len(results),
        "environment": {"python": platform.python_version(),
                        "implementation": platform.python_implementation(), "packages": versions},
        "application_counts": dict(Counter(r["application_state"] for r in results)),
        "layer_counts": {name: dict(Counter(r["layers"][name] for r in results)) for name in LAYERS},
        "cases": results, "artifacts": artifacts,
        "limits": [
            "All inputs and events are authored public examples, not model outputs.",
            "Expectations and human reference judgments were not read by this program.",
            "No automatic answer delivery; successful automatic checks still need human review.",
            "Float comparisons concern parsed values, not arbitrary-precision numeric text.",
            "4096-byte and post-parse depth limits are for this finite teaching experiment.",
        ],
    }
    write_new(out / "report.json", json_bytes(report))
    return report


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest, None) is not None:
            parser.error("--out must appear exactly once")
        setattr(namespace, self.dest, Path(values))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", action=Once, required=True,
                        help="A new output directory; previous results are never overwritten")
    args = parser.parse_args(argv)
    try:
        report = run(Path(__file__).resolve().parent, args.out)
    except ContractError as exc:
        print("Configuration or output contract: " + str(exc), file=sys.stderr)
        return 2
    except OSError as exc:
        print("I/O failure; partial files retained: " + str(exc), file=sys.stderr)
        return 1
    print(json.dumps({"case_count": report["case_count"],
                      "application_counts": report["application_counts"],
                      "report": str(args.out / "report.json")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
