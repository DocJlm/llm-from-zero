from pathlib import Path
import ast,hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/155-doorway-world'
sys.path.insert(0,str(L))
from doorway_run.common import source_signature,read_receipt,process_identity
from doorway_world.io import read_json
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def verify(row):assert lock(R/row['path'])=={k:row[k] for k in ['path','bytes','sha256']},row['path']
def save(p,value):
    with p.open('x',encoding='utf8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read_json(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
for name in ['protocol-v2','workflow-v1','failures-v1']:assert read_json(D/f'{name}.status.json')['exit_code']==0
for name in ['protocol-v1','acquire-v1']:assert read_json(D/f'{name}.status.json')['exit_code']==1
protocol=read_json(L/'results/run-protocol-v2/checks.json');workflow=read_json(L/'results/run-workflow-v1/checks.json');failure=read_json(L/'results/run-failures-v1/checks.json')
assert protocol['passed'] and protocol['count']==58 and workflow['passed'] and failure['passed']
assert workflow['totals']['neural_encoder_calls']==7 and workflow['totals']['neural_query_calls']==252 and workflow['totals']['triangle_render_calls']==80
assert workflow['totals']['score_processes']==12 and workflow['totals']['failed_processes']==0
assert workflow['M_dual_joint_success']['successes']==0 and workflow['M_dual_joint_success']['worlds']==2
source=source_signature();checked_receipts=set();queue_count=0
for result in ['run-workflow-v1','run-failures-v1']:
    workspace=L/'results'/result/('workspace' if result=='run-workflow-v1' else 'injected-failure-workspace')
    for path in (workspace/'queues').glob('*/queue.json'):
        q=read_json(path);s=read_json(path.parent/'summary.json');queue_count+=1
        assert q['identity']==s['identity'] and q['identity']['source']==source and s['complete']
        assert len(q['completed'])==len(q['identity']['expected'])==2
        for entry in q['completed']:
            p=path.parent/entry['record'];assert lock(p)['sha256']==entry['sha256'];record=read_json(p)
            for ref in record['stage_refs']:
                folder=workspace/ref['path'];read_receipt(folder,ref['identity'])
                assert lock(folder/'COMPLETE.json')['sha256']==ref['receipt_sha256']
                actual=read_json(folder/'process.json');assert process_identity(actual['pid'])!=actual
                checked_receipts.add(str(folder))
assert queue_count==7 and len(checked_receipts)==35
oldcore=read_json(R/'research/manifests/doorway-world-core-v1.json');assets=read_json(R/'research/manifests/doorway-world-assets-v1.json')
old={x['path']:x for x in oldcore['lab_files']+assets['new_lab_files']+assets['changed_lab_files']}
assert len(old)==3664
for rel,row in old.items():
    if rel!='labs/155-doorway-world/README.md':verify(row)
    else:assert lock(D/'before'/rel)['sha256']==row['sha256']
changed=subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs','package.json','package-lock.json','research/hunyuan-world-revisions-v1'],cwd=R,text=True).splitlines()
assert changed==['labs/155-doorway-world/README.md'],changed
sources=read_json(R/'research/manifests/hunyuan-3d-formal-v1.json')['source_locks']
for batch in ['hunyuan-world-primary-v1','hunyuan-world-geometry-v1','hunyuan-world-history-v1','hunyuan-world-revisions-v1','doorway-world-assets-v1']:
    sources+=read_json(R/'research/manifests'/f'{batch}.json')['files']
sources={row['path']:row for row in sources};assert len(sources)==176
for row in sources.values():verify(row)
current=[lock(p) for p in sorted(L.rglob('*')) if p.is_file() and not {'local-checkpoints','__pycache__'}&set(p.parts)]
new=[row for row in current if row['path'] not in old];changed=[lock(L/'README.md')]
assert not any(row['path'].endswith(('.pt','.pth','.safetensors')) for row in new)
parsed=[]
for row in new:
    if row['path'].endswith('.py'):ast.parse((R/row['path']).read_text('utf8'));parsed.append(row['path'])
scope={'new_neural_encoder_calls':7,'new_neural_pixel_query_calls':252,'neural_autograd_calls':0,
       'CPU_scalar_autograd_calls_including_first_attempt':64,'optimizer_updates':0,'analytic_renders':0,'triangle_renders':80,
       'asset_world_grades':8,'pixel_world_grades':4,'fixed_collision_paths_per_representation':512,
       'actual_diagnostic_configurations':5,'main_world_rows':10,'extra_sample_world_rows':2,'diagnostic_layout_pairs':1,
       'extra_sample_exports_not_rendered':16,'neural_training_runs':0,'full_CPU_test_or_OOD_evaluations':0,
       'full_CPU_training_runs':0,'DDP_or_BF16_runs':0,'GPU_runs':0,'upstream_weights_downloaded':0,'dependency_installs':0}
manifest={'version':'doorway-world-run-v1','parent_commit':parent,'lab_number':155,'new_lab_files':new,'changed_lab_files':changed,
          'new_file_count':len(new),'new_bytes':sum(x['bytes'] for x in new),'new_weight_files':0,'old_lab_files_preserved_except_README':3663,
          'files':[],'web_reading':read_json(D/'source-reading.json'),'old_source_locks_verified':176,'source_signature':source,
          'protocol_checks':58,'verified_complete_queues':7,'verified_terminal_stage_receipts':35,'actual_execution_scope':scope,
          'all_object_queue_implemented':True,'full_CPU_test_OOD_planning_checked':True,'multi_GPU_execution_contract':True,
          'DDP_BF16_runtime_implemented':False,'formal_integration_done':False,'new_Datawhale_credit':0,'new_full_reading_credit':0}
save(R/'research/manifests/doorway-world-run-v1.json',manifest)
save(D/'preservation-check.json',{'passed':True,'old_lab_files_preserved':3663,'README_only_old_Lab_edit':True,'old_source_locks_verified':176,
                               'docs_other_Labs_dependencies_candidates_preserved':True})
save(D/'execution-summary.json',scope)
save(D/'file-check.json',{'passed':True,'new_lab_files':len(new),'new_bytes':sum(x['bytes'] for x in new),'parsed_new_Python_files':parsed,
                        'source_signature':source,'complete_queues':7,'terminal_stage_receipts':35,'new_weight_files':0})
print(json.dumps({'passed':True,'new_lab_files':len(new),'old_lab_files_preserved':3663,'terminal_stage_receipts':35,'M_dual_success':'0/2 diagnostic worlds'}))
