from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/fusion-and-reranking.md'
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
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith(tuple(NAME+'/labs/'+str(n)+'-' for n in range(87,91)))}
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
    questions={}
    documents={}
    source={q['id']:q for q in get('inputs/lab90/queries')}
    for q in ('Q01','Q04','Q08'):
        budgets={}
        for name in ('shallow','main','deep'):
            x=get('requests/toy-learner-'+q+'-'+name)
            req=x['request']
            assert req['rrf_c']==60 and req['actor_id']=='learner' and x['status']=='ok'
            assert req['query']==source[q]['text']
            hits=[]
            for row in x['reranked']:
                key=row['doc_id']
                raw=row['source']['text']
                assert 'learner' in row['source']['allow_groups'] and documents.setdefault(key,raw)==raw
                pair=get('pairs/'+row['pair_id'])['trace']
                assert pair['document']==raw
                hits.append(dict(id=key,score=row['logit'],removed=pair['document_tokens_removed']))
            budgets[name]=dict(routes=x['routes'],limits=[req[k] for k in ('lexical_k','dense_k','pool_k','return_k')],
                               pool=[c['doc_id'] for c in x['rerank_pool']],hits=hits,final=[c['doc_id'] for c in x['final']])
        questions[q]=dict(text=source[q]['text'],support=[k for k in source[q]['supporting_documents_before_acl'] if k in documents],
                          budgets=budgets)
    assert len(documents)==10
    return dict(questions=questions,documents=dict(sorted(documents.items())))

import math
from collections import Counter
from itertools import product
stem=HERE/'part15-ranking-replay-20261230'
cpu=read(Path(str(stem)+'-90.json'))
assert cpu['released'] and cpu['offline'] and cpu['driver']==digest(stem.with_suffix('.py'))
assert cpu['stats']==dict(forward_batches=24,scored_pairs=71,cache_hits=75)
assert cpu['counts']==dict(upstream=191,requests=35) and len(cpu['differences'])==7
folder='labs/90-fusion-reranking/'
base=folder+'results/reference-v1/'
def get(k):return json.loads(files[base+k+'.json'])
report=get('report')
assert sha(files[base+'report.json'])==cpu['original_report'] and not report['dense_model_rerun']
for art in report['artifacts']:
    blob=files[base+art['path']]
    assert sha(blob)==art['sha256'] and len(blob)==art['bytes']
assert len(report['artifacts'])==316 and len(get('invalid-results'))==47
assert all(r['code'] and r['before']==r['after'] for r in get('invalid-results'))
assert get('inputs/lab90/training-design')['status']=='design_only_not_executed'
assert files[base+'inputs/upstream/labs/88-lexical-retrieval/retrieval.py']==files['labs/88-lexical-retrieval/results/reference-v1/inputs/retrieval.py']
projection=project(get)
assert projection==read(ROOT/'docs/.vitepress/theme/data/fusion-path.json')
blocks=list(map(json.loads,re.findall(r'\x60{3}json\n(.*?)\x60{3}',page,re.S)))
assert len(blocks)==3
chain=get('requests/lab87-S3-learner-main')
assert chain['request']['query']=='学习率'
assert [d['source']['body']['source']['doc_id'] for d in chain['final']]==['ADDED','CODE','C01']
assert 'learning_rate = 0.25' in chain['final'][1]['source']['search_text']
part=chain['final'][2]['source']['body']
assert part['source']['source_revision']=='card-v2' and [part['start_byte'],part['end_byte']]==[30,117]
c01=files['labs/87-traceable-index/results/reference-v1/inputs/sources/C01-card-v2.md']
assert sha(c01)==part['raw_sha256'] and c01[30:117].decode().replace('\r\n','\n')==part['text']
assert '学习率：0.1。' in part['text'] and 'C01-card-v2.md' in page
source=get('requests/toy-learner-Q01-main')
assert blocks[1]==source['request']
assert blocks[2]==dict(query=source['request']['query'],status=source['status'],
    rerank_pool=[x['doc_id'] for x in source['rerank_pool']],
    final=[dict(doc_id=x['doc_id'],logit=x['logit'],text=x['source']['text']) for x in source['final']])
pairs={}
for k in sorted(files):
    if not k.startswith(base+'pairs/'):continue
    pair=json.loads(files[k])
    assert k==base+'pairs/'+pair['pair_id']+'.json'
    pairs[pair['pair_id']]=pair
    t=pair['trace']
    assert t['query_tokens_removed']==0 and t['full_length']==len(t['full_tokens'])
    assert t['kept_length']==len(t['tokens'])<=512
    assert t['full_length']-t['kept_length']==t['document_tokens_removed']
    for side in (0,1):
        complete=[v['id'] for v in t['full_tokens'] if v['sequence_id']==side]
        kept=[v['id'] for v in t['tokens'] if v['sequence_id']==side]
        assert kept==complete[:len(kept)]
        assert len(complete)-len(kept)==(t['document_tokens_removed'] if side else 0)
