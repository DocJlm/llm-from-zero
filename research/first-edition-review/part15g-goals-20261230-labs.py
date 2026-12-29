from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/retrieval-vectors.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='87e20c30ef789d861c5c4b35b74dac1c5a97a84d'
NAME='application-retrieval'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==6212021 and len(names)==len(set(names))==1238 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/89-retrieval-vectors/',NAME+'/labs/87-traceable-index/'))}
sources={k:sha(b) for k,b in files.items()}
def checked(top,*args):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=top,capture_output=True,encoding='utf8',timeout=120)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr)[-1200:])
    return p.stdout,p.stderr
def write(top):
    for k,b in files.items():
        p=top/k
        assert p.resolve().is_relative_to(top)
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)

def project(get):
    queries=get('inputs/queries')
    questions={}
    docs={}
    for q in queries[:8]:
        key=q['id']
        choices={}
        for p in ['learner','no-prefix','lowercase','mean','teacher']:
            if p=='teacher' and key!='Q01':continue
            if p not in ['teacher','learner'] and key not in ('Q01','Q04','Q06'):continue
            r=get('toy/'+p+'-'+key)
            assert r['request']['query']==q['text'] and r['status']=='ok'
            trace=get('encodings/'+r['query_encoding_id'])['trace']
            hits=[]
            for row in r['ranking']:
                doc=row['doc_id']
                assert docs.setdefault(doc,row['provenance']['text'])==row['provenance']['text']
                assert r['request']['actor_id'] in row['provenance']['allow_groups']
                hits.append([doc,row['score'],doc in q['supporting_documents_before_acl']])
            choices[p]=dict(input=trace['encoder_input'],tokens=trace['kept_token_count'],hits=hits)
        questions[key]=dict(query=q['text'],choices=choices)
    return dict(questions=questions,docs=docs)

import math
from itertools import product
from collections import Counter
from types import SimpleNamespace

reader=HERE/'part15-ranking-replay-20261230'
cpu=read(Path(str(reader)+'-89.json'))
assert cpu['released'] and cpu['offline'] and len(cpu['tests'])==7
assert cpu['archive']==archive and cpu['pin']==PIN and cpu['driver']==digest(reader.with_suffix('.py'))
assert cpu['stats']==dict(forward_batches=35,encoded_items=83,cache_hits=262)
assert list(cpu['differences'])==['inputs/README.md']
lab='labs/89-retrieval-vectors/'
base=lab+'results/reference-v1/'
def get(k):return json.loads(files[base+k+'.json'])
projection=project(get)
assert projection==read(ROOT/'docs/.vitepress/theme/data/vector-evidence.json')
blocks=list(map(json.loads,re.findall(r'\x60{3}json\n(.*?)\x60{3}',page,re.S)))
assert len(blocks)==4 and blocks[0]==get('toy/learner-Q01')['request']
for k,block in zip(('Q01','Q08'),blocks[2:],strict=True):
    rec=get('toy/learner-'+k)
    assert block==dict(query=rec['request']['query'],status='ok',top_k=4,profile='main',
         ranking=[dict(doc_id=r['doc_id'],text=r['provenance']['text'],score=r['score']) for r in rec['ranking']])
report=get('report')
assert cpu['original_report']==sha(files[base+'report.json'])
for art in report['artifacts']:
    blob=files[base+art['path']]
    assert sha(blob)==art['sha256'] and len(blob)==art['bytes']
assert len(report['artifacts'])==157 and len(get('invalid-results'))==40 and len(get('tokenizer-results'))==19
assert all(x['actual_error'] and x['before_state']==x['after_state'] for x in get('invalid-results'))
def dot(x,y):return math.fsum(a*b for a,b in zip(x,y,strict=True))
def norm(x):return math.sqrt(dot(x,x))
def l2(x,y):return math.fsum((a-b)**2 for a,b in zip(x,y,strict=True))
def cosine(x,y):
    if not norm(x) or not norm(y):raise ValueError('undefined cosine')
    return dot(x,y)/(norm(x)*norm(y))

vectors={}
for path in sorted(k for k in files if k.startswith(base+'encodings/')):
    row=json.loads(files[path])
    key=row['encoding_id']
    assert path==base+'encodings/'+key+'.json'
    a,b=row['raw_vector'],row['unit_vector']
    assert len(a)==len(b)==512 and abs(norm(b)-1)<1e-6
    assert abs(norm(a)-row['raw_norm_float32'])<1e-5
    assert max(abs(x/row['raw_norm_float32']-y) for x,y in zip(a,b))<1e-6
    assert sum(row['batch']['attention_mask'])==row['trace']['kept_token_count']
    vectors[key]=row
