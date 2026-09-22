"""Check the 1503 schema candidate, not the future Lab85 receiving pipeline."""
from __future__ import annotations

import argparse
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
SCHEMA = ROOT / "research/reading/application-structured-study-step-v1.schema.json"
CHAPTER = ROOT / "research/reading/application-structured-course-candidate.md"


def identity(path: Path) -> dict:
    raw = path.read_bytes()
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="A fresh report path; never overwritten")
    args = parser.parse_args()
    # Reserve the report before checks, to avoid executing a repeated run just
    # because the caller accidentally named an existing result file.
    with args.report.open("x", encoding="utf-8", newline="\n") as output:
        schema_text = SCHEMA.read_text(encoding="utf-8")
        schema = json.loads(schema_text)
        chapter = CHAPTER.read_text(encoding="utf-8")
        blocks = re.findall(r"^```json\n(.*?)\n```", chapter, re.M | re.S)
        schema_blocks = [s for s in blocks if '"$schema"' in s]
        if schema_blocks != [schema_text.rstrip("\n")]:
            raise ValueError("The chapter schema and standalone schema differ")
        sample = json.loads(blocks[0])
        if sample["material_id"] != "C01" or sample["schema_version"] != "study-step-v1":
            raise ValueError("First JSON block is no longer the reference object")
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        cases = []

        def add(name, instance, valid, keyword=None, path=None):
            errors = list(validator.iter_errors(instance))
            serialized = [{
                "keyword": error.validator,
                "instance_path": list(error.absolute_path),
                "schema_path": list(error.absolute_schema_path),
                "message": error.message,
            } for error in errors]
            valid_matches = (not errors) == valid
            diagnostic_matches = keyword is None or any(
                error.validator == keyword and list(error.absolute_path) == path
                for error in errors
            )
            cases.append({
                "case": name,
                "instance": instance,
                "expected_schema_valid": valid,
                "expected_diagnostic": (
                    {"keyword": keyword, "instance_path": path} if keyword else None
                ),
                "observed_schema_valid": not errors,
                "errors": serialized,
                "matched": valid_matches and diagnostic_matches,
            })

        def change(name, keys, value, valid, keyword=None, path=None):
            obj = copy.deepcopy(sample)
            target = obj
            for key in keys[:-1]:
                target = target[key]
            target[keys[-1]] = value
            add(name, obj, valid, keyword, path)

        add("reference_unknown", sample, True)
        add("legal_top_level_number", 42, False, "type", [])
        add("legal_top_level_null", None, False, "type", [])
        for key in [
            "schema_version", "material_id", "material_version", "gradient",
            "updated_w", "calculation", "batch",
        ]:
            obj = copy.deepcopy(sample)
            del obj[key]
            add("missing_root_" + key, obj, False, "required", [])
        change("extra_root", ["approved"], False, False, "additionalProperties", [])
        change("wrong_schema_version", ["schema_version"], "study-step-v2", False,
               "const", ["schema_version"])
        change("gradient_string", ["gradient"], "4", False, "type", ["gradient"])
        change("gradient_bool", ["gradient"], True, False, "type", ["gradient"])
        change("numeric_but_wrong_gradient", ["gradient"], 5, True)
        change("numeric_but_wrong_update", ["updated_w"], 5, True)
        change("empty_calculation", ["calculation"], "", False,
               "minLength", ["calculation"])
        change("whitespace_calculation", ["calculation"], " ", True)
        change("false_calculation", ["calculation"], "5−0.25×4=6，所以结果是4。", True)
        change("empty_material_id", ["material_id"], "", False,
               "minLength", ["material_id"])
        change("different_material_id", ["material_id"], "C99", True)
        change("different_material_version", ["material_version"], "card-v9", True)
        change("unknown_with_eight", ["batch", "value"], 8, False,
               "type", ["batch", "value"])
        change("unknown_record_null", ["batch", "needed_record"], None, False,
               "type", ["batch", "needed_record"])
        change("unknown_record_empty", ["batch", "needed_record"], "", False,
               "minLength", ["batch", "needed_record"])
        change("extra_batch", ["batch", "source"], "guessed", False,
               "additionalProperties", ["batch"])
        for key in ["status", "value", "needed_record"]:
            obj = copy.deepcopy(sample)
            del obj["batch"][key]
            add("missing_batch_" + key, obj, False, "required", ["batch"])
        known = {"status": "known", "value": 8, "needed_record": None}
        change("known_eight_without_C01_evidence", ["batch"], known, True)
        for name, value, valid, keyword in [
            ("known_integer_one", 1, True, None),
            ("known_float_one", 1.0, True, None),
            ("known_fraction", 1.5, False, "type"),
            ("known_zero", 0, False, "minimum"),
            ("known_bool", True, False, "type"),
        ]:
            item = {**known, "value": value}
            change(name, ["batch"], item, valid, keyword, ["batch", "value"])
        change("known_record_string", ["batch"],
               {**known, "needed_record": "本次实际批量设置"},
               False, "type", ["batch", "needed_record"])
        change("status_outside_enum", ["batch"], {**known, "status": "banana"},
               False, "enum", ["batch", "status"])

        misspelled = copy.deepcopy(schema)
        misspelled["requried"] = misspelled.pop("required")
        Draft202012Validator.check_schema(misspelled)
        missing = copy.deepcopy(sample)
        del missing["gradient"]
        typo_accepts_missing = Draft202012Validator(misspelled).is_valid(missing)
        report = {
            "scope": "1503 sections 1-3: literal schema agreement, meta-schema and "
                     "hand-authored schema behavior probes only. No Lab85 parser, "
                     "business validation, human review, model, API or browser run.",
            "sources": [identity(CHAPTER), identity(SCHEMA), identity(Path(__file__))],
            "environment": {
                "python": platform.python_version(),
                "implementation": platform.python_implementation(),
                "packages": {name: importlib.metadata.version(name) for name in [
                    "jsonschema", "referencing", "jsonschema-specifications",
                    "attrs", "rpds-py",
                ]},
            },
            "literal_schema_agreement": True,
            "meta_schema_passed": True,
            "cases": cases,
            "misspelled_keyword_demonstration": {
                "meta_schema_passed": True,
                "missing_gradient_accepted": typo_accepts_missing,
                "meaning": "Meta-schema acceptance does not prove editorial intent.",
            },
            "all_passed": all(case["matched"] for case in cases) and typo_accepts_missing,
        }
        output.write(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    print(json.dumps({"cases": len(cases), "all_passed": report["all_passed"],
                      "report": str(args.report)}, ensure_ascii=False))
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
