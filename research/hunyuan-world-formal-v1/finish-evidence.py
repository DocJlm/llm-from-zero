from pathlib import Path
import hashlib,json,re,socket,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;A=R/'docs/public/labs/155-doorway-world'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
for name in ['assets','integrate','catalog','tests','build','package','content','sources','served']:
    assert read(D/f'{name}-v1.status.json')['exit_code']==0,name
tests=(D/'tests-v1.log').read_text('utf8');assert '# tests 397' in tests and '# pass 397' in tests and '# fail 0' in tests
records={name:read(D/(name+'-v1.json')) for name in ['browser-hidden','browser-assets','browser-layout','browser-reader','browser-search','browser-errors','browser-final','browser-shots']}
assert all(r['passed'] for r in records.values())
assert records['browser-hidden']['camera_states']==14 and records['browser-hidden']['sample_states']==16 and records['browser-hidden']['math_states']==5
assert records['browser-assets']['asset_camera_states']==126 and records['browser-layout']['layout_combinations']==48
assert len(records['browser-search']['queries'])==7 and records['browser-reader']['downloads']==2
assert records['browser-final']['unexpected_runtime_or_network_errors']==0
content=read(D/'content-check-v1.json');assert content['content']==361 and content['answers']==36 and content['strict_formulas']==17 and content['local_links']==83
sources=read(D/'source-check.json');assert sources['fixed_sources']==176 and sources['old_Lab_files_preserved']==4263
package=read(D/'package-check.json');assert package['passed'] and package['evaluation_package_members']==96
assert package['counts']=={'neural_encoder_calls':4,'neural_query_calls':84,'triangle_render_calls':48,'score_processes':6}
served=read(D/'served-check.json');assert served['passed'] and served['locked_assets_checked']==185
assert read(D/'download-check.json')['passed'] and read(D/'download-relocation.json')['passed']
assert "Browser 'hunyuanworldformal' closed" in (D/'browser-close-v1.log').read_text('utf8') and '(no browsers)' in (D/'browser-after-close.log').read_text('utf8')
preview=read(D/'preview-status-v1.json');stop=read(D/'preview-stop-identity.json');assert preview['exit_code']==4294967295 and stop['identity_verified'] is True
with socket.socket() as s:
    s.settimeout(2);code=s.connect_ex(('127.0.0.1',4215));assert code!=0
save(D/'closure.json',{'passed':True,'named_browser_closed':True,'initial_and_final_browser_inventory_empty':True,
                     'preview_pid':stop['pid'],'preview_terminal_exit_code':preview['exit_code'],'intentional_stop_after_verification':True,
                     'port4215_connect_result':code,'outside_directory_kept':read(D/'package-owner.json')['directory']})
assets=read(D/'assets.json')
for row in assets['assets']:
    p=A/row['path'];assert p.stat().st_size==row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
shots=sorted((R/'output/playwright/hunyuan-world-formal').glob('*.png'));assert len(shots)==59
visual=read(D/'visual-review.json');visual['additional_normal_page_images_reviewed']=['output/playwright/hunyuan-world-formal/papers-worldplay-390-dark.png','output/playwright/hunyuan-world-formal/labs-doorway-world-320-light.png']
visual['normal_page_observations']='Both normal mobile captures at22px wrap the title, explanation and native controls within the viewport; the existing reading-progress control remains visible.'
(D/'visual-review.json').write_text(json.dumps(visual,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
pages=[R/row['path'] for row in content['new_pages']]
runtime=[R/'docs/.vitepress/theme'/p for p in ['index.js','components/HiddenBranchLab.vue','components/PersistentWorldLab.vue','utils/doorway-world.mjs','data/catalog.json']]
scope={'new_neural_encoder_calls':4,'new_neural_pixel_query_calls':84,'neural_training_forward_calls':0,'autograd_calls':0,'optimizer_updates':0,
       'triangle_renders':48,'analytic_renders':0,'asset_world_grades':4,'pixel_world_grades':2,'fixed_collision_queries_per_representation':256,
       'new_asset_display_images_from_old_truth_arrays':28,'copied_existing_asset_images':126,'new_upstream_weights':0,'dependency_installs':0,'GPU_runs':0}
manifest={'version':'hunyuan-world-formal-v1','parent_commit':read(D/'start.json')['parent_commit'],'pages':[lock(p) for p in pages],
    'runtime_files':[lock(p) for p in runtime],'test':lock(R/'tests/doorway-world.test.mjs'),
    'public_files':[lock(p) for p in sorted(A.rglob('*')) if p.is_file()],'screenshots':[lock(p) for p in shots],
    'source_locks':sources['source_locks'],'candidate_locks':sources['candidates'],'old_Lab_locks':sources['old_Lab_locks'],
    'old_Lab_files_preserved':4263,'old_sources_verified':176,'formal_content':361,'navigation':7,'new_formal_pages':6,
    'tests_passed':397,'production_builds':1,'answers':36,'strict_formulas':17,'local_links':83,'related_links_added':10,
    'asset_files':186,'evaluation_package_members':96,'input_only_package_members':80,'actual_execution_scope':scope,
    'new_full_reading_credit':0,'new_Datawhale_credit':0,'whole_book_complete':False,'public_release':False}
save(R/'research/manifests/hunyuan-world-formal-v1.json',manifest)
save(D/'execution-summary.json',scope)
save(D/'preservation-check.json',{'passed':True,'old_Lab_files_preserved':4263,'old_candidates_preserved':5,'old_sources_verified':176,
                              'old_reader_prose_preserved':6,'old_dependencies_unchanged':True})
print(json.dumps({'passed':True,'pages':6,'formal_content':361,'assets':186,'screenshots':59,'source_locks':176,'browser_and_preview_closed':True}))
