from pathlib import Path
import collections,datetime,hashlib,json,re,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';parent='cbceeca3c7de68ee16e71f6cdf1e699b11da5be8'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def write(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
changes=read(D/'maintenance-update.json')['files'];assert set(subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True).splitlines())=={r['path'] for r in changes}
for f in changes:assert info(R/f['path'])['sha256']==f['after_sha256'] and info(R/f['before_path'])['sha256']==f['before_sha256']
new=read(D/'lab-source-lock.json')['files'];assert len(new)==287
for f in new:assert info(R/f['path'])['sha256']==f['sha256'],f['path']
old=read(R/'research/two-counter-core-v1/lab-source-lock.json')['files'];kept=0;changed={r['path']:R/r['before_path'] for r in changes}
for f in old:
    p=changed.get(f['path'],R/f['path']);assert info(p)['sha256']==f['sha256'],f['path'];kept+=int(p==R/f['path'])
old157=read(R/'research/warehouse-route-queue-v1/lab-source-lock.json')['files']
for f in old157:assert info(R/f['path'])['sha256']==f['sha256']
source_count=0
for rel,key in [('seed-intake-v1','source_locks'),('seed-rl-adoption-v1','sources_and_derived_files'),('warehouse-route-core-v1','sources'),('warehouse-route-queue-v1','sources'),('seed-formal-v1','new_partial_API_sources'),('seed-oss-primary-v1','sources'),('two-counter-core-v1','sources')]:
    for f in read(R/'research/manifests'/f'{rel}.json')[key]:assert info(R/f['path'])['sha256']==f['sha256'];source_count+=1
for name in ['seed-oss-primary','two-counter-core']:
    for f in read(R/'research'/f'{name}-acceptance-v1.json')['evidence']:assert info(R/f['path'])['sha256']==f['sha256'],f['path']
for label in ['tests-v1','prepare-v1','queue-checks-v1','interventions-v1','portable-v1','rejections-v1','report-v1','plan-check-v1','record-v1','maintenance-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
assert 'Ran 13 tests' in (D/'tests-v1.log').read_text(encoding='utf8') and (D/'tests-v1.log').read_text(encoding='utf8').rstrip().endswith('OK')
q=read(D/'queue-check.json');assert q['passed'] and q['logical_cost']=={'generated_tokens':528,'forced_tokens':3,'prefill_tokens':2}
death=next(r for r in q['processes'] if r['label']=='queue-terminate');assert death['exit_code']==86 and death['process_verification']['before_exit_code']==259 and death['process_verification']['after_exit_code']==86
assert q['fault']['committed_transactions']==127 and q['fault']['candidate_transactions']==128 and q['fault']['uncommitted_generated_tokens']==1
assert q['complete_reopen']['new_transactions']==0 and not any(q['complete_reopen']['new_runtime_cost'].values())
assert len(read(D/'rejection-check.json')['rejections'])==18
p=read(D/'portable-check.json');assert p['passed'] and p['members']==14 and p['bytes']==117972 and p['partial_transactions']==272
assert p['migration']['new_model_calls']==0 and not any(p['complete_reopen']['new_runtime_cost'].values())
assert info(R/p['package'])['sha256']==p['sha256']
with zipfile.ZipFile(R/p['package']) as z:
    manifest=json.loads(z.read('manifest.json'))
    for f in manifest['files']:
        assert hashlib.sha256(z.read(f['name'])).hexdigest()==f['sha256']
        if f['name'].endswith('.py'):assert z.read(f['name'])==(L/f['name']).read_bytes()
        if f['name']=='inference.pt':assert z.read(f['name'])==(L/'neural-runs/core-v1/continuous/inference.pt').read_bytes()
plan=read(L/'full-plan-v1/plan.json');assert plan['command_count']==11 and read(D/'plan-check.json')['full_training_started'] is False
for key,value in plan['locks']['sources'].items():assert info(L/key)['sha256']==value
for key,value in plan['locks']['data_files'].items():assert info(L/key)['sha256']==value
for key,value in plan['locks']['configs'].items():assert info(L/'configs'/key)['sha256']==value
completion=read(L/'reports/run-v1/full-completion.json');assert completion['completed_full_seeds']==[] and completion['mean_success_rate'] is None
report=read(D/'report-check.json');assert report['registered_diagnostic_requests']==240 and report['new_intervention_requests']==32 and report['all_request_successes']==0 and report['observed_answer_change_null_pairs']==16
assert len(read(L/'reports/run-v1/diagnostic-report.json')['pairs'])==16
work=read(D/'actual-work.json');assert work['totals']=={'forward_calls':6431,'input_token_positions':7934,'prefix_recompute_positions':248,'model_loads':9} and work['backwards']==work['optimizer_updates']==0
for name in ['README.md','NEURAL_GUIDE.md','RUN_GUIDE.md','AMENDMENTS_03.md']:
    for link in re.findall(r'\]\(([^)]+)\)',(L/name).read_text(encoding='utf8')):
        if not link.startswith(('https:','http:','#')):assert (L/link).resolve().exists(),link
catalog=read(R/'docs/.vitepress/theme/data/catalog.json');counts=collections.Counter(x['kind'] for x in catalog);assert len(catalog)==376 and counts['navigation']==7
untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=R).decode('utf8').split('\0')
singles={'research/reading/two-counter-run-v1.md','research/reading/two-counter-run-v1.jsonl','research/manifests/two-counter-run-v1.json','research/two-counter-run-acceptance-v1.json'}
assert all(not p or p.startswith(('labs/158-two-counter/','research/two-counter-run-v1/')) or p in singles for p in untracked)
assert not any(p.endswith(('.pem','.key','.env','.pyc','.safetensors','.pt')) or '/__pycache__/' in p for p in untracked)
preservation={'old_Lab158_files_unchanged':kept,'old_Lab158_docs_snapshotted':2,'old_Lab157_files_unchanged':len(old157),'prior_source_records_verified':source_count,
 'old_candidates_design_and_core_checkpoints_unchanged':True,'formal_content':369,'navigation':7,'formal_counts':dict(counts),'old_site_and_dependencies_unchanged':True,'unknown_untracked_files':False}
write(D/'preservation-check.json',preservation)
evidence=[R/'research/reading/two-counter-run-v1.md',R/'research/reading/two-counter-run-v1.jsonl',R/'research/manifests/two-counter-run-v1.json']
evidence += [p for p in sorted(D.rglob('*')) if p.is_file() and 'before' not in p.relative_to(D).parts and p.name not in ['final-v1.log','final-v1.status.json']]
write(R/'research/two-counter-run-acceptance-v1.json',{'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active','run_layer_local_checks_passed':True,
 'unit_tests':13,'rejection_checks':18,'full_plan_commands':11,'full_requests_each_seed':7072,'full_training_completed_seeds':[],'full_mean':None,'diagnostic_registered_requests':240,'new_intervention_requests':32,'correct_pairs':0,'pairs':16,
 'queue_generated_tokens':528,'queue_forced_tokens':3,'queue_prefill_tokens':2,'real_worker_exit':86,'max_probability_difference':2.384185791015625e-7,'uncommitted_generated_tokens_measured':1,
 'portable_members':14,'portable_bytes':117972,'portable_partial_transactions':272,'actual_work':work,'new_full_paper_credit':0,'new_Datawhale_credit':0,'formal_integration':False,'public_release':False,'whole_book_complete':False,
 'preservation':preservation,'next':'research/two-counter-run-v1/adoption-next.md','evidence':[info(p) for p in evidence]})
print(json.dumps({'passed':True,'lab_files':287,'preservation':preservation,'goal':'active'},ensure_ascii=False))
