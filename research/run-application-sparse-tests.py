"""Run one necessary behavior-test round and preserve stdout, stderr and exact code identities."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[1]
name = sys.argv[1]
assert name in {"v1", "v2", "v3"}, "Explicit bounded attempt label required"
target = root / f"research/application-sparse-tests-{name}.json"
assert not target.exists()
command = [sys.executable, "-X", "utf8", "-B", "-m", "unittest", "discover",
           "-s", "labs/88-lexical-retrieval", "-p", "test_retrieval.py", "-v"]
before = time.perf_counter()
result = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=55)
elapsed = time.perf_counter() - before
records = []
for relative in ["labs/88-lexical-retrieval/retrieval.py", "labs/88-lexical-retrieval/test_retrieval.py",
                 "research/application-sparse-fixtures-freeze-v1.json"]:
    raw = (root / relative).read_bytes()
    records.append({"path": relative, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
report = {"date": "2026-10-05", "command": command, "exit_code": result.returncode,
          "elapsed_seconds": elapsed, "stdout": result.stdout, "stderr": result.stderr,
          "identities": records, "scope": "Six behavior groups; original authored data and saved Lab87 snapshots, no old Lab87 advance/rebuild or model run."}
with target.open("xb") as stream:
    stream.write((json.dumps(report, ensure_ascii=False, indent=2)+"\n").encode("utf-8"))
print(result.stdout, end="")
print(result.stderr, end="")
print(json.dumps({"report":str(target),"exit_code":result.returncode,"elapsed_seconds":elapsed}))
raise SystemExit(result.returncode)