assert len(vectors)==83
pairs=0
statuses=Counter()
for req in report['request_summaries']:
    item=get(req['path'][:-5])
    assert req['status']==item['status']
    statuses[item['status']]+=1
    if req['status']!='ok':
        assert not item['ranking'] and not item['all_scores']
        continue
    q=vectors[item['query_encoding_id']]
    assert q['trace']['space_id']==item['space_id']
    assert item['matrix_crosscheck']['max_absolute_difference']<1e-12
    ordered=sorted(item['all_scores'],key=lambda x:(-x['score'],x['doc_id']))
    assert ordered[:item['request']['top_k']]==item['ranking']
    for d in ordered:
        emb=vectors[d['encoding_id']]
        assert emb['trace']['space_id']==item['space_id']
        qv,dv=q['unit_vector'],emb['unit_vector']
        assert dot(qv,dv)==d['score']
        assert abs(l2(qv,dv)-(2-2*d['score']))<3e-6
        pairs+=1
assert pairs==317
sp=blocks[1]
first=get('lab87/S3-learner')['ranking'][0]
assert first['doc_id']==sp['chunk_id'] and first['score']==sp['score']
v=vectors[first['encoding_id']]
assert sp['full_vector_file']==base+'encodings/'+v['encoding_id']+'.json'
assert sp['encoder_input']==v['trace']['encoder_input'] and sp['raw_norm_float32']==v['raw_norm_float32']
assert math.isclose(sp['unit_norm_recomputed'],norm(v['unit_vector']),abs_tol=1e-12)
piece,=sp['token']['source_parts']
orig=files['labs/87-traceable-index/sources/ADDED-v1.md']
assert sha(orig)==piece['raw_sha256'] and orig[slice(*piece['raw_bytes'])].decode()==piece['text']=='率'
assert sp['encoder_input'][slice(*sp['token']['encoder_offset'])]=='率'
assert any(t['slice']=='率' and t['offset']==sp['token']['encoder_offset'] for t in v['trace']['token_rows'])
geom=get('inputs/geometry')
manual=geom['hand_reference']
query=geom['query']
docs={d['id']:d['vector'] for d in geom['documents']}
assert {k:dot(query,x) for k,x in docs.items()}==manual['raw_dot']
assert {k:l2(query,x) for k,x in docs.items()}==manual['raw_l2_squared']
for f,sign,k in [(dot,-1,'raw_dot'),(l2,1,'raw_l2_squared'),(cosine,-1,'cosine')]:
    assert sorted(docs,key=lambda d:(sign*f(query,docs[d]),d))==manual[k+'_rank']
try:cosine(query,[0,0])
except ValueError:pass
else:raise AssertionError('zero norm')
rotated=[dot(line,query) for line in geom['rotation']]
assert sorted(docs,key=lambda d:(-cosine(rotated,docs[d]),d))==manual['query_only_rotation_cosine_rank']
assert [sum(col[i]*flag for i,flag in enumerate(geom['attention_mask']))/2 for col in zip(*geom['hidden_states'])]==manual['masked_mean']
codes=re.findall(r'\x60{3}python\n(.*?)\x60{3}',page,re.S)
assert len(codes)==2
import numpy as np
env={'model_output':SimpleNamespace(last_hidden_state=np.array([geom['hidden_states']]))}
exec(compile(codes[0],'cls','exec'),env)
assert env['raw_vectors'].tolist()==[manual['cls']]
with TemporaryDirectory(prefix='first-hit-') as tmp:
    top=Path(tmp).resolve()
    write(top)
    (top/'first.py').write_text(codes[1],'utf8')
    out,_=checked(top,'first.py')
    assert out.splitlines()==['T05',projection['docs']['T05'],'512 512']
assert not top.exists()

def loss(s,positives,t):
    weights=[math.exp(v/t) for v in s]
    return math.log(sum(weights))-math.log(sum(weights[j] for j in positives))
assert abs(loss([2,1,0],[0],1)-.4076059644)<1e-10
cases={}
for n,both,t in product([1,2,4],[0,1],[1,.5]):
    s=[2,1,3,0][:n]
    pos=[0,2] if both and n==4 else [0]
    value=loss(s,pos,t)
    weights=[math.exp(z/t) for z in s]
    fractions=[z/sum(weights) for z in weights]
    mass=sum(fractions[j] for j in pos)
    gradient=[]
    for j,p in enumerate(fractions):
        analytic=(p-(p/mass if j in pos else 0))/t
        def shifted(h):
            row=s[:]
            row[j]+=h
            return loss(row,pos,t)
        diff=(shifted(1e-5)-shifted(-1e-5))/2e-5
        assert abs(diff-analytic)<1e-8
        gradient.append(analytic)
    assert abs(sum(gradient))<1e-12
    cases[f'{n}/{both}/{t}']=dict(mass=mass,loss=value,shares=fractions,gradient=gradient,positive=pos)
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(Path(str(reader)+'-89.json')),scores=projection,
    statuses=statuses,pairs=pairs,output=out.splitlines(),code=[sha(c.encode()) for c in codes],origin=piece['raw_bytes'])
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
