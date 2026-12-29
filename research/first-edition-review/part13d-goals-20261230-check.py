"""Match 1304 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='feb8759d1ba2545ae2df993858f1ddd366fe2b73'
STEM='research/first-edition-review/part13d-goals-20261230'
TESTS=["tests/block-ownership.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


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
    result=lab['numeric']
    assert (result['layouts'],result['queries'],result['outputs'])==(24,1344,2016)
    assert max(result['max_prob'],result['max_output'])<1e-12
    ex=result['example']
    assert ex['table']==[2,0,3,1]
    p=report['probabilities'][0][0][6]
    v=[c[0] for c in report['cache']['value'][0][0]]
    masses=[sum(p[i:i+2]) for i in range(0,7,2)]
    parts=[sum(a*b for a,b in zip(p[i:i+2],v[i:i+2])) for i in range(0,7,2)]
    assert all(abs(x-y)<1e-12 for x,y in zip(masses,ex['masses'],strict=True))
    assert abs(sum(parts)-ex['correct'])<1e-12 and abs(sum(a/b for a,b in zip(parts,masses))/4-ex['wrong'])<1e-12
    assert lab['cases']['5']==lab['cases']['6']
    assert [r['bytes'] for r in lab['cases'].values()]==[160,160,240,240,320,320,240,0]
    assert [b['refs'] for b in lab['cases']['7']['blocks']]==[1,0,1,1]
    assert len(site['states'])==164 and len(site['links'])==2
    seen=set()
    for w,px,n,label,*data in site['states']:
        assert n==1304
        if label=='exercise':
            assert data==[px==17]
            seen.add((w,px,label))
        elif label=='owner':
            k,i,text=data
            b=lab['cases'][k]['blocks'][i]
            assert text==f'块 {i} · '+('，'.join(b['reads']) or '可重新分配')
            seen.add((w,px,k,i))
        else:
            d=lab['cases'][label]
            names=[[f"{r['name']} → {r['table']}",f"已处理 {r['n']}"+(' · 待处理 '+r['pending'] if r['pending'] else '')]
                   for r in d['requests']]
            blocks=[[f'块 {i}',f"{b['refs']} 引用",*[x or ('空槽' if b['refs'] else '空闲') for x in b['slots']]]
                    for i,b in enumerate(d['blocks'])]
            assert data==[[label,names,blocks,[f"{d['valid']} B",f"{d['bytes']} B",'320 B']]]
            seen.add((w,px,label))
    assert len(seen)==164


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1304],TESTS,check)
