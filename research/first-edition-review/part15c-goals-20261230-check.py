"""Match 1503 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='8174d01cc2a7230db7cd9d2f929bd700be0bc7e9'
STEM='research/first-edition-review/part15c-goals-20261230'
TESTS=["tests/suffix-mask.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    assert lab['artifacts']==63 and lab['tests']==6 and len(lab['sources'])==79
    assert all(sha(z.read('application-retrieval/'+k))==h for k,h in lab['sources'].items())
    assert len(lab['schema_branches'])==56 and sum(lab['schema_branches'])==4
    assert lab['layers']['schema']==dict(passed=10,failed=7,not_checked=12)
    assert lab['application']==dict(needs_human_review=4,content_rejected=21,incomplete=2,refused=1,service_error=1)
    assert len(site['links'])==4 and len(lab['cases'])==6
    assert lab['scores']['decimals']==json.loads(files['docs/.vitepress/theme/data/field-evidence.json'])
    observed=lab['scores']['responses']
    assert observed['json-object']==observed['schema']
    status={'passed':'通过','failed':'未通过','not_checked':'未检查'}
    seen=set()
    for w,px,n,key,*data in site['states']:
        assert n==1503
        if key=='exercise':assert data==[px==17]
        else:
            i,got,*tail=data
            if key=='prefix':
                group=lab['cases'][i]
                assert group['mass']=={'-0':.5,'un-0':.2}.get(i,0)
                assert got[-1]=='剩余质量 Z = '+format(group['mass'],'g')
                assert got[::3][:3]==[v['text'] for v in group['rows']]
                for j,row in enumerate(group['rows']):
                    value=row['probability']
                    assert got[3*j+2].endswith('→ '+('无法归一化' if value is None else format(value,'g')))
            elif key=='response':
                r=observed[i]
                assert sha(got[0].encode())==r['answer_sha256'] and got[1]==r['finish_reason']
                assert got[2:6]==[status[r['checks'][s]] for s in ('json_syntax','schema','business','human_review')]
                assert got[6]==('未完整交付' if r['state']=='incomplete' else '内容未通过')
                assert tail[0]==[e['location']['instance_path'][0] for e in r['failures'] if e['location']['kind']=='instance']
            elif key=='decimal':
                d=lab['scores']['decimals'][i]
                assert got[:5]==[d['token'],d['usual'],'等于 4' if d['passed'] else '不等于 4',d['exact'],'等于 4' if d['equal'] else '不等于 4']
            else:
                assert key=='command' and got in files[next(iter(lab['pages']))].decode()
                if i==1:assert sha((got+'\n').encode())==lab['listing']  # The copied text omits the listing's closing LF.
            key+=str(i)
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==80


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1503],TESTS,check)
