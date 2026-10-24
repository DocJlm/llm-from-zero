from pathlib import Path
import json,hashlib,zipfile,subprocess,sys,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/151-preserve-edits';T=R/'tmp/pe151-recovery-v1';U=T/'outside/151-preserve-edits'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p,base=R):return {'path':p.relative_to(base).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def read(p):return json.loads(p.read_bytes())
def is_tensor(p):return any(s.startswith('.pt') for s in p.suffixes)
T.mkdir(parents=True,exist_ok=False);archive=T/'151-preserve-edits-runtime.zip';files=[]
for p in sorted(L.rglob('*')):
    if p.is_file() and not is_tensor(p) and '__pycache__' not in p.parts:
        assert p.suffix not in {'.pyc','.safetensors','.bin'};files.append(rec(p,L))
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for r in files:z.write(L/r['path'],'151-preserve-edits/'+r['path'])
outside=T/'outside';outside.mkdir();root=outside.resolve()
with zipfile.ZipFile(archive) as z:
    assert len(z.infolist())==len(files)
    for info in z.infolist():
        target=(outside/info.filename).resolve();assert root in target.parents and not target.exists();z.extract(info,outside)
for r in files:assert rec(U/r['path'],U)==r
log=D/'package-workflow-process.log';start=time.perf_counter();cmd=[sys.executable,'-B','-X','utf8',str(U/'verify-workflow.py'),'--data',str(U/'data-v1'),'--out',str(U/'w')]
with log.open('xb') as f:p=subprocess.run(cmd,cwd=U,stdout=f,stderr=subprocess.STDOUT)
elapsed=time.perf_counter()-start;assert p.returncode==0,'outside workflow failed; inspect preserved process/stage logs'
w=U/'w';result=read(w/'result.json');assert result['passed']
assert result['views_manifest_sha256']==sha(L/'views-v1/manifest.json')
local_training=read(L/'results/training-check-v1/result.json');assert result['training_payloads']=={x['arm']:x['payload_sha256'] for x in local_training['comparisons']}
assert result['training_physical']==local_training['physical_execution']
local_gen=read(L/'results/generation-check-v2/result.json');external_gen=read(w/'generation/result.json');assert external_gen['passed'] and external_gen['physical_model_work']==local_gen['physical_model_work']
assert external_gen['cache_vs_full']==local_gen['cache_vs_full'] and external_gen['paired_oracle_and_rollout_second_request_ids']==local_gen['paired_oracle_and_rollout_second_request_ids']
for a,b in zip(local_gen['recovery_comparisons'],external_gen['recovery_comparisons']):
    assert {k:v for k,v in a.items() if k!='container_hash_differences'}=={k:v for k,v in b.items() if k!='container_hash_differences'}
assert len(local_gen['recovery_comparisons'])==len(external_gen['recovery_comparisons'])==13
local_runs={r['name']:r for r in local_gen['runs']};external_runs={r['name']:r for r in external_gen['runs']};assert set(local_runs)==set(external_runs)
comparisons=[]
for name in local_runs:
    a,b=local_runs[name],external_runs[name];assert a['summary']['payload_sha256']==b['summary']['payload_sha256'],name
    pa=Path(a['folder']);pb=Path(b['folder']);assert sha(pa/'read-audit.json')==sha(pb/'read-audit.json'),name+' read log'
    left=[json.loads(x) for x in (pa/'predictions.jsonl').read_bytes().splitlines()];right=[json.loads(x) for x in (pb/'predictions.jsonl').read_bytes().splitlines()];assert len(left)==len(right)
    for x,y in zip(left,right):
        assert {k:v for k,v in x.items() if k!='raw_file_sha256'}=={k:v for k,v in y.items() if k!='raw_file_sha256'}
        assert sha(pa/x['image'])==sha(pb/y['image'])
        for root,row in [(pa,x),(pb,y)]:assert sha(root/row['raw_file'])==row['raw_file_sha256']
    comparisons.append({'name':name,'payload_equal':True,'read_log_equal':True,'completed_raw_value_hash_and_PNG_equal':len(left)})
for arm in ['text','clean','noisy']:
    for suffix in ['full','prefix','resume']:
        a=L/'results/training-check-v1'/(arm+'-'+suffix);b=w/'training'/(arm+'-'+suffix)
        for name in ['state-tree.json','read-audit.json','training-log.json','validation-history.json']:assert sha(a/name)==sha(b/name),(arm,suffix,name)
local_eval=read(L/'results/evaluation-check-v2/result.json');external_eval=read(w/'evaluation/result.json')
for key in ['file_protocol_checks','primary_request_count','primary_counts','paired_oracle_and_rollout']:assert external_eval[key]==local_eval[key]
for a,b in zip(local_eval['fixtures'],external_eval['fixtures']):
    assert {k:v for k,v in a.items() if k!='errors'}=={k:v for k,v in b.items() if k!='errors'}
    assert [x.split(':',1)[0] for x in a['errors']]==[x.split(':',1)[0] for x in b['errors']]
for name in ['text-full','clean-full','noisy-full','text-cached','clean-cached','oracle','rollout']:
    assert sha(L/'results/evaluation-check-v2'/name/'result.json')==sha(w/'evaluation'/name/'result.json'),name+' scores'
for name in ['single-comparison.png','chain-comparison.png']:assert sha(L/'results/gallery-v1'/name)==sha(w/'gallery'/name)
code="import pathlib,json,model,spec,protocol,read_audit,runtime_data,checkpoint,training,generation,evaluate,score,oracle;print(json.dumps({m.__name__:str(pathlib.Path(m.__file__).resolve()) for m in [model,spec,protocol,read_audit,runtime_data,checkpoint,training,generation,evaluate,score,oracle]}))"
origins=json.loads(subprocess.check_output([sys.executable,'-B','-X','utf8','-c',code],cwd=U,text=True,encoding='utf8'));assert all(U.resolve() in Path(p).parents for p in origins.values())
# Ensure authoring did not mutate package inputs while the external run was active.
for r in files:assert rec(L/r['path'],L)==r,r['path']
evidence=D/'package-evidence';evidence.mkdir()
for name in ['result.json','views/manifest.json','view-check/result.json','training/result.json','generation/result.json','evaluation/result.json','gallery/manifest.json']:
    target=evidence/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((w/name).read_bytes())
for p in sorted(w.glob('*.log')):(evidence/p.name).write_bytes(p.read_bytes())
output={'passed':True,'archive':rec(archive),'members':len(files),'member_bytes':sum(x['bytes'] for x in files),'archive_files':files,'workflow_seconds':elapsed,'workflow_result':rec(evidence/'result.json'),'outside_workflow_root':str(w),'generation_run_comparisons':comparisons,'training_payloads_equal':True,'train_state_trees_and_read_logs_equal':True,'seven_score_results_byte_equal':True,'two_galleries_byte_equal':True,'source_modules':origins,'outside_physical_training':result['training_physical'],'outside_physical_generation':result['generation_physical'],'overwrite_refused':result['stages'][-1]['exit_code']!=0,'tensor_payloads_excluded_from_archive':True,'scope':'Fresh complete short CPU workflow from packaged source and original data; views rebuilt, all 3 training arms/13 generation recovery cases/15 file scoring cases rerun. No complete learning or GPU claim.'}
with (D/'package-workflow-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(output,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:output[k] for k in ['passed','members','member_bytes','training_payloads_equal','seven_score_results_byte_equal','overwrite_refused']},ensure_ascii=False))
