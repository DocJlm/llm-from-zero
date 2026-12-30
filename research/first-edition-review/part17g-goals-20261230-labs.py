from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/17-independent-research/small-language-model-project.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')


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

lab='labs/121-small-lm-project/'
a,b=[HERE/(p+'-20261230.json') for p in ('part17-small-model','part17-pair-replay')]
single,pair=read(a),read(b)
for f,r in [(a,single),(b,pair)]:
    assert r['pin']==pin and r['released'] and r['driver']==digest(f.with_suffix('.py'))
cases=read(ROOT/'docs/.vitepress/theme/data/small-lm-project-examples.json')
trace=read(ROOT/'docs/.vitepress/theme/data/cpu-pair.json')
for v in cases['sources']:
    key=v['path']
    raw=(ROOT/key).read_bytes() if (ROOT/key).is_file() else git(pin,key)
    assert len(raw)==v['bytes'] and sha(raw)==v['sha256']
assert [v['arms_identical'] for v in cases['materials']]==[False,True]
assert not read(ROOT/'research/small-lm-project-public-intake-v1/study-material.json')['effect_comparison_enabled']
with TemporaryDirectory(dir=ROOT/'tmp',prefix='smalls161-') as folder:
    work=Path(folder).resolve()
    hashes=extract(0,work,239)
    assert archives[0]==single['archive']
    index=lab+'data/author-v1/records.jsonl'
    dest=lab+'results/my-data'
    args=[lab+'prepare_v1.py','--index',index,'--output',dest]
    assert ' '.join(args) in page
    launch(*args,stdlib=True)
    args=[lab+'verify_prepared_v1.py','--index',index,'--prepared',dest,'--output',lab+'results/my-data-audit.json']
    assert ' '.join(args) in page
    subprocess.run([sys.executable,'-I','-B','-X','utf8',*args],cwd=work,check=True,capture_output=True,timeout=100)
    r=read(work/args[-1])
    assert r['passed'] and r['manifest_sha256']==single['manifest'] and r['raw_records']==30
    assert [r['statistics'][k]['documents'] for k in ('train-retain','train-dedup','validation','test')]==[22,16,4,4]
    for v in cases['samples']:
        key=lab+'results/generation-v1/'+v['condition']+'/'+v['id']
        predicted,=[item for item in single['outputs'] if item['id']==v['id'] and item['mode']==v['condition']]
        assert hashes[key+'.bin']==v['raw_sha256']==predicted['sha256']
        original=read(work/(key+'.json'))['trace']
        assert len(original[0]['first_step_unrestricted_logits'])==259
        projected=[{k:value for k,value in item.items() if k!='first_step_unrestricted_logits'} for item in original]
        assert projected==v['trace'] and len(v['trace'])==predicted['trace']==32
    assert all(digest(work/k)==v for k,v in hashes.items())
assert not work.exists()
with get(1) as z:
    names=z.namelist()
    assert len(set(names))==len(names)==41
    for key in names:assert sha(z.read(key))==pair['inputs'][key.split('/',1)[1]]
    assert json.loads(z.read('cpu-pair/'+lab+'trace.json'))==trace
    data=git(pin,packages[1])
    archives.append(dict(path=packages[1],entries=len(names),bytes=len(data),sha256=sha(data)))
    assert sha(data)==pair['archive'] and pair['files_equal']==[True,False]
    assert trace['records'][0]['samples'][0]['restored'][0]==[2258,2668]
    assert trace['records'][0]['samples'][0]['reset'][0]==[2013,1981]
    assert pair['next_starts']==[r['restored'][0] for r in trace['records'][1]['samples']]
    assert 'python -E -B -X utf8 '+lab+'run_cpu_pair.py --output my-pair' in page
scores=trace
extras=dict(pin=pin,archives=archives,assets={},scores=scores,single=digest(a),pair=digest(b),released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
