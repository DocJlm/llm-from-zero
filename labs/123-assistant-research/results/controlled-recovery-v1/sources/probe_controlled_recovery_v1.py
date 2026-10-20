"""Query while live, kill the actual controller, then reconcile without regeneration."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from common_v1 import LAB, ROOT, canonical, checked_imports, identity, new_output, read, require, write
from bounded_process_v1 import observe_owner, durable_write
from controlled_model_v1 import controlled
from windows_job_v1 import same_process_alive


def probe(prepared, retrieval, model_dir, output):
    prepared, retrieval, model_dir = map(lambda p: Path(p).resolve(), (prepared, retrieval, model_dir))
    checked_imports()
    from legacy_bridge_v1 import Runtime, obj
    from workspace_asr_v1 import ASRWorkspace
    from qwen_adapter_v2 import DEFAULTS
    output = new_output(output)
    (output / "sources").mkdir()
    for name in ("common_v1.py", "windows_job_v1.py", "process_gate_v1.py", "bounded_process_v1.py",
                 "controlled_model_v1.py", "recovery_owner_actor_v1.py", "controller_fixture_v1.py", "probe_controlled_recovery_v1.py"):
        (output / "sources" / name).write_bytes((LAB / name).read_bytes())
    workspace = output / "workspace"
    with Runtime(workspace, initialize=True) as app:
        app.create_task(obj("task_create", task_id="recovery-control", title="明确作者恢复控制", operation_id="create-recovery"))
    with ASRWorkspace(workspace, enable=True) as app:
        catalog = read(prepared / "manifest.json")["bundles"]["current"]["catalog_sha256"]
        app.adopt_bundle(prepared / "bundle-current", catalog, 0, "adopt-recovery")
        p = app.prepare("recovery-control", catalog, read(retrieval / "atomic/P01-direct/plan.json"),
                        read(retrieval / "atomic/P01-direct/derivations.json"), "prepare-recovery")
    aid = p["result"]["attempt_id"]
    attempt = new_output(output / "attempt")
    request = dict(workspace=str(workspace), attempt_id=aid, model_dir=str(model_dir), settings=DEFAULTS,
                   operation_id="run-recovery", trace_dir=str(attempt / "worker"))
    durable_write(attempt / "worker-request.json", request)
    command = [sys.executable, "-X", "utf8", str(LAB / "recovery_owner_actor_v1.py"), "--request", str(attempt / "worker-request.json")]
    result = {}
    with (output / "owner.stdout").open("xb") as stdout, (output / "owner.stderr").open("xb") as stderr:
        owner = subprocess.Popen(command, cwd=ROOT, stdout=stdout, stderr=stderr,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            limit = time.monotonic() + 15
            while time.monotonic() < limit:
                require(owner.poll() is None, "owner exited before live check")
                try:
                    leaf = read(attempt / "markers/leaf-identity.json")
                    live = observe_owner(attempt / "launch")
                    if live["state"] == "in_progress" and same_process_alive(leaf) is True:
                        break
                except (FileNotFoundError, json.JSONDecodeError):
                    pass
                time.sleep(0.02)
            else:
                raise RuntimeError("live control did not start")
            write(output / "live-observation.json", live)
            before = (workspace / "app.sqlite3").read_bytes()
            try:
                controlled(workspace, aid, model_dir, DEFAULTS, "run-recovery", attempt, reconcile_dead=True)
            except ValueError as exc:
                require("cannot abandon" in str(exc), "wrong live rejection")
                write(output / "live-reconcile-rejection.json", {"error":str(exc), "database_unchanged":before == (workspace / "app.sqlite3").read_bytes()})
            else:
                raise RuntimeError("live run was abandoned")
            owner.terminate()
            owner.wait(timeout=10)
            limit = time.monotonic() + 10
            while time.monotonic() < limit:
                dead = observe_owner(attempt / "launch")
                if dead["state"] == "dead_owner_and_tree" and same_process_alive(leaf) is False:
                    break
                time.sleep(0.02)
            require(dead["state"] == "dead_owner_and_tree" and same_process_alive(leaf) is False, "ownership not terminal")
            observed = controlled(workspace, aid, model_dir, DEFAULTS, "run-recovery", attempt)
            require(not observed["launched_now"] and observed["after"]["state"] == "started_result_missing", "query caused regeneration")
            fixed = controlled(workspace, aid, model_dir, DEFAULTS, "run-recovery", attempt, reconcile_dead=True)
            require(not fixed["launched_now"] and fixed["after"]["state"] == "generation_failed"
                    and fixed["after"]["model"]["result"]["report"]["termination"] == "abandoned"
                    and fixed["after"]["model"]["run"]["execution_kind"] == "authored_control", "dead reconciliation failed")
            before = (workspace / "app.sqlite3").read_bytes()
            again = controlled(workspace, aid, model_dir, DEFAULTS, "run-recovery", attempt, reconcile_dead=True)
            require(not again["launched_now"] and again["after"] == fixed["after"]
                    and before == (workspace / "app.sqlite3").read_bytes(), "repeated reconcile changed result")
            with ASRWorkspace(workspace) as app:
                counts = dict(app.store.connection.execute("SELECT kind,COUNT(*) FROM mm_records GROUP BY kind").fetchall())
            require(counts.get("model_run") == counts.get("model_result") == 1 and counts.get("candidate",0) == 0, "recovery record counts")
            result.update(passed=True, live=live, dead=dead, observed=observed, reconciled=fixed,
                          repeated=again, counts=counts, new_model_forward_calls=0,
                          registered_author_control_runs=1, no_second_actual_attempt=True)
        except Exception as exc:
            import traceback
            result.update(passed=False, error=str(exc), traceback=traceback.format_exc())
        finally:
            if owner.poll() is None:
                owner.terminate()
                owner.wait(timeout=10)
    write(output / "report.json", result)
    write(output / "manifest.json", {"files":[identity(p,output) for p in sorted(output.rglob("*")) if p.is_file()]})
    print(canonical({"passed":result["passed"],"error":result.get("error"),"model_forward_calls":0}).decode())
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("prepared", "retrieval", "model-dir", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    raise SystemExit(probe(args.prepared,args.retrieval,args.model_dir,args.output))
