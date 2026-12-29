from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/task-state-and-memory.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='98b85f7b64967f3dc44f05bf949aa3cee39cbe6e'
NAME='assistant-workbook'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==1799022 and len(names)==len(set(names))==1057 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==5371410
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith(NAME+'/labs/94-task-state/') or n.startswith(NAME+'/research/first-edition-review/')}
sources={k:sha(b) for k,b in files.items()}

def content(k):return files[k].decode('utf8')
base='labs/94-task-state/'
def get(k):return json.loads(content(base+k+'.json'))
tr=json.loads(content('research/first-edition-review/part15-recovery-traces.json'))
hist=base+'results/reference-v2/'
pin=PIN
def old(path):return json.loads(git(pin,hist+path+'.json'))
from collections import Counter
import sqlite3
refs=old('report')
members=[hist+x['path'] for x in refs['artifacts']]
def blobs(paths):
    stream=BytesIO(subprocess.check_output(['git','cat-file','--batch'],input=''.join(pin+':'+k+'\n' for k in paths).encode()))
    output={}
    for key in paths:
        oid,kind,n=stream.readline().split()
        assert kind==b'blob'
        output[key]=stream.read(int(n))
        assert stream.read(1)==b'\n'
    assert not stream.read()
    return output
stage=blobs(members)
def load94(path):return json.loads(stage[hist+path+'.json'])
def result(id):return load94('scenarios/'+id+'/result')
def connect(id,which):
    db=sqlite3.connect(':memory:',autocommit=True)
    db.deserialize(stage[hist+'scenarios/'+id+'/'+which+'.sqlite3'])
    db.execute('PRAGMA query_only=ON')
    return db
from contextlib import closing
keys=['proposals_admitted','dispatches_reserved','recovery_sessions_reserved','receipt_queries_reserved','observations_accepted','validation_commits']
def project94():
    output={}
    for case in get('scenarios'):
        sid=case['id']
        if sid not in ['C%02d'%i for i in range(1,11)]+['O02','B01','U01']:continue
        res=result(sid)
        first,restart=res['execution']['workers']
        assert first['exit_code']==73 and first['messages'][-1]['kind']=='controlled_exit'
        commits=[m['seq'] for m in first['messages'] if m['kind']=='application_commit']
        last=max([1]+commits)
        with closing(connect(sid,'state')) as db:
            entries=[json.loads(row[0]) for row in db.execute('select event_json from events order by seq')]
        state=entries[last-1]['state_after']
        assert [msg['event_kind'] for msg in first['messages'] if msg['kind']=='application_commit']==[e['kind'] for e in entries[1:last]]
        assert [msg['event_kind'] for msg in restart['messages'] if msg['kind']=='application_commit']==[e['kind'] for e in entries[last:]]
        with closing(connect(sid,'tool')) as db:
            cards=db.execute('select count(*) from artifacts').fetchone()[0]
            receipts=db.execute('select count(*) from receipts').fetchone()[0]
        limit=case['limit_overrides'].get('dispatches_reserved',get('config')['limits']['dispatches_reserved'])
        output[sid]=dict(seq=last,phase=state['phase'],profile=case['tool_profile'],limit=limit,
            before=[state['counters'][k] for k in keys],after=[res['runtime_verified_counts'][k] for k in keys],
            tail=[e['kind'] for e in entries[last:]],boundary=first['messages'][-1]['boundary'],
            entries=res['checks']['tool_body_entries']['actual'],cards=cards,receipts=receipts,
            outcome=restart['result']['outcome'],code=restart['exit_code'])
    return output

receipt=HERE/'part15-control-replay-20261230-94.json'
cpu=read(receipt)
assert cpu['driver']==digest(HERE/'part15-control-replay-20261230.py')
assert cpu['archive']==archive and cpu['released'] and cpu['result']['status']=='passed'
assert refs['frozen_input_manifest_sha256']==cpu['result']['freeze']
assert refs['scenario_passed']==52 and len(refs['checks'])==14 and all(x['passed'] for x in refs['checks'])
assert len(stage)==1251 and sum(map(len,stage.values()))==8925749
for item in refs['artifacts']:
    b=stage[hist+item['path']]
    assert len(b)==item['bytes'] and sha(b)==item['sha256']
