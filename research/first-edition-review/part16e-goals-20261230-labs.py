from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/image-resolution-and-documents.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='36bd2a4c87feda030e671ea835da03c16274c605'
NAME='vision-language'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==8426115 and len(names)==len(set(names))==1161 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==17481340
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/101-image-resolution/',NAME+'/research/first-edition-review/part16-connector-record/',NAME+'/docs/public/labs/vision-budget-previews/'))}
sources={k:sha(b) for k,b in files.items()}

import math
import numpy as np
from PIL import Image
base='labs/101-image-resolution/'
vr='research/first-edition-review/part16-connector-record/'
preview='docs/public/labs/vision-budget-previews/'
def get(k):return json.loads(files[base+k+'.json'])
cpu=HERE/'part16-connector-replay-20261230.json'
fresh=HERE/'part16-resolution-replay-20261230.json'
for path in [cpu,fresh]:
    record=read(path)
    assert record['archive']==archive and record['released'] and record['driver']==digest(path.with_suffix('.py'))
assert record['previous']==digest(cpu)
d=read(ROOT/'docs/.vitepress/theme/data/resolution-examples.json')
cases=d['cases']
answers=json.loads(files[vr+'budget-answers.json'])
assert digest(ROOT/vr/'budget-answers.json')==sources[vr+'budget-answers.json']
index=json.loads(files[preview+'index.json'])
assert sources[preview+'index.json']==digest(ROOT/preview/'index.json')
assets={}
for k,r in d['images'].items():
    src,pub=r['source'],r['published']
    if src['path'] in files:raw=files[src['path']]
    else:
        assert src['path'].startswith('research/resolution-lab-supplement-v1/')
        raw=git(PIN,src['path'])
    assert sha(raw)==src['sha256']==pub['sha256']==digest(ROOT/pub['path'])
    with Image.open(BytesIO(raw)) as image:
        image.load()
        assert image.size==(r['width'],r['height'])
    assets[pub['path']]=sha(raw)
for k,r in index.items():
    path=preview+k
    assert sources[path]==digest(ROOT/path)
    with Image.open(BytesIO(files[path])) as image:
        assert sha(image.convert('RGB').tobytes())==r['rgb_sha256']
        assert image.size==(r['width'],r['height']) and image.width*image.height==784*r['tokens']
    assets[path]=sources[path]
