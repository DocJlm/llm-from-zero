"""Match 1302 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='7e0dfaf8b81e768870681c55de5a6f22a41732cc'
STEM='research/first-edition-review/part13b-goals-20261230'
TESTS=["tests/prefill-work.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('inference-experiments/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part13-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert replay['archive']==lab['archive'] and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['manifest']==sha(files['research/first-edition-review/part13-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    gen='research/first-edition-review/part13-generation-cpu-20261230'
    hf=json.loads(files[gen+'.json'])
    assert hf['driver']==sha(files[gen+'.py']) and hf['released'] and lab['hf']==sha(files[gen+'.json'])
    assert hf['transformers']=='4.57.6' and hf['torch']=='2.9.1+cpu'
    assert hf['first']['forwards']==[[1 if i else 8,[1,1,17],8+i,False,False] for i in range(32)]
    a,b,c,d=hf['forced']
    for row in (a,b,c,d):
        n=min(row['budget'],2)
        assert row['ids']==[2,3,6,5,4]+[7,5][:n] and ''.join(row['pieces'])=='乙'
        assert row['forwards']==[[1 if i and row['cache'] else 5+i,[1,1,17],
                                  5+i if row['cache'] else None,False,False] for i in range(n)]
    assert [r['budget'] for r in hf['forced']]==[2,2,1,5] and a['cache'] and not b['cache']
    assert lab['helper43']==sha(files['research/first-edition-review/part13_attention.py'])
    assert lab['blocks']==[[0,3,3,[1,2,3]],[3,2,5,[4,5]],[5,1,6,[6]],[6,1,7,[7]]]
    report=json.loads(z.read('inference-experiments/labs/43-attention-positions/runs/2026-09-20-cpu-v1/report.json'))
    assert report['cache']['positions']==list(range(7)) and report['config']['chunks']==[3,2,1,1]
    assert report['comparisons']['chunked_error']==2**-52
    source2='research/first-edition-review/part13-cached-logits-20261230'
    result=json.loads(files[source2+'.json'])
    assert lab['comparison']==sha(files[source2+'.json']) and result['reference']==lab['hf']
    assert result['released'] and result['driver']==sha(files[source2+'.py'])
    assert result['rtol']==0 and result['atol']==1e-6
    assert [row['values'] for row in result['rows']]==[34,544]
    assert lab['maxima']==[max(row['errors']) for row in result['rows']]==[2**-27,2**-25]
    assert lab['intervals']==[15,18] and lab['roof']==[[.2,20,20],[1.6,20,20],[25.6,20,25.6]]
    assert len(site['states'])==52 and len(site['links'])==2
    seen=set()
    for w,px,n,k,got in site['states']:
        assert n==1302
        seen.add((w,px,k))
        if k=='exercise':
            assert got==(px==17)
            continue
        p,m=map(int,k.split('-'))
        t=p+m-1
        tri=lambda r:r*(r+1)//2
        rows=[m*p+tri(m-1),t]
        full=sum(tri(i) for i in range(p,t+1))
        old=t-1 if m>1 else 0
        assert lab['cases'][k]==dict(old=old,length=t,total=t+1,input=[t,t-old],
            current=[tri(t),tri(t)-tri(old)],rows=rows,linear=[r*3584 for r in rows],
            attention=[full*128,tri(t)*128],head=m*1024,byte_count=t*64)
        assert got[0]==[f'{p} 枚',str(m)]
        assert got[1]==[['old' if i<old else 'new' if i<t else 'tail',
                       f'x{i}' if i<p else f'y{i-p+1}'] for i in range(t+1)]
        assert got[2]==f'复用 {old} 枚，本轮处理 {t-old} 枚。刚选的 y{m} 还没有 K/V。'
        assert got[3]==sum((lab['cases'][k][q] for q in ('input','current','rows','linear','attention')),[])
        assert got[4]==[str(t+1),str(t),f'{64*t} B',f'各 {m*1024}']
    assert seen=={(w,px,key) for w in (320,1280) for px in (17,22) for key in [*lab['cases'],'exercise']}


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1302],TESTS,check)