cases=project94()
assert len(cases)==13 and cases==read(ROOT/'docs/.vitepress/theme/data/recovery-choice.json')
assert tr==read(HERE/'part15-recovery-traces.json')
for row in tr:
    sid=row['case']
    c=cases[sid]
    with closing(connect(sid,'state')) as db:
        assert [kind for kind, in db.execute('select kind from events order by seq')]==row['events']
    assert row['exit_codes']==[73,c['code']] and row['cards']==c['cards'] and row['backend_receipts']==c['receipts']
    assert [row['queries'],row['dispatches'],row['accepted']]==[c['after'][i] for i in (3,1,4)]

def canonical(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
workers=Counter()
audited=Counter()
expected={x['id']:x for x in get('expectations')}
for scenario in get('scenarios'):
    sid=scenario['id']
    res=result(sid)
    assert res['passed'] and all(v['passed'] for v in res['checks'].values())
    assert res['checks']['outcome']['actual']==expected[sid]['outcome']
    sessions=res['execution']['workers']
    workers.update(w['exit_code'] for w in sessions)
    entered=sum(m['kind']=='tool_body_entry' for w in sessions for m in w['messages'])
    assert entered==res['checks']['tool_body_entries']['actual']
    with closing(connect(sid,'state')) as db:
        target=(scenario['owner_id'],scenario['task_id'])
        params=' WHERE owner_id=? AND task_id=?'
        if sid.startswith('E'):
            assert res['runtime_verified_counts'] is None and expected[sid]['outcome']=='state_integrity_error'
            audited['failed_authority']+=1
            continue
        seq,state,digest_state=db.execute('SELECT last_event_seq,state_json,state_sha256 FROM tasks'+params,target).fetchone()
        assert sha(state)==digest_state
        stream=db.execute('SELECT seq,kind,event_json,event_sha256 FROM events'+params+' ORDER BY seq',target)
        previous=None
        for n,(no,kind,b,checksum) in enumerate(stream,1):
            e=json.loads(b)
            assert no==n==e['seq'] and e['kind']==kind and e['previous_event_sha256']==previous
            assert e.pop('event_sha256')==checksum==sha(canonical(e))
            assert (e['owner_id'],e['task_id'])==target
            previous=checksum
            audited['events']+=1
        assert seq==n and json.loads(state)==e['state_after']
        audited['states']+=1
    if sid in ['C08','K04']:
        resumed=[m for w in sessions for m in w['messages'] if m['kind']=='checkpoint_restored' and m['action']=='replay_tail']
        assert any(m['reduced_event_seqs']==[2,3,4] for m in resumed)
assert workers=={73:35,2:25,0:30} and audited['states']==47 and audited['failed_authority']==5
judgments=Counter(v['expected_authored_semantics'] for v in get('manual-reviews'))
assert judgments==dict(supported=27,not_delivered=24,unsupported=1)
samples=[json.loads(x) for x in re.findall(r'^\x60{3}json\n(.+?)\n\x60{3}',page,re.M|re.S)]
assert samples[:2]==[dict(phase='terminal',saved=True),get('memories')[0]]
with closing(connect('S02','tool')) as db:
    card,=db.execute('select content_bytes from artifacts').fetchone()
    assert bytes.fromhex(result('S02')['diagnostic']['artifacts'][0]['content_hex'])==card
    assert json.loads(card)['answer']['claims']==[samples[2]]

from datetime import datetime
docs={d['doc_id']:d for d in get('corpus')['documents']}
actors={a['owner_id']:a['groups'] for a in get('actors')}
seen=0
messages=read(HERE/'message-visibility-20261228.json')
assert messages['archive']==archive['sha256']
for k,b in stage.items():
    if not k.startswith(hist+'checks/') or not k.endswith('.messages.json'):continue
    row=json.loads(b)
    who,task=row['owner_id'],row['task_id']
    revoked=k.endswith('-revoked.messages.json')
    allowed=[]
    rejected={}
    for note in get('memories'):
        mid=note['memory_id']
        assert note['text_sha256']==sha(note['text'].encode())
        doc=docs.get(note['source_doc_id'])
        if who!=note['owner_id']:reason='owner'
        elif task!=note['task_id']:reason='task'
        elif note['revoked'] or (revoked and mid=='M01'):reason='revoked'
        elif datetime.fromisoformat(note['observed_at'])>datetime.fromisoformat(get('config')['evaluation_time']):reason='time'
        elif note['source_doc_id'] is not None and (not doc or doc['revision']!=note['source_revision'] or
             sha(doc['text'].encode())!=note['source_text_sha256'] or not set(doc['allow_groups']).intersection(actors[who])):
            reason='source_current_and_visible'
        else:
            allowed.append(mid)
            continue
        rejected[mid]=reason
    assert row['included_memory_ids']==allowed and row['excluded_memory_reasons']==rejected,(k,allowed,rejected)
    assert len(canonical(row['messages']))==row['messages_utf8_bytes'] and sha(canonical(row['messages']))==row['messages_sha256']
    if who=='owner-A' and task=='TS01':
        m=row['condition']
        flag='revoked' if revoked else 'present'
        assert messages['common']+messages['history'][m]+[messages['last'][flag]]==row['messages']
        assert dict(mode=m,note=flag,count=len(row['messages']),bytes=row['messages_utf8_bytes'],sha256=row['messages_sha256']) in messages['runs']
    seen+=1
assert seen==15

scripts=re.findall(r'^\x60{3}python\n(.+?)\n\x60{3}',page,re.S|re.M)
assert len(scripts)==3
env={}
exec(scripts[0],env)
assert env['saved'] is False and env['card']['updates']==8
sql,=re.findall(r'^\x60{3}sql\n(.+?)\n\x60{3}',page,re.M|re.S)
assert scripts[2]=='os._exit(73)'
with TemporaryDirectory(dir=ROOT,prefix='tx-') as work:
    assert subprocess.run([sys.executable,'-B','-c','import os\n'+scripts[2]],cwd=work).returncode==73
    dbpath=Path(work)/'test.sqlite3'
    with closing(sqlite3.connect(dbpath,autocommit=True)) as con,closing(sqlite3.connect(dbpath,autocommit=True)) as other:
        con.execute('CREATE TABLE tasks (owner_id TEXT,task_id TEXT,last_event_seq INT,state_json TEXT,state_sha256 TEXT)')
        con.execute("INSERT INTO tasks VALUES('A','T',1,'initial','initial')")
        exec(scripts[1],dict(con=con))
        assert other.execute('SELECT last_event_seq FROM tasks').fetchone()==(1,)
        commits=scripts[1].replace('    # 写入同一阶段的事件、计数、回执与当前状态','    count=con.execute(sql,args).rowcount')
        def update(conn,block=commits):
            state=dict(con=conn,sql=sql,args=('new',sha(b'new'),'A','T'))
            exec(block,state)
            return state['count']
        try:update(con,commits.replace('    con.execute("COMMIT")','    raise RuntimeError("injected")'))
        except RuntimeError as e:assert str(e)=='injected'
        else:raise AssertionError('rollback path')
        assert not con.in_transaction and other.execute('SELECT last_event_seq FROM tasks').fetchone()==(1,)
        assert [update(con),update(other)]==[1,0]
        assert other.execute('SELECT last_event_seq FROM tasks').fetchone()==(2,)
assert not Path(work).exists()
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(receipt),history=sha(git(PIN,hist+'report.json')),
            artifacts=len(stage),workers=dict(workers),verified=dict(audited),judgments=dict(judgments),assemblies=seen,
            scores=dict(traces=tr,runs=messages['runs']),cas=[1,0],rollback=True,exit_code=73)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
