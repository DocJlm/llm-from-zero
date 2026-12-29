"""Match 1205 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='f369e8829c49ad7664bdb6bdab82d8b4d9e8a075'
STEM='research/first-edition-review/part12e-goals-20261229'
TESTS=["tests/small-updates.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part12-replay-67-70-20261229'
    assert lab['replay']==sha(files[proof+'.json']) and lab['bundle']==sha(files['research/first-edition-review/part12_bundle.py'])
    replay=json.loads(files[proof+'.json'])
    assert replay['driver']==sha(files[proof+'.py']) and replay['bundle']==lab['bundle'] and replay['released']
    assert lab['archive']==replay['archive'] and lab['pin']==replay['pin']
    assert all(replay['sources'][k]==v for k,v in lab['sources'].items())
    run=replay['runs']['68']
    report=json.loads(z.read('training-systems/labs/68-activation-recompute/results/reference-v1/report.json'))
    assert run['reference']==sha(json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert run['checks']==8 and run['sameNumericalEvidence']
    assert report['config']['dtype']=='float64' and report['config']['device']=='cpu'
    assert lab['lab32']==sha(files['labs/32-training-upgrade/training_upgrade.py'])
    assert lab['torch']=='2.8.0+cpu' and len(lab['parsedCuda'])==2
    demo=lab['scaler']
    assert demo['totalAttempts']==5 and demo['totalCalls']==4 and demo['synthetic']
    assert [row[:4] for row in demo['rows']]==[[1,1,8,1],[2,1,4,0],[3,2,4,1],[4,3,8,0]]
    assert demo['rows'][0][4:]==demo['rows'][1][4:] and demo['restored']==demo['rows'][3]
    assert [row[4] for row in demo['rows']]==[1/16,1/16,1/32,1/64]
    assert len(site['links'])==2 and len(site['states'])==292
    expected=set()
    for label,(gap,rows) in lab['cases'].items():
        dtype,sign,units=label.split('/')
        delta=int(sign)*int(units)
        assert gap==({'FP16':4,'BF16':32}[dtype])*(2 if delta>0 else 1)
        direct=0
        for i,(d,m,c,tie) in enumerate(rows):
            if i:direct=round(F(direct+delta,gap))*gap
            assert d==direct and m==i*delta and c==round(F(m,gap))*gap
            assert tie==(abs(m-c)*2==gap)
            expected.add((label,i))
    assert len(expected)==72
    for width in (320,1280):
        for px in (17,22):
            seen=set()
            for w,font,lesson,label,*values in site['states']:
                if (w,font)!=(width,px):continue
                assert lesson==1205
                if label=='exercise':
                    assert values==[px==17]
                    seen.add(label)
                    continue
                i,display=values
                gap,rows=lab['cases'][label]
                d,m,c,tie=rows[i]
                assert display[:3]==[str(i),f'第 {i} 步',gap]
                for (number,amount),n in zip(display[3:6],(d,m,c),strict=True):
                    assert F(number)==1+F(n,8192) and int(amount.split()[0])==n
                assert ('偶数格' in display[6])==tie
                seen.add((label,i))
            assert seen==expected|{'exercise'}


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1205],TESTS,check)
