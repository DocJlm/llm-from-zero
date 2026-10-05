"""Run the first bounded test suite and preserve raw output and source identities."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT/"research/application-rerank-tests-v1.log"
REPORT = ROOT/"research/application-rerank-tests-v1.json"
assert not LOG.exists() and not REPORT.exists()
sources = []
for p in sorted((ROOT/"labs/90-fusion-reranking").iterdir()):
    if p.is_file():
        raw = p.read_bytes()
        sources.append({"path":p.relative_to(ROOT).as_posix(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()})
command = [str(ROOT/".venv-dense/Scripts/python.exe"),"-X","utf8","-B","-m","unittest","discover",
           "-s","labs/90-fusion-reranking","-p","test_retrieval.py","-v"]
start, stamp = datetime.now(timezone.utc).isoformat(), time.monotonic()
print("Lab90 tests started; preserving full combined log.",flush=True)
with LOG.open("xb") as stream:
    completed = subprocess.run(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
raw = LOG.read_bytes()
result = {"command":command,"started_utc":start,"finished_utc":datetime.now(timezone.utc).isoformat(),
          "elapsed_seconds":time.monotonic()-stamp,"exit_code":completed.returncode,"sources":sources,
          "log":{"path":LOG.relative_to(ROOT).as_posix(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}}
REPORT.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({k:v for k,v in result.items() if k!="sources"},ensure_ascii=False))
print(raw.decode("utf-8",errors="replace"))
raise SystemExit(completed.returncode)
