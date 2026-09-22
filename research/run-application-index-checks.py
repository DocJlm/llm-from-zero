"""Save exact bounded unittest output; refuse to overwrite an earlier attempt."""
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
tag = sys.argv[1]
destination = ROOT / f"research/application-index-unittest-{tag}.json"
if destination.exists():
    raise SystemExit("result already exists")
command = [sys.executable, "-X", "utf8", "-B", "-m", "unittest", "discover",
           "-s", "labs/87-traceable-index", "-p", "test_index.py", "-v"]
start = time.monotonic()
proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
result = {"command": command, "exit_code": proc.returncode, "elapsed_seconds": time.monotonic() - start,
          "stdout": proc.stdout, "stderr": proc.stderr, "scope": "six authored offline index behavior groups; not model evaluation"}
with destination.open("xb") as stream:
    stream.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(proc.stdout, end="")
print(proc.stderr, end="")
raise SystemExit(proc.returncode)
