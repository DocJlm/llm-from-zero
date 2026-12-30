"""Rebuild requests from the teaching ZIPs, then select among ten archived validations."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,subprocess,json,re,platform,os
import torch
from part11_proof import ROOT,HERE,sha,digest,read,git
from io import BytesIO
from zipfile import ZipFile
pin='3163a964e2ebd947a002d45189e0c7f6ebca8cef'
packages=['docs/public/labs/'+n+'/'+n+'.zip' for n in ['unified-results','multimodal-plan-inputs','checkpoint-selection']]
def get(i):
 p=packages[i]
 b=git(pin,p)
 assert sha(b)+'  '+p[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
 return ZipFile(BytesIO(b))

SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')
lab='labs/113-unified-multimodal/'
results=lab+'results/'
def run(file,*args):
    env=dict(os.environ,PYTHONNOUSERSITE='1')
    env.pop('PYTHONPATH',None)
    proc=subprocess.run([sys.executable,'-B','-X','utf8',lab+file+'.py',*args],cwd=work,env=env,capture_output=True,timeout=300)
    if proc.returncode:raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[-938:])
    print(file,*args[:1],flush=True)
    return json.loads(proc.stdout)
archives=[]
for i in [1,2]:
    with TemporaryDirectory(dir=ROOT/'tmp',prefix='select153-') as name:
        work=Path(name).resolve()
        with get(i) as z:
            keys=z.namelist()
            assert len(keys)==len(set(keys))==[0,37,2950][i]
            hashes={}
            for k in keys:
                assert k.startswith(Path(packages[i]).stem+'/') and '..' not in k and '//' not in k and re.fullmatch('[-a-zA-Z0-9_./]+',k)
                rel=k.split('/',1)[1]
                p=work/rel
                assert p.resolve().is_relative_to(work) and not p.exists()
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(z.read(k))
                hashes[rel]=digest(p)
                if k.endswith('.py'):assert hashes[rel]==digest(ROOT/rel)
            raw=git(pin,packages[i])
            archives.append(dict(path=packages[i],bytes=len(raw),entries=len(hashes),sha256=sha(raw)))
        if i==1:
            checks=run('probe_data_eval_v1','--data',results+'data-v1','--output',results+'my-data-check')
            assert checks['passed']
            b=run('b_job_plan_v1','--output',results+'my-b-plan')
            assert not b['execution_started']
            c=run('c_plan_eval_v1','plan','--output',results+'my-c-plan')
            schedule=run('check_selection_schedule')
            print(list(checks)[:9],b,list(c)[:10],list(schedule)[:8],flush=True)
        else:
            manifest=run('data_eval_v1','build','--output',results+'my-data')
            assert manifest['request_splits']==dict(train=2688,validation=672,test=672)
            for k in ['requests.jsonl','scenes.jsonl']:
                assert digest(work/results/'my-data'/k)==hashes[results+'data-v1/'+k]
            curve=run('read_selection_curve','--json')
            assert len(curve['validation_rows'])==10
            paths=[]
            for step in range(200,2001,200):
                path=f'observed/val-{step:04d}'
                paths.append(path)
                dest=results+('my-evaluation' if step==200 else f'check-{step:04d}')
                summary=run('data_eval_v1','evaluate','--data',results+'my-data','--predictions',path+'/predictions.jsonl',
                            '--split','validation','--output',dest)
                report=read(work/dest/'report.json')
                saved=read(work/path/'metrics.json')
                assert summary['requests']==summary['predictions_received']==672
                for key in ['tasks','rows','generation_conditions']:assert saved[key]==report[key],(step,key)
            choice=run('b_select_complete_v2','--runs',*paths,'--output','chosen')
            chosen=read(work/'chosen/selection.json')
            assert choice['status']=='selected_from_complete_validation'
            assert chosen['validation_checkpoints']==list(range(200,2001,200))
            assert chosen['chosen']['step']==curve['chosen_step']
            print('selected',curve['chosen_step'],curve['profile'],flush=True)
        assert all(digest(work/k)==v for k,v in hashes.items())
    assert not work.exists()
def summary_id(value):
    return sha(json.dumps(value,sort_keys=True,allow_nan=False).encode())
record=dict(pin=pin,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),archives=archives,
            python=platform.python_version(),torch=str(torch.__version__),request_splits=manifest['request_splits'],
            curve=curve,selection=chosen['chosen']['step'],held_out_requests=672,validation_records=6720,
            b_plan=b,c_plan=summary_id(c),probe_passed=checks['passed'],schedule=summary_id(schedule),training_updates=0,released=True)
if '--record' in sys.argv:
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(record,f,indent=2,allow_nan=False)
        f.write('\n')
print('released')
