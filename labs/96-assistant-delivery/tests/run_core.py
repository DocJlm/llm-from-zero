"""Execute the frozen core cases against the service, never the inverse.

Run with a new --out directory. Every first failure is retained; reruns need a
new directory. This does not test installation, HTTP, process crashes or models.
"""

import argparse
import base64
import hashlib
import json
import platform
import sqlite3
import sys
import tempfile
import time
import traceback
from importlib.metadata import version
from pathlib import Path

from llm_study_assistant.jsonio import AppError, canonical, sha
from llm_study_assistant.resources import source_manifest
from llm_study_assistant.runtime import Runtime


LAB = Path(__file__).resolve().parents[1]


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def at(value, path):
    for part in path.split("."):
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def resolve(value, results):
    if isinstance(value, dict):
        if set(value) == {"$from"}:
            return at(results, value["$from"])
        return {k: resolve(v, results) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve(v, results) for v in value]
    return value


def counts(app):
    with app.store.snapshot() as con:
        names = ("attempts", "events", "operations", "notes", "note_revisions", "reviews")
        return {name: con.execute(f"SELECT count(*) FROM {name}").fetchone()[0] for name in names}


def expectation(item, values, effects):
    if "effect" in item:
        mapping = dict(note_revision_count="note_revisions", attempts_count="attempts",
                       notes_count="notes", reviews_count="reviews")
        assert effects[mapping[item["effect"]]] == item["equals"], (item, effects)
        return
    value = values[item["step"]]
    if "error" in item:
        assert value.get("error_code") == item["error"], (item, value)
        return
    assert "error_code" not in value, (item, value)
    for path, expected in item.get("equals", {}).items():
        assert at(value, path) == expected, (path, at(value, path), expected)
    for path, expected in item.get("length_equals", {}).items():
        assert len(at(value, path)) == expected, (path, len(at(value, path)), expected)
    for name, op in (("same_as", lambda a, b: a == b), ("different_from", lambda a, b: a != b)):
        for path, reference in item.get(name, {}).items():
            assert op(at(value, path), at(values, reference)), (path, reference)
    if "contains_evidence_doc" in item:
        assert item["contains_evidence_doc"] in {e["doc_id"] for e in value["packet"]["evidence"]}
    if "source_substrings_present" in item:
        text = "\n".join(e["text"] for e in value["packet"]["evidence"])
        assert all(piece in text for piece in item["source_substrings_present"])
    if item.get("extract_claims_equal_selected_passages"):
        assert len(value["draft"]["answer"]["claims"]) == len(value["packet"]["evidence"])
        for claim, evidence in zip(value["draft"]["answer"]["claims"], value["packet"]["evidence"]):
            assert claim == dict(text=evidence["text"], citations=[dict(evidence_id=evidence["evidence_id"], quote=evidence["text"])])
    if "rejected_layer" in item:
        rejected = item["rejected_layer"]
        assert any(layer["layer"] == rejected["layer"] and layer["status"] == "rejected" and
                   layer["code"] == rejected["code"] for layer in value["check"]["layers"])


def case_run(path, out):
    case = json.loads(path.read_bytes())
    observations = []
    assertions = []
    start = time.monotonic_ns()
    errors = []
    values = {}
    with tempfile.TemporaryDirectory(prefix="lab96-core-") as temp:
        app = None
        try:
            app = Runtime(temp, initialize=True,
                          corpus=json.loads((path.parent / case["initial"]["corpus"]).read_bytes()),
                          policy=case["initial"]["policy"], config=case["initial"]["config"])
            values["initial"] = app.status()
            for step in case["steps"]:
                supplied = resolve(step["input"], values)
                before = counts(app)
                try:
                    action = step["action"]
                    if action == "close_and_reopen":
                        app.close()
                        app = Runtime(temp, writable=True)
                        result = dict(reopened=True)
                    elif action == "inspect_effect_counts":
                        result = counts(app)
                    elif action in ("read_attempt", "read_note"):
                        # A genuinely read-only connection, while the write owner
                        # still holds its lock. Never use the writer for this path.
                        with Runtime(temp) as reader:
                            result = getattr(reader, action)(**supplied)
                    else:
                        name = "ask_wait" if action == "submit_invalid_request" else action
                        result = getattr(app, name)(supplied)
                except AppError as exc:
                    result = dict(error_code=exc.code, message=exc.message, outcome=exc.outcome)
                after = counts(app)
                values[step["name"]] = result
                observations.append(dict(name=step["name"], action=step["action"], supplied=supplied,
                                         result=result, before=before, after=after))
            effects = counts(app)
            for item in case["expected"]:
                try:
                    expectation(item, values, effects)
                    assertions.append(dict(expected=item, passed=True))
                except Exception as exc:
                    assertions.append(dict(expected=item, passed=False, detail=str(exc)))
                    errors.append(str(exc))
            with app.store.snapshot() as con:
                # Independently inspect integrity/FKs and all saved raw bytes.
                assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
                assert not con.execute("PRAGMA foreign_key_check").fetchall()
                raw_rows = []
                for row in con.execute("SELECT id,payload,body FROM raw_artifacts ORDER BY id"):
                    metadata = json.loads(row["payload"])
                    body = bytes(row["body"])
                    assert len(body) == metadata["byte_count"] and sha(body) == metadata["sha256"]
                    raw_rows.append(dict(metadata=metadata, body_base64=base64.b64encode(body).decode("ascii")))
                write(out / (case["case_id"] + "-raw.json"), raw_rows)
        except Exception:
            errors.append(traceback.format_exc())
        finally:
            if app is not None:
                app.close()
    record = dict(case_id=case["case_id"], source_sha256=sha(path.read_bytes()),
                  passed=not errors, observed_steps=observations, assertions=assertions, errors=errors,
                  elapsed_ms=(time.monotonic_ns() - start) / 1e6,
                  model_requests=0, scope="core service, real SQLite, no HTTP/worker/UI/install/model execution")
    write(out / (case["case_id"] + ".json"), record)
    return {k: record[k] for k in ("case_id", "passed", "errors", "elapsed_ms")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    freeze_bytes = (LAB / "input-freeze.json").read_bytes()
    freeze = json.loads(freeze_bytes)
    for item in freeze["files"]:
        raw = (LAB / item["path"]).read_bytes()
        assert len(raw) == item["bytes"] and sha(raw) == item["sha256"], item["path"]
    manifest, code_sha = source_manifest()
    write(args.out / "code-snapshot.json", manifest)
    cases = []
    start = time.monotonic_ns()
    for path in sorted((LAB / "fixtures/core").glob("*.json")):
        result = case_run(path, args.out)
        cases.append(result)
        print(result["case_id"], "PASS" if result["passed"] else "FAIL", flush=True)
    report = dict(status="passed" if all(c["passed"] for c in cases) else "failed",
                  freeze_sha256=sha(freeze_bytes), frozen_files_verified=len(freeze["files"]),
                  code_snapshot_sha256=code_sha, python=sys.version, platform=platform.platform(),
                  sqlite=sqlite3.sqlite_version, jsonschema=version("jsonschema"), cases=cases,
                  cases_executed=len(cases), model_calls=0,
                  elapsed_ms=(time.monotonic_ns() - start) / 1e6,
                  excluded=["network", "worker", "crash recovery", "frontend", "package installation", "real model"])
    write(args.out / "report.json", report)
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
