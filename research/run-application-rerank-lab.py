"""Execute one formal CPU Lab90 run with exact sources and raw combined output retained."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"labs/90-fusion-reranking/results/reference-v1"
LOG=ROOT/"research/application-rerank-run-v1.log"
REPORT=ROOT/"research/application-rerank-run-v1.json"
assert not OUT.exists() and not LOG.exists() and not REPORT.exists()
sources=[]
for name in ["retrieval.py","test_retrieval.py","prepare_model.py","README.md"]:
    p=ROOT/"labs/90-fusion-reranking"/name;raw=p.read_bytes()
    sources.append({"path":p.relative_to(ROOT).as_posix(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()})
command=[str(ROOT/".venv-dense/Scripts/python.exe"),"-X","utf8","-B","labs/90-fusion-reranking/retrieval.py",
         "--out","labs/90-fusion-reranking/results/reference-v1"]
start,stamp=datetime.now(timezone.utc).isoformat(),time.monotonic()
print("One formal Lab90 CPU run started; complete combined output goes to research/application-rerank-run-v1.log",flush=True)
with LOG.open("xb") as stream:
    completed=subprocess.run(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
raw=LOG.read_bytes()
record={"started_utc":start,"finished_utc":datetime.now(timezone.utc).isoformat(),"elapsed_seconds":time.monotonic()-stamp,
        "exit_code":completed.returncode,"command":command,"sources":sources,
        "log":{"path":LOG.relative_to(ROOT).as_posix(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}}
REPORT.write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps(record,ensure_ascii=False))
print(raw.decode("utf-8",errors="replace"))
raise SystemExit(completed.returncode)
