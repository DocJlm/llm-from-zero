from pathlib import Path
import argparse,copy
from common import fresh,save,read_lines,digest,parse
from worlds import validate_dataset,dataset_id
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--output',required=True);a=p.parse_args();d=Path(a.data)
ws=read_lines(d/'worlds.jsonl');rs=read_lines(d/'requests.jsonl');counts=validate_dataset(ws,rs);negative=[]
def reject(name,mutate):
    w=copy.deepcopy(ws);r=copy.deepcopy(rs);mutate(w,r)
    try:validate_dataset(w,r)
    except (ValueError,TypeError) as e:negative.append({'case':name,'rejected':True,'error':str(e)});return
    raise AssertionError(name)
reject('bool-index',lambda w,r:w[0].update(index=False));reject('duplicate-id',lambda w,r:w[1].update(id=w[0]['id']));reject('split-leak',lambda w,r:w[0].update(split='test' if w[0]['split']!='test' else 'train'));reject('nonfinite-feature',lambda w,r:w[0]['features'][0].__setitem__(0,float('nan')));reject('feature-width',lambda w,r:w[0]['features'][0].pop());reject('wrong-time',lambda w,r:w[0]['events'][1].update(sample_8k=0));reject('wrong-frame-rate',lambda w,r:w[0].update(feature_rate=24));reject('bool-token',lambda w,r:r[0]['condition_tokens'].__setitem__(0,False));reject('request-order',lambda w,r:r.reverse());reject('wrong-hash',lambda w,r:r[0].update(world_sha256='0'*64));reject('missing-request',lambda w,r:r.pop());reject('unknown-mode',lambda w,r:r[0].update(mode='song'))
def rehash(w,r):
    w[0]['features'][0][1]=.123;w[0]['content_sha256']=digest({k:v for k,v in w[0].items() if k not in ['id','split','content_sha256']})
reject('changed-content-rehashed',rehash)
for name,raw in [('duplicate-json-key','{"a":1,"a":2}'),('json-nonfinite','{"a":NaN}')]:
    try:parse(raw)
    except ValueError as e:negative.append({'case':name,'rejected':True,'error':str(e)})
    else:raise AssertionError(name)
out=fresh(a.output);save(out/'results.json',{'passed':True,'counts':counts,'dataset_id':dataset_id(ws,rs),'negative_cases':negative,'no_resampling_after_split':True});print(len(negative),'negative cases rejected')
