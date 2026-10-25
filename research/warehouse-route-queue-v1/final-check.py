from pathlib import Path
import ast,datetime,hashlib,json,re,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';sys.path.insert(0,str(L))
from route_io import write_json
from neural_state import load_state,tree_hash
from run_plan import verify_plan
from prefix_queue import policies,validate_state,outputs
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
parent='cb3012bb40ba8ae74ffdb33f0b823e905025fa17';assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
maint=json.loads((D/'maintenance-update.json').read_text(encoding='utf8'))['files'];allowed={x['path'] for x in maint}
assert set(subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True,encoding='utf8').splitlines())==allowed
for f in maint:
    assert info(R/f['path'])['sha256']==f['after_sha256'];assert hashlib.sha256((D/'before'/f['path']).read_bytes()).hexdigest()==f['before_sha256']
old=json.loads((R/'research/warehouse-route-core-v1/lab-source-lock.json').read_text(encoding='utf8'))['files']
for f in old:
    p=R/f['path']
    if f['path'] in {'labs/157-warehouse-route/README.md','labs/157-warehouse-route/NEURAL_GUIDE.md'}:p=D/'before'/f['path']
    assert hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256'],str(p)
old_accept=json.loads((R/'research/warehouse-route-core-acceptance-v1.json').read_text(encoding='utf8'))
for f in old_accept['evidence']:assert info(R/f['path'])['sha256']==f['sha256']
source_count=0
for rel,key in [('seed-intake-v1','source_locks'),('seed-rl-adoption-v1','sources_and_derived_files'),('warehouse-route-core-v1','sources'),('warehouse-route-queue-v1','sources')]:
    m=json.loads((R/'research/manifests'/f'{rel}.json').read_text(encoding='utf8'))
    for f in m[key]:assert info(R/f['path'])['sha256']==f['sha256'];source_count+=1
plan=json.loads((L/'plans/full-cpu-v1.json').read_text(encoding='utf8'));assert verify_plan(plan)
manifest,known=policies(L/'queue-policies-v1/manifest.json')
tasks=[json.loads(x) for x in (L/'data-v1/diagnostic/test/inputs.jsonl').read_text(encoding='utf8').splitlines()]
states=[load_state(L/'queues/version-v2'/case/'state.pt') for case in ['continuous','split','fault']]
assert len({tree_hash(s) for s in states})==1
for s in states:
    validate_state(s,tasks,s['signature'],known)
    for name,h in s['signature']['sources'].items():assert info(L/name)['sha256']==h
assert outputs(states[0],tasks,manifest)[2]==json.loads((L/'queues/version-v2/continuous/summary.json').read_text(encoding='utf8'))
for label in ['snapshots-v1','controls-v1','controls-v2','analysis-v1','queue-checks-v2','portable-v1','record-v1','maintenance-v1']:
    assert json.loads((D/(label+'.status.json')).read_text(encoding='utf8'))['exit_code']==0,label
assert json.loads((D/'queue-checks-v1.status.json').read_text(encoding='utf8'))['exit_code']==1
actual=json.loads((D/'queue-self-terminate-v2.status.json').read_text(encoding='utf8'))
assert actual['exit_code']==86 and actual['actual_worker_verification']['actual_worker_terminal_exit']==86
assert actual['actual_worker_verification']['actual_worker_pid']!=actual['actual_worker_verification']['launcher_pid']
assert 'Ran 11 tests' in (D/'controls-v2.log').read_text(encoding='utf8')
portable=json.loads((D/'portable-check.json').read_text(encoding='utf8'));assert len(portable['rejections'])==10 and portable['package_members']==15
replay=json.loads((D/'probability-replay.json').read_text(encoding='utf8'));assert replay['audited_tokens_including_discarded']==56 and replay['maximum_logprob_error']==0.
links=0
for p in [L/'README.md',L/'NEURAL_GUIDE.md',L/'QUEUE_GUIDE.md',L/'AMENDMENTS_03.md',D/'adoption-next.md',R/'research/reading/warehouse-route-queue-v1.md']:
    for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
        if not link.startswith(('https:','http:','#')):assert (p.parent/link.split('#')[0]).resolve().exists(),link;links+=1
for p in [*L.glob('*.py'),*D.glob('*.py')]:ast.parse(p.read_text(encoding='utf8'))
untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=R).decode('utf8').split('\0')
prefixes=('labs/157-warehouse-route/','research/warehouse-route-queue-v1/')
singles={'research/reading/warehouse-route-queue-v1.md','research/reading/warehouse-route-queue-v1.jsonl','research/manifests/warehouse-route-queue-v1.json','research/warehouse-route-queue-acceptance-v1.json'}
assert all(not p or p.startswith(prefixes) or p in singles for p in untracked)
assert not any('.references/' in p or '__pycache__/' in p or p.endswith(('.env','.pem','.key')) for p in untracked)
assert subprocess.check_output(['git','check-ignore','.references/warehouse-route-queue-v1/python-msvcrt.html'],cwd=R,text=True).strip()
preservation={'old_lab_files':len(old),'old_lab_changed_with_snapshots':['README.md','NEURAL_GUIDE.md'],
 'old_stage_evidence_files':len(old_accept['evidence']),'total_verified_upstream_source_or_derived_files':source_count,
 'formal_docs_changed':False,'formal_content':366,'navigation':7,'local_links':links,'unexpected_untracked':False}
write_json(D/'preservation-check.json',preservation)
files=[info(p) for p in sorted(L.rglob('*')) if p.is_file()]
write_json(D/'lab-source-lock.json',{'files':files,'failure_evidence_retained':True,'notes':'Includes prior complete failed-rename .tmp checkpoint payloads and current failed fault-gate artifacts.'})
evidence=[R/'research/reading/warehouse-route-queue-v1.md',R/'research/reading/warehouse-route-queue-v1.jsonl',R/'research/manifests/warehouse-route-queue-v1.json']
evidence += [p for p in sorted(D.rglob('*')) if p.is_file() and 'before' not in p.relative_to(D).parts]
write_json(R/'research/warehouse-route-queue-acceptance-v1.json',{'date':'2026-10-26','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':parent,'goal':'active','run_layer_checks_passed':True,'ready_for_formal_integration':True,'formal_acceptance':False,
 'formal_content':366,'navigation':7,'full_plan_jobs':21,'full_plan_commands':147,'full_completed_seeds':[],
 'queue_tests':11,'rejection_cases':10,'queue_complete_state_match':True,'actual_worker_terminal_exit':86,
 'queue_committed_tokens':56,'discarded_prefix_tokens':8,'queue_successes':0,'queue_denominator':8,
 'probability_replay_tokens':56,'max_logprob_error':0.,'group_sampled_responses':64,'group_sampled_tokens':296,
 'group_strict_successes':0,'group_flawed_positive_rewards':9,'strict_retained_groups':0,'flawed_retained_groups':7,
 'new_full_paper_reading_credit':0,'new_Datawhale_credit':0,'public_release':False,'whole_book_complete':False,
 'next':'research/warehouse-route-queue-v1/adoption-next.md','preservation':preservation,'evidence':[info(p) for p in evidence]})
print(json.dumps({'preservation':preservation,'lab_files':len(files),'max_file_bytes':max(x['bytes'] for x in files)},ensure_ascii=False))
