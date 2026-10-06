"""Limited Windows direct-interpreter identity/exit/owned-kill probe."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
env = os.environ.copy()
env["__PYVENV_LAUNCHER__"] = sys.executable
env["PYTHONIOENCODING"] = "utf-8"
base = sys._base_executable
flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
results = []
for label, code in [
    ("identity", "import os,sys,json,jsonschema; print(json.dumps({'pid':os.getpid(),'executable':sys.executable,'prefix':sys.prefix,'base':sys._base_executable,'jsonschema_file':jsonschema.__file__}),flush=True)"),
    ("controlled_exit", "import os,json; print(json.dumps({'pid':os.getpid(),'boundary':'probe'}),flush=True); os._exit(73)"),
    ("owned_timeout", "import os,json,time; print(json.dumps({'pid':os.getpid(),'ready':True}),flush=True); time.sleep(10)"),
]:
    process = subprocess.Popen([base, "-X", "utf8", "-B", "-u", "-c", code], env=env,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=flags)
    timed_out = False
    try:
        out, err = process.communicate(timeout=0.5 if label == "owned_timeout" else 5)
    except subprocess.TimeoutExpired:
        timed_out = True
        if process.poll() is None:
            process.kill()
        out, err = process.communicate(timeout=5)
    value = json.loads(out)
    passed = value["pid"] == process.pid and not err
    if label == "identity":
        passed = passed and process.returncode == 0 and Path(value["prefix"]) == Path(sys.prefix)
    elif label == "controlled_exit":
        passed = passed and process.returncode == 73 and not timed_out
    else:
        passed = passed and timed_out and process.poll() is not None
    results.append({"probe": label, "popen_pid": process.pid, "stdout": value,
                    "exit_code": process.returncode, "timed_out": timed_out, "passed": passed,
                    "stderr": err.decode("utf-8", errors="backslashreplace")})
report = {"status": "passed" if all(x["passed"] for x in results) else "failed",
          "python": sys.version.split()[0], "base_executable": base,
          "mechanism": "Direct base executable with process-local __PYVENV_LAUNCHER__; no global environment change.",
          "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          "scope": "Three owned local child processes; no Lab94 DB/state/model execution.", "results": results}
(root / "research/application-task-state-launcher-probe.json").write_bytes(
    (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(report, ensure_ascii=False, indent=2))
raise SystemExit(0 if report["status"] == "passed" else 1)
