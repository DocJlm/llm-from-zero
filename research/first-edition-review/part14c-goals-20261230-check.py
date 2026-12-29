"""Match 1403 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='90fd9f29dd67209f76ef49e5ea1df48a9db6f76d'
STEM='research/first-edition-review/part14c-goals-20261230'
TESTS=["tests/filter-coverage.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('evaluation-reliability/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part14-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert replay['archive']==lab['archive'] and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['tests']==8 and replay['reader']==sha(files['research/first-edition-review/part14-reader-check.py'])
    assert replay['manifest']==sha(files['research/first-edition-review/part14-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from math import comb
    folder='research/first-edition-review/part14-filter-20261230'
    assert lab['sweep']==sha(files[folder+'.json'])
    prior=json.loads(files[folder+'.json'])
    assert prior['driver']==sha(files[folder+'.py']) and prior['released']
    assert prior['source']==lab['sources']['labs/83-text-code-scoring/scoring.py']
    assert lab['cells']==118 and lab['trials']==20 and len(lab['blocks'])==6 and len(lab['sources'])==6
    assert prior['totals']==[6725601,6725601,2015539,345751] and prior['invalid']==6
    for n,row in enumerate(prior['counts']):
        assert row==lab['cases'][str(n)]==[7**n]*2+[6**n,sum(comb(n,j)*comb(4,j)*3**(n-j) for j in range(min(n,4)+1))]
    ner='research/reading/base-ner-spans-20261212'
    assert lab['spans']==sha(files[ner+'.json'])
    assert json.loads(files[ner+'.json'])['script']==sha(files[ner+'.py'])
    assert lab['metrics']['T04']['overlap_f1']=='1' and lab['metrics']['T04']['lcs_beta1_f1']=='1/2'
    assert lab['metrics']['T03']['overlap_f1']=='4/5' and 'T08' not in lab['metrics']
    assert lab['metrics']['T02']['raw_exact']=='0' and lab['metrics']['T02']['normalized_exact']=='1'
    assert len(site['states'])==76 and len(site['links'])==2
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1403
        if k=='exercise':assert data==[px==17]
        elif k=='command':
            assert data==[0,'python -B labs/83-text-code-scoring/run_lab.py --out labs/83-text-code-scoring/results/my-run/report.json']
            assert data[1] in files[next(iter(lab['pages']))].decode()
        elif k=='span':
            label,got=data
            assert got==lab['scores'][label]
            k=label
        else:
            total,_,positive,ordered=prior['counts'][int(k)]
            assert data==[list(map(str,[k,total,positive,total-positive,ordered,total-ordered]))]
        seen.add((w,px,k))
    assert len(seen)==76


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1403],TESTS,check)
