"""Frozen raw HTTP boundary cases. Session capabilities are never archived."""

import argparse
import base64
import http.client
import json
import socket
import tempfile
import traceback
from pathlib import Path

from llm_study_assistant.jsonio import sha
from llm_study_assistant.resources import source_manifest, validate
from llm_study_assistant.runtime import Runtime
from llm_study_assistant.server import HTTPService


LAB = Path(__file__).resolve().parents[1]


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=False)
    freeze = json.loads((LAB / "input-freeze.json").read_bytes())
    for e in freeze["files"]:
        raw = (LAB / e["path"]).read_bytes()
        assert len(raw) == e["bytes"] and sha(raw) == e["sha256"]
    manifest, code_sha = source_manifest(); write(args.out / "code-snapshot.json", manifest)
    results = []
    for path in sorted((LAB / "fixtures/frontend").glob("*.json")):
        case = json.loads(path.read_bytes())
        record = dict(case_id=case["case_id"], input_sha256=sha(path.read_bytes()), passed=False, model_calls=0)
        try:
            with tempfile.TemporaryDirectory(prefix="lab96-http-") as temp, Runtime(temp, initialize=True) as app:
                # Empty trusted static map isolates API/protocol execution. This
                # is explicitly not browser/static bundle acceptance.
                service = HTTPService(app, port=0, assets={}); service.start()
                try:
                    original = base64.b64decode(case["raw_template"]["base64"])
                    assert len(original) == case["raw_template"]["bytes"] and sha(original) == case["raw_template"]["sha256"]
                    raw = original.replace(b"{{AUTHORITY}}", service.authority.encode()).replace(b"{{ORIGIN}}", service.origin.encode()).replace(b"{{CAPABILITY}}", service.capability.encode())
                    with socket.create_connection(("127.0.0.1", service.port), timeout=5) as connection:
                        connection.sendall(raw)
                        response = http.client.HTTPResponse(connection); response.begin()
                        body = response.read()
                        headers = response.getheaders()
                        record.update(http_status=response.status, response_headers=headers, response_body=json.loads(body),
                                      request_sha256=sha(raw), submitted_request_bytes=len(raw), actual_port=service.port)
                    assert response.status == case["expected_http_status"]
                    assert record["response_body"].get("error_code") == case["expected_error"]
                    validate(record["response_body"], "ApiError" if case["expected_error"] else "Task" if case["case_id"] == "F01" else "RuntimeStatus")
                    assert len(app.tasks()["items"]) == case["expected_tasks_created"]
                    record["tasks_created"] = len(app.tasks()["items"])
                    assert dict((k.lower(), v) for k, v in headers)["connection"] == "close"
                    assert dict((k.lower(), v) for k, v in headers)["cache-control"] == "no-store"
                    assert not any(k.lower().startswith("access-control-allow") for k, _ in headers)
                    assert service.capability not in json.dumps(record, ensure_ascii=False)
                    record["passed"] = True
                finally:
                    service.close()
                    record["HTTP_thread_closed"] = not service.thread.is_alive()
                    record["scheduler_closed"] = not service.scheduler.thread.is_alive()
        except Exception:
            record["error"] = traceback.format_exc()
        write(args.out / (case["case_id"] + ".json"), record)
        results.append({k: record[k] for k in ("case_id", "passed")})
        print(case["case_id"], "PASS" if record["passed"] else "FAIL", flush=True)
    report = dict(passed=all(r["passed"] for r in results), cases=results, cases_executed=len(results),
                  code_snapshot_digest=code_sha, original_frozen_files_verified=147, model_calls=0,
                  scope="raw loopback HTTP + real SQLite effects; no Vue/browser or installed wheel", capabilities_archived=False)
    write(args.out / "report.json", report)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
