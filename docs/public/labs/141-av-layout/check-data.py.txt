import argparse,copy
from collections import Counter
from common import load,read_lines,fresh,save,file_sha,require,digest,encoded
from worlds import validate_dataset
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--output',required=True);a=p.parse_args()
from pathlib import Path
d=Path(a.data);manifest=load(d/'manifest.json')
for n,h in manifest['files'].items():require(n in ['worlds.jsonl','requests.jsonl'] and file_sha(d/n)==h,'File checksum mismatch')
worlds=read_lines(d/'worlds.jsonl');requests=read_lines(d/'requests.jsonl');counts=validate_dataset(worlds,requests);require(manifest['dataset_id']==digest({'worlds':worlds,'requests':requests}),'Dataset identity mismatch')
require(type(manifest['schema']) is int and manifest['schema']==1 and encoded(manifest['counts'])==encoded(counts),'Manifest schema/counts mismatch')
require(manifest['generator_sha256']==file_sha(Path(__file__).with_name('worlds.py')),'Generator identity mismatch')
negative=[]
def check(name,mutate):
    ws=copy.deepcopy(worlds);rs=copy.deepcopy(requests);mutate(ws,rs)
    try:validate_dataset(ws,rs)
    except (ValueError,KeyError,TypeError) as exc:negative.append({'case':name,'rejected':True,'error':str(exc)});return
    raise AssertionError('Corruption accepted: '+name)
check('bool-world-index',lambda w,r:w[0].update(index=False))
check('duplicate-world-id',lambda w,r:w[1].update(id=w[0]['id']))
check('bool-shape',lambda w,r:w[0]['assets'][0]['shape'].__setitem__(0,True))
check('nonfinite-value',lambda w,r:w[0]['assets'][0]['values'].__setitem__(0,float('nan')))
check('target-corruption',lambda w,r:w[0]['target']['audio'].__setitem__(0,.5))
def rehash(w,r):
    x=w[0]['assets'][0];x['values'][0]=.25;x['sha256']=digest({k:v for k,v in x.items() if k not in ['id','sha256']})
check('mutated-content-with-new-SHA',rehash)
check('asset-id-collision',lambda w,r:w[0]['assets'][1].update(id=w[0]['assets'][0]['id']))
check('wrong-reference-order',lambda w,r:r[2]['references'].reverse())
check('unknown-role',lambda w,r:r[1]['references'][0].update(role='unknown'))
check('stale-reference-hash',lambda w,r:r[1]['references'][0].update(sha256='0'*64))
check('split-leak',lambda w,r:r[0].update(split='test' if r[0]['split']!='test' else 'train'))
check('bool-token',lambda w,r:r[0]['tokens'].__setitem__(0,True))
check('target-as-unregistered-reference',lambda w,r:r[1]['references'][0].update(asset_id='W0000:target'))
check('missing-request',lambda w,r:r.pop())
distribution={split:{field:dict(Counter(str(w['parameters'][field]) for w in worlds if next(x for x in requests if x['world_id']==w['id'])['split']==split)) for field in ['color','direction','row','event','side']} for split in ['train','dev','test']}
out=fresh(a.output);save(out/'results.json',{'passed':True,'counts':counts,'dataset_id':manifest['dataset_id'],'negative_cases':negative,'split_distribution':distribution,'resampling_after_split':False});print('Data and14negative cases passed')
