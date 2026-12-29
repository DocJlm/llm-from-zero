"""Match 1606 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='231da6a850c510f1ef9562e2904c3f6f26491829'
STEM='research/first-edition-review/part16f-goals-20261230'
TESTS=["tests/window-loss.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    name='research/first-edition-review/part16-instruction-replay-20261230'
    receipt=files[name+'.json']
    cpu=json.loads(receipt)
    assert lab['cpu']==sha(receipt) and cpu['driver']==sha(files[name+'.py'])
    assert cpu['released'] and cpu['archive']==lab['archive'] and not cpu['pretrained_forward']
    assert all(sha(z.read('instruction-evidence/'+k))==v for k,v in lab['sources'].items())
    assert all(sha(files[k])==v for k,v in lab['assets'].items()) and len(lab['assets'])==4
    raw=json.loads(files['docs/.vitepress/theme/data/instruction-examples.json'])
    assert lab['cases']=={k:raw[k] for k in lab['cases']}
    run=json.loads(files['research/first-edition-review/part16-instruction-record/lesson-observations.json'])
    assert lab['scores']==run['training']
    assert lab['summary']==dict(last_assistant=1593,all_assistant=1873)
    assert len(lab['pairs'])==4 and cpu['checks']['mini']['cases']==22
    seen=set()
    for w,px,n,key,*args in site['states']:
        assert n==1606
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            i,text=args
            assert i in range(4) and text in files[next(iter(lab['pages']))].decode()
            key+=str(i)
        elif key=='visible':
            sid,image,answer=args
            row,=[a for a in raw['evidence'] if a['id']==sid]
            assert (image,answer)==(row['image'],row['answer'])
            key+=sid
        elif key=='graph':
            on,split,msg=args
            assert msg.startswith(str(2 if on else 3)+'个连通分量')
            assert ('发现跨划分分量' in msg)==(on and split=='dev')
            key+=str(on)+split
        elif key=='mixed':
            s,l,targets,token,rec=args
            assert targets==2*s+6*l and token==(2*s+18*l)/targets and rec==(s+3*l)/(s+l)
            key+=str(s)+'/'+str(l)
        elif key=='target':
            sid,policy,i,value=args
            assert raw['labels'][sid]['labels'][policy][i]==value
            key+=sid+policy+str(i)
        elif key=='batch':
            side,targets,patches=args
            assert targets==raw['batch'][side]['targets']==41 and patches==raw['batch'][side]['patches']
            key+=side
        elif key=='pair':
            sid,c,r=args
            pair=raw['preferences'][sid]['branches']
            assert [c,r]==[pair[k]['weight_sum'] for k in ('chosen','rejected')]
            key+=sid
        elif key=='score':
            sid,flag=args
            assert flag=={True:'是',False:'否',None:'未自动判断'}[raw['scoring'][sid]['score']['success']]
            key+=sid
        else:
            assert key=='update'
            policy,i,(token,rec),extra=args
            a,b=[run['training'][arm]['windows'][i-1] for arm in ('last_assistant','all_assistant')]
            rows=run['training'][policy]['windows'][i-1]['microbatches']
            assert extra==[y['tokens']-x['tokens'] for x,y in zip(a['microbatches'],b['microbatches'],strict=True)]
            assert abs(float(token)-sum(r['nll'] for r in rows)/sum(r['tokens'] for r in rows))<=5.01e-6
            assert abs(float(rec)-sum(r['nll']/r['tokens'] for r in rows)/len(rows))<=5.01e-6
            key+=policy+str(i)
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==644


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1606],TESTS,check)
