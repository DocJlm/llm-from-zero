"""Freeze original material inputs and link, without rerunning, prior A evidence."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
LAB='labs/109-latent-image-generation/'
OUT='research/latent-image-materials-freeze-v1.json'


def ident(p):
    b=(ROOT/p).read_bytes()
    return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def dump(p,obj):
    assert not (ROOT/p).exists(),p
    (ROOT/p).write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))


assert not (ROOT/OUT).exists() and not (ROOT/LAB/'results').exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()=='35037ec4c9f01dc979b3903f765d6e2407886e90'
prior=json.loads((ROOT/'research/latent-image-section7-acceptance-v1.json').read_bytes())
bound={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']}
records=[]
for name,count in [('foundations',24),('vae-cfg',27),('vq',28),('implementation',10),('training',10),
                   ('conditioning',7),('guidance',7),('execution',3),('evaluation',5)]:
    p=f'research/latent-image-{name}-check-v1.json'; identity=ident(p)
    assert identity==bound[p]
    r=json.loads((ROOT/p).read_bytes())
    assert r['passed'] and len(r['checks'])==count and all(c['passed'] for c in r['checks'])
    records.append(dict(source=identity,check_count=count,rerun=False))
assert sum(r['check_count'] for r in records)==121
dump(LAB+'a-evidence-v1.json',dict(created_at=datetime.now(timezone.utc).isoformat(),scope='Index of existing finite evidence; no new execution',
    records=records,existing_checks=121,new_checks=0,model_training=False,whole_model_validation=False))
files=[LAB+p for p in ['b-inputs-v1.json','B_INPUTS_V1.md','b_materials.py','A_SCOPE_V1.md','a-evidence-v1.json']]
files.append('research/freeze-latent-image-materials-v1.py')
dump(OUT,dict(created_at=datetime.now(timezone.utc).isoformat(),parent='35037ec4c9f01dc979b3903f765d6e2407886e90',
    source_files=[ident(p) for p in files],before_first_material_execution=True,actual_results=None,
    intended_execution='Original384 images and finite scorer controls only; no training or sampling',
    expected_split_counts=dict(train=216,dev=72,combination_holdout=96),prior_a_evidence_rerun=False))
print(json.dumps(dict(freeze=ident(OUT),existing_checks=121,source_files=len(files))))
