"""Match 1409 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part14_inline import sha,verify

REV='a46e55070a53eafbb1f6cabc0fb5eeef05d2a8ba'
STEM='research/first-edition-review/part14i-goals-20261230'
TESTS=["tests/card-position.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    path='research/first-edition-review/part13-conversion.json'
    metadata=json.loads(files[path])['source_manifest']
    assert sha(files[path])==lab['manifest'] and metadata['revision']==lab['revision']
    assert {f['file']:f['sha256'] for f in metadata['files'] if f['file'] in lab['resources']}==lab['resources']
    assert len(lab['cases'])==10 and len(lab['scores'])==40 and len(site['states'])==164
    assert len({item['tokens'] for item in lab['cases'].values()})==10
    visited=set()
    for w,px,n,k,*data in site['states']:
        assert n==1409
        if k=='exercise':assert data==[px==17]
        else:
            i,mode,length=map(int,k.split('-'))
            row=lab['cases'][str(i)+'-'+str(mode)]
            assert row['n']==385-4*mode and row['start']==[56,121,175,235,290][i-1]
            assert row['extra']==['','\n\n'] and row['question']==343 and row['end']==row['start']+49
            keep=max(0,min(49,length-row['start']))
            status='完整' if keep==49 else '只剩一部分' if keep else '没有读到'
            question='完整' if length==row['n'] else '没有读到'
            assert lab['scores'][k]==[keep,status,question]
            assert data==[[str(i),' → '.join(row['order']),['关闭','开启'][mode],'全部' if length==row['n'] else str(length),
                          str(row['n'])+' 个',f"[{row['start']}, {row['end']})",f'{keep} / 49',status,question]]
        visited.add((w,px,k))
    assert len(visited)==164


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1409],TESTS,check)
