"""Wait for the owning controller to attach a job before executing any worker."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True)
    parser.add_argument("--gate", required=True)
    args = parser.parse_args()
    raw = Path(args.request).read_bytes()
    request = json.loads(raw)
    gate = Path(args.gate)
    deadline = time.monotonic() + 15
    while not gate.is_file():
        if time.monotonic() >= deadline:
            raise SystemExit(125)
        time.sleep(0.02)
    release = json.loads(gate.read_bytes())
    if release != {"request_sha256": hashlib.sha256(raw).hexdigest(), "pid": os.getpid()}:
        raise SystemExit(126)
    command = request["command"]
    if not isinstance(command, list) or not command or not all(isinstance(v, str) for v in command):
        raise SystemExit(127)
    child = subprocess.run(command, cwd=request["cwd"], stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    raise SystemExit(child.returncode)
