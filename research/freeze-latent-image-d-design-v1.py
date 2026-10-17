"""Freeze D protocol and readonly B/C identities before its finite verifier."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,subprocess

ROOT=Path(__file__).resolve().parents[1];LAB='labs/109-latent-image-generation/'
OUT=ROOT/'research/latent-image-d-design-freeze-v1.json'
assert not OUT.exists() and not (ROOT/LAB/'results/d-design-first-v1').exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()=='c0ed439e9c0fd201f5c505c0061c09092c627039'
names=['D_SPEC_V1.md','ENVIRONMENT_ADDENDUM_V1.md','d-profiles-v1.json','d-plan-v1.json','d-bindings-v1.json',
       'd-discriminator-layout-v1.json','d_author_design.py','d_verify_design.py','b-plan-v1.json','b-layout-v1.json','c-plan-v1.json','c-bindings-v1.json']
paths=[LAB+p for p in names]+['research/freeze-latent-image-d-design-v1.py']
files=[]
for p in paths:
    b=(ROOT/p).read_bytes();files.append(dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
OUT.write_bytes((json.dumps(dict(created_at=datetime.now(timezone.utc).isoformat(),files=files,before_first_finite_check=True,
    process_groups_started=0,model_runs=0,actual_results=None),ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(dict(path=OUT.relative_to(ROOT).as_posix(),bytes=OUT.stat().st_size,sha256=hashlib.sha256(OUT.read_bytes()).hexdigest(),files=len(files))))
