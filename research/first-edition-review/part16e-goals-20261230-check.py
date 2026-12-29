"""Match 1605 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='5bfeaaa1262b3dc846e900f33f237a5858ccfa8a'
STEM='research/first-edition-review/part16e-goals-20261230'
TESTS=["tests/budget-observations.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    prefix='research/first-edition-review/part16-'
    for marker,key in [('connector','cpu'),('resolution','replay')]:
        name=prefix+marker+'-replay-20261230'
        blob=files[name+'.json']
        cpu=json.loads(blob)
        assert sha(blob)==lab[key] and cpu['driver']==sha(files[name+'.py'])
        assert cpu['released'] and cpu['archive']==lab['archive'] and not cpu['pretrained_forward']
    assert cpu['previous']==lab['cpu'] and cpu['checks']['tiny-model-v1']['checks']==10
    assert all(sha(z.read('vision-language/'+k))==v for k,v in lab['sources'].items())
    assert all(sha(files[k])==v for k,v in lab['assets'].items()) and len(lab['assets'])==38
    raw=json.loads(files['docs/.vitepress/theme/data/resolution-examples.json'])
    assert lab['cases']==raw['cases'] and len(lab['cases'])==46
    assert lab['counts']==dict(sourced=34,grids=8,views=21,positions=36,requests=48,images=66,target_last=165,target_all=237,observed=2)
    answers=json.loads(files[prefix+'connector-record/budget-answers.json'])
    assert answers==lab['scores']['answers']
    table={(row['id'],v['budget']):v for row in answers['rows'] for v in row['outputs']}
    assert len(table)==48 and sum('finish' in v for v in table.values())==2
    import re
    page=files[next(iter(lab['pages']))].decode()
    example=json.loads(re.findall(r'```json\s+([^{]*\{[^\x60]+)```',page)[0])
    region=raw['document']['regions'][example['observed_region']]
    assert region['text']==example['transcription']
    assert {k:region[k+'_id'] for k in ['row','page','column']}==example['assigned_field']
    seen=set()
    for w,px,n,key,*args in site['states']:
        assert n==1605
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            i,text=args
            assert i in range(2) and text in page
            key+=str(i)
        elif key=='detail':
            card,route,zoom,value=args
            crop=raw['images'][card+'-'+route+'-detail']
            assert value==f"原生窗口 {crop['width']}×{crop['height']} · 当前只放大显示{zoom}倍"
            key+=card+route+str(zoom)
        elif key=='copy':
            mode,sid=args
            assert sid in raw['modes'][mode]
            key+=sid
        elif key=='ambiguity':
            parent,sid,answer=args
            assert parent in raw['ambiguity']['parents']
            q,=[x for x in raw['ambiguity']['questions'] if x['id']==sid]
            assert answer=='参考答案：'+q['answer']
            key+=parent+sid
        elif key=='budget':
            sid,b,observed,cells=args
            item=table[sid,b]
            assert observed==sum('finish' in row for (_,budget),row in table.items() if budget==b)
            assert cells[:3]==list(map(str,[b,item['visual'],item['input']]))
            if 'finish' in item:assert cells[3:]==[item['answer'],'不符']
            else:assert cells[3:] in ([],['待测','—'])
            key+=sid+str(b)
        else:
            sid=args[0]
            c=lab['cases'][sid]
            a=c['result']
            if key=='document':
                value=args[1]
                if a['status']=='rejected':assert value==a['code']
                elif sid.startswith('C'):assert ('两项均通过' in value)==a['accepted']
                else:assert ', '.join(a['source_box_fraction']) in value
            elif key=='target':
                _,policy,i,pred=args
                label=c['labels'][policy][i]
                assert label!=-100 and pred==f'logit位置{i-1}预测目标位置{i}，目标ID={label}'
                key+=policy+str(i)
            else:
                _,i,value=args
                if key=='axis':assert ', '.join(str(row[i]) for row in a['positions']) in value
                elif key=='tile':
                    if i==a['thumbnail_index']:assert value.startswith('全局缩略图')
                    else:assert ', '.join(map(str,a['local_boxes'][i])) in value
                else:raise ValueError(key)
                key+=str(i)
            key+=sid
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==856


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1605],TESTS,check)
