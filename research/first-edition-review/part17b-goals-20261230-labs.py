from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/17-independent-research/reading-research-evidence.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

import sys,subprocess
from tempfile import TemporaryDirectory
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='e6dce60cbf23accae5934564488274f5975f4516'
packages=['docs/public/labs/116-evidence-reading/evidence-reading-v1.zip']
def get(i):
 p=packages[i]
 b=git(pin,p)
 assert sha(b)+'  '+p[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
 return ZipFile(BytesIO(b))

lab='labs/116-evidence-reading/'
raw=git(pin,packages[0])
archives=[dict(path=packages[0],entries=11,bytes=len(raw),sha256=sha(raw))]
cases=read(ROOT/'docs/.vitepress/theme/data/research-evidence-examples.json')
with TemporaryDirectory(dir=ROOT/'tmp',prefix='reading156-') as dirname:
    work=Path(dirname).resolve()
    hashes={}
    with get(0) as z:
        keys=z.namelist()
        assert len(keys)==len(set(keys))==11
        for k in keys:
            assert '..' not in k and '//' not in k and re.fullmatch('[-a-zA-Z0-9_./]+',k)
            dest=work/k
            assert dest.resolve().is_relative_to(work) and not dest.exists()
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(z.read(k))
            hashes[k]=digest(dest)
            if k.startswith(lab):assert hashes[k]==digest(ROOT/k)
    def execute(*args):
        return subprocess.run([sys.executable,'-B','-S','-X','utf8',*args],cwd=work,timeout=60,capture_output=True,check=True)
    run=execute(lab+'test_arithmetic_v1.py')
    assert b'Ran 6 tests' in run.stderr and b'OK' in run.stderr
    args=[lab+'check_arithmetic_v1.py','--input',lab+'numeric-inputs-v1.json','--output',lab+'results/my-arithmetic']
    assert 'python -X utf8 '+' '.join(args) in page
    r=json.loads(execute(*args).stdout)
    assert r==read(work/args[-1]/'report.json')==read(ROOT/lab/'results/reference-v1/arithmetic/report.json')
    assert cases['input']==read(work/args[-1]/'input.json')==read(work/args[2])
    assert r['table5_second_minus_first_percentage_points']==dict(WikiSQL='0',MultiNLI='2/5')
    assert not r['upstream_model_execution']
    q=read(work/lab/'reading-task-v1.json')
    j=read(work/lab/'reference-judgments-v1.json')['judgments']
    ids=['C'+str(i) for i in range(1,8)]
    assert [a['id'] for a in q['claims']]==[a['claim_id'] for a in j]==ids
    assert all(row['reason'] and row['revised_claim'] and row['unknown'] for row in j)
    assert all(h['id'] in {v['id'] for v in q['sources']} and h['location'] for a in q['claims'] for h in a['source_hints'])
    assert all(digest(work/k)==v for k,v in hashes.items())
assert not work.exists()
a,b=map(F,[cases['input']['throughput'][k] for k in ['baseline','method']])
assert [10*a,10*b,140075/a,140075/b]==[325,431,4310,3250] and '140,075' in page
assert F(r['rates']['throughput_relative_increase'])==F(106,325)
assert F(r['rates']['fixed_work_time_relative_reduction'])==F(1060,4310)
expected=[]
for n in (1,2):
    for relation,scalar in [('same',F(1)),('orthogonal',F(0)),('tilted',F(3,5))]:
        distance=n*(1-scalar**2)
        expected.append([n,relation,str(scalar**2),str((1-distance)/n),str(F(n-1,n))])
scores=dict(rows=expected,rates=r['rates'])
extras=dict(pin=pin,archives=archives,assets={},scores=scores,checks=6,claims=ids,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
