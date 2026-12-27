"""Verify two reading exercises, including the exact gain boundary, without audio."""
from fractions import Fraction as F
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
BEFORE='f4f7095b4fc80b826b3b4385d6bd3db4b9257e96'
UTIL='docs/.vitepress/theme/utils/seed-audio.mjs'
ZIP='docs/public/labs/seed-audio/seed-audio-v1.zip'
FIXED={
    'docs/zh-cn/papers/clasi.md':'c8f31ea7929bff1d932c7ff533eb6ad06c5e3cbe8e1c063b8b6770cf57f69a1a',
    'docs/zh-cn/papers/seed-liveinterpret.md':'e999458bd12322e512f60834e231573b7a0fb1d59edb76a53f9fbecfee7e569e',
    ZIP:'54468c341da9ecaf4c29d1ffbd3c9877bae594c7159dd596bd0fd677d7520ed1'
}


def original(path):
    return subprocess.check_output(['git','--no-replace-objects','show',BEFORE+':'+path],cwd=ROOT)


def archive():
    for path,expected in FIXED.items():
        body=(ROOT/path).read_bytes() if (ROOT/path).is_file() else original(path)
        assert sha256(body).hexdigest()==expected
    with TemporaryDirectory() as name:
        root=Path(name)
        with ZipFile(BytesIO(body)) as z:
            assert len(z.infolist())==16 and not z.testzip()
            z.extractall(root)
        def run(*args):
            return subprocess.check_output([sys.executable,'-B','-S','-X','utf8',*args],cwd=root)
        run('run.py','--out','outputs/my-run')
        fresh=json.loads(run('verify_saved.py','outputs/my-run'))
        reference=json.loads(run('verify_saved.py','reference-run'))
        assert fresh==reference and fresh['passed'] and fresh['groups']==14
        matches={k:(root/'reference-run'/k).read_bytes()==(root/'outputs/my-run'/k).read_bytes()
                 for k in ('summary.json','mechanisms.json')}
        assert matches['summary.json']
    assert not root.exists()
    return dict(comparison=fresh,byteMatch=matches)


def examine(module):
    script=module+b"""
const gains=[],commits=[]
for(let a=0;a<=12;a++)for(let b=0;b<=20;b++)gains.push([a,b,adaptiveKL(a/2,b/10)])
for(const policy of ['stable','late-tail','omit'])for(let t=0;t<=18;t++)
  commits.push([policy,t,interpretationTrace(t,policy)])
console.log(JSON.stringify([gains,commits]))
"""
    gains,commits=json.loads(subprocess.check_output(['node','--input-type=module'],input=script,cwd=ROOT))
    assert len(gains)==273 and len(commits)==57
    mismatches=[]
    for a,b,row in gains:
        error=max(F(-1,5),min(F(1,5),F(b,10)-1))
        factor=1+F(a,2)*error
        assert abs(float(factor)-row['factor'])<1e-14
        if (factor>0)!=row['positive']:
            mismatches.append([a/2,b/10,str(factor),row['factor']])
    for policy,now,item in commits:
        arrivals={'stable':[3,6,10],'late-tail':[3,10,14],'omit':[3,None,10]}[policy]
        ends=[2,5,9]
        lags=[t-e for t,e in zip(arrivals,ends) if t is not None and t<=now]
        assert [r['completeInput'] for r in item['rows']]==[end<now for end in ends]
        assert item['firstStable']==(3 if now>=3 else None)
        assert [item['coverage'],item['denominator']]==[len(lags),3]
        assert item['coveredMeanLag']==(sum(lags)/len(lags) if lags else None)
        assert item['fullMeanLag']==(sum(lags)/3 if len(lags)==3 else None)
    return dict(module=sha256(module).hexdigest(),gains=len(gains),times=len(commits),signErrors=mismatches)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    old=examine(original(UTIL))
    new=examine((ROOT/UTIL).read_bytes())
    print(old,new,flush=True)
    replay=archive()
    print(replay)
    assert old['signErrors']==[[5,.8,'0',2**-52]] and not new['signErrors']
    result=dict(script=sha256(SELF.read_bytes()).hexdigest(),python=sys.version.split()[0],
                node=subprocess.check_output(['node','-v']).decode().strip(),before=old,after=new,
                source=BEFORE,inputs=FIXED,experiment=replay)
    out=SELF.with_suffix('.json')
    if not out.exists():out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    assert json.loads(out.read_bytes())==result
