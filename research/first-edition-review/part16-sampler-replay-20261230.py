"""Recheck Lab108 in isolated reader directories. No downloaded data or pretrained models."""
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
from tempfile import TemporaryDirectory
import json, platform, re, subprocess, sys
import numpy as np
import torch
from part11_proof import ROOT, HERE, git, sha, digest, read

SELF=Path(__file__).resolve()
PIN='34fb24331bdde8541b3f02d788848ba13ec8f70d'
review='research/first-edition-review/part16-'
lab='labs/108-image-diffusion/'
if not __debug__:raise ValueError('Enable assertions')
task=sys.argv[1]
name,count,size=dict(oracle=('diffusion-oracle',35,1100995),B1=('denoising-points',155,23239633),
                     B2=('denoising-stripes',149,41037019))[task]
path='docs/public/labs/'+name+'/'+name+'.zip'
b=git(PIN,path)
archive=dict(path=path,bytes=len(b),sha256=sha(b))
assert sha(b)+'  '+path[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
def execute(*cmd):
    run=subprocess.run([sys.executable,'-B','-X','utf8',*cmd],cwd=work,timeout=360,capture_output=True)
    if run.returncode:
        for p in work.glob('my-checks/*/*.log'):
            print(p.name,p.read_text('utf8',errors='replace')[-570:])
        raise RuntimeError((run.stdout+run.stderr).decode('utf8',errors='replace')[-1200:])
    print(cmd[0],run.stdout.decode('utf8')[-188:],flush=True)

def oracle():
    execute(lab+'b_oracle.py','--jobs','all-b04','--out','my-jobs')
    execute(review+'diffusion-oracle-check.py','--results','my-jobs','--out','my-check.json')
    now=read(work/'my-check.json')
    assert now==read(work/(review+'diffusion-oracle-check.json'))
    assert now['completed_jobs']==6 and now['output_slots']==12288
    matched={}
    for job in now['jobs']:
        key=job['job']
        new=work/'my-jobs'/key/'samples.npz'
        prior=work/(review+'diffusion-oracle')/key/'samples.npz'
        with np.load(new,allow_pickle=False) as x,np.load(prior,allow_pickle=False) as y:
            assert x.files==y.files
            for k in x.files:
                assert x[k].shape==y[k].shape and x[k].dtype==y[k].dtype
                assert x[k].tobytes()==y[k].tobytes(),(key,k)
            matched[key]={k:sha(x[k].tobytes()) for k in x.files}
    return dict(**now,arrays=matched)

def recovery():
    execute(review+'denoising-check.py','--task',task)
    execute(lab+'b_resume_probe.py','--task',task,'--out','my-checks')
    key='B06-'+task
    path=work/'my-checks'/key
    prior=work/(review+'denoising-record/checks')/key
    r=read(path/'report.json')
    assert r['passed'] and r['interrupted_at']==7 and r['resumed_updates']==13
    assert r['continuous_updates']==20 and r['final_raw_ema_adam_rng_exact']
    assert r['reset_adam_max_parameter_difference']>0
    assert r==read(prior/'report.json')
    control=read(path/'adam-control.json')
    assert control==read(prior/'adam-control.json') and control['step']==8
    def traces(p):
        return [json.loads(line) for line in (p/'trace.jsonl').read_text('utf8').splitlines()]
    rows={k:traces(path/k) for k in ['continuous','prefix','resumed']}
    assert rows['continuous']==rows['prefix']+rows['resumed']
    assert all(rows[k]==traces(prior/k) for k in rows)
    assert len(rows['continuous'])==20
    return dict(report=r,control=control,traces={k:digest(path/k/'trace.jsonl') for k in rows})

with TemporaryDirectory(prefix='verify108-',dir=ROOT/'tmp') as folder:
    work=Path(folder).resolve()
    sources={}
    with ZipFile(BytesIO(b)) as z:
        assert len(z.namelist())==len(set(z.namelist()))==count and sum(i.file_size for i in z.infolist())==size
        for k in z.namelist():
            assert k.startswith(name+'/') and re.fullmatch('[-a-zA-Z0-9_./]+',k) and '..' not in k and '//' not in k
            key=k[len(name)+1:]
            p=work/key
            assert p.resolve().is_relative_to(work) and not p.exists()
            data=z.read(k)
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(data)
            sources[key]=sha(data)
            if key.endswith('.py'):assert digest(ROOT/key)==sources[key]
    actual=oracle() if task=='oracle' else recovery()
    assert all(digest(work/k)==value for k,value in sources.items())
assert not work.exists()
summary=dict(driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),pin=PIN,archive=archive,
             inputs=sources,task=task,results=actual,python=platform.python_version(),numpy=np.__version__,
             torch=torch.__version__,released=True,production_training=False,pretrained_inference=False)
if '--record' in sys.argv:
    with SELF.with_name(SELF.stem+'-'+task+'.json').open('x',encoding='utf8',newline='\n') as out:
        json.dump(summary,out,indent=2,ensure_ascii=False,allow_nan=False)
        out.write('\n')
print('released',task,flush=True)
