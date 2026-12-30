"""Match 1710 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='c19ab9e1643458ea50578f52fcadd8aa04025dee'
STEM='research/first-edition-review/part17j-goals-20261230'
TESTS=["tests/research-reporting.test.mjs","tests/claim-edits.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    assert [v['entries'] for v in z]==[37,27] and lab['refused_overwrite']
    assert (lab['sources'],lab['pointers'],lab['model_calls'])==(9,45,0)
    base={v['id']:v for v in lab['scores']['base']}
    edits={v['example']:v for v in lab['cases']}
    assert len(base)==len(edits)==13
    assert Counter(r['numeric_status'] for r in base.values())==dict(matched=10,mismatch=2,not_checked=1)
    assert all(r['semantic_status']=='not_evaluated' for r in [*base.values(),*edits.values()])
    rows={(r[0],r[1]):r for r in lab['scores']['views']}
    assert len(rows)==6
    expected=dict(exercise=1,command=2,reset=1,claim=13,coverage=9,edit=39)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1710
        counts[w,px,key]+=1
        if key=='claim':
            row=base[args[0]]
            assert args[1:]==[row['numeric_status'],len(row['checks'])]
        elif key=='coverage':
            split,metric,pp=args
            def value(kind):
                _,_,_,full,n,hit,den,ratio,_=rows[split,kind]
                return dict(complete=F(full,n),micro=F(hit,den),macro=F(ratio))[metric]
            assert abs(float(100*(value('adjacent')-value('atomic')))-pp)<1e-10
        elif key=='edit':
            assert args[1] in ('matched','mismatch','not_checked') and args[2]==edits[args[0]]['numeric_status']
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==260 and len(site['links'])==4


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1710],TESTS,check)
