from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')



import sys,subprocess,os,platform
from tempfile import TemporaryDirectory
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='ca507382ea60004bb74b6782736e2534a5a27a2c'
packages=["docs/public/labs/121-small-lm-project/small-lm-project-v3.zip","docs/public/labs/cpu-pair/cpu-pair.zip"]
def get(i):
    key=packages[i]
    raw=git(pin,key)
    assert sha(raw)+'  '+key[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    return ZipFile(BytesIO(raw))
archives=[]
def extract(i,work,count,strip=False):
    key=packages[i]
    raw=git(pin,key)
    with get(i) as z:
        names=z.namelist()
        assert len(names)==len(set(names))==count
        archives.append(dict(path=key,bytes=len(raw),entries=len(names),sha256=sha(raw)))
        hashes={}
        for name in names:
            assert '..' not in name and '//' not in name and re.fullmatch('[-a-zA-Z0-9_./]+',name)
            if strip:assert name.startswith(Path(key).stem+'/')
            rel=name.split('/',1)[1] if strip else name
            p=work/rel
            assert p.resolve().is_relative_to(work) and not p.exists()
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(z.read(name))
            hashes[rel]=digest(p)
            if rel.endswith(('.py','.mjs')) and (ROOT/rel).is_file():assert hashes[rel]==digest(ROOT/rel)
        return hashes

def launch(*args,stdlib=False):
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1')
    env.pop('PYTHONPATH',None)
    cmd=[sys.executable,'-B','-X','utf8']+(['-S'] if stdlib else [])+list(args)
    proc=subprocess.run(cmd,cwd=work,timeout=330,env=env,capture_output=True)
    if proc.returncode:raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[-1150:])
    return proc

import torch
lab='labs/121-small-lm-project/'
data=lab+'results/my-data'
results=lab+'results/'
assert str(torch.__version__)=='2.9.1+cpu'
with TemporaryDirectory(dir=ROOT/'tmp',prefix='tiny161-') as folder:
    work=Path(folder).resolve()
    hashes=extract(0,work,239)
    def execute(script,*args):
        launch(lab+script+'_v1.py',*args)
        print(script,'ok',flush=True)
    index=lab+'data/author-v1/records.jsonl'
    execute('prepare','--index',index,'--output',data)
    execute('verify_prepared','--index',index,'--prepared',data,'--output','verify.json')
    prepared=read(work/'verify.json')
    manifest=digest(work/data/'manifest.json')
    assert prepared['passed'] and prepared['raw_records']==30 and prepared['manifest_sha256']==manifest
    assert manifest==hashes[results+'data-stage-v2/prepared/manifest.json']
    shared=['--prepared',data,'--expected-manifest-sha256',manifest]
    fresh={}
    for mode in ['continuous','prefix','resumed','dedup']:
        extra=[]
        if mode=='prefix':extra=['--stop-after','5']
        if mode=='resumed':
            cp='prefix/checkpoint-000005.pt'
            extra=['--resume',cp,'--resume-sha256',digest(work/cp)]
        if mode=='dedup':extra=['--condition','dedup']
        execute('train',*shared,'--output',mode,*extra)
        observed=read(work/mode/'run.json')
        original=read(work/results/'cpu-stage-v1'/mode/'run.json')
        for k in ['completed_updates','new_updates','new_target_presentations','history','validation','parameters']:
            assert observed[k]==original[k],(mode,k)
        assert not observed['GPU_used']
        fresh[mode]=dict(updates=observed['new_updates'],targets=observed['new_target_presentations'],
                        history=sha(json.dumps(observed['history'],sort_keys=True).encode()))
    assert sum(v['updates'] for v in fresh.values())==36 and sum(v['targets'] for v in fresh.values())==4608
    execute('audit_cpu',*shared,'--continuous','continuous','--prefix','prefix','--resumed','resumed','--dedup','dedup','--output','audit')
    audit=read(work/'audit/audit.json')
    assert audit['passed'] and audit['checkpoints_unchanged'] and not audit['GPU_checked']
    original=read(work/results/'cpu-stage-v1/audit/audit.json')
    for k in ['state_comparisons','next_window_starts','scores','baselines']:
        assert original[k]==audit[k],k
    (work/'generation').mkdir()
    outputs=[]
    for mode,c in [('continuous','retain'),('dedup','dedup')]:
        path=mode+'/checkpoint-000012.pt'
        execute('generate','--checkpoint',path,'--expected-sha256',digest(work/path),'--plan',lab+'generation-plan-v1.json','--output','generation/'+c)
        for name in ['empty','tea','rain','long-note']:
            raw=work/'generation'/c/(name+'.bin')
            obs=read(raw.with_suffix('.json'))
            expected=work/results/'generation-v1'/c/raw.name
            assert raw.read_bytes()==expected.read_bytes() and obs==read(expected.with_suffix('.json')),(c,name)
            outputs.append(dict(mode=c,id=name,bytes=raw.stat().st_size,sha256=digest(raw),trace=len(obs['trace'])))
    execute('audit_generation','--results','generation','--retain-checkpoint','continuous/checkpoint-000012.pt','--dedup-checkpoint','dedup/checkpoint-000012.pt','--output','audit-generation.json')
    ga=read(work/'audit-generation.json')
    assert ga['passed'] and not ga['model_optimized'] and not ga['scientific_effect_claim']
    assert sum(v['trace'] for v in outputs)==256 and all(digest(work/k)==v for k,v in hashes.items())
assert not work.exists()
receipt=dict(pin=pin,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),archive=archives[0],python=platform.python_version(),
             torch=str(torch.__version__),manifest=manifest,runs=fresh,outputs=outputs,released=True,gpu=False)
if '--record' in sys.argv:
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(receipt,f,ensure_ascii=False,indent=2)
        f.write('\n')
print('released')
