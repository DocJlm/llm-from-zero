"""Bind the tolerance repair without changing the first probe or C protocol."""
from pathlib import Path
from datetime import datetime,timezone
import json
import hashlib

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/latent-image-c-design-freeze-v2.json'
OLD='research/latent-image-c-design-freeze-v1.json'
FAILED='labs/109-latent-image-generation/results/c-design-first-v1/report.json'
assert not OUT.exists() and not (ROOT/'labs/109-latent-image-generation/results/c-design-v2').exists()
def ident(p):
    b=(ROOT/p).read_bytes();return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
prior=json.loads((ROOT/OLD).read_bytes())
for r in prior['files']:assert ident(r['path'])==r
failed=json.loads((ROOT/FAILED).read_bytes());assert not failed['passed'] and failed['check_count']==8
paths={r['path'] for r in prior['files']}|{OLD,FAILED,'labs/109-latent-image-generation/c_verify_design_v2.py',
    'research/freeze-latent-image-c-design-v2.py'}
obj=dict(created_at=datetime.now(timezone.utc).isoformat(),files=[ident(p) for p in sorted(paths)],
    first_failed_run=ident(FAILED),first_failed_run_terminal_tool='e38c14',diagnosis_tool='c995ac',
    protocol_unchanged=True,change='scale-aware float64 tolerance and wrong-schedule negative control',
    full_model_constructed=False,actual_results=None)
OUT.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(dict(path=OUT.relative_to(ROOT).as_posix(),bytes=OUT.stat().st_size,sha256=hashlib.sha256(OUT.read_bytes()).hexdigest(),files=len(paths))))
