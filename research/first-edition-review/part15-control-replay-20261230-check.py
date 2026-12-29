"""Check four local offline runs and preserve the evidence of the initial recovery timeout."""
from pathlib import Path
from part11_proof import git,read,digest,sha,HERE
from io import BytesIO
from zipfile import ZipFile
import json
if not __debug__:raise ValueError('Enable assertions')
stem='part15-control-replay-20261230'
driver=HERE/(stem+'.py')
def load(suffix):return read(HERE/(stem+'-'+suffix+'.json'))
a,b,c=load('93'),load('94'),load('95-v1')
pin=a['pin']
assert b['pin']==c['pin']==pin and a['archive']==b['archive']==c['archive']
assert a['driver']==b['driver']==digest(driver)
assert all(r['released'] and r['helper']==digest(HERE/'part11_proof.py') and r['jsonschema']=='4.26.0' for r in (a,b,c))
prior=git('534ec93c2f115590eb422fe8fb305c8c90a145b9','research/first-edition-review/part15-control-replay-20261230.py')
assert sha(prior)==c['driver']
def unaffected(s):return (s.split(b'def check93(')[0],s.split(b'def check94(')[1])
assert unaffected(prior)==unaffected(driver.read_bytes())
raw=git(pin,a['archive']['path'])
assert sha(raw)==a['archive']['sha256'] and len(raw)==a['archive']['bytes']
assert sha(raw)+'  '+a['archive']['path'][12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
def get(k):return z.read('assistant-workbook/'+k)
x,y,w=[r['result'] for r in (a,b,c)]
first=load('94-first')
with ZipFile(BytesIO(raw)) as z:
    assert z.testzip() is None
    assert x['reference']==sha(get('labs/93-agent-control/results/reference-v1/report.json'))
    assert x['tests']==7 and x['artifacts']==639 and x['per_run_times_checked']==70
    assert x['invalid']==dict(cases=20,matches_design=20) and x['execution']['model_requests']==0
    assert git(first['pin'],a['archive']['path'])==raw and first['zip_sha256']==sha(raw) and first['scenario']=='N01'
    assert first['worker']['timed_out'] and first['worker']['exit_confirmed'] and first['worker']['cleanup_complete']
    limits=json.loads(get('labs/94-task-state/config.json'))['limits']
    assert first['limits']['worker_wall_ms']==limits['worker_wall_ms']==5000
    assert set(y['scenarios'])=={q['id'] for q in json.loads(get('labs/94-task-state/scenarios.json'))}
    assert y['status']=='passed' and len(y['scenarios'])==52 and y['supplementary']==14 and y['artifacts']==1251
    for row in y['implementation']:
        assert sha(get('labs/94-task-state/'+row['path']))==row['sha256']
    assert w['by_arm']==dict(shape_only=42,keyword_stop=42,task_scoped=42) and w['matches']==126
    assert w['parser']==10 and w['controls']==7 and w['artifacts']==1649 and w['model_calls']==0
    assert w['evidence']['E08']['record_status']=='unknown' and w['evidence']['E08']['reason']=='missing_event_log'
    cli=HERE/'part15-assistant-v9-20261230.py'
    v=read(cli.with_suffix('.json'))
    assert v['archive']==sha(raw) and v['pin']==pin and v['driver']==digest(cli)
    dist='dist/llm_study_assistant-0.1.0.dev1'
    assert sha(get(dist+'-py3-none-any.whl'))==v['wheel'] and sha(get(dist+'.tar.gz'))==v['source']
    assert v['same_receipt'] and v['committed_revision']==1 and v['changed_request']=='operation_conflict'
    assert v['temporary_released'] and not v['server'] and not v['model']
print('Lab93 70 runs, Lab94 52 cases after one timeout, Lab95 126 runs, Lab96 v9 CLI')
