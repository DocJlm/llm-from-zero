from pathlib import Path
import json,hashlib,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/146-mode-boundaries'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def put(p,v):
 with p.open('x',encoding='utf8') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
port1=read(D/'portability-check.json');port2=read(D/'portability-check-v2.json');assert port1['passed'] and port2['passed'];pack=read(D/'package-manifest-v2.json');assert sha(R/pack['archive'])==pack['sha256'] and len(pack['members'])==port2['member_count']==68 and pack['bytes']==336664
for row in pack['members']:assert sha(L/row['name'])==row['sha256']
with zipfile.ZipFile(R/pack['archive']) as z:
 assert z.testzip() is None
 for row in pack['members']:assert hashlib.sha256(z.read(row['name'])).hexdigest()==row['sha256']
checks={'data':'data-check-v2','protocol':'protocol-check-v1','model':'model-check-v2','cache':'cache-check-v1','routing':'routing-check-v1','reference':'reference-check-v1','scoring':'scoring-check-v2','recovery':'recovery-check-v2'}
for name,path in checks.items():assert read(L/path/'results.json')['passed']
assert read(D/'data-overlap-adoption-v2.json')['v2']['cross_split_normalized_prompt_groups']==0
totals={'root_forward_attempts':0,'root_forward_completed':0,'backward':0,'autograd_grad_calls':0,'optimizer_updates':0};runs=[]
for version in ['v1','v2']:
 x=read(L/('model-check-'+version)/'results.json');runs.append({'kind':'model_check','version':version,'counts':{k:x[k] for k in ['forward_attempts','forward_completed','backward','autograd_grad_calls','optimizer_updates']}});totals['root_forward_attempts']+=x['forward_attempts'];totals['root_forward_completed']+=x['forward_completed'];totals['backward']+=x['backward'];totals['autograd_grad_calls']+=x['autograd_grad_calls']
x=read(L/'cache-check-v1/results.json');totals['root_forward_attempts']+=x['forward_attempts'];totals['root_forward_completed']+=x['forward_completed'];runs.append({'kind':'cache_check','counts':{'forward_attempts':x['forward_attempts'],'forward_completed':x['forward_completed']}})
def add_train(label,x):
 totals['root_forward_attempts']+=x['forward_calls'];totals['root_forward_completed']+=x['forward_calls'];totals['backward']+=x['backward_calls'];totals['optimizer_updates']+=x['optimizer_updates_this_invocation'];runs.append({'kind':'train','label':label,'forward':x['forward_calls'],'backward':x['backward_calls'],'updates':x['optimizer_updates_this_invocation'],'final_step':x['step']})
def add_gen(label,x):
 n=x['forward_calls_this_invocation'];totals['root_forward_attempts']+=n;totals['root_forward_completed']+=n;runs.append({'kind':'generate','label':label,'forward_this_invocation':n,'cumulative_tokens':x['generated_tokens_cumulative']})
for version,port in [('v1',port1),('v2',port2)]:
 for name in ['train-full-','train-paused-','train-resumed-']:add_train(name+version,read(L/(name+version)/'summary.json'))
 for name in ['generate-full-','generate-paused-','generate-resumed-']:add_gen(name+version,read(L/(name+version)/'summary.json'))
 add_train('isolated-'+version,read(L/('recovery-check-'+version)/'isolated-training/summary.json'));add_gen('isolated-'+version,read(L/('recovery-check-'+version)/'isolated-generation/summary.json'));add_train('portable-'+version,port['actual_neural_runs']['training']);add_gen('portable-'+version,port['actual_neural_runs']['generation'])
assert totals=={'root_forward_attempts':678,'root_forward_completed':677,'backward':34,'autograd_grad_calls':6,'optimizer_updates':30},totals
execution={'totals_including_superseded_v1_and_both_portable_runs':totals,'runs':runs,'direct_FeedForward_comparison_calls':9,'independent_per_row_FFN_component_calls':90,'component_reference_count_derivation':'Sum(valid_positions*(1+top_k)) over9 routing comparison cases; does not double count internal components of root Model calls','longest_continuous_training_updates':6,'full_1000_step_training_executed':False,'GPU_executed':False,'neural_source':'Original Lab146 random small models only','new_upstream_model_weights':False,'new_dependencies':0,'new_agents':0,'API_generation_calls':0,'fees':0};put(D/'execution-summary.json',execution)
files=sorted(p for p in L.rglob('*') if p.is_file() and p.suffix not in ['.pt','.pyc','.tmp'] and '__pycache__' not in p.parts);put(D/'lab-file-index.json',[rec(p) for p in files]);put(D/'local-checkpoint-index.json',{'scope':'Own tensors retained locally, not in portable source/data package or Git staging; summaries and payload hashes preserved','files':[rec(p) for p in sorted(L.rglob('*.pt'))]})
groups=read(R/'research/hunyuan-dense-a13b-code-v1/preservation-check.json')['old_cache']+[{'batch':'hunyuan-dense-a13b-code-v1'}];n=0
for group in groups:
 rows=read(R/'research'/group['batch']/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256']
 n+=len(rows)
assert n==1698
for p,count in [('research/expert-cache-lab-v1/lab-file-index.json',72),('research/hunyuan-large-formal-v1/final-source-lock.json',84)]:
 rows=read(R/p);assert len(rows)==count
 for row in rows:assert sha(R/row['path'])==row['sha256']
for batch in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1','hunyuan-dense-a13b-intake-v1','hunyuan-dense-a13b-code-v1']:
 for row in read(R/'research'/batch/'final-draft-source-lock.json'):assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs/145-expert-cache'],cwd=R).strip()
put(D/'cache-file-index.json',[]);put(D/'preservation-check.json',{'passed':True,'old_cache':groups,'old_cache_files':n,'Lab145_files':72,'latest_formal_source_files':84,'five_prior_draft_source_locks_unchanged':True,'docs_and_old_lab_tracked_bytes_unchanged':True,'old_v1_lab_evidence':'data-overlap-adoption-v2.json'})
put(D/'package-adoption.json',{'adopted':rec(R/pack['archive']),'adopted_manifest':rec(D/'package-manifest-v2.json'),'adopted_portable_validation':rec(D/'portability-check-v2.json'),'superseded':{'archive':rec(D/'lab146-mode-boundaries-v1.zip'),'manifest':rec(D/'package-manifest.json'),'mechanical_checks_passed_but_data_not_adopted':True,'reason':'5cross-split initial-quadruple groups and20normalized prompt groups; fixedv2 and reran affected experiments'},'old_package_and_original_files_retained':True,'private_backup_only':True})
put(R/'research/manifests/mode-boundaries-lab-v1.json',{'date':'2026-10-24','parent_commit':read(D/'start.json')['parent_commit'],'lab':'labs/146-mode-boundaries','lab_file_index':rec(D/'lab-file-index.json'),'adopted_dataset':rec(L/'data-v2/MANIFEST.json'),'adopted_package':rec(R/pack['archive']),'upstream_source_metadata':rec(L/'source-contracts.json'),'sources_note':rec(L/'SOURCES.md'),'execution':rec(D/'execution-summary.json'),'new_upstream_downloads':0,'new_upstream_full_read_credit':0,'new_Datawhale_credit':0,'formal_integration':False})
print({'passed':True,'lab_files':len(files),'counts':totals,'package_members':68,'package_bytes':336664,'old_cache_files':1698})
