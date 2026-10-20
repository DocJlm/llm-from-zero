"""Explicit process controls, not model responses or performance measurements."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time

from common_v1 import write
from windows_job_v1 import process_identity


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["finish", "tree", "leaf", "orphan", "crash"])
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    write(out / (args.mode + "-identity.json"), process_identity(os.getpid()))
    if args.mode in ("tree", "orphan"):
        child = subprocess.Popen([sys.executable, "-X", "utf8", __file__, "leaf", "--output", str(out)],
                                 stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        limit = time.monotonic() + 5
        while not (out / "leaf-identity.json").exists() and time.monotonic() < limit:
            time.sleep(0.02)
        if args.mode == "orphan":
            print("AUTHORED CONTROL: returning with an owned descendant still sleeping", flush=True)
            raise SystemExit(0)
    if args.mode == "crash":
        os._exit(17)
    if args.mode in ("tree", "leaf"):
        memory = bytearray(2 * 1024 * 1024)
        time.sleep(60)
    print("AUTHORED CONTROL: no model was loaded or executed", flush=True)
