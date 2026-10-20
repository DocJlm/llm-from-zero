"""Actual owned-process controls, including grandchildren and owner termination."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import threading
import time

from common_v1 import LAB, ROOT, canonical, identity, new_output, read, require, write
from bounded_process_v1 import run_bounded, observe_owner
from windows_job_v1 import same_process_alive


def probe(output):
    output = new_output(output)
    (output / "sources").mkdir()
    for name in ("common_v1.py", "windows_job_v1.py", "process_gate_v1.py", "bounded_process_v1.py",
                 "controller_fixture_v1.py", "controller_owner_actor_v1.py", "probe_controller_v1.py"):
        (output / "sources" / name).write_bytes((LAB / name).read_bytes())
    checks = []

    def check(name, passed, detail):
        checks.append(dict(name=name, passed=bool(passed), detail=detail))
        write(output / "checks" / (name + ".json"), checks[-1])
        require(passed, name)

    result = {}
    try:
        for mode, limit in (("finish", 5), ("tree", 3), ("orphan", 5), ("crash", 5)):
            root = output / mode
            command = [sys.executable, "-X", "utf8", str(LAB / "controller_fixture_v1.py"), mode, "--output", str(root / "markers")]
            receipt = run_bounded(command, root / "launch", timeout_seconds=limit)
            expected = "timed_out" if mode == "tree" else "completed_with_descendant_cleanup" if mode == "orphan" else "completed"
            code = 124 if mode == "tree" else 17 if mode == "crash" else 0
            check(mode + "-termination", receipt["status"] == expected and receipt["exit_code"] == code
                  and receipt["tree_stopped_confirmed"], receipt)
            identities = [read(p) for p in (root / "markers").glob("*-identity.json")]
            check(mode + "-identities-dead", bool(identities) and all(same_process_alive(v) is False for v in identities), identities)
            if mode == "tree":
                check("timeout-reached-not-shortened", receipt["stop_requested_at_seconds"] >= 3
                      and receipt["final_accounting"]["total_processes"] >= 3, receipt["final_accounting"])
        cancel_root = output / "cancel"
        cancel = output / "cancel.request"
        signals = []

        def request_cancel():
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                try:
                    who = read(cancel_root / "markers/leaf-identity.json")
                    if same_process_alive(who) is True:
                        cancel.write_bytes(b"explicit controlled cancellation\n")
                        signals.append(who)
                        return
                except (FileNotFoundError, json.JSONDecodeError):
                    pass
                time.sleep(0.02)

        thread = threading.Thread(target=request_cancel)
        thread.start()
        command = [sys.executable, "-X", "utf8", str(LAB / "controller_fixture_v1.py"), "tree", "--output", str(cancel_root / "markers")]
        receipt = run_bounded(command, cancel_root / "launch", timeout_seconds=10, cancel_file=cancel)
        thread.join(timeout=10)
        check("explicit-cancel-tree", not thread.is_alive() and bool(signals) and receipt["status"] == "cancelled"
              and receipt["tree_stopped_confirmed"] and same_process_alive(signals[0]) is False, receipt)
        owner_root = output / "owner-loss"
        owner_root.mkdir()
        command = [sys.executable, "-X", "utf8", str(LAB / "controller_owner_actor_v1.py"), "--output", str(owner_root)]
        with (owner_root / "owner.stdout").open("xb") as stdout, (owner_root / "owner.stderr").open("xb") as stderr:
            owner = subprocess.Popen(command, cwd=ROOT, stdout=stdout, stderr=stderr,
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            try:
                deadline = time.monotonic() + 10
                current, leaf = None, None
                while time.monotonic() < deadline:
                    if owner.poll() is not None:
                        raise RuntimeError("owner exited before control")
                    try:
                        leaf = read(owner_root / "markers/leaf-identity.json")
                        current = observe_owner(owner_root / "launch")
                        if current["state"] == "in_progress" and same_process_alive(leaf) is True:
                            break
                    except (FileNotFoundError, json.JSONDecodeError):
                        pass
                    time.sleep(0.02)
                check("live-owner-observed", current is not None and current["owner_alive"] is True
                      and current["gateway_alive"] is True and same_process_alive(leaf) is True, current)
                owner.terminate()
                owner.wait(timeout=10)
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    current = observe_owner(owner_root / "launch")
                    if current["state"] == "dead_owner_and_tree" and same_process_alive(leaf) is False:
                        break
                    time.sleep(0.02)
                check("dead-owner-job-kills-descendants", current["state"] == "dead_owner_and_tree"
                      and same_process_alive(leaf) is False and not (owner_root / "launch/final.json").exists(),
                      {"observation": current, "leaf": leaf, "owner_exit": owner.returncode})
            finally:
                if owner.poll() is None:
                    owner.terminate()
                    owner.wait(timeout=10)
        bad = output / "unsupported-deadline"
        try:
            run_bounded([sys.executable, "-c", "raise SystemExit(99)"], bad, timeout_seconds=301)
        except ValueError:
            check("deadline-above-frozen-maximum-refused", not bad.exists(), {"created": bad.exists()})
        else:
            check("deadline-above-frozen-maximum-refused", False, {})
        result["passed"] = True
    except Exception as exc:
        import traceback
        result.update(passed=False, error=str(exc), traceback=traceback.format_exc())
    result.update(checks=checks, model_forward_calls=0, scope="authored process controls; no real model reaching300 seconds")
    write(output / "report.json", result)
    write(output / "manifest.json", {"files": [identity(p, output) for p in sorted(output.rglob("*")) if p.is_file()]})
    print(canonical({"passed": result["passed"], "checks": len(checks), "error": result.get("error")}).decode())
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    raise SystemExit(probe(args.output))
