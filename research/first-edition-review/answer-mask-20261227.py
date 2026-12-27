"""Check the area exercise using the distributed two-score code and separate per-position losses."""
from hashlib import sha256
from io import BytesIO
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PIN='ad67eb2fbf4556eb50a940974fdcfd0a66fa8e3a'
LESSON='docs/zh-cn/labs/constitutional-feedback.md'
ARCHIVE='docs/public/labs/model-family-experiments/model-family-experiments.zip'
LAB='labs/22-constitutional-feedback'
CODE=LAB+'/constitutional_feedback.py'


def sha(raw):
    return sha256(raw).hexdigest()


def read_git(path):
    return subprocess.check_output(['git','show',PIN+':'+path],cwd=ROOT)


def independent(numbers,mask,a,b,denominator):
    # Evaluate each selected prediction separately, without collapsing its targets.
    assert len(numbers)==len(mask) and denominator>0
    def loss(x,y):
        norm=math.log(math.exp(x)+math.exp(y))
        return sum(norm-(x if n==12 else y) for n,keep in zip(numbers,mask) if keep)/denominator
    eps=1e-5
    da=(loss(a+eps,b)-loss(a-eps,b))/(2*eps)
    db=(loss(a,b+eps)-loss(a,b-eps))/(2*eps)
    return loss(a,b),da,db


def run(script,expected):
    blob=read_git(ARCHIVE)
    prefix=Path(ARCHIVE).stem+'/'
    source=read_git(CODE)
    with ZipFile(BytesIO(blob)) as z:
        assert z.testzip() is None and z.read(prefix+CODE)==source==(ROOT/CODE).read_bytes()
    env={k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME')}
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONIOENCODING='utf-8')
    results={}
    with TemporaryDirectory(prefix='mask-') as where:
        folder=Path(where)
        (folder/'constitutional_feedback.py').write_bytes(source)
        (folder/'count_answers.py').write_bytes(script)
        for spec in ('-3.12-32','-3.13'):
            def call(args):
                return subprocess.check_output(['py',spec,'-B','-X','utf8',*args],
                           env=env,cwd=folder,timeout=40).decode().splitlines()
            version,=call(['-c','import platform; print(platform.python_version())'])
            output=call(['count_answers.py'])
            assert output==expected,output
            results[version]=output
        # Only import the local teaching module whose bytes matched the release.
        sys.path.insert(0,where)
        import constitutional_feedback as lab
        sys.path.pop(0)
        assert Path(lab.__file__).resolve().parent==folder
        cases=[]
        for mask in ((1,1,1),(1,0,1),(0,1,1),(0,0,1)):
            for a,b in ((0.,0.),(math.log(4),0.),(0.,math.log(4))):
                q=1/sum(mask)
                step=lab.one_update(a,b,q,.3)
                for div in sorted({sum(mask),3}):
                    loss,da,db=independent((24,24,12),mask,a,b,div)
                    factor=sum(mask)/div
                    assert abs(loss-step['before']['loss']*factor)<1e-10
                    assert abs(da-step['gradients']['score_a']*factor)<1e-9
                    assert abs(db-step['gradients']['score_b']*factor)<1e-9
                    gap=(a-.3*da)-(b-.3*db)
                    p=1/(1+math.exp(-gap))
                    if div==sum(mask):
                        assert abs(p-step['after']['probability_a'])<1e-9
                    cases.append(dict(mask=list(mask),initial=step['before']['probability_a'],divisor=div,
                           gradient=round(da,9),gap=round(gap,9),probability=round(p,9)))
        assert len(cases)==21
        neutral=[r for r in cases if r['initial']==.5]
        assert [r['gap'] for r in neutral]==[-.1,0.,0.,0.,0.,.3,.1]
        assert [f"{neutral[i]['probability']:.6f}" for i in (0,1,5)]==[line.split()[-1] for line in expected]
    assert not folder.exists()
    return dict(input=PIN,driver=sha(SELF.read_bytes()),archive=sha(blob),path=ARCHIVE,member=prefix+CODE,
                code=sha(source),example=sha(script),cases=cases,observed=results,temporaryRemoved=True,modelCalls=0)


def check(text):
    section=text.split('{#who-said-24}',1)[1].split('\n## ',1)[0]
    script=section.split('```python\n')[1].split('```')[0].encode()
    expected=section.split('```text\n')[1].split('```')[0].splitlines()
    return run(script,expected)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    proof=check((ROOT/LESSON).read_text('utf8'))
    dest=SELF.with_suffix('.json')
    if not dest.exists():
        dest.write_bytes((json.dumps(proof,indent=2,ensure_ascii=False)+'\n').encode())
    assert json.loads(dest.read_bytes())==proof
    print(proof['observed'],len(proof['cases']))
