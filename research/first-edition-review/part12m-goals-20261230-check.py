"""Match 1213 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='a09beef73c041abe744f3687e4dfe5021ef3f7a7'
STEM='research/first-edition-review/part12m-goals-20261230'
TESTS=["tests/pipeline-live.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    base='research/first-edition-review/part12-parallel-replay-20261230'
    row=base+'-75.json'
    assert lab['replay']==sha(files[row]) and lab['bundle']==sha(files['research/first-edition-review/part12_parallel.py'])
    replay=json.loads(files[row])
    assert replay['lab']==75 and replay['released'] and replay['driver']==sha(files[base+'.py'])
    for field in ('archive','pin','bundle','sources'):assert lab[field]==replay[field]
    result=replay['result']
    report=json.loads(z.read('training-systems/labs/75-pipeline-schedules/results/reference-v1/report.json'))
    key=lambda x:sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert replay['reference']==key(report)
    for field,digest in result.get('matched',{}).items():assert key(report[field])==digest
    assert result['checks']==9 and result['counts']['events']['completed']==256
    frame='docs/public/labs/pipeline-schedules-reference-v1.html'
    assert lab['frame']==sha(files[frame])==sha(z.read('training-systems/labs/75-pipeline-schedules/results/reference-v1/timeline.html'))
    assert lab['table']==sha(files['docs/.vitepress/theme/data/pipeline-live.json'])
    table=json.loads(files['docs/.vitepress/theme/data/pipeline-live.json'])
    assert [p['time'] for p in lab['cases'].values()]==[33,33,57,53]
    assert len(site['states'])==748 and len(site['links'])==2
    expected=[]
    for width in (320,1280):
        for size in (17,22):
            start=[width,size,1213]
            expected.append(start+['exercise',size==17])
            for label,p in lab['cases'].items():
                expected.append(start+['frame',label,64,lab['frame']])
                for t in range(p['time']+1):
                    rows=[''.join(str(j) for j,(a,b) in enumerate(stage) if a<=t<b) for stage in table[int(label)]]
                    total=sum(len(r)*n for r,n in zip(rows,[64,48,32,16]))
                    assert p['totals'][t]==total
                    expected.append(start+[label,t,total,rows])
            expected.extend(start+['step',n] for n in (52,53))
    assert site['states']==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1213],TESTS,check)
