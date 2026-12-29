"""Match 1307 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='2a37a34fa3a72e40fd184b294900a2e0ec8a576d'
STEM='research/first-edition-review/part13g-goals-20261230'
TESTS=["tests/calibration-loss.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('inference-experiments/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part13-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert replay['archive']==lab['archive'] and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['manifest']==sha(files['research/first-edition-review/part13-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert len(site['states'])==40 and len(site['links'])==2
    r=lab['toy']
    assert r['rank']==2 and r['damping']==.03 and r['torch']=='2.8.0+cpu'
    assert [c for c,error in r['updates'] if error<1e-12]==[1,2,4]
    assert r['codes']==[[2,3,-5,7],[2,-4,5,-7]] and abs(r['adjusted_loss']-32/49)<1e-12
    fmt=lambda x:f'{x:g}'
    def inputs(data):return '、'.join(map(lambda t:str(tuple(t)),data))
    seen=set()
    for w,px,n,k,out in site['states']:
        assert n==1307
        seen.add((w,px,k))
        if k=='exercise':
            assert out==(px==17)
            continue
        row=lab['cases'][k]
        fit,ev=map(int,k.split('-'))
        assert row['adjusted']==[.2,.4,.3][fit]
        assert out[:2]==[inputs(row['fit']),inputs(row['test'])]
        assert out[2]==f"0.3 → {row['adjusted']} → {fmt(row['paths'][2]['weights'][1])}"
        for data,expected in zip(out[3:6],row['paths'],strict=True):
            a,b=map(lambda x:F(str(x)),expected['weights'])
            errors=[(a-F(2,5))*x+(b-F(3,10))*y for x,y in row['test']]
            assert list(map(float,errors))==expected['errors'] and sum(t*t for t in errors)==F(str(expected['loss']))
            assert data==['，'.join(map(fmt,expected[s])) for s in ['weights','errors']]+[fmt(expected['loss'])]
        change=row['paths'][2]['loss']-row['paths'][0]['loss']
        assert out[-1]==('两种舍入办法的误差平方和相同。' if change==0 else '补偿再舍入后，检验误差平方和'+('变小' if change<0 else '变大')+'了。')
    assert len(seen)==40 and len(lab['cases'])==9


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1307],TESTS,check)
