"""Freeze C design and source identities before finite source-interface probes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1];LAB='labs/109-latent-image-generation/'
OUT=ROOT/'research/latent-image-c-design-freeze-v1.json'
assert not OUT.exists() and not (ROOT/LAB/'results/c-design-first-v1').exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()=='79ccda5442c21109b5fe1115e83ad99d90634bed'
design=json.loads((ROOT/LAB/'c-design-v1.json').read_bytes())
paths=[LAB+p for p in ['C_SPEC_V1.md','c-design-v1.json','c-plan-v1.json','c-bindings-v1.json','c_author_design.py','c_verify_design.py']]
paths += [r['path'] for r in design['source']['identities']]
paths += ['research/freeze-latent-image-c-design-v1.py']
files=[]
for p in sorted(set(paths)):
    b=(ROOT/p).read_bytes();files.append(dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
OUT.write_bytes((json.dumps(dict(created_at=datetime.now(timezone.utc).isoformat(),files=files,before_first_probe=True,
    checkpoint_loaded=False,actual_results=None),ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(dict(path=OUT.relative_to(ROOT).as_posix(),bytes=OUT.stat().st_size,sha256=hashlib.sha256(OUT.read_bytes()).hexdigest(),files=len(files))))
