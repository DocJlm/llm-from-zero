from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/17-independent-research/capability-improvement-project.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')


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
    proc=subprocess.run(cmd,cwd=work,timeout=330,env=env,capture_output=True)
    if proc.returncode:raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[-1150:])
    return proc

from collections import Counter
from itertools import product
r=HERE/'part17-answer-replay-20261230.json'
e=read(r)
assert e['driver']==digest(r.with_suffix('.py')) and e['released'] and e['selected_independent_steps']==42
assert e['attempts']==1120 and e['steps']==50565 and not e['updates'] and not e['public_weights']
assert len(e['records'])==35
source=read(ROOT/'docs/.vitepress/theme/data/capability-project-examples.json')
lab='labs/122-capability-project/'
main=Path(packages[0]).name
with TemporaryDirectory(dir=ROOT/'tmp',prefix='pairs162-') as temp:
    work=Path(temp).resolve()
    hashes=extract(1,work,6,True)
    previous=read(work/'research/first-edition-review/part17-lab122-pairs.json')['cases']
    (work/main).write_bytes(git(pin,packages[0]))
    with get(0) as z:
        raw=git(pin,packages[0])
        archives.insert(0,dict(path=packages[0],bytes=len(raw),entries=len(z.namelist()),sha256=sha(raw)))
        assert archives[0]==e['archive']
        root=lab+'results/generation-stage-v1/scored/'
        report=json.loads(z.read(root+'report.json'))
        assert all(sha(z.read(root+t['name']))==t['previous'] for t in e['records'])
        scores=[]
        order='not_ended encoding_error format_error unnecessary_refusal unsupported_answer wrong_value correct'.split()
        for model,split in product(source['model_order'],['validation','confirmation']):
            nll=[]
            for task,n in [('new',40),('old',16)]:
                role='cpu-'+task+'-'+split
                res=report['results'][model][role]
                before=source['models'][model][role]
                assert res['generation']==before['generation'] and res['teacher_forced']['content_mean_nll']==before['teacher_forced']['content_mean_nll']
                nll.append(res['teacher_forced']['content_mean_nll'])
                counts=res['generation']['counts']
                assert sum(counts.values())==n and not counts['correct']
                if task=='new':out=[counts[k] for k in order]
            scores.append([model,split,nll,out])
    cases=[]
    assert len(previous)==36
    for row in previous:
        spec=[row[k] for k in ('model','split','task')]
        cli=[lab+'pair_answers.py',main]
        if spec!=['lora-17081','train','copy']:cli+=['--model',spec[0],'--split',spec[1],'--task',spec[2]]
        else:assert 'python -B -X utf8 '+' '.join(cli) in page
        fresh=json.loads(launch(*cli,stdlib=True).stdout)
        assert fresh==row
        data={key:fresh[key] for key in ['question','at_least_one','both']}
        for mode,cell in data.items():
            ids=[i for name in ('kept','lost','gained','neither') for i in cell[name]]
            assert len(set(ids))==len(ids)==cell['n']
            assert cell['retention']==(len(cell['kept'])/cell['before'] if cell['before'] else None)
        cases.append(dict(spec=spec,units=data))
    assert len(set(tuple(t['spec']) for t in cases))==36 and sum(t['units']['question']['n'] for t in cases)==480
    assert digest(work/main)==archives[0]['sha256'] and all(digest(work/k)==v for k,v in hashes.items())
assert not work.exists()
assert (2*24576+2*16384+3*32768)*28==5046272 and 28*7==196
assert 12*596049920*18==128746782720 and F(40+64,20+16)==F(26,9)
assert 120*(10+4)==1680 and 3*(7976+800)==26328
extras=dict(pin=pin,archives=archives,assets={},scores=scores,replay=digest(r),released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
