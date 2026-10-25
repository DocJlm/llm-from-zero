from pathlib import Path
import json,hashlib,datetime,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
assert read(D/'preservation-check.json')['passed'] and read(D/'closure.json')['controller_terminal_observed']
for label in ['assets-v1','integrate-v1','catalog-v1','content-v1','content-v2','tests-v1','sources-v1','package-v1','build-v1','build-v2','served-v1','served-v2','download-v1','finish-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
labels=['browser-assets-v1','browser-fields-v1','browser-material-v1','browser-layout-v2','browser-search-v2','browser-reader-v2','browser-errors-v1','browser-math-v1','browser-clean-shots-v2','browser-final-v1']
for label in labels:assert read(D/(label+'.json'))['passed'],label
assert '# pass 391' in (D/'tests-v1.log').read_text('utf8')
content=read(D/'content-check-v2.json');assert content['content']==355 and content['navigation']==7 and content['answers']==36 and content['strict_formulas']==13
assert content['counts']=={'navigation':7,'resource':1,'model':47,'paper':62,'lab':65,'course':180},content['counts']
assert read(D/'browser-assets-v1.json')['render_states']==200 and read(D/'browser-fields-v1.json')['field_states']==200
assert read(D/'browser-material-v1.json')['states']==15 and read(D/'browser-layout-v2.json')['layout_combinations']==48
search=read(D/'browser-search-v2.json')['queries'];assert len(search)==7 and [x['rank'] for x in search]==[1,1,1,1,2,1,1]
assert read(D/'browser-reader-v2.json')['code_copies']==3 and read(D/'browser-reader-v2.json')['crosslinks']==6
assert read(D/'browser-final-v1.json')['unexpected_failed_requests']==0
package=read(D/'package-check.json');assert package['counts']=={'encoder_calls':6,'query_calls':64} and package['optimizer_updates']==0
assert read(D/'assets.json')['asset_files']==441 and read(D/'download-check.json')['unique_members']==2014
current=['clean-labs-star-surface-1280.png','clean-labs-star-surface-390.png','clean-papers-hunyuan3d25-1280.png','clean-papers-hunyuan3d21-390.png','formula-keyboard-320.png']
initial=['first-widget.png','labs-star-surface-320-light.png','papers-hunyuan3d25-390-dark.png',
 'capture-v1-clean-labs-star-surface-1280.png','capture-v1-clean-papers-hunyuan3d25-1280.png','capture-v1-clean-labs-star-surface-390.png','capture-v1-clean-papers-hunyuan3d21-390.png']
save(D/'visual-review.json',{'current_images_actually_viewed':[lock(D/'browser-artifacts'/x) for x in current],
 'initial_images_actually_viewed':[lock(D/'initial-browser-artifacts'/x) for x in initial],
 'findings':['Current desktop/light and mobile/dark complete widget captures have readable provenance, selectors, data and verdicts.',
 'Back-facing light4 makes the copied star visible; format success and content failure use distinct consistent colors.',
 'Two initial mobile element screenshots shifted during scroll. Tall capture viewport and instant scrolling fixed capture only; normal 900px viewport layout had passed.',
 'The 320px/22px formula retains a visible horizontal scrollbar and keyboard focus; ArrowRight movement was observed.',
 'Other layout screenshots were measured programmatically, not individually visually reviewed.'],
 'programmatic_layout_combinations':48,'programmatic_font_px':22,'current_element_capture_font':'default after reset','unresolved_product_visual_defects':[]})
summary='''
> **最新续作定位（混元三维/Lab154六正式页完成）**：2026-10-25，Goal active，父650d2ba0。models/hunyuan-3d、papers/hunyuan3d1/2/21/25、labs/star-surface，两交互与441资源本地验收完成；正式355正文+7导航（180课程/47模型/62带读/65实验/1资源）。详reading/hunyuan-3d-formal-v1.md与hunyuan-3d-formal-acceptance-v1.json。

> **实际检查**：391测试、2次生产构建，200渲染+200材质层状态、15手算状态、48种22px布局、36答案/13公式/72本地链接、7搜索、6页收藏进度/6互链/3代码复制通过。440资源HTTP摘要、浏览器下载2014成员包一致；项目外6encoder/64query复验，0训练/反传/更新。原Lab2118文件保持，短训练0/4与无零面结论不变，完整学习/GPU仍设计。

> **直接下一与边界**：进入World2正文身份/版本与实际阅读，再世界表示、混元翻译/专用、其余家族/17方向/Datawhale逐篇/整书公开验收。133旧源锁复核不新增全文信用；5候选、6旧正文与依赖保持。搜索v1与reader-v1重叠作废，v2串行复验通过；截图偏移保留并只修捕获方式。自有浏览器与4214预览已关闭且终态，包外目录保留。0新权重/依赖/API/GPU/代理/云费；私有备份，未公开/complete。

'''
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes(),rel
raw=(R/rels[3]).read_bytes().decode('utf8');obj=json.loads(raw);family=next(x for x in obj['families'] if x['family']=='混元 Hunyuan');entry=next(x for x in family['entries'] if x['name']=='三维与世界表示')
old_state,old_next=family['state'],family['next']
entry['runtime_acceptance']=entry['acceptance']
entry.update(state='Hunyuan3D_formal_local_acceptance_done_World_body_pending',
 next='按hunyuan-3d-formal-v1/adoption-next.md取得并实际阅读World2正文/图表及必要链，再世界表示、翻译/专用与全书既定范围。',
 reading='reading/hunyuan-3d-formal-v1.md',manifest='manifests/hunyuan-3d-formal-v1.json',acceptance='hunyuan-3d-formal-acceptance-v1.json',
 experiment_implemented=True,experiment_implementation_state='Lab154_formal_local_acceptance_done_complete_learning_GPU_remain_design',
 new_neural_calls=0,new_encoder_only_calls=6,new_query_only_calls=64,new_autograd_calls=0,new_pure_tensor_autograd_calls=0,new_optimizer_updates=0,
 full_training_runs=0,trained_model_asset_quality_passed=False,
 three_d_formal={'pages':[x['path'] for x in content['new_pages']],'widgets':2,'static_assets':441,'content_count':355,'navigation':7,
   'local_browser_verified':True,'new_training_updates':0,'package_encoder_calls':6,'package_query_calls':64,'public_release':False,'family_complete':False,'whole_book_complete':False})
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for before,after in [(old_state,'language_OCR_image_video_audio_3D_formal_done_World_and_remaining_branches_pending'),(old_next,entry['next'])]:
    token=json.dumps(before,ensure_ascii=False);assert token in frag;a,b=frag.rsplit(token,1);frag=a+json.dumps(after,ensure_ascii=False)+b
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-3d-formal-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
for a,b in zip(obj['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for x,y in zip(a['entries'],b['entries']):
            if x['name']!='三维与世界表示':assert x==y
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode()+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：混元三维六正式页与Lab154交互\n\n'+summary.replace('> **','**').rstrip()+'\n').encode())
(R/rels[3]).write_bytes(newraw.encode())
save(D/'maintenance-update.json',{'files':[lock(R/x) for x in rels],'old_markdown_bytes_retained':True,'inbox_scope':'Hunyuan state/next/reading_records and 3D/World entry only','other_family_entries_unchanged':True})
pages=[R/x['path'] for x in content['new_pages']]
paths=pages+[R/x['path'] for x in read(D/'integration.json')['backlinks']]+[R/'docs/.vitepress/theme'/x for x in ['index.js','components/SurfaceEvidenceLab.vue','components/SharedMaterialLab.vue','utils/star-surface.mjs','data/catalog.json']]+[R/'tests/star-surface.test.mjs']
sources=read(D/'source-check.json')
save(R/'research/manifests/hunyuan-3d-formal-v1.json',{'parent_commit':read(D/'start.json')['parent_commit'],'formal_source_files':[lock(p) for p in paths],
    'source_locks':sources['source_locks'],'candidate_locks':sources['candidates'],'assets':read(D/'assets.json'),
    'reading':lock(R/'research/reading/hunyuan-3d-formal-v1.md'),'next':lock(D/'adoption-next.md'),'new_upstream_full_readings':0,'new_Datawhale_readings':0})
evidence=[lock(p) for p in sorted(D.glob('*.json'))]+[lock(R/'research/manifests/hunyuan-3d-formal-v1.json'),lock(R/'research/reading/hunyuan-3d-formal-v1.md'),lock(D/'adoption-next.md')]
save(R/'research/hunyuan-3d-formal-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':read(D/'start.json')['parent_commit'],'goal':'active','passed_formal_local_acceptance':True,'formal_content':355,'navigation':7,'counts':content['counts'],
 'new_pages':6,'widgets':2,'unit_tests':391,'successful_builds':2,'render_states':200,'material_layer_states':200,'material_arithmetic_states':15,
 'layout_combinations':48,'large_font_px':22,'answers':36,'strict_formulas':13,'local_link_occurrences':72,'search_matches':7,'search_rank1':6,'search_rank2':1,
 'favorites_and_progress_pages':6,'code_blocks_copied':3,'crosslinks_followed':6,'intentional_resource_error_recoveries':2,'formula_keyboard_scroll_verified':True,
 'static_assets':441,'nonzip_http_verified':440,'download_members':2014,'package_bytes':65157113,'package_outside_commands':8,
 'new_training_forward_calls':0,'new_autograd_calls':0,'new_optimizer_updates':0,'new_encoder_calls':6,'new_query_calls':64,
 'existing_trained_quality_passed':False,'full_learning_GPU':'design_only','Lab_files_unchanged':2118,'source_locks':133,'candidate_files_unchanged':5,'old_prose_unchanged':6,
 'new_full_reading_Datawhale_credit':0,'new_GPU_API_upstream_weights_dependencies_agents_fees':0,'unexpected_browser_errors':0,
 'invalid_overlapping_attempts_excluded':['browser-search-v1','browser-reader-v1'],'browser_closed':True,'preview_stopped':True,
 'bounded_Lab154_delivery_complete':True,'family_complete':False,'whole_book_complete':False,'public_release':False,'evidence':evidence})
print(json.dumps({'passed':True,'formal_content':355,'navigation':7,'new_pages':6,'current_widgets':2,'goal':'active'}))
