"""Check Part XV's first ten lessons and the retrieval-to-evaluation chain using the pinned Git snapshot."""
from importlib import import_module
from part10_audit import BASE
from part11_proof import *
from unittest.mock import patch
from collections import Counter

if not __debug__:raise ValueError('Enable assertions')
version='db1652e627f9d908f58daf6520c32a7f87b9bf66'
inputs={}
used=set()
tests=set()
counts=Counter()
for i in range(10):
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
used.add('research/first-edition-review/part15-evidence-replay-20261230.md')
used.update(tests)
print(counts,len(inputs),len(tests),len(set(inputs)|used),flush=True)

from io import BytesIO
from zipfile import ZipFile
prefix='application-retrieval'
archive=git(version,'docs/public/labs/'+prefix+'/'+prefix+'.zip')
assert sha(archive)==read(HERE/'part15-evidence-replay-20261230.json')['archive']['sha256']
z=ZipFile(BytesIO(archive))
def raw(k):return z.read(prefix+'/'+k)
def obj(k):return json.loads(raw('labs/92-rag-evaluation/'+k+'.json'))
def bound(spec):
    b=raw(spec['path'])
    assert len(b)==spec['bytes'] and sha(b)==spec['sha256']
    return b
def display(k):return read(ROOT/'docs/.vitepress/theme/data'/(k+'.json'))
audit=display('retrieval-audit')
ground=display('grounded-trace')
cases={c['case_id']:c for c in obj('cases')['cases']}
report=obj('results/reference-v1/report')
reviews={r['response_id']:r for r in obj('manual-reviews')['reviews']}
labels={row['case_id']:row for row in obj('qrels')['labels']}
events=Counter()
for cid,case in cases.items():
    events['cases']+=1
    row=audit[cid]
    labels_by_id={a['record_id']:a for a in labels[cid]['items']}
    assert row['actor']==case['actor_id'] and row['query']==case['query'].strip()
    if case['retrieval_source']:
        saved=json.loads(bound(case['retrieval_source']))
        assert saved['request']['actor_id']==case['actor_id'] and saved['request']['query']==case['query']
        assert saved['status']==case['retrieval_status']
        events['retrieval_cases']+=1
        if saved['status']=='rejected':assert not row['order']
        else:assert [v['doc_id'] for v in saved['final']]==row['order']['final']
    if not case['packet_source']:
        assert cid=='C05' and not row['answers']
        continue
    packet=json.loads(bound(case['packet_source']))
    events['packets']+=1
    assert packet['packet_id']==case['packet_id'] and packet['request']['request_id']==case['packet_request_id']
    assert packet['status']==row['packet']==case['packet_status']
    assert [e['record_id'] for e in packet['registry']]==(row['groups']['packet_registry'] or [])
    for e in packet['registry']:
        events['passages']+=1
        assert sha(e['text'].encode())==e['text_sha256']==labels_by_id[e['record_id']]['text_sha256']
        if case['retrieval_source']:
            source=saved['final'][e['saved_final_position']]
            assert source['doc_id']==e['record_id'] and source['source']['text']==e['text']
            assert source['record_sha256']==e['record_sha256'] and source['source']['revision']==e['source_revision']
            events['from_final']+=1
for resp in obj('response-selection')['responses']:
    cid,fid=resp['case_id'],resp['response_id']
    check=json.loads(bound(resp['check']))
    assert sha(bound(resp['raw']))==check['raw_sha256']==reviews[fid]['raw_sha256']
    assert resp['check']['sha256']==reviews[fid]['check_sha256']
    assert resp['packet_id']==check['packet_id']==cases[cid]['packet_id']==reviews[fid]['packet_id']
    assert resp['request_id']==check['request_id']==cases[cid]['packet_request_id']
    status,accepted=audit[cid]['answers'][fid]
    assert check['status']==resp['saved_protocol_status']==status
    events['selected']+=1
    if accepted is not None:events['reviewed']+=1
    if fid in ground:
        sample=ground[fid]
        assert sample['status']==status and sample['request']==check['request_id']
        assert sample['response']==json.loads(bound(resp['raw']))
        assert (sample['review'] is not None)==(accepted is not None)
        events['shared']+=1
for arm,record in zip(obj('control-specs')['controls'],report['controls'],strict=True):
    cid=arm['case_id']
    assert arm['evaluation_id']==cases[cid]['evaluation_id'] and arm['parent_packet_id']==cases[cid]['packet_id']
    assert arm['design_id']==record['design_id'] and arm['control_id']==record['control_id']
    assert [e['record_id'] for e in arm['evidence']]==record['record_ids']
    assert not arm['generation_executed'] and arm['model_output'] is None and arm['input_tokens'] is None
    for e in arm['evidence']:
        label=next(a for a in labels[cid]['items'] if a['record_id']==e['record_id'])
        assert sha(e['text'].encode())==label['text_sha256']
        events['control_passages']+=1
    events['designs']+=1
print(events,flush=True)
assert events==dict(control_passages=31,designs=24,passages=20,selected=20,from_final=17,
                    cases=13,packets=12,shared=12,retrieval_cases=11,reviewed=10)

assert len(inputs)==139 and len(tests)==21
assert counts==dict(goals=52,visits=40,states=3044,links=24)
with patch.object(BASE,'REVISION',version):
    frozen=dict(BASE.frozen_files(set(inputs)|used))
assert len(frozen)==179 and all(sha(data)==digest(ROOT/k) for k,data in frozen.items())
fingerprint=sha(''.join(f'{digest(ROOT/k)}  {k}\n' for k in sorted(frozen)).encode())
assert fingerprint=='66fb84b23e5cadf5f9800b47c1a24481bf01349255ead9fd4f717df8020a8b11'
print(fingerprint,flush=True)
subprocess.run(['node',str(Path(__file__).with_suffix('.mjs'))],cwd=ROOT,check=True)
if '--node' in sys.argv:
    subprocess.run(['node','--test','--test-concurrency=2','--test-reporter=tap',*sorted(tests)],cwd=ROOT,check=True)
