"""Seal measured formal acceptance; full-book release remains pending."""
from pathlib import Path
import copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='29df40cd8b5b181d0f8c4af1fa11be646bac8813'
def read(p):return json.loads(p.read_bytes())
def local(n):return read(D/n)
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def rec(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==BASE
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R).strip()
for n in ['companion-v2','controls-v1','package-v1','catalog-v1','content-v1','tests-v1','build-v3','design-v1','preservation-v1','download-v1']:
    assert local(n+'.status.json')['exit_code']==0,n
assert local('build-v1.status.json')['exit_code']!=0
assert local('build-v2.status.json')['exit_code']==0
tests=(D/'tests-v1.log').read_text('utf8');assert '# tests 475' in tests and '# pass 475' in tests and '# fail 0' in tests
c=local('content-check-v1.json');assert c['passed'] and c['markdown_files']==412 and c['answers']==42 and c['strict_formulas']==5
assert sum(x['sections'] for x in c['pages'])==68
for row in c['pages']:assert rec(R/row['file'])=={'path':row['file'],'bytes':row['bytes'],'sha256':row['sha256']}
controls=local('companion-controls.json');assert controls['passed'] and len(controls['tampered_record_cases'])==13
inter=local('browser-functional-v1.json');assert inter['passed'] and inter['table_states']==15 and inter['additional_checks']==11
layout=[local(f'browser-layout-{i}-v{2 if i in [2,3,4] else 1}.json') for i in range(7)]
assert all(x['passed'] for x in layout) and sum(x['layout_combinations'] for x in layout)==56
assert sum(x['answers_opened'] for x in layout)==42 and sum(x['bookmarks_restored'] for x in layout)==7
reader=local('browser-reader-v1.json');assert reader['passed'] and len(reader['search_queries'])==7 and len(reader['anchors'])==3
assert len(reader['crosslinks'])==7 and reader['downloads']==reader['code_copies']==1 and reader['favorites']==7
visual=local('browser-visual-v2.json');final=local('browser-final-v1.json')
assert visual['passed'] and visual['contrast_cases']==52 and final['passed'] and final['unexplained_failures']==0
assert not any(final['audit'][k] for k in ['errors','consoleErrors','consoleWarnings'])
assert local('preview-closure.json')['passed'] and "Browser 'seedaudio' closed" in (D/'browser-close-v1.log').read_text('utf8')
package=local('package-check.json');download=local('download-check.json');assert package['passed'] and download['passed']
assert len(download['files'])==4 and all(x['sha256']==package['sha256'] for x in download['files']) and download['http']['sha256']==package['sha256']
assert local('download-final-check.json')['passed']
pres=local('preservation-check.json');assert pres['passed'] and pres['source_records_rehashed']==230 and pres['old_lab_tracked_index_records']==9764
vr=local('visual-review.json');assert vr['passed'] and vr['final_valid_views']==13 and vr['actually_viewed_count']==17
pngs=sorted((R/'output/playwright'/N).rglob('*.png'));assert len(pngs)==111
L=R/'labs/106-speech-generation/seed-audio-v1'
initial=local('reference-initial-run/manifest.json')
assert initial['sources']['DESIGN.md']['sha256']==rec(D/'design-initial.md')['sha256']
for name,row in initial['sources'].items():
    if name!='DESIGN.md':assert row=={k:v for k,v in rec(L/name).items() if k!='path'}
summary={'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active',
 'status':'seven_pages_three_interactions_independent_companion_and_incremental_design_locally_verified',
 'new_formal_pages':7,'new_interactions':3,'formal_content':405,'navigation':7,'sections':68,'answers':42,'strict_formulas':5,'local_body_links':38,
 'new_paper_reading_credit':0,'new_Datawhale_reading_credit':0,'new_video_viewing_credit':0,'new_audio_listening_credit':0,'adopted_previous_reports':4,'adopted_report_pages':83,'adopted_blog_texts':4,'adopted_blog_lines':413,'adopted_static_charts':8,
 'finite_groups':14,'pdf_selected_numeric_cells':171,'chart_selected_numeric_cells':71,'all_tables_transcribed':False,
 'tamper_rejections':13,'overwrite_refused':True,'disabled_assertions_refused':True,'isolated_restore_and_fresh_run':True,
 'package_sha256':package['sha256'],'package_bytes':package['bytes'],'package_members':16,'browser_HTTP_download_identical':True,
 'node_tests':475,'layout_combinations':56,'layout_checks_executed_total':80,'reader_font_px':22,'new_widget_table_cell_font_px':19.8,'browser_table_states':15,'browser_additional_checks':11,'browser_search_queries':7,'bookmarks_restored':7,'anchors':3,'contrast_cases':52,
 'screenshots_generated':len(pngs),'screenshots_actually_viewed':vr['actually_viewed_count'],
 'old_source_records_rehashed':230,'old_source_check_files':46,'old_formal_exact':33,'old_lab_root_exact':120,'old_lab_READMEs_append_only':4,'old_lab_tracked_index_records':9764,
 'B_C_D_incremental_design_complete':True,'B_C_D_new_entrypoints_implemented':False,'model_calls':0,'training_runs':0,'GPU_runs':0,'paid_cloud_usage':0,'new_agents':0,
 'local_functional_acceptance':True,'current_batch_runtime_errors':0,'current_batch_hydration_warnings':0,'prior_whole_book_hydration_warning_open':True,'whole_book_table_font_audit_complete':False,'whole_book_performance_gate_complete':False,'large_chunk_warning_preserved':True,
 'source_anomalies_resolved':False,'family_complete':False,'public_release':False,'whole_goal_complete':False,
 'next':'按seed-audio-formal-v1/adoption-next.md先审全站表格字号继承（VitePress默认单元格14px已定位），再接Seed3D/DepthAnything3必要原文；继续其余家族/17方向/Datawhale及整书终验。',
 'limits':['Four original reports and four blogs were read in the primary checkpoint; no new full-reading credit here.','The package uses frozen selected numeric cells, not bundled upstream snapshots or complete tables.','B/C/D additions are complete designs with unimplemented entrypoints; no model, media or multi-GPU results.','The first build was deliberately stopped to fix reader font inheritance, not restarted after an observation timeout.','Full-book hydration, performance, remaining scope and final public acceptance stay open.']}
