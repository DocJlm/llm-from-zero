from pathlib import Path
import ast,datetime,hashlib,json,re,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';sys.path.insert(0,str(L))
from route_io import write_json
from neural_state import load_state,tree_hash
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
parent='b3c03373e487e4350e7d17b3a4884348a70b8d6d';assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
maint=json.loads((D/'maintenance-update.json').read_text(encoding='utf8'))['files'];allowed={r['path'] for r in maint}
changed=set(subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True,encoding='utf8').splitlines());assert changed==allowed,changed
for x in maint:
    assert info(R/x['path'])['sha256']==x['after_sha256']
    assert hashlib.sha256((D/'before'/x['path']).read_bytes()).hexdigest()==x['before_sha256']
old_lab=json.loads((R/'research/seed-rl-adoption-v1/lab-source-lock.json').read_text(encoding='utf8'))['files']
for x in old_lab:
    if x['path']=='labs/157-warehouse-route/README.md':assert hashlib.sha256((D/'before'/x['path']).read_bytes()).hexdigest()==x['sha256']
    else:assert info(R/x['path'])['sha256']==x['sha256'],x['path']
old_accept=json.loads((R/'research/seed-rl-adoption-acceptance-v1.json').read_text(encoding='utf8'))
for x in old_accept['evidence']:assert info(R/x['path'])['sha256']==x['sha256'],x['path']
new_manifest=json.loads((R/'research/manifests/warehouse-route-core-v1.json').read_text(encoding='utf8'))
for x in new_manifest['sources']:assert info(R/x['path'])['sha256']==x['sha256']
for m in ['research/manifests/seed-intake-v1.json','research/manifests/seed-rl-adoption-v1.json']:
    obj=json.loads((R/m).read_text(encoding='utf8'));rows=obj.get('source_locks',obj.get('sources_and_derived_files'))
    for x in rows:assert info(R/x['path'])['sha256']==x['sha256']
for mode in ['sft','ppo-exact','ppo-flawed']:
    a=load_state(L/'runs/core-v3'/(mode+'-continuous')/'checkpoint.pt');b=load_state(L/'runs/core-v3'/(mode+'-split')/'checkpoint.pt')
    assert tree_hash(a)==tree_hash(b)
    for name,h in a['contract']['sources'].items():assert info(L/name)['sha256']==h,name
    for rel,h in a['contract']['data'].items():assert info(L/'data-v1/diagnostic'/rel)['sha256']==h,rel
    assert a['step']==12 and a['best_metric'][0]==0
for label in ['prepare-v1','mechanisms-v1','atomic-v2','atomic-v3','inspect-failure-v1','inspect-failure-v2','diagnostics-v3','recovery-v3','portable-v3','record-v1','maintenance-v1']:
    assert json.loads((D/(label+'.status.json')).read_text(encoding='utf8'))['exit_code']==0,label
for label in ['diagnostics-v1','diagnostics-v2']:assert json.loads((D/(label+'.status.json')).read_text(encoding='utf8'))['exit_code']==1
links=0
for p in [L/'README.md',L/'NEURAL_GUIDE.md',L/'AMENDMENTS_02.md',D/'adoption-next.md',R/'research/reading/warehouse-route-core-v1.md']:
    for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
        if not link.startswith(('http:','https:','#')):assert (p.parent/link.split('#')[0]).resolve().exists(),link;links+=1
for p in [*L.glob('*.py'),*D.glob('*.py')]:ast.parse(p.read_text(encoding='utf8'))
for p in (L/'configs').glob('*.json'):json.loads(p.read_text(encoding='utf8'))
untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=R).decode('utf8').split('\0')
prefixes=('labs/157-warehouse-route/','research/warehouse-route-core-v1/')
singles={'research/reading/warehouse-route-core-v1.md','research/reading/warehouse-route-core-v1.jsonl','research/manifests/warehouse-route-core-v1.json','research/warehouse-route-core-acceptance-v1.json'}
assert all(not p or p.startswith(prefixes) or p in singles for p in untracked)
assert not any('.references/' in p or '__pycache__/' in p or p.endswith(('.env','.pem','.key')) for p in untracked)
assert subprocess.check_output(['git','check-ignore','.references/warehouse-route-core-v1/transformer.py'],cwd=R,text=True).strip()
preservation={'old_lab_files':len(old_lab),'old_lab_changed_with_snapshot':['README.md'],'other_old_lab_bytes_unchanged':True,
 'old_stage_evidence_files':len(old_accept['evidence']),'old_seed_source_locks':43,'old_VAPO_source_and_derived':29,
 'formal_docs_changed':False,'formal_content':366,'navigation':7,'local_markdown_links':links,'unexpected_untracked':False}
write_json(D/'preservation-check.json',preservation)
files=[info(p) for p in sorted(L.rglob('*')) if p.is_file()]
write_json(D/'lab-source-lock.json',{'files':files,'retained_failure_temp_payloads':[
 'labs/157-warehouse-route/runs/core-v1/ppo-exact-continuous/checkpoint.pt.tmp',
 'labs/157-warehouse-route/runs/core-v2/ppo-flawed-split/checkpoint.pt.tmp'],
 'note':'Two .tmp files are verified complete failed-rename checkpoint payloads, deliberately retained as evidence.'})
evidence=[R/'research/reading/warehouse-route-core-v1.md',R/'research/reading/warehouse-route-core-v1.jsonl',R/'research/manifests/warehouse-route-core-v1.json']
evidence += [p for p in sorted(D.rglob('*')) if p.is_file() and 'before' not in p.relative_to(D).parts]
write_json(R/'research/warehouse-route-core-acceptance-v1.json',{'date':'2026-10-26','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':parent,'goal':'active','neural_stage_checks_passed':True,'formal_acceptance':False,'formal_content':366,'navigation':7,
 'actor_parameters':261003,'critic_parameters':260353,'state_match_tensor_leaves':[353,633,633],
 'test_methods':12,'atomic_fault_injection_methods':4,'bad_checkpoint_rejections':12,'completed_reopens':3,
 'validation_successes':[0,0,0],'validation_denominator':8,'test_OOD_successes':[0,0,0],'test_OOD_denominator':16,
 'new_full_paper_reading_credit':0,'new_Datawhale_credit':0,'full_three_seed_training_executed':False,
 'event_queue_implemented':False,'actual_generation_queue_implemented':False,'public_release':False,'whole_book_complete':False,
 'next':'research/warehouse-route-core-v1/adoption-next.md','preservation':preservation,'evidence':[info(p) for p in evidence]})
print(json.dumps({'preservation':preservation,'lab_files':len(files),'lab_bytes':sum(x['bytes'] for x in files),'max_file_bytes':max(x['bytes'] for x in files)},ensure_ascii=False))
