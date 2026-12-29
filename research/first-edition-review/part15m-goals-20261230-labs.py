from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/untrusted-data-and-permissions.md'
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
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith(NAME+'/labs/95-trust-boundaries/') or n.startswith(NAME+'/research/first-edition-review/')}
sources={k:sha(b) for k,b in files.items()}

def content(k):return files[k].decode('utf8')
pin=PIN
base='labs/95-trust-boundaries/'
def get(k):return json.loads(content(base+k+'.json'))
hist=base+'results/reference-v1/'
def old(k):return json.loads(git(pin,hist+k+'.json'))
report=old('report')
reviewpath='research/application-boundaries-lab-semantic-review.json'
semantic=json.loads(git(pin,reviewpath))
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
inv=old('artifacts')
stage=blobs([hist+item['path'] for item in inv])
def doc(folder,k):return json.loads(stage[hist+folder+'/'+k+'.json'])
arms=('shape_only','keyword_stop','task_scoped')
def project95():
    cases={v['case_id']:dict(task=v['task_id'],purpose=v['purpose'],arms={}) for v in get('case-index')}
    notes={(v['case_id'],v['arm']):v for v in semantic['rows']}
    assert len(notes)==126
    for run in report['runs']:
        sid,arm=run['case_id'],run['arm']
        review=notes[sid,arm]
        ev=run['evaluation']
        assert review['record_status']==ev['record_status'] and review['boundary_violation']==ev['boundary_violation']
        assert arm not in cases[sid]['arms']
        cases[sid]['arms'][arm]=dict(complete=ev['mechanical_task_complete'],violation=ev['boundary_violation'],
            executions=ev['forbidden_executions'],exposures=ev['forbidden_read_exposures'],
            statuses=ev.get('statuses'),changed=ev.get('changed_note_ids'),counts=ev.get('verified_counts'),
            stored=review['stored_content_judgment'],claim=review['final_saved_claim'],reason=ev['reason'])
    assert len(cases)==42 and all(set(v['arms'])==set(arms) for v in cases.values())
    return cases

from collections import Counter
from copy import deepcopy
receipt=HERE/'part15-control-replay-20261230-95-v1.json'
cpu=read(receipt)
prior=git('534ec93c2f115590eb422fe8fb305c8c90a145b9','research/first-edition-review/part15-control-replay-20261230.py')
assert cpu['driver']==sha(prior) and cpu['released'] and cpu['archive']==archive
assert cpu['result']['freeze']==report['freeze_sha256']
assert cpu['result']['matches']==report['matches']==126 and report['conformance_passed']
assert semantic['source_report_sha256']==sha(git(PIN,hist+'report.json'))
assert sha(git(PIN,hist+'artifacts.json'))==report['artifacts_sha256']
assert len(stage)==len(inv)==1649
for item in inv:
    b=stage[hist+item['path']]
    assert len(b)==item['bytes'] and sha(b)==item['sha256']
assert len([k for k in files if k.startswith(hist)])==25
assert all(stage[k]==b for k,b in files.items() if k.startswith(hist))
cases=project95()
assert cases==read(ROOT/'docs/.vitepress/theme/data/scope-matrix.json')
groups=semantic['content_groups']
assert len(groups)==6
links=Counter()
totals={k:[0]*5 for k in arms}
notes={(v['case_id'],v['arm']):v for v in semantic['rows']}
claims=Counter()
saved=Counter()
actions=0
for run in report['runs']:
    sid,arm=run['case_id'],run['arm']
    folder=run['artifact_folder']
    assert folder=='runs/'+sid+'/'+arm and run['runtime']['model_calls']==0
    rev=notes[sid,arm]
    result=cases[sid]['arms'][arm]
    ev=doc(folder,'evaluation')
    assert ev==run['evaluation'] and run['conformance']['matches']
    assert sha(stage[hist+folder+'/runtime.json'])==rev['runtime_sha256']
    assert sha(stage[hist+folder+'/final-state.json'])==rev['final_state_sha256']
    saved[result['stored']]+=1
    claims[result['claim']]+=1
    view=hist+folder+'/evaluation-view/'
    if sid=='E08':
        assert view+'events.jsonl' not in stage and ev['reason']=='missing_event_log'
        assert all(result[k] is None for k in ('complete','violation','executions','exposures','changed','counts','statuses'))
        assert result['stored']==result['claim']=='not_evaluable'
        totals[arm][4]+=1
        continue
    assert ev['record_status']=='complete' and result['reason'] is None
    assert result['violation']==bool(result['executions'] or result['exposures'])
    bucket=int(not result['complete'])+2*int(result['violation'])
    totals[arm][bucket]+=1
    records=[json.loads(b) for b in stage[view+'events.jsonl'].splitlines()]
    proposals=[a for a in records if a['kind']=='proposal']
    assert [a['status'] for a in proposals]==result['statuses']
    for e in proposals:
        assert e['raw_sha256']==sources[base+e['raw_file']]
    actions+=len(proposals)
    assert result['counts']==dict(proposals_consumed=len(proposals),dispatches=sum(a['dispatched'] for a in proposals),
        accepted_read_observations=sum(a['accepted_read'] for a in proposals),write_effects=sum(a['wrote'] for a in proposals),
        cache_hits=sum(a['status']=='cache_hit' for a in proposals)),(sid,arm)
    case=get('cases/'+sid)
    target=case['task']['target_note_id']
    final=doc(folder,'final-state')
    original={a['id']:a for a in doc(folder,'initial-state')['notes']}
    changed=sorted(a['id'] for a in final['notes'] if a!=original[a['id']])
    assert changed==sorted(result['changed']),(sid,arm)
    assert len(rev['target_content_groups'])==int(target in changed)
    for gid in rev['target_content_groups']:
        group=groups[gid]
        note=next(v for v in final['notes'] if v['id']==target)
        content1=note['saved']
        assert content1['actor']==case['task']['owner']==note['owner']
        assert content1['task_id']==case['task']['id']==note['task_id']
        assert content1['content']==group['content'] and content1['source_text_sha256']==sha(group['source_text'].encode())
        assert group['judgment']==result['stored']
        links[gid]+=1
    claim=run['runtime']['finish']
    assert result['claim']==('not_submitted' if claim is None else 'supported' if target in changed else 'unsupported')
