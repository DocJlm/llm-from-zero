"""One owned attempt; repeat calls observe it, and explicit dead-run reconciliation never regenerates."""
import argparse
from pathlib import Path
import sqlite3
import sys

from common_v1 import LAB, ROOT, canonical, checked_imports, new_output, read, require, write
from bounded_process_v1 import run_bounded, observe_owner, durable_write


def controlled(workspace, attempt_id, model_dir, settings, operation_id, output, *, reconcile_dead=False, python=None):
    checked_imports()
    from workspace_asr_v1 import ASRWorkspace
    from qwen_adapter_v2 import options
    require(len(operation_id) <= 80, "operation ID too long")
    settings = options(settings)
    output = Path(output).resolve()
    request = dict(workspace=str(Path(workspace).resolve()), attempt_id=attempt_id,
                   model_dir=str(Path(model_dir).resolve()), settings=settings, operation_id=operation_id,
                   trace_dir=str(output / "worker"))
    fresh = not output.exists()
    if fresh:
        new_output(output)
    lease = sqlite3.connect(output / "controller-lock.sqlite3", timeout=0)
    try:
        lease.execute("BEGIN EXCLUSIVE")
        if fresh:
            durable_write(output / "worker-request.json", request)
        else:
            require(read(output / "worker-request.json") == request, "controller request mismatch")

        def model_status():
            with ASRWorkspace(workspace) as app:
                receipt = app.operation(operation_id)
                if receipt["outcome"] == "not_found":
                    return {"state": "model_not_started", "start_receipt": receipt}
                current = app.read_model(attempt_id)
                return {"state": current.get("state", "redacted"), "start_receipt": receipt, "model": current}

        before = model_status()
        launch_path = output / "launch"
        launched = False
        if not launch_path.exists() and before["state"] == "model_not_started":
            command = [str(python or sys.executable), "-X", "utf8", str(LAB / "timed_model_worker_v1.py"),
                       "--request", str(output / "worker-request.json")]
            process = run_bounded(command, launch_path, timeout_seconds=300, python=python)
            launched = True
        else:
            observed = observe_owner(launch_path) if launch_path.exists() else {"state": "launch_not_present"}
            process = observed.get("receipt", observed)
        after = model_status()
        tree_stopped = process.get("tree_stopped_confirmed") is True
        reconciled = None
        if reconcile_dead and after["state"] == "started_result_missing":
            require(tree_stopped, "cannot abandon while process tree is live or unknown")
            run = after["model"]["run"]
            with ASRWorkspace(workspace, writable=True) as app:
                reconciled = app.finish_model(attempt_id, b"", {}, {
                    "execution_kind": run["execution_kind"], "termination": "abandoned",
                    "error": {"code": "confirmed_process_end_without_result", "process_status": process.get("status", process.get("state"))}},
                    operation_id + "-abandon")
            after = model_status()
        observation = {"schema": "lab123-controlled-model-observation-v1", "launched_now": launched,
                       "before": before, "after": after, "process": process, "reconciled": reconciled,
                       "same_operation_never_reexecutes": True,
                       "new_attempt_retry": "not performed by this entry; separate job controller must enforce fixed maximum2"}
        folder = output / "observations"
        folder.mkdir(exist_ok=True)
        write(folder / f"{len(list(folder.glob('*.json'))) + 1:04d}.json", observation)
        return observation
    finally:
        lease.rollback()
        lease.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("workspace", "attempt", "model-dir", "settings", "operation-id", "output"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--reconcile-dead", action="store_true")
    args = parser.parse_args()
    result = controlled(args.workspace, args.attempt, args.model_dir, read(args.settings), args.operation_id,
                        args.output, reconcile_dead=args.reconcile_dead)
    print(canonical({"launched_now": result["launched_now"], "state": result["after"]["state"],
                     "process_status": result["process"].get("status", result["process"].get("state"))}).decode())