save(D/'final-evidence.json',summary)
save(R/'research/seed-audio-formal-acceptance-v1.json',{'summary':summary,'reading':f'reading/{N}.md','evidence':f'{N}/final-evidence.json','formal_lock':f'{N}/formal-lock.json','next':f'{N}/adoption-next.md','public_release':False,'whole_goal_complete':False})
subprocess.run([str(R/'.venv-resolution/Scripts/python.exe'),'-B','-X','utf8',str(D/'write-records.py')],check=True)
paragraphs=[
 '**最新续作定位（Seed声音正式接入）**：2026-10-27，Goal active，父29df40cd。语音家族、TTS、ASR、CLASI、LiveInterpret2、全双工、场景声音7正式页，3交互、独立CPU包及四音频Lab完整增量设计局部验收。405正文+7导航，68节42答案5公式；复用4报告83页、4博客413行和8静态图，新增论文/Datawhale/动态媒体/试听信用0。',
 '**实际检查与保全**：475测试、最终build-v3、56最终明暗/四宽度/22px布局（累计80）、新交互表格单元格19.8px、42答案、7搜索/收藏/进度恢复、3锚点、52对比度、复制与实际下载。14有限组242个所选数值，13篡改拒绝、16成员ZIP隔离重跑；230来源/46原核查、33旧正式与9764旧Lab索引记录保全，120根文件精确、4README只追加。新B/C/D入口未实现，0模型/训练/GPU/云费/代理。容器及表格字号两次修正、B2设计原件均保留。',
 '**直接下一步**：'+summary['next']+' 当前批无页面运行错误，旧hydration与大chunk性能门继续；私有push不是完整首版验收。详reading/seed-audio-formal-v1.md与seed-audio-formal-acceptance-v1.json。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1
    (R/rel).write_bytes(old[:at]+('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()+old[at:])
    now=(R/rel).read_bytes();assert now[:at]==old[:at] and now.endswith(old[at:]);maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-27：Seed声音七页、三交互与完整增量实验设计\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(old);maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode();obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');before=copy.deepcopy(seed)
seed['state']='audio_seven_formal_pages_three_interactions_companion_incremental_design_locally_verified';seed['next']=summary['next'];seed['last_checked']='2026-10-27'
entry=next(x for x in seed['entries'] if x['name']=='实时语音、LiveInterpret、Seed Audio与SeedRealtime');entry['state']='fixed_reports_and_blogs_formal_integration_design_done_dynamic_media_unreviewed';entry['next']=summary['next']
seed['reading_records'] += [f'reading/{N}.md']
seed['seed_audio_formal_checkpoint']={'reading':f'reading/{N}.md','acceptance':'seed-audio-formal-acceptance-v1.json','evidence':f'{N}/final-evidence.json','formal_lock':f'{N}/formal-lock.json','pages':7,'interactions':3,'finite_groups':14,'selected_numeric_cells':242,'formal_content':405,'new_reading_credit':0,'incremental_design_complete':True,'new_model_runs':0,'local_functional_acceptance':True,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==before
block=text[start:start+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);new=text[:start]+replacement+text[start+length:]
(R/rel).write_bytes(new.encode());assert json.loads(new)==obj and new[:start]==text[:start] and new[start+len(replacement):]==text[start+length:]
restored=copy.deepcopy(seed)
for key in ['state','next','last_checked','reading_records']:restored[key]=before[key]
del restored['seed_audio_formal_checkpoint']
for item in restored['entries']:
    if item['name']==entry['name']:
        original=next(x for x in before['entries'] if x['name']==entry['name'])
        for key in ['state','next']:item[key]=original[key]
assert restored==before
maintenance.append({'file':rec(R/rel),'bytes_outside_Seed_preserved':True,'other_entries_and_previous_checkpoints_preserved':True})
save(D/'maintenance-check.json',{'passed':True,'files':maintenance})
files=[R/x['file'] for x in c['pages']]+[R/p for p in local('integration.json')['append_only']]
files += [R/'docs/.vitepress/theme'/p for p in ['index.js','data/catalog.json','components/ContextSpeechLab.vue','components/InterpretationCommitLab.vue','components/SpeechRewardLab.vue','components/seed-audio-lab.css','utils/seed-audio.mjs']]
files += [R/'tests/seed-audio.test.mjs',R/'docs/public/labs/seed-audio/seed-audio-v1.zip']
files += sorted(p for p in L.rglob('*') if p.is_file())
assert len(files)==40
evidence=[p for p in sorted(D.iterdir()) if p.is_file() and p.suffix in ['.json','.log','.py','.js','.mjs','.md','.ps1','.css'] and p.name not in ['formal-lock.json','seal-v1.log']]
evidence += [R/'research/reading/seed-audio-formal-v1.md',R/'research/seed-audio-formal-acceptance-v1.json']
save(D/'formal-lock.json',{'files':[rec(p) for p in files],'screenshots':[rec(p) for p in pngs],'evidence_files':[rec(p) for p in evidence]})
print(json.dumps({'status':summary['status'],'formal_content':405,'tests':475,'layouts':56,'public_release':False}))
