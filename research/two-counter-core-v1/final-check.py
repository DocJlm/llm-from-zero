from pathlib import Path
import collections,datetime,hashlib,json,re,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';parent='afa077609f0bffab6caf54db3b69975dec3ae521'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def write(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
maint=read(D/'maintenance-update.json')['files'];allowed={f['path'] for f in maint}
assert set(subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True).splitlines())==allowed
for f in maint:
    assert info(R/f['path'])['sha256']==f['after_sha256'];assert info(D/'before'/f['path'])['sha256']==f['before_sha256']
lock=read(D/'lab-source-lock.json')['files'];assert len(lock)==180
for f in lock:assert info(R/f['path'])['sha256']==f['sha256'],f['path']
old_lab=read(R/'research/two-counter-data-v1/lab-source-lock.json')['files'];old_kept=0
for f in old_lab:
    source=D/'before'/f['path'] if f['path']=='labs/158-two-counter/README.md' else R/f['path']
    assert info(source)['sha256']==f['sha256'];old_kept+=int(source==R/f['path'])
old157=read(R/'research/warehouse-route-queue-v1/lab-source-lock.json')['files']
for f in old157:assert info(R/f['path'])['sha256']==f['sha256']
source_records=0
for rel,key in [('seed-intake-v1','source_locks'),('seed-rl-adoption-v1','sources_and_derived_files'),('warehouse-route-core-v1','sources'),('warehouse-route-queue-v1','sources'),('seed-formal-v1','new_partial_API_sources'),('seed-oss-primary-v1','sources')]:
    for f in read(R/'research/manifests'/f'{rel}.json')[key]:assert info(R/f['path'])['sha256']==f['sha256'];source_records+=1
for f in read(R/'research/manifests/two-counter-core-v1.json')['sources']:assert info(R/f['path'])['sha256']==f['sha256']
for name in ['seed-oss-primary','two-counter-data']:
    for f in read(R/'research'/f'{name}-acceptance-v1.json')['evidence']:assert info(R/f['path'])['sha256']==f['sha256'],f['path']
for label in ['mechanisms-v1','prepare-v1','train-continuous-v1','train-first5-v1','train-resume7-v1','recovery-v1','noop-v1','outputs-v1','portable-v1','replay-v1','record-v1','maintenance-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
mechanism=read(D/'mechanisms-v1.json');assert mechanism['passed'] and mechanism['test_methods']==17
recovery=read(D/'recovery-check.json');assert recovery['passed'] and recovery['tensor_leaves_exact']==137 and recovery['primitive_leaves_exact']==961 and len(recovery['bad_checkpoint_rejections'])==16
assert read(D/'noop-check.json')['passed']
output=read(D/'neural-output-check.json');assert len(output['conditions'])==13 and all(r['successes']==r['format_successes']==0 and r['denominator']==16 for r in output['conditions'])
replay=read(D/'probability-replay.json');assert replay['passed'] and replay['replayed_generated_token_logprobs']==19559 and replay['max_abs_error']<3e-6
portable=read(D/'portable-check.json');assert portable['passed'] and portable['members']==12 and portable['neural_input_rows']==416 and portable['cli_matches'] and portable['policy_forgery_rejections']==16
assert info(R/portable['package'])['sha256']==portable['package_sha256']
with zipfile.ZipFile(R/portable['package']) as z:
    m=json.loads(z.read('manifest.json'))
    for f in m['members']:
        assert hashlib.sha256(z.read(f['name'])).hexdigest()==f['sha256']
        if f['name'].endswith('.py'):assert z.read(f['name'])==(L/f['name']).read_bytes()
        if f['name']=='inference.pt':assert z.read(f['name'])==(L/'neural-runs/core-v1/continuous/inference.pt').read_bytes()
actual=read(D/'actual-work.json');assert actual['model_forward_calls']==68575 and actual['model_input_token_positions']==131156 and actual['backward_calls']==103 and actual['optimizer_updates']==24
contracts=[read(L/'neural-runs/core-v1'/n/'contract.json') for n in ['continuous','split']];assert contracts[0]==contracts[1]==read(D/'preparation.json')['diagnostic_contract']
for name,value in contracts[0]['sources'].items():assert info(L/name)['sha256']==value,name
for name,value in contracts[0]['data'].items():assert info(L/'data-v1/diagnostic'/name)['sha256']==value,name
for file in ['README.md','NEURAL_GUIDE.md','AMENDMENTS_02.md']:
    for link in re.findall(r'\]\(([^)]+)\)',(L/file).read_text(encoding='utf8')):
        if not link.startswith(('http:','https:','#')):assert (L/link).resolve().exists(),link
catalog=read(R/'docs/.vitepress/theme/data/catalog.json');counts=collections.Counter(r['kind'] for r in catalog);assert len(catalog)==376 and counts['navigation']==7
untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=R).decode('utf8').split('\0')
singles={'research/reading/two-counter-core-v1.md','research/reading/two-counter-core-v1.jsonl','research/manifests/two-counter-core-v1.json','research/two-counter-core-acceptance-v1.json'}
assert all(not p or p.startswith(('labs/158-two-counter/','research/two-counter-core-v1/')) or p in singles for p in untracked)
assert not any(p.endswith(('.pem','.key','.env','.pyc','.safetensors')) or '/__pycache__/' in p for p in untracked)
own_weights=[p for p in untracked if p.endswith('.pt')];assert len(own_weights)==5 and all(p.startswith('labs/158-two-counter/neural-runs/core-v1/') for p in own_weights)
assert subprocess.check_output(['git','check-ignore','.references/two-counter-core-v1/context7-1.json'],cwd=R,text=True).strip()
preservation={'old_Lab158_files_unchanged':old_kept,'old_Lab158_README_snapshotted':True,'old_Lab157_files_unchanged':len(old157),'prior_Seed_source_records_verified':source_records,
 'old_candidates_and_design_unchanged':True,'formal_content':369,'navigation':7,'formal_counts':dict(counts),'old_site_and_dependencies_unchanged':True,'new_own_checkpoint_files':len(own_weights),'unknown_untracked_files':False}
write(D/'preservation-check.json',preservation)
evidence=[R/'research/reading/two-counter-core-v1.md',R/'research/reading/two-counter-core-v1.jsonl',R/'research/manifests/two-counter-core-v1.json']
evidence += [p for p in sorted(D.rglob('*')) if p.is_file() and 'before' not in p.relative_to(D).parts and p.name not in ['final-v1.log','final-v1.status.json']]
write(R/'research/two-counter-core-acceptance-v1.json',{'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active','neural_core_and_recovery_verified':True,
 'parameters':25312,'mechanism_tests':17,'checkpoint_rejections':16,'exact_tensor_leaves':137,'exact_primitive_leaves':961,'validation_successes':0,'validation_denominator':8,
 'neural_conditions':13,'successes_each':0,'denominator_each':16,'probability_replay_tokens':19559,'probability_replay_max_abs_error':replay['max_abs_error'],
 'portable_members':12,'portable_bytes':112352,'portable_neural_input_rows':416,'portable_CLI_rows':16,'actual_work':actual,
 'full_training_completed_seeds':[],'output_queue_implemented':False,'formal_integration':False,'new_full_paper_credit':0,'new_Datawhale_credit':0,'public_release':False,'whole_book_complete':False,
 'preservation':preservation,'next':'research/two-counter-core-v1/adoption-next.md','evidence':[info(p) for p in evidence]})
print(json.dumps({'passed':True,'lab_files':180,'preservation':preservation,'goal':'active'},ensure_ascii=False))
