from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/14-evaluation-reliability/test-contamination.md'
reader=import_module('part14-reader-replay-20261230')
if not __debug__:raise ValueError('Enable assertions')
archive,files=reader.bundle(reader.DATA)
page=(ROOT/PAGE).read_text('utf8')

from tempfile import TemporaryDirectory
from collections import Counter
from itertools import product
import math,subprocess,sys,unicodedata

prefix='labs/34-data-pipeline/'
used=sorted(k for k in files if k.startswith(prefix))
assert len(used)==41
def raw(k):return files[prefix+k]
def load(k):return json.loads(raw(k))
out='outputs/formal-20260920/'
details=load(out+'details.json')
report=load(out+'report.json')
oracle=load('outputs/formal-20260920-oracle-review.json')
cfg=load('config.json')
assert cfg==report['config'] and cfg['contamination_ngram']==8 and cfg['ngram']==3
with TemporaryDirectory(prefix='overlap-review-') as tmp:
    top=Path(tmp)
    for k in used:
        target=top/k
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(files[k])
    suite=subprocess.run([sys.executable,'-B','-X','utf8',prefix+'check_examples.py'],cwd=top,
                         check=True,capture_output=True,encoding='utf8',timeout=90)
    assert re.search(r'Ran 19 tests in [0-9.]+s\s+OK$',suite.stderr)
    results=dict(tests=19,verify_saved=json.loads(run(top,prefix+'verify_saved.py')))
    assert all((top/k).read_bytes()==files[k] for k in used)
    assert {p.relative_to(top).as_posix() for p in top.rglob('*') if p.is_file()}==set(used)
assert not top.exists()
assert results['verify_saved']['status']=='passed' and not results['verify_saved']['model_training_executed']
docs={v['id']:v['text'] for v in details['cleaned']}
assert len(docs)==17 and len(details['audit'])==22
known=load('data/evaluation-reference.jsonl')
ref=known['text']
assert ref in page and len(ref)==23
def grams(text,n):
    compact=''.join(unicodedata.normalize('NFC',text).split())
    return {compact[i:i+n] for i in range(len(compact)-n+1)}
cases={}
hits={}
subset=['r15','r16','r07','r08','r22']
for n in range(1,25):
    common={k:sorted(grams(text,n)&grams(ref,n)) for k,text in docs.items()}
    hits[str(n)]=[k for k,v in common.items() if v]
    if n==8:
        assert details['overlaps']==[dict(id='r15',reference_id=known['id'],matching_shingles=common['r15'])]
        assert hits['8']==report['known_reference_hit_ids']==['r15']
    if n in (2,3,8,23):
        for key in subset:
            assert raw('data/raw/'+key+'.bin').decode()==docs[key]
            cases[f'{n}-{key}']=dict(id=key,grams=common[key],sample=docs[key],hits=hits[str(n)])
assert hits['2']==sorted(subset) and cases['2-r16']['grams']==['个数','元素','行三']
assert all(hits[str(n)]==['r15'] for n in range(3,24)) and not hits['24']
assert oracle['contamination']==dict(true_positive=['r15'],false_positive=[],false_negative=['r16'])
assert not oracle['release_ready_for_training'] and oracle['duplicate_pairs']['false_positive']==[['r07','r08']]
assert len(details['comparisons'])==105
for r in details['comparisons']:
    left,right=[grams(docs[r[k]],3) for k in ('left','right')]
    x,y=len(left&right),len(left|right)
    assert r['intersection']==x and r['union']==y and r['matched']==(100*x>=85*y)
near,=[v for v in details['comparisons'] if v['matched']]
assert (near['left'],near['right'],near['intersection'],near['union'])==('r07','r08',43,48)
decisions={r['id']:r for r in details['audit']}
assert decisions['r15']['decision']=='quarantine_overlap' and decisions['r16']['decision']=='keep'
assert decisions['r16']['split']=='train' and report['split_counts']==dict(train=7,validation=6,test=0)
assert not raw(out+'test.jsonl').strip()
# Under a uniform original ordering of three items, let two of six orders tie at the top.
# M=3 independent draws including possible repeats. Check all 6^4 tuples of ranks.
scores=[1,1,2,3,4,4]
conservative=Counter()
strict=Counter()
for a,*others in product(scores,repeat=4):
    conservative[1+sum(b>=a for b in others)]+=1
    strict[1+sum(b>a for b in others)]+=1
for t in [1,2,3]:
    assert sum(conservative[k] for k in range(1,t+1))*4<=t*6**4
assert 4*strict[1]>6**4
extras=dict(reference=ref,hits=hits,near=near,tail=dict(ge=dict(conservative),gt=dict(strict)),checks=results)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},pin=reader.PIN,archive=archive,
               sources={k:sha(files[k]) for k in used},cases=cases,**extras))
