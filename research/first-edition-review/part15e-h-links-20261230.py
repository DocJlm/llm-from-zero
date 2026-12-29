"""Check Part XV's index, retrieval, and reranking chain using the pinned Git snapshot."""
from importlib import import_module
from part10_audit import BASE
from part11_proof import *
from unittest.mock import patch
from collections import Counter

if not __debug__:raise ValueError('Enable assertions')
version='ddd69f6dcc99b7d3c940ca93219d445f26b52e4e'
inputs={}
used=set()
tests=set()
counts=Counter()
for i in range(4,8):
    stem='part15'+chr(97+i)+'-goals-20261230'
    audit=import_module(stem+'-check')
    prefix=HERE.relative_to(ROOT).as_posix()+'/'+stem
    tests.update(audit.TESTS)
    page=read(HERE/(stem+'-site.json'))
    assert not page['errors'] and page['released'] and not page['uploaded']
    assert all(v[2]==1501+i and v[-1]==0 for v in page['visits'])
    text=(HERE/(stem+'.md')).read_text('utf8')
    counts.update(goals=sum(s.startswith('| [') for s in text.splitlines()),visits=len(page['visits']),
                  states=len(page['states']),links=len(page['links']))
    for k,v in page['inputs'].items():
        assert inputs.setdefault(k,v)==v and digest(ROOT/k)==v
    for ext in ['-site.json','-site.js','-labs.json','-check.py','.md']:used.add(prefix+ext)
    if '--individual' in sys.argv:
        subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/(stem+'-check.py'))],cwd=ROOT,check=True)
used.add('research/first-edition-review/part15-ranking-replay-20261230.md')
print(counts,len(inputs),len(tests),len(set(inputs)|used),flush=True)

from io import BytesIO
from zipfile import ZipFile
from fractions import Fraction
review={i:read(HERE/('part15'+chr(97+i)+'-goals-20261230-labs.json')) for i in range(4,8)}
pack=review[4]['archive']
assert all(o['archive']==pack for o in review.values())
data=git(version,pack['path'])
assert sha(data)==pack['sha256'] and len(data)==pack['bytes']
def combine(flows):
    voters={}
    for ids in flows.values():
        for rank,key in enumerate(ids,1):
            voters[key]=voters.get(key,Fraction())+Fraction(1,60+rank)
    return sorted(voters,key=lambda k:(-voters[k],k))
labels=['87-traceable-index','88-lexical-retrieval','89-retrieval-vectors','90-fusion-reranking']
with ZipFile(BytesIO(data)) as z:
    assert z.testzip() is None and len(z.namelist())==1238
    def path(n,path):
        return 'application-retrieval/labs/'+labels[n-87]+'/results/reference-v1/'+path
    def fetch(n,key):
        return json.loads(z.read(path(n,key+'.json')))
    manifest=fetch(87,'inputs/source-manifest')['sources']
    covered=Counter()
    for i in range(4):
        root=f'stages/S{i}/'
        raw=fetch(87,root+'index')
        index={r['chunk_id']:r for r in raw['chunks']}
        for actor in ['learner','teacher','visitor']:
            case=f'S{i}-{actor}'
            query=fetch(87,root+'candidate-pools')[actor]
            pool=set(query['chunk_ids'])
            assert len(pool)==len(query['chunk_ids']) and pool<=set(index)
            sparse=fetch(88,'lab87/'+case+'/response')
            sparse_view=fetch(88,'lab87/'+case+'/view')
            dense=fetch(89,'lab87/'+case)
            dense_view=fetch(89,dense['view_path'][:-5])['view']
            final=fetch(90,'requests/lab87-'+case+'-main')
            assert final['common_view']==dense_view and final['dense_saved']==dense
            assert pool==set(sparse_view['documents'])=={row['doc_id'] for row in dense_view['candidates']}
            for doc in dense_view['candidates']:
                chunk=index[doc['doc_id']]
                assert doc['search_text']==chunk['search_text']==sparse_view['documents'][doc['doc_id']]['search_text']
            for req in [sparse['request'],dense['request'],final['request']]:
                assert req['actor_id']==actor and req['query']=='学习率'
                assert req['index_id']==raw['index_id'] and req['policy_id']==raw['policy_id']
            lexical=final['lexical']['response']
            assert sparse['request']['top_k']==50 and lexical['request']==dict(sparse['request'],top_k=4)
            assert {**sparse,'request':lexical['request'],'top':sparse['ranked'][:4]}==lexical
            routes=final['routes']
            assert routes['lexical']==[d['doc_id'] for d in sparse['ranked'][:4]]
            assert routes['dense']==[d['doc_id'] for d in dense['ranking'][:4]]
            assert set().union(*routes.values())<=pool
            assert final['request']['rrf_c']==60 and [d['doc_id'] for d in final['fusion']]==combine(routes)
            assert final['rerank_pool']==final['fusion'][:6]
            assert final['final']==final['reranked'][:3]
            returned=[]
            for item in final['final']:
                chunk=index[item['doc_id']]
                assert chunk==item['source'] and item['doc_id'] in pool
                source=chunk['body']['source']
                returned.append(source['doc_id'])
                doc,=[m for m in manifest if m['source']==source]
                body=z.read(path(87,'inputs/sources/'+doc['path']))
                assert sha(body)==doc['raw_sha256']==chunk['body']['raw_sha256']
                parts=[]
                for s in item['source_parts']:
                    if s['kind']=='synthetic_separator':
                        assert s==dict(kind='synthetic_separator',text='\n')
                    else:
                        assert s['source']==source and s['raw_sha256']==sha(body)
                        start,end=s['raw_bytes']
                        assert body[start:end].decode().replace('\r\n','\n').replace('\r','\n')==s['text']
                        covered['spans']+=1
                    parts.append(s['text'])
                assert ''.join(parts)==chunk['search_text']
            expected=[] if actor=='visitor' else (['ADDED','CODE','C01'] if i else
                ['CODE','C01','NOTES'] if actor=='learner' else ['CODE','MIRROR-C01','C01'])
            assert returned==expected
            covered.update(queries=1,candidates=len(pool),returned=len(returned))
    assert covered['candidates']==115 and covered['queries']==12 and covered['returned']==24 and covered['spans']==49
    print('Across labs',covered,flush=True)

assert len(inputs)==54 and len(tests)==9
assert counts==dict(goals=20,visits=16,states=1688,links=8)
with patch.object(BASE,'REVISION',version):
    frozen=dict(BASE.frozen_files(set(inputs)|used))
assert len(frozen)==67 and all(sha(data)==digest(ROOT/k) for k,data in frozen.items())
fingerprint=sha(''.join(f'{digest(ROOT/k)}  {k}\n' for k in sorted(frozen)).encode())
assert fingerprint=='967a78facbab7dc7e2df52b74873e9de55012fdf0b230e6aa2b3c5aa8293f05d'
print(fingerprint,flush=True)
subprocess.run(['node',str(Path(__file__).with_suffix('.mjs'))],cwd=ROOT,check=True)
if '--node' in sys.argv:
    subprocess.run(['node','--test','--test-concurrency=2','--test-reporter=tap',*sorted(tests)],cwd=ROOT,check=True)
