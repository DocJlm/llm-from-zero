"""Match 1204 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='839505c01e36154668cdeca3e8e0cb23af7a2fa5'
STEM='research/first-edition-review/part12d-goals-20261229'
TESTS=["tests/profile-events.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/training-rates.test.mjs"]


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
    run=replay['runs']['67']
    report=json.loads(z.read('training-systems/labs/67-training-profiling/results/reference-v1/report.json'))
    assert run['reference']==sha(json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert report['status']=='failed' and run['checks']==8 and run['historicalChecks']==[2,6]
    assert run['counts']['update']['completed']==30
    assert lab['table']==sha(files['docs/.vitepress/theme/data/lab67-bmm.json'])
    assert lab['figure']==sha(files['docs/public/images/training-systems/profiler-t4-intervals.svg'])
    assert lab['archives']==sha(files['research/first-edition-review/part12-archives.json'])
    assert lab['listings'][0]['output']==['256','1024'] and lab['listings'][1]['illustrative']
    data=json.loads(files['docs/.vitepress/theme/data/lab67-bmm.json'])
    recovery=json.loads(z.read('training-systems/labs/67-training-profiling/results/trace-recovery-v1/report.json'))
    assert recovery['cumulative_counts']['updates']==34
    expected=[]
    for w in (320,1280):
        for px in (17,22):
            key=[w,px,1204]
            expected.append(key+['exercise',px==17])
            for mode in ('reference','replay'):
                expected.append(key+[mode,lab['scores'][mode]])
            for shape in ('T4','T8'):
                events=recovery['shapes'][shape]['diagnostic']['events']
                calls=data[shape]
                assert calls==lab['cases'][shape]['calls'] and len(calls)==12
                for r in calls:
                    i=r['id']
                    path=[]
                    while True:
                        event=events[i]
                        path.append([i,event['key']])
                        if i==1:break
                        i=event['cpu_parent_index']
                        assert len(path)<10
                    assert path==r['path'] and r['stage']==path[-2][1]
                    e=events[r['id']]
                    assert e['input_shapes']==[r['left'],r['right']] and r['us']==format(e['cpu_time_total_us'],'.3f')
                    group=[row for row in calls if [row['left'],row['right']]==e['input_shapes']]
                    forward=sum(row['stage']=='forward' for row in group)
                    label='事件 '+str(r['id'])+' · '+('前向' if r['stage']=='forward' else '反向')
                    shapes='左'+str(r['left']).replace(' ','')+'右'+str(r['right']).replace(' ','')
                    chain=[[('↑ ' if j else '● ')+str(index),name] for j,(index,name) in enumerate(path)]
                    expected.append(key+[shape,r['id'],label,r['us']+' μs',shapes,chain,[len(group),forward,len(group)-forward]])
    assert site['states']==expected and len(expected)==108 and len(site['links'])==2


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1204],TESTS,check)
