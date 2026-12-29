"""Match 1308 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='a079dff51ece2d4ce6cb747dc561820fb2680754'
STEM='research/first-edition-review/part13h-goals-20261230'
TESTS=["tests/draft-mass.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('inference-experiments/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part13-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert replay['archive']==lab['archive'] and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['manifest']==sha(files['research/first-edition-review/part13-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['comparison']['matched']==replay['ratios']['78']['matched']
    assert lab['grid']==dict(pairs=7056,identical=84,disjoint=362,wrong=6290)
    assert lab['tree']==dict(budgets=5,draft_caps=4,eos=2,leaves=[1,3,7,17,39])
    assert lab['rates']==[[[2,0],.5,2],[[1,0],.25,1.5]]
    assert len(site['states'])==100 and len(site['links'])==2
    seen=set()
    for w,px,n,k,out in site['states']:
        assert n==1308
        seen.add((w,px,k))
        if k=='exercise':
            assert out==(px==17)
            continue
        i,wrong,j=map(int,k.split('-'))
        r=lab['cases'][k]
        assert sum(F(row[-1]) for row in r['rows'])==1
        assert F(r['kept'])+sum(map(F,r['from']))==F(r['rows'][j][-1])
        assert r['matches']==(i!=0 or wrong==0)
        assert (r['conditional'] is None)==(i==1)
        assert out[:4]==[[['原例','两者相同','只提 D'][i],['按缺口补','重抽目标'][wrong],''.join(r['rows'][j])],
                        ['共接受 '+r['accepted'],'共拒绝 '+r['rejected']],r['rows'],'最终返回 '+'ABCD'[j]]
        assert out[4]==[r['kept']]+([] if i==1 else [r['conditional'],*r['from']])+[r['rows'][j][-1]]
        assert out[5]==('没有拒绝，不用重抽。' if i==1 else '')
        assert out[6]==('四项都与目标相符。' if r['matches'] else '合计仍为 1，有些词符的概率变了。')
    assert len(seen)==100 and len(lab['cases'])==24


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1308],TESTS,check)
