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
packages=["docs/public/labs/122-capability-project/capability-project-v2.zip","docs/public/labs/answer-pairs/answer-pairs.zip"]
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
    proc=subprocess.run(cmd,cwd=work,timeout=960 if args[0].endswith('/cpu_generate_v1.py') else 330,env=env,capture_output=True)
    if proc.returncode:raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[-1150:])
    return proc

import torch
lab='labs/122-capability-project/'
results=lab+'results/'
assert str(torch.__version__)=='2.9.1+cpu'
with TemporaryDirectory(dir=ROOT/'tmp',prefix='answer162-') as folder:
    work=Path(folder).resolve()
    hashes=extract(0,work,538)
    def command(name,*args):
        proc=launch(lab+name+'.py',*args)
        print(name,'completed',flush=True)
        return proc.stdout
    command('prepare_v1','--output',results+'my-data')
    command('audit_data_v1','--prepared',results+'my-data','--output',results+'my-audit')
    brief=json.loads(command('reader_check_v1','--output',results+'my-reader-check'))
    assert brief['generated_attempts']==16 and brief['optimizer_updates']==0
    runs=results+'cpu-stage-v1'
    command('cpu_generate_v1','--runs',runs,'--output','scored')
    command('audit_cpu_generation_v1','--scored','scored','--output','rescored.json')
    folder=work/'scored'
    audit=read(work/'rescored.json')
    current=read(folder/'report.json')
    archived=work/results/'generation-stage-v1/scored'
    previous=read(archived/'report.json')
    assert current['passed'] and audit['passed']
    assert current['attempts']==audit['attempts_independently_rescored']==1120
    assert current['greedy_generated_steps']==audit['steps_structurally_reconstructed']==50565
    assert current['optimizer_updates']==0 and not current['public_model_execution']
    for k in ['greedy_forward_batches','teacher_forced_examples','old_task_retention','greedy_generated_steps','attempts']:
        assert previous[k]==current[k],k
    records=[]
    for p in sorted(folder.glob('*/*.jsonl')):
        rel=p.relative_to(folder)
        fresh=list(map(json.loads,p.read_bytes().splitlines()))
        old=list(map(json.loads,(archived/rel).read_bytes().splitlines()))
        assert fresh==old,rel
        records.append(dict(name=rel.as_posix(),rows=len(fresh),steps=sum(t['generated_steps'] for t in fresh),
                            current=digest(p),previous=digest(archived/rel)))
    assert len(records)==35 and sum(row['rows'] for row in records)==1120
    assert all(digest(work/k)==v for k,v in hashes.items())
assert not work.exists()
receipt=dict(pin=pin,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),archive=archives[0],torch=str(torch.__version__),
             python=platform.python_version(),attempts=current['attempts'],steps=current['greedy_generated_steps'],
             batches=current['greedy_forward_batches'],sample_check=16,updates=0,public_weights=False,records=records,
             selected_independent_steps=len(audit['selected_steps_with_independent_decoder']),
             max_log_probability_error=audit['max_log_probability_error'],released=True)
if '--record' in sys.argv:
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(receipt,f,ensure_ascii=False,indent=2)
        f.write('\n')
print('released',len(records),receipt['selected_independent_steps'])
