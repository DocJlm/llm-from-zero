"""A gated, owned Windows process tree with wall deadline and durable evidence."""
import os
from pathlib import Path
import subprocess
import sys
import time

from common_v1 import LAB, ROOT, canonical, identity, new_output, read, require, sha, write
from windows_job_v1 import WindowsJob, process_identity, same_process_alive, observe_job, resume_suspended_process


def durable_write(path, value):
    with Path(path).open("xb") as stream:
        stream.write(canonical(value) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())


def run_bounded(command, output, *, timeout_seconds=300, sample_seconds=0.1,
                cancel_file=None, python=None):
    require(type(timeout_seconds) in (int, float) and 0 < timeout_seconds <= 300, "invalid wall deadline")
    require(0.02 <= sample_seconds <= 1, "invalid sample interval")
    require(type(command) is list and command and all(type(x) is str and "\x00" not in x for x in command), "invalid command")
    job = WindowsJob()  # Unsupported OS/ownership failure never falls back to an uncontained run.
    process, assigned = None, False
    folder = None
    samples, error = [], None
    status, stop_requested = "controller_error", None
    started = time.perf_counter()
    utc_start = time.time_ns()
    try:
        folder = new_output(output)
        request = {"command": command, "cwd": str(ROOT), "timeout_seconds": timeout_seconds,
                   "sample_seconds": sample_seconds, "owner": process_identity(os.getpid())}
        durable_write(folder / "request.json", request)
        gate = folder / "release.json"
        gateway = [str(python or sys.executable), "-X", "utf8", str(LAB / "process_gate_v1.py"),
                   "--request", str(folder / "request.json"), "--gate", str(gate)]
        with (folder / "stdout.raw").open("xb") as stdout, (folder / "stderr.raw").open("xb") as stderr:
            process = subprocess.Popen(gateway, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                       close_fds=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | 0x00000004)
            job.assign(process)
            assigned = True
            durable_write(folder / "started.json", {"process": process_identity(process.pid),
                          "owner": request["owner"], "utc_ns": utc_start,
                          "job_assigned": True, "job_name": job.name, "gateway": gateway,
                          "created_suspended": True,
                          "deadline_seconds": timeout_seconds,
                          "source": [identity(LAB / name) for name in ("windows_job_v1.py", "process_gate_v1.py", "bounded_process_v1.py")]})
            durable_write(gate, {"request_sha256": sha((folder / "request.json").read_bytes()), "job_name": job.name})
            durable_write(folder / "resumed.json", resume_suspended_process(process))
            while True:
                sample = {"elapsed_seconds": time.perf_counter() - started, **job.sample()}
                samples.append(sample)
                with (folder / "resources.jsonl").open("ab") as stream:
                    stream.write(canonical(sample) + b"\n")
                code = process.poll()
                if code is not None:
                    if sample["active_processes"]:
                        status, stop_requested = "completed_with_descendant_cleanup", time.perf_counter() - started
                        job.terminate(124)
                    else:
                        status = "completed"
                    break
                if cancel_file is not None and Path(cancel_file).exists():
                    status, stop_requested = "cancelled", time.perf_counter() - started
                    job.terminate(124)
                    break
                if time.perf_counter() - started >= timeout_seconds:
                    status, stop_requested = "timed_out", time.perf_counter() - started
                    job.terminate(124)
                    break
                time.sleep(min(sample_seconds, max(0.001, timeout_seconds - (time.perf_counter() - started))))
            process.wait(timeout=10)
            cleanup_deadline = time.monotonic() + 10
            while job.sample()["active_processes"] and time.monotonic() < cleanup_deadline:
                time.sleep(0.02)
            final = job.sample()
            require(final["active_processes"] == 0, "process tree termination not confirmed")
    except BaseException as exc:
        error = {"type": type(exc).__name__, "detail": str(exc)}
        status = "interrupted" if isinstance(exc, KeyboardInterrupt) else "controller_error"
        if assigned:
            try:
                job.terminate(124)
            except OSError:
                pass
        elif process is not None and process.poll() is None:
            process.kill()  # Gateway was never released, so no worker descendants exist.
        if process is not None:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
        final = job.sample()
    finally:
        job.close()  # KILL_ON_JOB_CLOSE also applies if controller cleanup itself failed.
    if folder is None:
        raise ValueError(error["detail"] if error else "output unavailable")
    result = {"schema": "lab123-owned-process-v1", "status": status,
              "exit_code": process.returncode if process else None,
              "job_assigned": assigned, "tree_stopped_confirmed": final["active_processes"] == 0,
              "timeout_seconds": timeout_seconds, "stop_requested_at_seconds": stop_requested,
              "elapsed_seconds": time.perf_counter() - started,
              "utc_start_ns": utc_start, "utc_end_ns": time.time_ns(),
              "final_accounting": final, "sample_count": len(samples), "error": error,
              "timing_scope": "gate, Python startup, worker and descendant cleanup; termination grace reported separately",
              "cancel_requested": cancel_file is not None and Path(cancel_file).exists()}
    durable_write(folder / "final.json", result)
    return result


def observe_owner(folder):
    folder = Path(folder)
    if (folder / "final.json").is_file():
        return {"state": "terminal_receipt", "receipt": read(folder / "final.json")}
    if not (folder / "started.json").is_file():
        return {"state": "start_not_recorded", "safe_to_retry": False}
    started = read(folder / "started.json")
    owner = same_process_alive(started["owner"])
    process = same_process_alive(started["process"])
    job = observe_job(started["job_name"])
    stopped = job.get("active_processes") == 0
    return {"state": "in_progress" if owner is True or process is True or job.get("active_processes", 0) > 0 else
            "dead_owner_and_tree" if owner is False and process is False and stopped else "liveness_unknown",
            "owner_alive": owner, "gateway_alive": process,
            "job": job, "tree_stopped_confirmed": stopped,
            "safe_to_retry": False, "meaning": "query durable model operation before deciding recovery; never relaunch from file state alone"}
