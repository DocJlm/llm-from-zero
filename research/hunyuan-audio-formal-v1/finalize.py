from pathlib import Path
import hashlib,json,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def write(p,obj):
    assert not p.exists(),p
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
assert read(D/'preservation-check.json')['passed'] and read(D/'closure.json')['controller_terminal_observed']
for label in ['assets-v1','integrate-v2','catalog-v2','unit-audio-v1','tests-v1','content-v1','sources-v1','build-v1','download-v1','served-v1','finish-evidence-v2']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
for label in ['browser-clock-v1','browser-evidence-v1','browser-layout-v1','browser-search-v1','browser-reader-v1','browser-clean-shots-v1','browser-final-v1']:
    assert read(D/(label+'.json'))['passed'],label
summary='''
> **最新续作定位（混元声音/Lab153四正式页完成）**：2026-10-25，Goal active，父d789a3c3。models/hunyuan-audio、papers/hunyuan-foley/hunyuan-auk、labs/beat-preservation，两交互与198资源本地验收完成；正式349内容+7导航（180课程/46模型/58带读/64实验/1资源）。详reading/hunyuan-audio-formal-v1.md与hunyuan-audio-formal-acceptance-v1.json。

> **实际检查**：385测试、1次成功构建，288时间状态/72声音状态/504指标、32种22px布局、24答案/9公式、5搜索/4进度收藏/4复制/4互链通过；197资源HTTP摘要和浏览器下载9593成员包一致。56新规则例+16既有神经WAV，不新增推理；原64主输出协议64/64、严格成功0/64保持，完整学习/GPU仍设计。72WAV元数据与一次静音播放时钟核验，不冒充人工听核。

> **直接下一与保持**：按hunyuan-audio-formal-v1/adoption-next.md进入已登记“三维与世界表示”关键原文，继而翻译/专用、其余家族/17方向/Datawhale/整书公开验收。53源锁/3候选/8旧正文/9593 Lab包成员保持；0新神经/优化/GPU/API/权重/依赖/代理/费用/通读信用。自有浏览器与4213预览已关且终态，旧Chrome空白页状态仍未知。旧B试听/旧审阅不扩；私有备份，未公开/complete。

'''
maint=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in maint:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes(),rel
for rel in maint[:2]:
    p=R/rel;raw=p.read_bytes();head,tail=raw.split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode('utf8')+tail)
p=R/maint[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：混元声音四正式页、双交互与完整下载\n\n'+summary.replace('> **','**')+'完整证据见research/reading/hunyuan-audio-formal-v1.md。初次YAML集成错误及整理脚本编码别名错误保留，修正后通过；没有据失败输出登记成功。\n').encode('utf8'))
p=R/maint[3];x=read(p);f=next(z for z in x['families'] if z['family']=='混元 Hunyuan');e=next(z for z in f['entries'] if z['name']=='视频与声音')
f['state']='language_OCR_image_video_audio_formal_done_remaining_branches_pending'
f['next']='按hunyuan-audio-formal-v1/adoption-next.md进入三维与世界表示关键原文，再翻译/专用及全部既定范围；349+7不等于整书完成。'
f['reading_records'].append('reading/hunyuan-audio-formal-v1.md')
e['state']='video_audio_formal_local_acceptance_done_family_incomplete';e['next']=f['next']
e['audio_recovery_reading']=e['audio_reading'];e['audio_recovery_acceptance']=e['audio_acceptance']
e['audio_reading']='reading/hunyuan-audio-formal-v1.md';e['audio_acceptance']='hunyuan-audio-formal-acceptance-v1.json';e['audio_adoption_next']='hunyuan-audio-formal-v1/adoption-next.md'
pages=[q['path'] for q in read(D/'content-check-v1.json')['new_pages']]
e['audio_formal']={'pages':pages,'widgets':2,'static_assets':198,'content_count':349,'navigation':7,'local_browser_verified':True,'new_neural_calls':0,'new_optimizer_updates':0,'human_listening':False,'original_rule_cases':56,'curated_existing_neural_cases':16,'public_release':False,'whole_book_complete':False}
p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
write(D/'maintenance-update.json',{'changed':[{**lock(R/rel),'before_sha256':lock(D/'before'/rel)['sha256']} for rel in maint],'preserved_old_markdown_bytes':True,'json_scope':'Hunyuan family state,next,reading_records and video/audio entry only'})
write(D/'diagnostic-corrections.json',{'product_integration_failure':'integrate-v1 JSON assumption on YAML; first-attempt source and log retained; integrate-v2 uses gray-matter and preserves old prose','read_only_inspection_errors':[{'error':'KeyError width on heterogeneous browser rows and wrong maintenance .md paths','recovery':'used row.get and exact .json/dated paths; no product mutation'},{'error':'pw-run helper given full relative path despite resolving relative to its own directory','recovery':'browser-final.js basename; passed browser-final-v1'},{'error':'unknown Python encoding utf8-sig in evidence organizer before first write','recovery':'utf-8-sig; first-attempt source retained; finish-evidence-v2 passed'}],'failed_attempts_count_as_passed':False})
sources=read(D/'source-check.json')
sourcepaths=[R/p for p in pages]+[R/'docs/.vitepress/theme'/p for p in ['index.js','utils/audio-evidence.mjs','data/beat-preservation-clock.json','data/catalog.json','components/AudioClockLab.vue','components/AudioEditEvidenceLab.vue']]+[R/'tests/audio-evidence.test.mjs']
write(R/'research/manifests/hunyuan-audio-formal-v1.json',{'version':'hunyuan-audio-formal-v1','parent_commit':read(D/'start.json')['parent_commit'],'formal_source_files':[lock(p) for p in sourcepaths],'prior_identity_locks':sources['source_locks'],'candidate_locks':sources['candidates'],'assets':read(D/'assets.json'),'new_upstream_full_readings':0,'new_Datawhale_readings':0})
evidence=[lock(p) for p in sorted(D.glob('*.json')) if p.name!='catalog-after-partial-integration.json']
write(R/'research/hunyuan-audio-formal-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':read(D/'start.json')['parent_commit'],'goal':'active','passed_formal_local_acceptance':True,'formal_content':349,'navigation':7,'new_pages':4,'widgets':2,'unit_tests':385,'successful_builds':1,'clock_states':288,'audio_states':72,'metric_cells':504,'layout_combinations':32,'large_font_px':22,'answers':24,'strict_formulas':9,'full_design_sections':9,'local_links':37,'search_queries_rank1':5,'favorites_progress_pages':4,'code_copies':4,'crosslinks':4,'static_assets':198,'nonzip_http_verified':197,'actual_download_members':9593,'fixed_source_locks':53,'old_prose_preserved':8,'rule_cases_constructed':56,'existing_neural_cases_curated':16,'new_neural_calls':0,'new_optimizer_updates':0,'existing_main_requests':64,'existing_main_protocol_valid':64,'existing_main_strict_success':0,'WAV_metadata_decodes':72,'muted_playback_clock_observed':True,'human_listening':False,'new_full_reading_Datawhale_credit':0,'new_GPU_API_weights_dependencies_agents_fees':0,'Lab_source_data_results_changed':False,'full_learning_GPU':'design_only','unexpected_browser_errors':0,'download_navigation_abort_resolved':1,'browser_closed':True,'preview_stopped':True,'old_Chrome_blank_page_closure':'unknown; untouched','family_complete':False,'whole_book_complete':False,'public_release':False,'evidence':evidence})
print(json.dumps({'acceptance':True,'formal':349,'navigation':7,'maintenance_files':4,'new_neural_calls':0}))