assert len(assets)==38 and len(cases)==46
doc=get('document-inputs-v1/spec')
assert doc==d['document']
mapping=get('results/document-mapping-v1/report')['checks']
assert len(mapping)==12
for row in mapping:
    sid=row['id']
    c=cases[sid]
    a,x=c['result'],c['input']
    assert row['passed'] and a==row['actual']
    if sid.startswith('R'):
        p=next(p for p in doc['pages'] if p['page_id']==x['page_id'])
        j=x['view_index']
        u=x['units']
        l,t,r,b=x['box']
        if not(0<=j<=p['thumbnail_index'] and 0<=l<r<=u and 0<=t<b<=u):
            assert a['status']=='rejected'
            continue
        cols,rows=p['grid'] if j<p['thumbnail_index'] else [1,1]
        if j==p['thumbnail_index']:j=0
        xy=[F((j%cols)*u+l,cols*u)*p['width'],F((j//cols)*u+t,rows*u)*p['height'],
            F((j%cols)*u+r,cols*u)*p['width'],F((j//cols)*u+b,rows*u)*p['height']]
        assert list(map(str,xy))==a['source_box_fraction']
        assert [math.floor(v) if i<2 else math.ceil(v) for i,v in enumerate(xy)]==a['pixel_cover']
    else:
        region=doc['regions'][x['observed_region_id']]
        correct=region['text']==x['transcription']
        associated=all(region[k]==x['assigned'][k] for k in ('page_id','row_id','column_id'))
        assert (correct,associated,correct and associated)==(a['transcription_correct'],a['association_correct'],a['accepted'])
counts=dict(sourced=0,grids=0,views=0,positions=0,requests=0,images=0,target_last=0,target_all=0,observed=0)
for sid,c in cases.items():
    if 'source' not in c:continue
    src=c['source']['path']
    assert sources[src]==c['source']['sha256']
    original=json.loads(files[src])
    a,x=c['result'],c['input']
    assert all(original[k]==v for k,v in a.items())
    counts['sourced']+=1
    if sid in d['modes']['geometry']:
        if sid.startswith('I'):
            cols,rows=a['grid']
            n=cols*rows
            extra=int(n>1 and x['thumbnail'])
            assert a['canvas']==[448*cols,448*rows] and n<=x['max_tiles']
            assert a['views']==n+extra and a['visual_tokens']==256*(n+extra)
            assert a['local_boxes']==[[(j%cols)*448,(j//cols)*448,(j%cols+1)*448,(j//cols+1)*448] for j in range(n)]
            counts['views']+=n+extra
        else:
            h,w=x['height'],x['width']
            lo,hi=x['min_pixels'],x['max_pixels']
            u,v=(round(t/28)*28 for t in (h,w))
            if u*v>hi:
                factor=math.sqrt(w*h/hi)
                u,v=(max(28,math.floor(t/factor/28)*28) for t in (h,w))
            elif u*v<lo:
                factor=math.sqrt(lo/(w*h))
                u,v=(math.ceil(t*factor/28)*28 for t in (h,w))
            if a['status']=='rejected':
                assert u*v==a['detail']['actual_pixels'] and u*v>hi
            else:
                assert [u,v]==[a['height'],a['width']] and [1,u//14,v//14]==a['grid_thw']
                assert u*v//784==a['visual_tokens']
            counts['grids']+=1
    if sid in d['modes']['positions']:
        ids=x['input_ids']
        pos=[]
        next_pos=0
        left=0
        for token,enabled in zip(ids,x['attention_mask'],strict=True):
            if not enabled:pos.append([1,1,1])
            elif token!=151655:
                pos.append([next_pos]*3)
                next_pos+=1
            else:
                _,h,w=x['grids'][0]
                pos.append([next_pos,next_pos+left//(w//2),next_pos+left%(w//2)])
                left+=1
                if left==h*w//4:next_pos+=max(h,w)//2
        assert np.array(pos).T.tolist()==a['positions']
        assert len(ids)+a['delta']==next_pos==a['next_position']
        counts['positions']+=len(ids)
print(counts)

prefix=base+'results/model-inputs-v1/'
matrix=get('results/model-inputs-v1/report')['records']
assert len(matrix)==len({(i['id'],i['max_pixels']) for i in matrix})==48
assert len(answers['rows'])==16 and all([v['budget'] for v in item['outputs']]==[50176,200704,401408] for item in answers['rows'])
plan=json.loads(files[vr+'qwen/plan.json'])
assert len(plan['cases'])==48
for entry in matrix:
    sid,budget=entry['id'],entry['max_pixels']
    question,=[item for item in answers['rows'] if item['id']==sid]
    result,=[item for item in question['outputs'] if item['budget']==budget]
    assert question['images']==entry['image_order']
    folder=prefix+f'p{budget}/{sid}/'
    def load(k):return json.loads(files[folder+k+'.json'])
    for k in ('prompt','training'):assert sources[folder+k+'.json']==entry[k]['sha256']
    p,t=load('prompt'),load('training')
    ids=p['input_ids']
    assert len(ids)==result['input']==entry['input_tokens'] and not p['generation_target_included']
    assert p['image_order']==t['image_order']==[u['image_id'] for u in p['image_mapping']]==question['images']
    assert ids.count(151655)==result['visual']==entry['visual_tokens']
    assert ids.count(151652)==ids.count(151653)==len(question['images'])
    feature=0
    for image,grid in zip(p['image_mapping'],p['image_grid_thw'],strict=True):
        j=image['image_id']
        expected=index[f'{budget}/{j}.png']
        assert grid==image['grid_thw']==[1,expected['height']//14,expected['width']//14]
        n=expected['tokens']
        a,b=image['token_interval']
        assert ids[a-1:b+1]==[151652]+[151655]*n+[151653]
        assert image['boundary_positions']==[a-1,b] and image['feature_interval']==[feature,feature+n]
        assert image['patch_interval']==[4*feature,4*(feature+n)]
        feature+=n
        counts['images']+=1
    assert feature==result['visual']
    inputs=t['input_ids']
    assert inputs[:len(ids)]==ids and len(inputs)==entry['training_tokens']
    with np.load(BytesIO(files[folder+'prompt.npz']),allow_pickle=False) as q,np.load(BytesIO(files[folder+'training.npz']),allow_pickle=False) as train:
        assert q['input_ids'].tolist()==[ids] and train['input_ids'].tolist()==[inputs]
        assert q['pixel_values'].shape==(4*feature,1176)
        np.testing.assert_array_equal(q['pixel_values'],train['pixel_values'])
        for policy,spans,key in [('last_assistant',t['assistant_spans'][-1:],'target_last'),('all_assistants',t['assistant_spans'],'target_all')]:
            labels=[-100]*len(inputs)
            for span in spans:
                a,b=span['start'],span['end_exclusive']
                assert inputs[b-1]==151645 and inputs[b]==198 and a>=1
                labels[a:b]=inputs[a:b]
            n=sum(x!=-100 for x in labels)
            assert n==entry['supervised_counts'][policy] and train['labels_'+policy].tolist()==[labels]
            if budget==50176 and 'labels-'+sid in cases:assert labels==cases['labels-'+sid]['labels'][policy]
            counts[key]+=n
    log=vr+f'qwen/{sid}-{budget}.json'
    if 'finish' in result:
        counts['observed']+=1
        actual=json.loads(files[log])
        assert actual['sha256']==sources[folder+'prompt.npz'] and actual['prompt_tokens']==len(ids)
        assert result['answer']==actual['answer'] and result['finish']==actual['finish_reason']=='eos'
        assert actual['new_ids'][-1]==151645 and result['answer']!=question['target'] and not result['score']['strict']
    else:assert log not in files and not {'answer','score','raw'}&set(result)
    counts['requests']+=1
assert counts['observed']==2
example,=re.findall(r'```json\n([^\x60]*)```',page)
example=json.loads(example)
print(counts,example)
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(cpu),replay=digest(fresh),assets=assets,
            counts=counts,scores=dict(answers=answers,index=index,modes=d['modes'],images=d['images']),released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
