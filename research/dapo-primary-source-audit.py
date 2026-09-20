"""Byte identity / bounded supplement comparison only, not semantic source review."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import json, zipfile, difflib

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/dapo-primary'
COMMIT='4f80e465c2ec79ab9c3c30ec74b9745de61d0490'
out=ROOT/'research/reading/dapo-primary-source-audit.json'
if out.exists():raise FileExistsError(out)
checked=[]
for name in ['acquisition','code-acquisition','code-more']:
    manifest=ROOT/f'research/manifests/dapo-primary-{name}.json'
    obj=json.loads(manifest.read_text(encoding='utf-8'))
    for row in obj['sources']:
        actual=sha256((ROOT/row['path']).read_bytes()).hexdigest()
        assert actual==row['sha256'],row['path'];checked.append(row['path'])
    for doc in obj.get('documents',[]):
        for row in doc['derived']:
            assert sha256((ROOT/row['path']).read_bytes()).hexdigest()==row['sha256']
            checked.append(row['path'])
selected=['verl/trainer/ppo/core_algos.py','verl/workers/actor/dp_actor.py',
          'verl/workers/reward_manager/dapo.py','verl/utils/reward_score/math_dapo.py',
          'verl/utils/reward_score/__init__.py','verl/utils/torch_functional.py',
          'verl/workers/fsdp_workers.py','verl/trainer/ppo/ray_trainer.py']
comparison=[]
with zipfile.ZipFile(BASE/'neurips-supplement.zip') as z:
    for name in selected:
        member='DAPO-main/verl/'+name;raw=z.read(member)
        p=BASE/'supplement'/member;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(raw)
        fixed=(BASE/'code'/COMMIT/name).read_bytes()
        comparison.append({'zip_member':member,'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(raw).hexdigest(),
                           'same_as_fixed_reproduction':raw==fixed,'fixed_sha256':sha256(fixed).hexdigest()})
    data_inventory=[{'member':n,'bytes':len(z.read(n)),'sha256':sha256(z.read(n)).hexdigest(),
                     'status':'bytes_hashed_only; parquet contents not parsed; no pyarrow/duckdb/fastparquet installed in checked runtimes'}
                    for n in ['DAPO-main/data/dapo-math-17k.parquet','DAPO-main/data/aime-2024.parquet']]
shell='recipe/dapo/run_dapo_qwen2.5_32b.sh'
a=(BASE/'code'/COMMIT/shell).read_text(encoding='utf-8').splitlines()
b=(BASE/'supplement'/'DAPO-main/verl'/shell).read_text(encoding='utf-8').splitlines()
script_diff=list(difflib.unified_diff(a,b,fromfile='fixed-4f80e4',tofile='neurips-supplement',lineterm=''))
payload={'utc':datetime.now(timezone.utc).isoformat(),'checked_manifest_paths':checked,'checked_count':len(checked),
         'supplement_comparison':comparison,'full_recipe_diff':script_diff,'parquet_bytes_only':data_inventory,
         'limits':['Hash equality allows same-file reading mapping, not full-library reading.','No upstream execution.','Official supplementary archive has no embedded verified Git commit; only the listed files are compared.']}
with out.open('x',encoding='utf-8') as f:json.dump(payload,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'checked':len(checked),'compared':comparison,'script_diff':script_diff},ensure_ascii=False,indent=2))
