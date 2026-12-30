from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/17-independent-research/writing-research-reports.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')


import sys,subprocess,os,platform
from tempfile import TemporaryDirectory
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='ca507382ea60004bb74b6782736e2534a5a27a2c'
packages=["docs/public/labs/124-research-reporting/research-reporting-v2.zip","docs/public/labs/claim-edits/claim-edits.zip"]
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
lab='labs/124-research-reporting/'
data=read(ROOT/'docs/.vitepress/theme/data/research-reporting-examples.json')
def demo(*argv):
    assert 'python -B -X utf8 '+' '.join(argv) in page
    return launch(*argv,stdlib=True).stdout
def blocked(*argv):
    proc=subprocess.run([sys.executable,'-B','-S','-X','utf8',*argv],cwd=work,timeout=45,capture_output=True)
    assert proc.returncode==2
    return proc.stderr.decode('utf8').strip()
with TemporaryDirectory(dir=ROOT/'tmp',prefix='report164-') as temp:
    work=Path(temp).resolve()
    hashes=extract(0,work,37)
    listing=read(work/'MANIFEST.json')['files']
    assert {x['path']:x['sha256'] for x in listing}=={k:v for k,v in hashes.items() if k!='MANIFEST.json'}
    argv=[lab+'reporting_v1.py','--out','labs/runs/my-report-check']
    brief=json.loads(demo(*argv))
    result=work/argv[-1]/'report.json'
    original=digest(result)
    report=read(result)
    assert report==read(work/lab/'results/mechanical-v1/report.json')
    assert 'output exists' in blocked(*argv) and digest(result)==original
    assert not report['model_calls'] and report['source_files_verified']==9 and brief['numeric_matched']==10
    assert report['facts']==data['facts']
    files={x['id']:work/lab/x['path'] for x in read(work/lab/'source-lock-v1.json')['files']}
    locations=0
    for item in report['facts'].values():
        for ref in item['references']:
            raw=read(files[ref['source']])
            for t in ref['pointer'][1:].split('/'):
                raw=raw[int(t)] if isinstance(raw,list) else raw[t.replace('~1','/').replace('~0','~')]
            assert type(ref['value']) is type(raw) and ref['value']==raw
            locations+=1
    base=report['claims']
    assert len(base)==13 and all(r['semantic_status']=='not_evaluated' for r in base)
    assert Counter(r['numeric_status'] for r in base)==dict(matched=10,mismatch=2,not_checked=1)
    for old,fresh in zip(data['claims'],base,strict=True):assert {k:old[k] for k in fresh}==fresh
    questions=list(map(json.loads,(work/lab/'evidence-v1/questions.jsonl').read_bytes().splitlines()))
    assert questions==data['questions'] and len(questions)==48
    views=[]
    for row in data['metrics']:
        split,policy=row['split'],row['policy']
        entries=[q for q in questions if q['policy']==policy and split in ('all',q['split'])]
        counts=[]
        for q in entries:
            assert q['answer_correctness'] is None and q['answerable']==bool(q['required_ids'])
            need,given=set(q['required_ids']),set(q['retained_ids'])
            if need:counts.append((len(need&given),len(need)))
        n=len(counts)
        hit,den=map(sum,zip(*counts))
        full=sum(x==y for x,y in counts)
        macro=sum(F(x,y) for x,y in counts)/n
        assert (full,n,hit,den)==tuple(row[k] for k in ('all_required_count','answerable','covered_paragraphs','required_paragraphs'))
        assert abs(float(macro)-row['coverage_macro'])<1e-12
        views.append([split,policy,len(entries),full,n,hit,den,str(macro),float(macro)])
    assert len(views)==6
    assert all(digest(work/k)==v for k,v in hashes.items())
assert not work.exists()
with TemporaryDirectory(dir=ROOT/'tmp',prefix='edits164-') as temp:
    work=Path(temp).resolve()
    files=extract(1,work,27,True)
    demo(lab+'compare_claims.py','--out','my-edits')
    cases=read(work/'my-edits/comparison.json')
    assert cases==read(ROOT/'docs/.vitepress/theme/data/claim-edits.json') and len(cases)==13
    demo(lab+'check_claims.py','--cases','my-edits/fix_both/input.json','--out','my-check')
    fixed=read(work/'my-check/report.json')
    assert fixed==read(work/'my-edits/fix_both/result/report.json')
    assert sum(r['numeric_status']=='matched' for r in fixed['claims'])==11
    assert all(r['semantic_status']=='not_evaluated' for r in fixed['claims'])
    assert all(digest(work/k)==v for k,v in files.items())
assert not work.exists()
scores=dict(base=base,views=views)
extras=dict(pin=pin,archives=archives,assets={},scores=scores,sources=9,pointers=locations,baseline=original,refused_overwrite=True,model_calls=0,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