assert len(pairs)==71
d=get('pair-diagnostics')
for row in d:assert pairs[row['pair_id']]['logit']==row['logit']
clip,=[pairs[r['pair_id']] for r in d if r['id']=='truncated-negative-tail']
t=clip['trace']
assert blocks[0]==dict(query=t['query'],document_codepoints=len(t['document']),document_utf8_sha256=sha(t['document'].encode()),
    document_tail=t['document'][-20:],full_length=t['full_length'],kept_length=t['kept_length'],
    document_tokens_removed=t['document_tokens_removed'],logit=clip['logit'])
assert t['full_tokens'][-2]['raw_slice_at_native_offset']=='否'
assert t['tokens'][-2]['native_offset']==[494,495] and t['document_tokens_removed']==26

def fuse(rows,c):
    assert all(len(row)==len(set(row)) for row in rows)
    keys=set().union(*rows)
    parts={key:[F(1,c+row.index(key)+1) for row in rows if key in row] for key in keys}
    return [(key,list(map(str,parts[key])),str(sum(parts[key]))) for key in sorted(keys,key=lambda k:(-sum(parts[k]),k))]

statuses=Counter()
uses=0
for row in report['requests']:
    r=get(row['path'][:-5])
    req=r['request']
    assert r['status']==row['status']
    statuses[r['status']]+=1
    if r['status']=='rejected':
        assert r['state_before']==r['state_after'] and r['code']==row['code']
        continue
    assert r['current_view_rechecked']
    path=r['dense_source']['path']
    assert sha(files[path])==r['dense_source']['sha256'] and json.loads(files[path])==r['dense_saved']
    order=sorted(r['dense_saved']['all_scores'],key=lambda x:(-x['score'],x['doc_id']))
    assert r['routes']['dense']==[x['doc_id'] for x in order[:req['dense_k']]]
    assert r['routes']['lexical']==[x['doc_id'] for x in r['lexical']['response']['ranked'][:req['lexical_k']]]
    expected=fuse([r['routes']['lexical'],r['routes']['dense']],req['rrf_c'])
    actual=[(v['doc_id'],[y['fraction'] for y in v['contributions']],v['fraction']) for v in r['fusion']]
    assert actual==expected
    assert r['rerank_pool']==r['fusion'][:req['pool_k']]
    assert sorted(x['doc_id'] for x in r['rerank_pool'])==sorted(x['doc_id'] for x in r['reranked'])
    assert r['reranked']==sorted(r['reranked'],key=lambda x:(-x['logit'],x['doc_id']))
    assert r['final']==r['reranked'][:req['return_k']]
    for hit in r['reranked']:
        pair=pairs[hit['pair_id']]
        assert pair['logit']==hit['logit'] and pair['trace']['query']==req['query']
        text=hit['source']['text'] if 'text' in hit['source'] else hit['source']['search_text']
        assert pair['trace']['document']==text and sha(text.encode())==hit['text_sha256']
        uses+=1
assert uses+len(d)==71+75
routes=[['T01','T02','T03'],['T05','T03','T01']]
cases={f'{c}/{dup}':fuse(routes+routes[:dup],c) for c,dup in product([0,1,2,60],[0,1])}
assert cases['0/1'][-1][-1]==cases['0/1'][-2][-1]=='1'
assert cases['60/0'][0][-1]=='124/3843'
losses=[]
for z,y in [(0,1),(2,0),(-2,1),(1000,0)]:
    p=1/(1+math.exp(-z))
    loss=max(z,0)-z*y+math.log1p(math.exp(-abs(z)))
    fields=f'| {z} | {y} | {p:.6f} | {loss:.6f} | {p-y:.6f} |'
    assert fields in page
    losses.append([p,loss,p-y])
codes=re.findall(r'\x60{3}python\n(.*?)\x60{3}',page,re.S)
outputs=[]
with TemporaryDirectory(prefix='fusion-') as tmp:
    top=Path(tmp).resolve()
    write(top)
    for path,code in zip([top/folder,top],codes,strict=True):
        (path/'example.py').write_text(code,'utf8')
        text,_=checked(top,str((path/'example.py').relative_to(top)))
        outputs.append(text.splitlines())
    assert outputs[0]==[f"{c} {[r[0] for r in cases[str(c)+'/0']]}" for c in [0,1,60]]
    assert outputs[1][0]=='T05 '+str(blocks[2]['final'][0]['logit'])
assert not top.exists()
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(Path(str(stem)+'-90.json')),scores=projection,
          snippets=[sha(c.encode()) for c in codes],outputs=outputs,pair_uses=uses,diagnostics=len(d),statuses=statuses,
          losses=losses,truncated=sum(v['trace']['truncated'] for v in pairs.values()))
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
