"""Run only inside the temporary, installed reader environment."""
from llm_study_assistant.runtime import Runtime
from llm_study_assistant.jsonio import obj
from llm_study_assistant.resources import data
from pathlib import Path
from hashlib import sha256
import json,base64

def check(view,sample=None):
    a=view['attempt']
    c=view['check']
    p=view['packet']
    d=view['draft']
    assert a['attempt_id']==p['attempt_id']==c['attempt_id']
    assert a['check_id']==c['check_id'] and a['packet_id']==p['packet_id']==c['packet_id']
    assert a['request']['mode'] in ('extract','replay_fixture')
    assert (d is not None)==c['mechanical_pass']==(a['status']=='completed')
    if d:
        assert d['draft_id']==a['draft_id'] and d['check_id']==a['check_id']
        assert d['candidate_sha256']==c['candidate_sha256'] and d['packet_id']==a['packet_id']
    chain=[[x['layer'],x['status'],x['code']] for x in c['layers']]
    assert len(chain)==6
    failed=False
    for layer,state,reason in chain:
        if failed:assert state=='not_run'
        elif state=='rejected':failed=True
        else:assert state=='passed'
    assert failed!=c['mechanical_pass']
    art=app.read_attempt(a['attempt_id'],c['candidate_artifact_id'])['requested_artifact']
    b=base64.b64decode(art['body_base64'],validate=True)
    meta=art['metadata']
    assert sha256(b).hexdigest()==c['candidate_sha256']==meta['sha256']
    assert meta['complete'] and meta['attempt_id']==a['attempt_id'] and len(b)==meta['byte_count']
    if sample:assert b==base64.b64decode(sample['raw_base64'],validate=True)
    for e in p['evidence']:
        assert docs[e['doc_id']][e['start']:e['end']]==e['text']
    return dict(mode=a['request']['mode'],status=a['status'],stop=a['stop_reason'],transport=a['transport_state'],
                layers=chain,draft=d is not None,review=d['initial_review_state'] if d else None,
                size=len(b),sha256=sha256(b).hexdigest(),sources=[e['evidence_id'] for e in p['evidence']])

with Runtime(Path('samples'),initialize=True) as app:
    app.create_task(obj('task_create',operation_id='create-test',task_id='lab',title='原件与检查'))
    docs={d['doc_id']:d['text'] for d in data('course-pack','CorpusPack')['documents']}
    fixtures=data('replay-fixtures','ReplayLibrary')['fixtures']
    records={}
    ids=set()
    for fixture in fixtures:
        fid=fixture['fixture_id']
        action=obj('ask',request_id='view-'+fid,task_id='lab',query=fixture['query'],collections=fixture['collections'],
                   top_k=fixture['top_k'],mode='replay_fixture',fixture_id=fid)
        view=app.ask_wait(action)
        records[fid]=check(view,fixture)
        aid=view['attempt']['attempt_id']
        assert aid not in ids
        ids.add(aid)
        if fid=='receipt-duplicate-key':
            parent=aid
            assert app.read_attempt(parent)['check']==view['check']
    assert len(ids)==len(records)==12
    current=app.recompute_wait(obj('recompute',request_id='current',source_attempt_id=parent,mode='extract'))
    assert current['attempt']['attempt_id'] not in ids and current['attempt']['parent_attempt_id']==parent
    assert current['attempt']['request'].get('fixture_id') is None
    records['recompute']=check(current)
    assert records['recompute']['mode']=='extract' and records['recompute']['draft']
    assert app.read_attempt(parent)['attempt']['status']=='failed'
    with Path('samples.json').open('x',encoding='utf8',newline='\n') as f:
        f.write(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
    print([(k,v['status'],v['stop']) for k,v in records.items()])
