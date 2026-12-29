"""Match 1303 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='11e35dbae40a44d01ee889401d01e1e4baa14a60'
STEM='research/first-edition-review/part13c-goals-20261230'
TESTS=["tests/cache-positions.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('inference-experiments/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part13-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert replay['archive']==lab['archive'] and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['manifest']==sha(files['research/first-edition-review/part13-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['helper43']==sha(files['research/first-edition-review/part13_attention.py'])
    assert lab['blocks']==[[0,3,3,[1,2,3]],[3,2,5,[4,5]],[5,1,6,[6]],[6,1,7,[7]]]
    report=json.loads(z.read('inference-experiments/labs/43-attention-positions/runs/2026-09-20-cpu-v1/report.json'))
    assert report['cache']['positions']==list(range(7)) and report['config']['chunks']==[3,2,1,1]
    assert report['comparisons']['chunked_error']==2**-52
    root='research/first-edition-review/part13-cache-layers-20261230'
    layer=json.loads(files[root+'.json'])
    assert layer['driver']==sha(files[root+'.py']) and layer['released']
    assert layer['loader']==sha(files['research/first-edition-review/part13-generation-cpu-20261230.py'])
    assert lab['layer']==sha(files[root+'.json']) and layer['sources']==lab['sources']
    assert layer['mismatch']==dict(error='RuntimeError',keyWritten=True,valuesZero=True,shape=[2,2,12,4])
    assert layer['zero_key_length']==2
    assert layer['cache_utils'] in files['research/reading/inference-kv-cache-source-manifest.json'].decode()
    name='research/reading/smollm-switches-20261227'
    original=json.loads(files[name+'-trial.json'])
    assert original['loader']==sha(files[name+'-inputs.py']) and original['experiment']['check']==sha(files[name+'-trial.py'])
    phases=original['experiment']['model']['phases']
    assert lab['smol']==[p['maxAbs'] for p in phases] and max(lab['smol'])<1e-6
    assert [p['cache']['bytes'] for p in phases]==[1024,1280,1536,1792]
    assert [s.split(': ')[-1] for s in lab['lines'][3:7]]==['196','float64','1568','392']
    assert len(site['links'])==2 and len(site['states'])==116
    seen=set()
    for w,px,n,k,got in site['states']:
        assert n==1303
        seen.add((w,px,k))
        if k=='exercise':
            assert got==(px==17)
            continue
        plan,window,x=k.split(':')
        q=int(x)
        steps=layer['runs'][plan.replace('+','')]
        actual,=[row for row in steps if row['start']<=q<row['end']]
        start,end=actual['start'],actual['end']
        shrink=int(window)==1
        r=lab['cases'][k]
        assert r['start']==start and r['end']==end and actual['equal_width_static']==3072
        assert r['visible']==list(range(max(q-3,0) if shrink else 0,q+1))
        assert r['returned']==(actual['returned'] if shrink else list(range(end)))
        assert r['kept']==(actual['retained'] if shrink else list(range(end)))
        assert r['retained']==224*len(r['kept']) and r['held']==224*len(r['returned'])
        assert got[0]==[plan,'窗口 4' if shrink else '全历史',x]
        assert got[1]==[[i,'未写' if i>=end else '未来' if i>q else '窗外' if shrink and q-i>=4 else '可见']
                        for i in range(12)]
        assert got[2]==[str(start) if start+1==end else f'{start} 到 {end-1}',
                        *['、'.join(map(str,r[field])) for field in ['returned','visible','kept']],
                        str(end),f"{r['retained']} B",f"{r['held']} B"]
    assert len(lab['cases'])==28
    assert seen=={(w,px,k) for w in (320,1280) for px in (17,22) for k in [*lab['cases'],'exercise']}


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1303],TESTS,check)
