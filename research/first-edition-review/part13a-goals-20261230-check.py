"""Match 1301 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='065dd4ec3d9cd72feff3c7fcba14dae6ca080e6f'
STEM='research/first-edition-review/part13a-goals-20261230'
TESTS=["tests/request-trace.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/sampling.test.mjs"]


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
    manifest=files['research/reading/inference-request-lifecycle-sources.json']
    assert hf['manifest']==sha(manifest) and hf['page']==next(iter(lab['pages'].values()))
    assert set(hf['sources'].values())<={f['sha256'] for f in json.loads(manifest)['sources']} and len(hf['sources'])==6
    assert hf['stop']==[False,True,False,True] and hf['code']==lab['listings'][:4]
    assert lab['decoded']==["''","'你'",'\ufffd'*2]
    trials=json.loads(z.read('inference-experiments/labs/23-language-generation/validation/default/report.json'))['sampling']
    assert set(trials)==set(lab['cases']) and sum(len(v) for v in lab['cases'].values())==22
    for k,steps in lab['cases'].items():
        for i,(s,row) in enumerate(zip(steps,trials[k]['trace'],strict=True)):
            assert s['ids']==trials[k]['generated_ids'][:i+1] and s['prefix']==row['prefix']
            assert s['token']==row['selected_token'] and row['selected_id']==s['ids'][-1]
            assert s['draw']==row['uniform_draw'] and s['raw']==row['probabilities']['raw'][row['selected_id']]
    assert len(site['states'])==100 and len(site['links'])==2
    names=dict(greedy='贪心',base='原分布采样',filtered='过滤后采样',truncated='只选两枚')
    for w in (320,1280):
        for px in (17,22):
            seen=set()
            for width,size,n,k,*got in site['states']:
                if (width,size)!=(w,px):continue
                assert n==1301
                if k=='exercise':
                    assert got==[px==17]
                    seen.add(k)
                elif k=='clamp':
                    assert got in [['truncated','2'],['filtered','4']]
                    seen.add((k,got[0]))
                else:
                    index,out=got
                    s=lab['cases'][k][index]
                    assert out[:3]==[names[k],str(index+1),s['prefix']]
                    data=out[3]
                    assert data[0]==f"{s['ids'][-1]} · {s['token']}" and abs(float(data[1][:-1])-s['raw']*100)<.005001
                    assert data[-3:]==[' · '.join(map(str,s['ids'])),s['visible'],s['status']]
                    if s['bounds']:
                        assert abs(float(data[2])-s['draw'])<=.00000051
                        assert all(abs(float(v)-t)<.000051 for v,t in zip(data[3][1:-1].split(', '),s['bounds'],strict=True))
                    else:assert data[2]=='原始分数最高'
                    seen.add((k,index))
            assert len(seen)==25


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1301],TESTS,check)
