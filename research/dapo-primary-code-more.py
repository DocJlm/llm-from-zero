"""Fetch only call-chain files located by the fixed official recipe; never run upstream."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import json, urllib.request, zipfile

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/dapo-primary'
COMMIT='4f80e465c2ec79ab9c3c30ec74b9745de61d0490'
FILES=['recipe/dapo/src/main_dapo.py','recipe/dapo/src/dapo_ray_trainer.py',
       'recipe/dapo/config/dapo_trainer.yaml','recipe/dapo/src/config/dapo_trainer.yaml',
       'verl/trainer/config/ppo_trainer.yaml','verl/trainer/ppo/ray_trainer.py',
       'verl/workers/fsdp_workers.py','verl/utils/reward_score/__init__.py']
rows=[];failures=[]
for name in FILES:
    url=f'https://raw.githubusercontent.com/verl-project/verl/{COMMIT}/{name}'
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-research'}),timeout=40) as r:
            data=r.read(1_000_001)
        assert len(data)<=1_000_000
        p=BASE/'code'/COMMIT/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(data)
        rows.append({'url':url,'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(data).hexdigest(),'bytes':len(data)})
    except Exception as e:failures.append({'url':url,'error':str(e)})
with zipfile.ZipFile(BASE/'neurips-supplement.zip') as z:
    selected=[n for n in z.namelist() if '/recipe/dapo/' in n and not n.endswith('/')]
    selected += ['DAPO-main/README.md','DAPO-main/eval/eval_aime24.py']
    for name in selected:
        data=z.read(name);p=BASE/'supplement'/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(data)
        rows.append({'zip_member':name,'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(data).hexdigest(),'bytes':len(data)})
out={'acquired_utc':datetime.now(timezone.utc).isoformat(),'sources':rows,'failures':failures,'status':'acquired_not_read'}
with (ROOT/'research/manifests/dapo-primary-code-more.json').open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'sources':rows,'failures':failures},ensure_ascii=False,indent=2))
