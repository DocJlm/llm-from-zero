"""Match 1507 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='68b16721511ab3960777e950f94c3edb6f26eff1'
STEM='research/first-edition-review/part15g-goals-20261230'
TESTS=["tests/vector-evidence.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/candidate-batch.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    stem='research/first-edition-review/part15-ranking-replay-20261230'
    receipt=files[stem+'-89.json']
    assert sha(receipt)==lab['cpu']
    cpu=json.loads(receipt)
    assert cpu['driver']==sha(files[stem+'.py']) and cpu['archive']==lab['archive'] and cpu['released'] and cpu['offline']
    assert cpu['previous']==sha(files['research/first-edition-review/part15-reader-check.json'])
    assert len(cpu['tests'])==7 and cpu['lab']==89 and len(site['links'])==2
    assert all(sha(z.read('application-retrieval/'+k))==v for k,v in lab['sources'].items())
    assert cpu['counts']=={'requests':36} and lab['pairs']==317 and lab['origin']==[40,43]
    assert cpu['stats']==dict(forward_batches=35,encoded_items=83,cache_hits=262) and cpu['artifacts']==157
    assert list(cpu['differences'])==['inputs/README.md']
    assert lab['scores']==json.loads(files['docs/.vitepress/theme/data/vector-evidence.json'])
    assert len(lab['cases'])==12 and sum(len(v['choices']) for v in lab['scores']['questions'].values())==18
    assert lab['cases']['4/1/1']['gradient'][2]<0<lab['cases']['4/0/1']['gradient'][2]
    seen=set()
    for w,px,n,key,*data in site['states']:
        assert n==1507
        if key=='exercise':assert data==[px==17]
        elif key=='command':
            i,code=data
            assert code in files[next(iter(lab['pages']))].decode()
            if i in (0,2):assert sha((code+'\n').encode())==lab['code'][i//2]
            key+=str(i)
        elif key=='batch':
            i,values=data
            r=lab['cases'][i]
            assert len(values)==2+len(r['shares'])*2 and abs(sum(r['gradient']))<1e-12
            assert math.isclose(float(values[-1]),r['loss'],abs_tol=5.1e-5)
            key+=i
        else:
            mode,flag,rows=data
            q=lab['scores']['questions'][key]['choices'][mode]
            assert len(rows)==len(q['hits'])==4
            for i,(v,(doc,score,support)) in enumerate(zip(rows,q['hits'])):
                assert v[0]==f'{i+1} · {doc}' and v[1]==f'{score:.6f}'
                assert v[3]==(('标为支持' if support else '未标为支持') if flag else '')
            key+=mode+str(flag)
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==208


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1507],TESTS,check)
