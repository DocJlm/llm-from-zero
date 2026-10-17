"""Freeze the B training design and finite verifier before its first run."""
from pathlib import Path
from datetime import datetime, timezone
import json
import hashlib
import subprocess

ROOT=Path(__file__).resolve().parents[1];LAB='labs/109-latent-image-generation/'
OUT=ROOT/'research/latent-image-b-design-freeze-v1.json'
assert not OUT.exists() and not (ROOT/LAB/'results/b-design-first-v1').exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()=='07100164eb659e6ff8b5c41f0c6bc40dc6f5ff8e'
files=[LAB+p for p in ['B_SPEC_V1.md','b-design-v1.json','b-layout-v1.json','b-plan-v1.json','b_author_design.py','b_verify_design.py',
    'b-inputs-v1.json','B_INPUTS_V1.md','results/materials-first-v1/report.json','results/materials-first-v1/train.npy',
    'results/materials-first-v1/evaluation-library.jsonl']]+['research/freeze-latent-image-b-design-v1.py']
rows=[]
for p in files:
    b=(ROOT/p).read_bytes();rows.append(dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
OUT.write_bytes((json.dumps(dict(created_at=datetime.now(timezone.utc).isoformat(),files=rows,before_first_verifier_run=True,
    model_runs=0,training_runner_implemented=False,actual_results=None),ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(dict(path=OUT.relative_to(ROOT).as_posix(),bytes=OUT.stat().st_size,sha256=hashlib.sha256(OUT.read_bytes()).hexdigest(),files=len(rows))))
