"""Regenerate only the contact-sheet labels from frozen arrays; preserve v1 and all checks."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import numpy as np
from b_materials import draw_contact

HERE=Path(__file__).resolve().parent
OUT=HERE/'results/materials-first-v1'
ROOT=HERE.parents[1]
dest=OUT/'contact-v2.png'
receipt=OUT/'visual-v2.json'
assert not dest.exists() and not receipt.exists()
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
before={p.name:ident(p) for p in OUT.iterdir() if p.is_file()}
library=np.load(OUT/'evaluation-library.npy',allow_pickle=False)
cases=[json.loads(line) for line in (OUT/'evaluation-library.jsonl').read_text(encoding='utf-8').splitlines()]
indices=[next(i for i,c in enumerate(cases) if c['condition_id']==cid and c['split']!='dev') for cid in range(32)]
labels=[dict(cases[i],display=cases[i]['id']+' '+('holdout' if cases[i]['split']=='combination_holdout' else cases[i]['split'])) for i in indices]
draw_contact(dest,library[indices],labels,'32 CONDITIONS - ORIGINAL INPUTS, NOT MODEL OUTPUTS')
for name,identity in before.items():assert ident(OUT/name)==identity
receipt.write_text(json.dumps({'created_at':datetime.now(timezone.utc).isoformat(),
    'reason':'v1 long combination_holdout label clipped at the rightmost tile; shorten display label only',
    'source_arrays_unchanged':True,'material_checks_rerun':False,'prior_files_preserved':list(before.values()),
    'new_contact':ident(dest)},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'new_contact':ident(dest),'prior_files_preserved':len(before)},ensure_ascii=False))
