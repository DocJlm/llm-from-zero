"""Match 1404 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='914463944f023d785eac05c6be1f23b85c815fad'
STEM='research/first-edition-review/part14d-goals-20261230'
TESTS=["tests/reference-overlap.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('data-pretraining/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part14-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert lab['archive']['path']=='docs/public/labs/data-pretraining/data-pretraining.zip'
    assert lab['archive']['bytes']==3234458 and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['tests']==8 and replay['reader']==sha(files['research/first-edition-review/part14-reader-check.py'])
    assert replay['manifest']==sha(files['research/first-edition-review/part14-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['checks']['tests']==19 and len(lab['sources'])==41
    result=lab['checks']['verify_saved']
    assert not result['model_training_executed'] and result['status']=='passed'
    base='data-pretraining/labs/34-data-pipeline/'
    assert result['report_sha256']==sha(z.read(base+'outputs/formal-20260920/report.json'))
    details=json.loads(z.read(base+'outputs/formal-20260920/details.json'))
    source={r['id']:r['text'] for r in details['cleaned']}
    question=json.loads(z.read(base+'data/evaluation-reference.jsonl'))['text']
    assert question==lab['reference'] and len(question)==23 and len(source)==17
    hits={}
    for n in (2,3,8,23):
        # Enumerate reference offsets and test containment, independent of the set intersection.
        q=[question[j:j+n] for j in range(len(question)-n+1)]
        hits[n]={k:sorted({s for s in q if s in ''.join(v.split())}) for k,v in source.items()}
        assert sorted(k for k,v in hits[n].items() if v)==lab['hits'][str(n)]
    assert lab['hits']['2']==['r07','r08','r15','r16','r22'] and lab['hits']['8']==['r15']
    assert hits[2]['r16']==['个数','元素','行三']
    assert lab['near']['intersection']==43 and lab['near']['union']==48
    assert lab['tail']['ge']['1']==sum(n**3 for n in [0,0,2,3,4,4])==163
    assert lab['tail']['gt']['1']==sum(n**3 for n in [2,2,3,4,6,6])==539
    assert all(sum(v.values())==6**4 for v in lab['tail'].values())
    assert len(site['states'])==84 and len(site['links'])==2
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1404
        if k=='exercise':assert data==[px==17]
        else:
            number,key=k.split('-')
            pieces=hits[int(number)][key]
            ids=lab['hits'][number]
            assert data==[[number,key,source[key],str(len(pieces))+' 个','、'.join(pieces[:3]) or '没有相同片段',
                           '是' if key in ['r15','r16'] else '否',str(len(ids))+' 份','、'.join(ids)]]
        seen.add((w,px,k))
    assert len(seen)==84


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1404],TESTS,check)
