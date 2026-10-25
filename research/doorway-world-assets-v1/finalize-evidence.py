from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/155-doorway-world'
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def verify(x):assert lock(R/x['path'])=={k:x[k] for k in ['path','bytes','sha256']},x['path']
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
changed=subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs','package.json','package-lock.json','research/hunyuan-world-revisions-v1'],cwd=R,text=True).splitlines()
assert changed==['labs/155-doorway-world/README.md'],changed
for label in ['mechanics-v2','controls-v1','scoring-v1','acquire-v2','ply-interop-v1','package-v1','package-v2','entrypoints-v1']:
    assert read(D/f'{label}.status.json')['exit_code']==0,label
assert read(D/'mechanics-v1.status.json')['exit_code']==1 and read(D/'acquire-v1.status.json')['exit_code']==1
mechanics=read(L/'results/asset-mechanics-v2/checks.json');controls=read(L/'results/asset-controls-v1/checks.json')
scoring=read(L/'results/asset-scoring-v1/checks.json');package=read(L/'results/asset-package-v2/checks.json')
interop=read(D/'ply-interop.json');portable=read(D/'portable-entrypoints.json')
for r in [mechanics,controls,scoring,package,interop,portable]:assert r['passed']
assert mechanics['groups']==23 and scoring['groups']==12 and interop['files_checked']==16
assert [r['joint_success'] for r in controls['controls']]==[True,True,False,False,False,False,False,False]
dual=[r for r in controls['models'] if r['name'].startswith('M_dual')];assert len(dual)==2 and not any(r['joint_success'] for r in dual)
assert package['package_members']==80 and package['matched_output_files']==116 and portable['files_identical']==4
core=read(R/'research/manifests/doorway-world-core-v1.json');oldlab={r['path']:r for r in core['lab_files']}
for name,row in oldlab.items():
    if name!='labs/155-doorway-world/README.md':verify(row)
    else:
        b=D/'before'/name;assert hashlib.sha256(b.read_bytes()).hexdigest()==row['sha256']
        assert subprocess.check_output(['git','show',parent+':'+name],cwd=R)==b.read_bytes()
assert len(oldlab)==2878
old=read(R/'research/manifests/hunyuan-3d-formal-v1.json')['source_locks']
for name in ['hunyuan-world-primary-v1','hunyuan-world-geometry-v1','hunyuan-world-history-v1','hunyuan-world-revisions-v1']:
    old+=read(R/'research/manifests'/f'{name}.json')['files']
old={r['path']:r for r in old};assert len(old)==173
for r in old.values():verify(r)
sources=read(D/'acquisition.json')['files']
for r in sources:verify(r)
reuse=read(D/'reuse-source.json');verify(reuse)
current=[lock(p) for p in sorted(L.rglob('*')) if p.is_file() and 'local-checkpoints' not in p.parts and '__pycache__' not in p.parts]
new=[r for r in current if r['path'] not in oldlab];changed=[lock(L/'README.md')]
allowed_weight_hashes={r['sha256'] for r in core['own_inference_weight_files']}
newweights=[r for r in new if r['path'].endswith('.pt')]
assert len(newweights)==6 and all(r['sha256'] in allowed_weight_hashes for r in newweights)
for version in ['v1','v2']:
    p=L/f'results/asset-package-{version}';record=read(p/'checks.json')
    assert lock(p/'doorway-assets-v1.zip')['sha256']==record['archive_sha256']
    for r in read(p/'package/manifest.json')['files']:
        q=p/'package'/r['path'];assert q.stat().st_size==r['bytes'] and hashlib.sha256(q.read_bytes()).hexdigest()==r['sha256']
        assert not any(x in Path(r['path']).parts for x in ['truth','geometry.py','data.py','learning.py','score.py','plyfile.py'])
scope={'new_neural_encoder_calls':1,'new_autograd_calls':0,'optimizer_updates':0,'analytic_renders':56,'triangle_renders':362,
       'fixed_collision_paths_per_representation':1216,'extra_mesh_sentinels':6,'direct_triangle_distance_examples':4,
       'full_asset_grades':16,'pixel_only_grades':2,'CPU_test_layout_pairs':1,'M_dual_joint_success_worlds':0,'M_dual_worlds':2,
       'GPU_runs':0,'upstream_weights_downloaded':0,'dependency_installs':0,'temporary_PLY_reader_used':True}
manifest={'version':'doorway-world-assets-v1','parent_commit':parent,'lab_number':155,'new_lab_files':new,'changed_lab_files':changed,
    'new_file_count':len(new),'new_bytes':sum(r['bytes'] for r in new),'own_copied_weight_files':newweights,
    'old_lab_files_preserved_except_README':2877,'before_README':lock(D/'before/labs/155-doorway-world/README.md'),
    'old_source_locks_verified':173,'files':sources,'reused_own_source':reuse,'project_license':lock(R/'LICENSE.md'),
    'actual_execution_scope':scope,'mechanics_checks':23,'scoring_checks':12,'third_party_PLY_files_checked':16,
    'final_package':lock(L/'results/asset-package-v2/doorway-assets-v1.zip'),'final_package_members':80,'outside_output_files_identical':116,
    'portable_entrypoints':lock(D/'portable-entrypoints.json'),'new_Datawhale_credit':0,'new_full_reading_credit':0,
    'all_object_queue_done':False,'multi_GPU_runtime_done':False,'formal_integration_done':False}
save(R/'research/manifests/doorway-world-assets-v1.json',manifest)
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'old_lab_files_preserved':2877,
    'README_only_old_lab_edit':True,'old_source_locks_verified':173,'old_docs_other_labs_dependencies_and_candidates_unchanged':True})
save(D/'execution-summary.json',scope)
save(D/'asset-file-check.json',{'passed':True,'new_lab_files':len(new),'new_bytes':sum(r['bytes'] for r in new),'changed_old_lab_files':1,
    'copied_original_inference_weights':len(newweights),'package_members':80,'outside_files_identical':116})
print(json.dumps({'passed':True,'new_lab_files':len(new),'new_bytes':sum(r['bytes'] for r in new),'old_lab_files_preserved':2877,
                  'package_members':80,'M_dual_success':'0/2 diagnostic worlds','goal':'active'}))
