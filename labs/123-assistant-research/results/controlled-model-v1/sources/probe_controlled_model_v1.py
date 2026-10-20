"""Exercise the real locked model CLI through ownership, using missing weights as a real failure."""
import argparse
from pathlib import Path
import sys

from common_v1 import LAB, canonical, checked_imports, identity, new_output, read, require, verify_manifest, write
from controlled_model_v1 import controlled


def probe(prepared, retrieval, model_dir, output):
    prepared, retrieval, model_dir = map(lambda p: Path(p).resolve(), (prepared, retrieval, model_dir))
    verify_manifest(prepared)
    verify_manifest(retrieval)
    checked_imports()
    from legacy_bridge_v1 import Runtime, obj
    from workspace_asr_v1 import ASRWorkspace
    from qwen_adapter_v2 import DEFAULTS, LOCK
    require(not any((model_dir / w["name"]).exists() for w in LOCK["weights"]), "probe requires metadata-only folder")
    output = new_output(output)
    (output / "sources").mkdir()
    for name in ("common_v1.py", "windows_job_v1.py", "process_gate_v1.py", "bounded_process_v1.py",
                 "controlled_model_v1.py", "timed_model_worker_v1.py", "probe_controlled_model_v1.py", "source-lock-v1.json"):
        (output / "sources" / name).write_bytes((LAB / name).read_bytes())
    workspace = output / "workspace"
    with Runtime(workspace, initialize=True) as app:
        app.create_task(obj("task_create", task_id="controlled-probe", title="真实缺权重失败", operation_id="create-probe"))
    with ASRWorkspace(workspace, enable=True) as app:
        catalog = read(prepared / "manifest.json")["bundles"]["current"]["catalog_sha256"]
        app.adopt_bundle(prepared / "bundle-current", catalog, 0, "adopt-probe")
        prepared_receipt = app.prepare("controlled-probe", catalog,
                                      read(retrieval / "atomic/P01-direct/plan.json"),
                                      read(retrieval / "atomic/P01-direct/derivations.json"), "prepare-probe")
    aid = prepared_receipt["result"]["attempt_id"]
    write(output / "prepare.json", prepared_receipt)
    write(output / "settings.json", DEFAULTS)
    result = {}
    try:
        first = controlled(workspace, aid, model_dir, DEFAULTS, "run-probe", output / "attempt", python=sys.executable)
        write(output / "first-observation.json", first)
        require(first["launched_now"] and first["process"]["tree_stopped_confirmed"], "owned launch did not terminate")
        current = first["after"]
        require(current["state"] == "generation_failed", "expected real failure")
        report = current["model"]["result"]["report"]
        require(report["error"]["code"] == "model_file_missing" and report["model_loaded"] is False
                and report["model_execution"] == "not_started" and report["preflight"]["tokenization_executed"], "missing weights boundary")
        before = (workspace / "app.sqlite3").read_bytes()
        again = controlled(workspace, aid, model_dir, DEFAULTS, "run-probe", output / "attempt", python=sys.executable)
        write(output / "second-observation.json", again)
        require(not again["launched_now"] and again["after"] == first["after"]
                and (workspace / "app.sqlite3").read_bytes() == before, "same operation executed again or changed database")
        with ASRWorkspace(workspace) as app:
            counts = dict(app.store.connection.execute("SELECT kind,COUNT(*) FROM mm_records GROUP BY kind").fetchall())
        require(counts.get("model_run") == counts.get("model_result") == 1
                and counts.get("candidate", 0) == counts.get("note", 0) == 0, "unexpected model outcome records")
        phases = [__import__("json").loads(x) for x in (output / "attempt/worker/phases.jsonl").read_text(encoding="utf-8").splitlines()]
        require(any(p["phase"] == "weight_check_load_generate" and p["state"] == "failed" for p in phases)
                and any(p["phase"] == "mechanical_check_and_archive" and p["state"] == "returned" for p in phases), "phase evidence")
        result.update(passed=True, counts=counts, processor_input_tokens=report["preflight"]["input_tokens"],
                      process_receipt=first["process"], same_operation_launched_again=False,
                      registered_local_model_attempts=1, model_forward_calls=0, model_weights_loaded=False)
    except Exception as exc:
        import traceback
        result.update(passed=False, error=str(exc), traceback=traceback.format_exc())
    write(output / "report.json", result)
    write(output / "manifest.json", {"files": [identity(p, output) for p in sorted(output.rglob("*")) if p.is_file()]})
    print(canonical({"passed": result["passed"], "error": result.get("error"), "model_forward_calls": 0}).decode())
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("prepared", "retrieval", "model-dir", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    raise SystemExit(probe(args.prepared, args.retrieval, args.model_dir, args.output))
