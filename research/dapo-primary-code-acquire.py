"""Bounded official reproduction-code acquisition, never import/execute it."""
from datetime import datetime,timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/dapo-primary'
COMMIT='4f80e465c2ec79ab9c3c30ec74b9745de61d0490'


def get(url,path):
    req=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research/1.0'})
    with urllib.request.urlopen(req,timeout=60) as r:
        raw=r.read(30_000_001);final=r.geturl()
    assert len(raw)<=30_000_000
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
    return {'url':url,'final_url':final,'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(raw).hexdigest(),'bytes':len(raw)}


def main():
    sources=[];failures=[]
    urls=[('https://verl.readthedocs.io/en/latest/algo/dapo.html','verl-dapo-docs.html'),
          ('https://proceedings.neurips.cc/paper_files/paper/2025/file/a4277440d50f1f15d2cb4c14f7e0c0d2-Supplemental-Conference.zip','neurips-supplement.zip')]
    files=['recipe/dapo/README.md','recipe/dapo/run_dapo_qwen2.5_32b.sh','recipe/dapo/run_dapo_early_qwen2.5_32b.sh',
           'recipe/dapo/run_dapo_wo_ds_qwen2.5_32b.sh','recipe/dapo/prepare_dapo_data.sh',
           'recipe/dapo/dapo_ray_trainer.py','recipe/dapo/main_dapo.py','recipe/dapo/config/dapo_trainer.yaml',
           'verl/trainer/ppo/core_algos.py','verl/workers/actor/dp_actor.py',
           'verl/workers/reward_manager/dapo.py','verl/utils/reward_score/math_dapo.py','verl/utils/torch_functional.py']
    urls += [('https://raw.githubusercontent.com/verl-project/verl/'+COMMIT+'/'+f,'code/'+COMMIT+'/'+f) for f in files]
    for url,name in urls:
        try:sources.append(get(url,BASE/name))
        except Exception as e:failures.append({'url':url,'error':str(e)})
    supplemental=[]
    if (BASE/'neurips-supplement.zip').exists():
        with zipfile.ZipFile(BASE/'neurips-supplement.zip') as z:
            supplemental=[{'name':i.filename,'size':i.file_size} for i in z.infolist()]
    payload={'acquired_utc':datetime.now(timezone.utc).isoformat(),'commit':COMMIT,
             'basis':'Official verl DAPO documentation reproduction table explicitly links 4f80e465...; original official project README old gm-tyx/puffin/main branch not advertised in ls-remote. Fixed reproduction rather than floating latest main.',
             'sources':sources,'failures':failures,'supplemental_zip_inventory':supplemental,
             'status':'acquired_not_yet_read','limits':['No upstream installation/import/training/model weights.','GitHub API branch lookup hit403 rate limit; not treated as absent code.','Only bounded known necessary raw files requested.']}
    path=ROOT/'research/manifests/dapo-primary-code-acquisition.json'
    with path.open('x',encoding='utf-8') as f:json.dump(payload,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'files':len(sources),'failures':failures,'supplemental_inventory':supplemental},ensure_ascii=False))


if __name__=='__main__':main()
