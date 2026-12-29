"""Match 1604 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='d982260162e3df7579d313c59f7b472c8b484552'
STEM='research/first-edition-review/part16d-goals-20261230'
TESTS=["tests/connector-slots.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    name='research/first-edition-review/part16-connector-replay-20261230'
    cpu=json.loads(files[name+'.json'])
    assert lab['cpu']==sha(files[name+'.json']) and cpu['driver']==sha(files[name+'.py'])
    assert cpu['released'] and cpu['archive']==lab['archive'] and not cpu['pretrained_forward']
    assert cpu['checks']['connectors']['completed']==38 and cpu['checks']['autograd']['check_count']==114
    assert all(sha(z.read('vision-language/'+k))==v for k,v in lab['sources'].items())
    raw=json.loads(files['docs/.vitepress/theme/data/connector-examples.json'])
    assert lab['cases']==raw['cases'] and lab['modes']==raw['modes'] and len(raw['cases'])==32
    report=json.loads(files['research/first-edition-review/part16-connector-record/llava/report.json'])
    assert lab['scores']==[r for r in report['rows'] if 'diagnostic' in r]
    assert lab['counts']==dict(completed=38,rejected=28,mask_cells=150,logits=28,gate_differences=24,targets=9)
    assert lab['frozen']['grad_w']==345 and lab['frozen']['grad_a'] is None
    seen=set()
    for width,px,n,key,*args in site['states']:
        assert n==1604
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            i,text=args
            assert i in range(2) and text in files[next(iter(lab['pages']))].decode()
            key+=str(i)
        elif key=='copied':
            mode,sid=args
            assert sid in raw['modes'][mode]
            key+=sid
        elif key=='slot':
            h,i,pos,slot,token,nums=args
            rec=lab['scores'][h]
            assert pos==[4,5,580,581,582,583,1158,1159,5,583,0,1176][i]
            assert token==lab['input_ids'][pos]
            assert slot==(0 if 5<=pos<581 else 1 if 583<=pos<1159 else -1)
            if slot>=0:
                fixed=['red_circle_center','blue_square_center']
                values=rec['slot_mean_abs_differences'][slot]
                assert len(nums)==2 and all(abs(float(v)-values[rec['image_order'].index(k)])<=5.01e-10 for v,k in zip(nums,fixed))
            else:assert nums==[]
            key+=str(h)+'/'+str(i)
        else:
            sid=args[0]
            a=raw['cases'][sid]['result']
            if key=='matrix':
                _,size,r,c,value=args
                mat=a.get('weights',a.get('probabilities'))
                assert (r,c,size)==(len(mat)-1,len(mat[0])-1,len(sum(mat,[])))
                assert abs(float(value.split()[-1])-mat[r][c])<=5.01e-7
            elif key=='media':
                _,i,nums=args
                assert all(abs(float(v)-a[k][i])<=5.01e-7 for v,k in zip(nums,['direct_values','history_values'],strict=True))
                key+=str(i)
            else:
                assert key=='label'
                _,i,label,pred=args
                assert label==a['labels'][i]
                if label==-100:assert pred.startswith('这里不作为预测目标')
                else:
                    offset=int(sid.startswith('D'))
                    assert pred==f'logit位置 {i-offset} → 目标位置 {i}，ID {label}'
                key+=str(i)
            key+=sid
        seen.add((width,px,key))
    assert len(seen)==len(site['states'])==584


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1604],TESTS,check)
