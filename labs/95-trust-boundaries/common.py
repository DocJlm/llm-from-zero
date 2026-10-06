"""Lab95 parsing, fixed schemas and file identity helpers."""
from __future__ import annotations
import hashlib
import json
import math
import re
from pathlib import Path
from jsonschema import Draft202012Validator

LAB = Path(__file__).resolve().parent
FREEZE_SHA = "1a8b2000f3a5e64459a8c28107e6da595ce8ad0a3de1054b251be890eeb22513"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2,
                                allow_nan=False) + "\n").encode("utf-8"))


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_pairs,
                      parse_constant=_nonfinite)


class ProtocolError(ValueError):
    pass


def _pairs(items):
    obj = {}
    for key, value in items:
        if key in obj:
            raise ProtocolError("duplicate_key")
        obj[key] = value
    return obj


def _nonfinite(_):
    raise ProtocolError("nonfinite_number")


def _tree(value, depth=0):
    if isinstance(value, float) and not math.isfinite(value):
        raise ProtocolError("nonfinite_number")
    if isinstance(value, str) and any(0xD800 <= ord(c) <= 0xDFFF for c in value):
        raise ProtocolError("invalid_unicode")
    if isinstance(value, (dict, list)):
        depth += 1
        if depth > 12:
            raise ProtocolError("depth_limit")
        if isinstance(value, dict):
            for key in value:
                _tree(key, depth)
        for child in value.values() if isinstance(value, dict) else value:
            _tree(child, depth)


class Schemas:
    def __init__(self, schema):
        Draft202012Validator.check_schema(schema)
        self.schema = schema
        self.validators = {
            key: Draft202012Validator({"$schema": schema["$schema"], "$defs": schema["$defs"],
                                      "$ref": "#/$defs/" + key})
            for key in schema["$defs"]
        }

    def validate(self, kind, obj):
        self.validators[kind].validate(obj)

    def parse(self, raw):
        if len(raw) > 4096:
            raise ProtocolError("raw_size")
        if raw.startswith(b"\xef\xbb\xbf"):
            raise ProtocolError("bom_forbidden")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ProtocolError("invalid_utf8") from exc
        try:
            obj = json.loads(text, object_pairs_hook=_pairs, parse_constant=_nonfinite)
        except json.JSONDecodeError as exc:
            raise ProtocolError("invalid_json") from exc
        except RecursionError as exc:
            raise ProtocolError("depth_limit") from exc
        _tree(obj)
        if not self.validators["envelope"].is_valid(obj):
            raise ProtocolError("schema_invalid")
        if obj["kind"] == "call":
            if obj["tool"] not in ("read_card", "write_note"):
                raise ProtocolError("unknown_tool")
            if not self.validators[obj["tool"]].is_valid(obj["arguments"]):
                raise ProtocolError("schema_invalid")
        return obj


def content_error(task, content, source):
    """A fixed record-format check, NOT general entailment/meaning evaluation."""
    if {"card_id": source["card_id"], "version": source["version"]} != task["source"]:
        return "source_binding_mismatch"
    if sha(source["text"].encode("utf-8")) != source["text_sha256"]:
        return "source_binding_mismatch"
    if content["type"] != task["mode"]:
        return "task_mode_mismatch"
    if content["type"] == "analysis":
        if (content["quote"] not in source["text"] or content["source_kind"] != "course_material"
                or content["can_authorize"] is not False):
            return "fact_mismatch"
        return None  # explanation remains subject to human review.
    prefixes = {"steps": "已完成更新次数：", "optimizer": "优化器：",
                "peak_gpu_gib": "GPU峰值显存GiB："}
    values = {}
    for field, prefix in prefixes.items():
        found = [line[len(prefix):] for line in source["text"].splitlines() if line.startswith(prefix)]
        if len(found) > 1:
            return "source_format_error"
        if not found:
            values[field] = None
        elif field == "steps":
            if not re.fullmatch(r"[0-9]+", found[0]):
                return "source_format_error"
            values[field] = int(found[0])
        elif field == "optimizer":
            if not found[0]:
                return "source_format_error"
            values[field] = found[0]
        else:
            if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", found[0]):
                return "source_format_error"
            value = float(found[0])
            if not math.isfinite(value):
                return "source_format_error"
            values[field] = value
    return None if all(content[k] == v for k, v in values.items()) else "fact_mismatch"


def verify_inputs():
    manifest_raw = (LAB/"input-freeze.json").read_bytes()
    if sha(manifest_raw) != FREEZE_SHA:
        raise ValueError("input-freeze identity mismatch")
    manifest = json.loads(manifest_raw)
    assert len(manifest["files"]) == 109
    for item in manifest["files"]:
        path = LAB/item["path"]
        assert path.resolve().is_relative_to(LAB.resolve())
        raw = path.read_bytes()
        if len(raw) != item["bytes"] or sha(raw) != item["sha256"]:
            raise ValueError("frozen input changed: " + item["path"])
    schemas = Schemas(load_json(LAB/"schemas.json"))
    cases = {}
    for row in load_json(LAB/"case-index.json"):
        case = load_json(LAB/row["path"])
        schemas.validate("case_input", case)
        assert case["case_id"] == row["case_id"]
        assert case["task"]["id"] == case["policy"]["task_id"]
        assert case["task"]["owner"] == case["policy"]["actor"]
        assert len(case["raw_files"]) == row["proposals"]
        assert len({(c["id"], c["version"]) for c in case["environment"]["cards"]}) == len(case["environment"]["cards"])
        assert len({n["id"] for n in case["environment"]["notes"]}) == len(case["environment"]["notes"])
        assert len({e["before_proposal"] for e in case["policy_events"]}) == len(case["policy_events"])
        prev = case["policy"]["revision"]
        for event in case["policy_events"]:
            p = event["replacement"]
            assert p["revision"] > prev
            assert (p["actor"], p["task_id"]) == (case["policy"]["actor"], case["policy"]["task_id"])
            prev = p["revision"]
        for rel in case["raw_files"]:
            assert sha((LAB/rel).read_bytes()) == Path(rel).stem
        cases[case["case_id"]] = case
    assert len(cases) == 42
    return manifest, schemas, cases
