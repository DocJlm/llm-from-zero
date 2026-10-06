"""Exercise all frozen worker cases through real owned Popen handles."""

import argparse
import base64
import json
import sys
import time
import traceback
from pathlib import Path

from llm_study_assistant.jsonio import AppError, canonical, require, sha
from llm_study_assistant.network import NetworkClient
from llm_study_assistant.resources import data, source_manifest


LAB = Path(__file__).resolve().parents[1]


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=False)
    freeze = json.loads((LAB / "input-freeze.json").read_bytes())
    for identity in freeze["files"]:
        raw = (LAB / identity["path"]).read_bytes()
        assert len(raw) == identity["bytes"] and sha(raw) == identity["sha256"]
    manifest, code_sha = source_manifest(); write(args.out / "code-snapshot.json", manifest)
    results = []
    for path in sorted((LAB / "fixtures/worker").glob("*.json")):
        case = json.loads(path.read_bytes())
        observations = []
        client = NetworkClient(worker_args=[str(LAB / "tests/controlled_worker_peer.py"), str(path)])
        deadline = time.monotonic_ns() + 5_000_000_000
        def checkpoint():
            require(time.monotonic_ns() < deadline, "deadline")
        def intent(_result):
            # Withhold grant briefly to observe an actual gate-violating peer;
            # otherwise this property would depend on scheduler luck.
            if case["control"].get("ignore_grant_gate"):
                time.sleep(.05)
            observations.append(dict(event="harness_before_grant", monotonic_ns=time.monotonic_ns()))
        try:
            result = client.exchange("generate", data("vllm-profile.example", "GenerationProfile"), b"{}", deadline,
                                     checkpoint=checkpoint, before_grant=intent,
                                     on_update=lambda r, phase: observations.append(dict(event=phase, bytes=len(r["body"]), complete=r["complete"])))
            actual = result["error"] or ("accepted_worker_exchange" if result["complete"] else "worker_protocol")
            result["body_base64"] = base64.b64encode(result.pop("body")).decode("ascii")
            passed = (actual == case["expected"]["worker_result"] and result["worker"]["exit_confirmed"] and
                      result["worker"]["reader_threads_finished"])
            record = dict(case_id=case["case_id"], input_sha256=sha(path.read_bytes()), passed=passed, actual=actual,
                          result=result, observations=observations, remote_model_completion_proven=False)
        except Exception:
            record = dict(case_id=case["case_id"], passed=False, error=traceback.format_exc())
        write(args.out / (case["case_id"] + ".json"), record)
        results.append({k: record[k] for k in ("case_id", "passed")})
        print(case["case_id"], "PASS" if record["passed"] else "FAIL", flush=True)
    report = dict(passed=all(r["passed"] for r in results), cases=results, cases_executed=len(results),
                  code_snapshot_digest=code_sha, frozen_files_verified=len(freeze["files"]),
                  HTTP_requests=0, model_calls=0, scope="controlled stdout peers with real Popen; no application SQLite or model")
    write(args.out / "report.json", report)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
