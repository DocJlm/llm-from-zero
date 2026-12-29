"""Match 1202 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='3f14b4e327da0870fe0a91131676bc5efa93e4ec'
STEM='research/first-edition-review/part12b-goals-20261229'
TESTS=["tests/storage-pair.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part12-replay-66-20261229'
    r=json.loads(files[proof+'.json'])
    assert lab['replay']==sha(files[proof+'.json']) and r['driver']==sha(files[proof+'.py']) and r['released']
    assert r['sources']==lab['sources'] and r['archive']==lab['archive'] and r['checks']==39
    assert r['losses']==[1.9008813935712774,1.8572724442506896]
    obs=json.loads(z.read('training-systems/labs/66-training-execution/results/reference-v1/observed.json'))
    assert len(obs['module_events'])==46 and len(obs['saved_events'])==len(obs['unpack_events'])==126
    stage=files['docs/.vitepress/theme/data/training-storage.json']
    assert lab['table']==sha(stage) and json.loads(stage)==lab['cases'] and len(lab['cases'])==11
    assert lab['listings'][1]['output']==['True 1 0.2 False','False 2 0.18 True']
    assert len(lab['listings'][2]['output'])==11 and lab['scalarCalls']==4 and lab['scalarUpdates']==3
    assert len(site['states'])==48
    for w in (320,1280):
        for px in (17,22):
            expected=[[1202,'exercise',px==17]]
            for i,(row,snap) in enumerate(zip(lab['cases'],obs['phase_snapshots'],strict=True)):
                assert row['entries']==snap['optimizer_state_entries'] and row['phase']==snap['phase']
                assert row['categories']==snap['category_logical_bytes']
                a,b,u=[row[k] for k in ('owned','packed','union')]
                assert u==snap['known_plus_packed_storages']['unique_storage_bytes_at_this_checkpoint']
                expected.append([1202,'storage',i,row['entries'],a,b,a+b-u,u])
            assert [s[2:] for s in site['states'] if s[:2]==[w,px]]==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1202],TESTS,check)
