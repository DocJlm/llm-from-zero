from pathlib import Path
import hashlib,json,socket
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;A=R/'docs/public/labs/156-reservation-translation'
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
for label in ['assets-v1','integrate-v1','catalog-v1','tests-v1','tests-full-v1','build-v1','package-v2','content-v1','served-v1']:assert read(D/(label+'.status.json'))['exit_code']==0,label
assert read(D/'package-v1.status.json')['exit_code']==1
log=(D/'tests-full-v1.log').read_text('utf8');assert '# tests 402' in log and '# pass 402' in log and '# fail 0' in log
browser={name:read(D/(name+'-v1.json')) for name in ['browser-interactions','browser-layout','browser-search','browser-reader','browser-final']}
assert all(x['passed'] for x in browser.values())
assert browser['browser-layout']['layout_combinations']==40 and browser['browser-layout']['bookmarks_restored']==5
assert len(browser['browser-search']['queries'])==6 and browser['browser-reader']['downloads']==3 and browser['browser-final']['unexpected_runtime_or_network_errors']==0
assert read(D/'visual-review.json')['passed'] and read(D/'download-check.json')['passed']
content=read(D/'content-check-v1.json');assert content['content']==366 and content['answers']==30
assert content['counts']=={'navigation':7,'resource':1,'model':49,'paper':69,'lab':67,'course':180}
old=read(R/'research/manifests/reservation-translation-ptq-v1.json');preserved=read(D/'preservation-check.json');assert preserved['passed']
package=read(D/'package-check.json');assert package['passed'] and package['members']==355 and package['neural_calls']==0
assert read(D/'served-check.json')['assets_checked']==18
assert "Browser 'hunyuanmtformal' closed" in (D/'browser-close-v1.log').read_text('utf8')
preview=read(D/'preview-status-v1.json');stop=read(D/'preview-stop-identity.json');assert stop['identity_verified'] and preview['exit_code']==4294967295
with socket.socket() as sock:
 sock.settimeout(2);code=sock.connect_ex(('127.0.0.1',4216));assert code!=0
save(D/'closure.json',{'passed':True,'named_browser_closed':True,'preview_pid':stop['pid'],'preview_exit_code':preview['exit_code'],'intentional_stop_after_verification':True,'port4216_connect_result':code,'outside_kept':package['outside']})
for row in read(D/'assets.json')['assets']:assert lock(R/row['path'])==row,row['path']
for row in content['new_pages']:
 p=R/row['path'];assert p.stat().st_size==row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],row['path']
runtime=[R/'docs/.vitepress/theme'/name for name in ['index.js','data/catalog.json','utils/translation-lab.mjs','components/TranslationContractLab.vue','components/TranslationKlLab.vue','components/TranslationPackedLab.vue']]
scope={'new_model_forward_calls':0,'neural_backward_calls':0,'optimizer_updates':0,'new_standard_library_scorer_invocations':1,'original_controls_scored':8,
       'GPU_runs':0,'upstream_weights_downloaded':0,'dependency_installs':0,'model_API_calls':0,'agents_spawned':0,'source_bundle_byte_hashes_verified':354}
save(D/'execution-summary.json',scope)
shots=sorted((R/'output/playwright/hunyuan-mt-formal').glob('*.png'));assert len(shots)>=53
save(R/'research/manifests/hunyuan-mt-formal-v1.json',{'version':'hunyuan-mt-formal-v1','parent_commit':read(D/'start.json')['parent_commit'],
 'pages':[lock(R/row['path']) for row in content['new_pages']],'runtime_files':[lock(p) for p in runtime],'test':lock(R/'tests/translation-lab.test.mjs'),
 'public_files':[lock(p) for p in sorted(A.rglob('*')) if p.is_file()],'screenshots':[lock(p) for p in shots],
 'source_locks':old['source_locks'],'candidate_locks':old['candidate_locks'],'old_Lab_locks':old['lab_files'],'experiment_design':old['experiment_design'],
 'old_Lab_files_preserved':757,'old_sources_verified':266,'formal_content':366,'navigation':7,'new_formal_pages':5,
 'tests_passed':402,'production_builds':1,'answers':30,'strict_formulas':content['strict_formulas'],'local_links':content['local_links'],'related_links_added':9,
 'asset_files':18,'source_package_members':355,'input_only_PTQ_package_members':25,'actual_execution_scope':scope,
 'new_full_reading_credit':0,'new_Datawhale_credit':0,'full_training_executed':False,'whole_book_complete':False,'public_release':False})
print(json.dumps({'passed':True,'formal_content':366,'pages':5,'assets':18,'screenshots':len(shots),'browser_and_preview_closed':True}))