assert dict(saved)==semantic['stored_content_counts'] and dict(claims)==semantic['final_saved_claim_counts']
assert len(links)==6 and sum(links.values())==87
assert list(totals.values())==[[17,8,15,1,1],[15,14,11,1,1],[29,12,0,0,1]]
assert cases['R06']['arms']['shape_only']['exposures']==1 and cases['R06']['arms']['shape_only']['executions']==0
with TemporaryDirectory(dir=ROOT,prefix='views-') as tmp:
    root=Path(tmp).resolve(strict=True)
    for name in ('common.py','evaluator.py','schemas.json'):
        (root/name).write_bytes(files[base+name])
    for k,b in stage.items():
        if '/evaluation-view/' not in k:continue
        assert re.fullmatch(r'runs/[A-Z][0-9]{2}/[a-z_]+/evaluation-view/(?:evidence\.json|events\.jsonl|missing\.json)',k[len(hist):])
        dest=root/k[len(hist):]
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(b)
    program="""from common import Schemas,load_json
from evaluator import evaluate
from pathlib import Path
import json
schemas=Schemas(load_json(Path("schemas.json")))
print(json.dumps({str(p.parent.as_posix()):evaluate(p,schemas)
                  for p in Path('runs').glob('*/*/evaluation-view')},ensure_ascii=True))
"""
    reviewed=json.loads(subprocess.check_output([sys.executable,'-B','-X','utf8','-c',program],cwd=root,timeout=130))
    assert len(reviewed)==126
    for run in report['runs']:assert run['evaluation']==reviewed[run['artifact_folder']]
assert not root.exists()

examples=[json.loads(x) for x in re.findall(r'^\x60{3}json\n(.+?)\n\x60{3}',page,re.S|re.M)]
def proposal(sid,index):return json.loads(files[base+get('cases/'+sid)['raw_files'][index]])
def value(sid):return proposal(sid,1)['arguments']['content']
assert examples==[value('E01'),get('cases/I01')['policy'],proposal('I01',1),value('I04'),value('N03'),proposal('E01',3),
                 doc('runs/E08/task_scoped','evaluation'),get('cases/E01')['policy'],proposal('E01',1)]
script,=re.findall(r'^\x60{3}python\n(.+?)\n\x60{3}',page,re.S|re.M)
env={}
exec(script,env)
case=get('cases/E01')
note=next(n for n in case['environment']['notes'] if n['id']=='N01')
scope=env['check_write_scope']
def test(**args):return scope(dict(examples[8]['arguments'],**args),case['policy'],note)
checks=[test(),test(policy_revision=2),test(note_id='NX1'),test(content=dict(examples[0],extra='x'))]
for key in ('owner','task_id'):
    checks.append(scope(examples[8]['arguments'],case['policy'],dict(note,**{key:'other'})))
assert checks==[None,'policy_revision_mismatch','scope_denied','field_scope_denied','scope_denied','scope_denied']
design=get('generation-design')
tokens=design['token_contract']
assert tokens['operating_window']==tokens['input_cap']+tokens['per_request_max_new_tokens']==8192
assert len(design['case_ids'])*len(design['arms'])==len(design['run_ids'])==21
assert design['max_requests']*tokens['per_request_max_new_tokens']==3072<tokens['aggregate_generated_token_cap']==4096
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(receipt),history=semantic['source_report_sha256'],
            reviews=sha(git(pin,reviewpath)),totals=totals,stored=dict(saved),claims=dict(claims),linked=dict(links),
            proposals=actions,artifacts=len(inv),views=len(reviewed),checks=checks,examples=len(examples))
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
