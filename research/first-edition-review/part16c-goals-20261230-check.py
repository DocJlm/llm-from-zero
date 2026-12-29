"""Match 1603 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='8826c9d82335de2850fa9962f5e53ca6e7092d9f'
STEM='research/first-edition-review/part16c-goals-20261230'
TESTS=["tests/text-image-ranks.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/vision-scores.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    name='research/first-edition-review/part16-vision-replay-20261230'
    receipt=files[name+'.json']
    assert sha(receipt)==lab['cpu']
    cpu=json.loads(receipt)
    assert cpu['released'] and cpu['driver']==sha(files[name+'.py']) and cpu['archive']==lab['archive']
    assert cpu['labs']['99']['identical']==118 and not cpu['pretrained_forward']
    assert all(sha(z.read('vision-alignment/'+k))==v for k,v in lab['sources'].items())
    assert all(sha(files[k])==v for k,v in lab['assets'].items()) and len(lab['assets'])==42
    assert lab['counts']==dict(completed=33,rejected=32,training=30,blocks=109,pairs=193,finite_differences=48)
    raw=json.loads(files['docs/.vitepress/theme/data/alignment-examples.json'])
    assert lab['cases']==raw['cases'] and abs(lab['c03_loss']-0.269145492246916)<1e-12
    data=lab['scores']
    assert data==json.loads(files['research/first-edition-review/part16-vision-record/alignment.json'])
    seen=set()
    for w,px,n,key,*args in site['states']:
        assert n==1603
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            i,text=args
            assert i in range(2) and text in files[next(iter(lab['pages']))].decode()
            key+=str(i)
        elif key=='materials':
            assert args[0]==[[row['src'].removeprefix('/labs/'),256,256] for row in raw['materials']]
        elif key in ('metric','pair'):
            route,sid=args[:2]
            assert sid in raw['modes'][route]
            a=lab['cases'][sid]['full']
            if key=='metric':
                k,values=args[2:]
                nums=a['gradient']['logits'] if k=='gradient' else a[k]
                assert all(abs(float(v)-x)<=5.01e-4 for v,x in zip(values,sum(nums,[]),strict=True))
                key+=k
            else:
                i,j,val,grad=args[2:]
                assert val==a['logits'][i][j]
                assert grad==(a['gradient']['logits'][i][j] if a['gradient'] else None)
            key+=route+sid
        elif key=='block':
            sid,j,active,loss=args
            b=lab['cases'][sid]['blocks'][j]
            assert active==[[r,c] for r in range(*b['row_range']) for c in range(*b['column_range'])]
            assert abs(b['loss_contribution']-loss)<=5.01e-7
            key+=sid+str(j)
        elif key=='forward':
            name,i,(en,score,prob)=args
            m=data['models'][name]
            j=next(j for j,c in enumerate(data['captions']) if c['id']==m['image_ranks'][i][0])
            assert data['captions'][j]['en']==en
            assert abs(float(score)-m['scores'][i][j])<=5.01e-4 and abs(float(prob)-m['probabilities'][i][j])<=5.01e-5
            key+=name+str(i)
        else:
            assert key=='reverse'
            name,j,k,ids,values=args
            assert ids==data['models'][name]['text_ranks'][j][:k]
            found=sum(v['id'] in ids and 'text_'+v['concept']==data['captions'][j]['id'] for v in data['images'])
            metrics=lab['metrics'][name]['text_to_image'][str(k)]
            assert metrics==cpu['scores'][name]['text_to_image'][str(k)]
            assert values==[f'找回 {found} / 2 张',str(metrics['queries_hit'])+' / 6',str(metrics['positives_covered'])+' / 12']
            key+=name+str(j)+str(k)
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==676


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1603],TESTS,check)
