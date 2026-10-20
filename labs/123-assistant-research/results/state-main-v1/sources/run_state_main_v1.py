"""Persist every frozen packet using authored controls and reopen in new processes."""
import argparse
from pathlib import Path
import subprocess
import sys
import time

from common_v1 import (LAB, ROOT, canonical, checked_imports, identity, new_output,
                       read, require, sha, verify_manifest, write)


def run(prepared, retrieval, output):
    prepared, retrieval = Path(prepared).resolve(), Path(retrieval).resolve()
    manifest = verify_manifest(prepared)
    verify_manifest(retrieval)
    checked_imports()
    frozen = read(retrieval / "run.json")
    require(frozen["prepared_manifest_sha256"] == sha((prepared / "manifest.json").read_bytes()), "input pairing")
    expected = [(r["question_id"], r["policy"]) for r in frozen["packets"]]
    require(len(expected) == len(set(expected)) == 48, "packet matrix")
    output = new_output(output)
    (output / "sources").mkdir()
    for name in ("common_v1.py", "state_worker_v1.py", "run_state_main_v1.py", "state-protocol-v1.json", "source-lock-v1.json"):
        (output / "sources" / name).write_bytes((LAB / name).read_bytes())
    workspace = output / "workspace"
    records, processes = [], []
    started = time.perf_counter()

    def invoke(name, request):
        request = {**request, "workspace": str(workspace)}
        file = output / (name + ".request.json")
        write(file, request)
        command = [sys.executable, "-X", "utf8", str(LAB / "state_worker_v1.py"),
                   "--request", str(file), "--output", str(output / name)]
        tick = time.perf_counter()
        run = subprocess.run(command, cwd=ROOT, capture_output=True)
        (output / (name + ".stdout")).write_bytes(run.stdout)
        (output / (name + ".stderr")).write_bytes(run.stderr)
        process = dict(name=name, command=command, exit_code=run.returncode,
                       seconds=time.perf_counter() - tick)
        processes.append(process)
        write(output / (name + ".process.json"), process)
        require(run.returncode == 0, "child failed: " + name)
        report = read(output / name / "report.json")
        require(report["passed"], "control failed: " + name)
        return report

    result = {}
    try:
        invoke("000-init", {"action": "init", "bundle": str(prepared / "bundle-current"),
                            "catalog_sha256": manifest["bundles"]["current"]["catalog_sha256"]})
        for index, item in enumerate(frozen["packets"], 1):
            key = (item["question_id"] + "-" + item["policy"]).lower()
            name = f"{index:03d}-{key}"
            saved = invoke(name + "-control", {"action": "control", "key": key,
                                                "packet_folder": str(retrieval / item["path"])})
            observed = invoke(name + "-observe", {"action": "observe",
                                                  "control_report": str(output / (name + "-control") / "report.json")})
            require(saved["pid"] != observed["pid"], "not a new process")
            record = {"question_id": item["question_id"], "policy": item["policy"],
                      "control": name + "-control", "observe": name + "-observe",
                      "attempt_id": saved["attempt_id"], "note_id": saved["save_request"]["note_id"],
                      "packet_sha256": saved["packet_sha256"], "save_operation": saved["save_request"]["operation_id"],
                      "original_packet_sha256": item["packet_sha256"],
                      "model_input_sha256": saved["model_input_sha256"], "passed": True,
                      "model_answer_quality": None, "semantic_review": None}
            records.append(record)
            print(canonical({"completed_pairs": len(records), "expected_pairs": 48, "model_calls": 0}).decode(), flush=True)
        result["passed"] = True
    except Exception as exc:
        result.update(passed=False, error_type=type(exc).__name__, error=str(exc))
    result.update(schema="lab123-state-main-v1", prepared_manifest_sha256=sha((prepared / "manifest.json").read_bytes()),
                  retrieval_manifest_sha256=sha((retrieval / "manifest.json").read_bytes()),
                  expected_pairs=[list(x) for x in expected], records=records, processes=processes,
                  elapsed_seconds=time.perf_counter() - started, model_calls=0,
                  evidence_scope="author echo controls and real storage/reopen, not model answers or semantic performance")
    write(output / "report.json", result)
    # Processes and SQLite writers have terminated before freezing the file manifest.
    write(output / "manifest.json", {"schema": "lab123-state-main-files-v1",
                                     "files": [identity(p, output) for p in sorted(output.rglob("*")) if p.is_file()]})
    print(canonical({"passed": result["passed"], "pairs": len(records), "processes": len(processes), "model_calls": 0}).decode())
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True)
    parser.add_argument("--retrieval", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.prepared, args.retrieval, args.output))
