from pathlib import Path
import datetime,hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/155-doorway-world'
sys.path.insert(0,str(L))
from doorway_world.io import signature
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def verify(x):assert lock(R/x['path'])=={k:x[k] for k in ['path','bytes','sha256']},x['path']
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs','package.json','package-lock.json','research/hunyuan-world-revisions-v1'],cwd=R)
labels=['generate-diagnostic-v1','generate-cpu-v1','core-v2','data-diagnostic-v1','data-cpu-v1','recovery-v1','inference-package-v1','checkpoint-contract-v1']
labels += [f'{prefix}-{kind}-v1' for prefix in ['train','half','resume'] for kind in ['M','S','V']]
for label in labels:assert read(D/f'{label}.status.json')['exit_code']==0,label
assert read(D/'core-v1.status.json')['exit_code']==1
cpu=read(L/'results/data-cpu-check-v1/checks.json');diag=read(L/'results/data-diagnostic-check-v1/checks.json')
core=read(L/'results/core-v2/checks.json');recovery=read(L/'results/recovery-check.json');contract=read(L/'results/checkpoint-contract-v1/checks.json');package=read(L/'results/inference-package-v1/check.json')
for x in [cpu,diag,core,recovery,contract,package]:assert x['passed']
assert cpu['groups']==264 and cpu['worlds']==528 and diag['rebuilt_identical_files']==43
assert core['groups']==38 and contract['groups']==10
assert package['compared_output_files']==34 and package['actual_neural_encoder_calls']==13 and package['actual_neural_query_calls']==336
runs={f'{prefix}-{kind}':read(L/f'results/{prefix}-{kind}-v1/result.json') for prefix in ['train','half','resume'] for kind in ['M','S','V']}
assert all(x['source']==signature() for x in runs.values())
assert sum(x['updates_this_process'] for x in runs.values())==72
assert [runs[f'train-{k}']['best']['step'] for k in ['M','S','V']]==[0,0,12]
for row in read(L/'results/inference-package-v1/package/manifest.json')['files']:
    p=L/'results/inference-package-v1/package'/row['path'];assert p.stat().st_size==row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
assert hashlib.sha256((L/'results/inference-package-v1/doorway-inference-v1.zip').read_bytes()).hexdigest()==package['package_sha256']
old=read(R/'research/manifests/hunyuan-3d-formal-v1.json')['source_locks']
for name in ['hunyuan-world-primary-v1','hunyuan-world-geometry-v1','hunyuan-world-history-v1','hunyuan-world-revisions-v1']:
    old+=read(R/'research/manifests'/f'{name}.json')['files']
unique={x['path']:x for x in old};assert len(unique)==173
for x in unique.values():verify(x)
files=[lock(p) for p in sorted(L.rglob('*')) if p.is_file() and 'local-checkpoints' not in p.parts and '__pycache__' not in p.parts]
local_checkpoints=[lock(p) for p in sorted(L.rglob('*.pt')) if 'local-checkpoints' in p.parts]
weight_files=[x for x in files if x['path'].endswith('.pt')]
assert weight_files and all('/results/' in x['path'] and x['bytes']<2_000_000 for x in weight_files)
scope={'training_top_level_forwards':144,'training_autograd_calls':144,'optimizer_updates_repeated_diagnostics':72,
       'validation_top_level_forwards':20,'core_top_level_forwards_including_failed_attempt':12,'core_autograd_calls_including_failed_attempt':8,
       'package_encoder_calls':13,'package_pixel_decoder_calls':336,'longest_training_updates':12,'full_learning_budget_runs':0,
       'analytic_renders_including_preflights_and_rebuilds':14640,'GPU_runs':0,'upstream_weights_downloaded':0,'new_dependencies':0}
manifest={'version':'doorway-world-core-v1','parent_commit':parent,'lab_number':155,'lab_files':files,
          'file_count':len(files),'bytes':sum(x['bytes'] for x in files),'own_inference_weight_files':weight_files,
          'local_checkpoints_not_committed':local_checkpoints,'old_source_locks_verified':173,
          'protocol':lock(R/'research/hunyuan-world-geometry-v1/experiment-contract.json'),
          'CPU_data':cpu,'diagnostic_data':diag,'recovery':recovery,'actual_execution_scope':scope,
          'source_signature':signature(),'package':lock(L/'results/inference-package-v1/doorway-inference-v1.zip'),
          'API_reading':lock(D/'api-reading.json'),'new_full_reading_credit':0,'new_Datawhale_credit':0,
          'scope':'data/model/CPU recovery and inference core only; mesh, independent asset scoring and formal integration pending'}
save(R/'research/manifests/doorway-world-core-v1.json',manifest)
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'old_source_locks_verified':173,
    'tracked_docs_labs1_to154_dependencies_and_candidates_unchanged':True,'all_runtime_signatures_match':True})
save(D/'execution-summary.json',scope)
save(D/'lab-file-check.json',{'passed':True,'file_count':len(files),'bytes':sum(x['bytes'] for x in files),
     'own_inference_weights':len(weight_files),'ignored_local_checkpoint_files':len(local_checkpoints),'new_formal_pages':0})
print(json.dumps({'passed':True,'lab_files':len(files),'lab_bytes':sum(x['bytes'] for x in files),'own_inference_weights':len(weight_files),
                  'CPU_worlds':528,'diagnostic_updates':72,'old_sources':173}))
