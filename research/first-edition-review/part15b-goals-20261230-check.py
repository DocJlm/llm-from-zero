"""Match 1502 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='89bd7be6ed816e1823b62c702cb5e2eb5d7492e5'
STEM='research/first-edition-review/part15b-goals-20261230'
TESTS=["tests/prompt-capacity.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['tests']==5 and len(lab['snapshots'])==6 and len(lab['sources'])==13
    assert all(sha(z.read('application-retrieval/'+k))==v for k,v in lab['sources'].items())
    assert all(sha(z.read('application-retrieval/labs/84-prompt-assembly/results/reference-v1/'+k))==v for k,v in lab['snapshots'].items())
    manifest=files['research/first-edition-review/part13-conversion.json']
    assert sha(manifest)==lab['manifest']
    m=json.loads(manifest)['source_manifest']
    assert lab['revision']==m['revision'] and lab['model']==m['repo_id']=='Qwen/Qwen3-0.6B'
    assert {f['file']:f['sha256'] for f in m['files'] if f['file'] in ('tokenizer.json','tokenizer_config.json')}==lab['resources']
    assert len(lab['cases'])==12 and len(lab['scores'])==36 and len(site['links'])==2
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1502 and all(d==0 for *_,d in site['visits'])
        if k=='exercise':assert data==[px==17]
        elif k=='command':
            assert data[1] in files[next(iter(lab['pages']))].decode()
            k+=str(data[0])
        else:
            v,h,t,r=map(int,k.split('-'))
            a=lab['cases'][f'{v}-{h}-{t}']
            tokens=[211,347,485][v]+30*h-4*t
            left=[83,219,357][v]+30*h
            assert [a['n'],a['card'],a['bare']]==[tokens,[left,left+50],[194,330,468][v]+20*h]
            capacity=max(0,512-tokens)
            gap=512-tokens-r
            assert lab['scores'][k]==[capacity,gap]
            assert data==[[str(2+2*h),str(a['bare']),str(tokens),f'[{left}, {left+50})',str(capacity),
                          f'512 − {tokens} − {r} = {gap}',f'超出 {-gap} 个位置' if gap<0 else f'还剩 {gap} 个位置'],
                          [left,50,capacity]]
        seen.add((w,px,k))
    assert len(seen)==len(site['states'])==156


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1502],TESTS,check)
