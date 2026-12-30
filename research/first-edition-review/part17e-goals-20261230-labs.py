from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/17-independent-research/learning-from-failed-experiments.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')


import sys,subprocess,os,platform
from tempfile import TemporaryDirectory
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='c5bc6248607d457f881adefd4a9e6317c7dfe712'
packages=["docs/public/labs/119-failure-evidence/failure-evidence-v1.zip","docs/public/labs/failure-intervals/failure-intervals.zip"]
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

from statistics import NormalDist
import math
lab='labs/119-failure-evidence/'
cases=read(ROOT/'docs/.vitepress/theme/data/failure-evidence-examples.json')
views=read(ROOT/'docs/.vitepress/theme/data/failure-intervals-v2.json')
sources={}
for case in cases['archive']['cases']:
    for item in case['evidence']:
        key=item['path']
        data=git(pin,key)
        assert len(data)==item['bytes'] and sha(data)==item['sha256']
        sources[key]=sha(data)
assert len(sources)==6
results=[]
for i in [0,1]:
    with TemporaryDirectory(dir=ROOT/'tmp',prefix='failure159-') as folder:
        work=Path(folder).resolve()
        hashes=extract(i,work,[11,9][i],bool(i))
        assert read(work/lab/'archived-cases-v1.json')==cases['archive']
        if i==0:
            test=launch(lab+'test_interpret_v1.py',stdlib=True)
            assert b'Ran 8 tests' in test.stderr and b'OK' in test.stderr
            launch(lab+'interpret_v1.py','--input',lab+'normal-scenarios-v1.json','--output','old',stdlib=True)
            assert read(work/'old/report.json')['cases']==cases['report']['cases']
        else:
            assert hashes[lab+'interpret_v1.py']==views['core_sha256'] and hashes[lab+'interpret_v2.py']==views['entry_sha256']
            for group in views['views']:
                alpha=group['alpha']
                values=[]
                for j,name in enumerate(['normal-scenarios-v1','boundary-scenarios-v2']):
                    source=lab+name+'.json'
                    dest=lab+'results/'+['my-interpretation-v2','my-boundary-v2'][j]
                    if alpha!=.05:
                        copy=read(work/source)
                        copy['alpha']=alpha
                        source=f'changed-{alpha}-{j}.json'
                        (work/source).write_text(json.dumps(copy),'utf8')
                        dest+=f'-{alpha}'
                    args=[lab+'interpret_v2.py','--input',source,'--output',dest]
                    if alpha==.05:assert ' '.join(args) in page
                    summary=json.loads(launch(*args,stdlib=True).stdout)
                    assert summary==read(work/dest/'summary.json')
                    report=read(work/dest/'report.json')
                    assert not any(report[k] for k in ('observations_collected','model_executed','archived_experiments_rerun'))
                    assert summary['report_sha256']==digest(work/dest/'report.json')
                    for v in summary['cases']:
                        assert v['zero_difference']['interval_level']==1-alpha and v['equivalence']['interval_level']==1-2*alpha
                    values.extend(report['cases'])
                assert values==group['cases'] and len(values)==11
                for row in values:
                    for key,level in [('zero_test',1-alpha),('equivalence_test',1-2*alpha)]:
                        test=row[key]
                        radius=NormalDist().inv_cdf((1+level)/2)*row['known_se']
                        assert all(abs(v-(row['estimate']+sign*radius))<1e-13 for sign,v in zip([-1,1],test['interval'],strict=True))
                    lo,hi=row['equivalence_test']['interval']
                    a,b=row['bounds']
                    flag=row['equivalence_test']['reject_union_null']
                    if flag is not None:assert flag==(a<lo<hi<b)
                    results.append([alpha,row['id'],row['zero_test']['reject'],flag])
            inside,outside=views['views'][0]['cases'][5:7]
            a,b=[row['equivalence_test']['interval'][1] for row in [inside,outside]]
            assert a<.2<b and f'{a:.4f}'==f'{b:.4f}'=='0.2000'
        assert all(digest(work/k)==v for k,v in hashes.items())
    assert not work.exists()
assert len(results)==33
scores=views
extras=dict(pin=pin,archives=archives,assets={},scores=scores,checks=8,history=sources,results=results,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
