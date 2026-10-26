"""Seal this bounded formal batch; whole-book and publication gates remain open."""
from pathlib import Path
import copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='c54e44af77959ffcf20c833d4fd5dfc1aedfe871'
def read(p):return json.loads(p.read_bytes())
def local(n):return read(D/n)
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==BASE
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R).strip()
for name in ['prepare-v2','companion-run-v1','controls-v1','package-v1','integrate-v1','catalog-v1','content-v2','tests-v1','build-v1','design-v1','preservation-v1','download-v1']:
    assert local(name+'.status.json')['exit_code']==0,name
tests=(D/'tests-v1.log').read_text('utf8');assert '# tests 467' in tests and '# pass 467' in tests and '# fail 0' in tests
c=local('content-check-v2.json');assert c['passed'] and c['markdown_files']==405 and c['answers']==24 and c['strict_formulas']==5
for row in c['pages']:assert record(R/row['file'])=={'path':row['file'],'bytes':row['bytes'],'sha256':row['sha256']}
assert local('new-tests-v1.status.json')['exit_code']!=0 and local('new-tests-v2.status.json')['exit_code']==0
controls=local('companion-controls.json');assert controls['passed'] and len(controls['tampered_record_cases'])==13
inter=local('browser-interactions-v2.json');assert inter['passed'] and (inter['shape_cases'],inter['cost_cases'],inter['timeline_cases'],inter['rating_examples'],inter['overlap_cases'])==(36,36,64,5,11)
layout=[local(f'browser-layout-{i}-v1.json') for i in range(4)]
assert all(x['passed'] for x in layout) and sum(x['layout_combinations'] for x in layout)==32
assert sum(x['answers_opened'] for x in layout)==24 and sum(x['bookmarks_restored'] for x in layout)==4
reader=local('browser-reader-v2.json');assert reader['passed'] and len(reader['search_queries'])==4 and len(reader['anchors'])==3
assert reader['downloads']==reader['code_copies']==1 and reader['favorites']==4
visual=local('browser-visual-v1.json');final=local('browser-final-v2.json')
assert visual['passed'] and visual['contrast_cases']==51 and final['passed'] and final['unexplained_failures']==0
assert not any(final['audit'][k] for k in ['errors','consoleErrors','consoleWarnings'])
assert local('preview-closure.json')['passed'] and "Browser 'seedvideo' closed" in (D/'browser-close-v1.log').read_text('utf8')
package=local('package-check.json');download=local('download-check.json');assert package['passed'] and download['passed']
assert len(download['files'])==5 and all(x['sha256']==package['sha256'] for x in download['files'])
assert download['http']['sha256']==package['sha256']
pres=local('preservation-check.json');assert pres['passed'] and pres['source_records_rehashed']==192 and pres['old_lab_tracked_index_records']==28975
vr=local('visual-review.json');assert vr['passed'] and vr['actually_viewed_count']>=8
pngs=sorted((R/'output/playwright'/N).rglob('*.png'));assert len(pngs)==48
summary={'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active',
 'status':'four_pages_three_interactions_independent_companion_and_incremental_design_locally_verified',
 'new_formal_pages':4,'new_interactions':3,'formal_content':398,'navigation':7,'sections':45,'answers':24,'strict_formulas':5,'local_body_links':24,
 'new_paper_reading_credit':0,'new_Datawhale_reading_credit':0,'new_video_viewing_credit':0,'new_audio_listening_credit':0,
 'adopted_previous_reports':3,'adopted_report_pages':63,'separate_data_disclosure_pages':12,
 'finite_groups':11,'table_numeric_cells':2008,'manual_numeric_anchor_subset':163,'support_marks':80,'disclosure_numeric_bounds':10,
 'tamper_rejections':13,'overwrite_refused':True,'disabled_assertions_refused':True,'isolated_restore_and_fresh_run':True,
 'package_sha256':package['sha256'],'package_bytes':package['bytes'],'package_members':20,'browser_HTTP_download_identical':True,
 'node_tests':467,'layout_combinations':32,'reader_font_px':22,'browser_shape_cases':36,'browser_cost_cases':36,'browser_timeline_cases':64,
 'rating_examples':5,'overlap_configurations':11,'browser_search_queries':4,'bookmarks_restored':4,'anchors':3,'contrast_cases':53,
 'screenshots_generated':48,'screenshots_actually_viewed':vr['actually_viewed_count'],
 'old_source_records_rehashed':192,'old_formal_exact':35,'old_lab_root_exact':72,'old_lab_tracked_index_records':28975,
 'B_C_D_incremental_design_complete':True,'B_C_D_new_entrypoints_implemented':False,'model_calls':0,'training_runs':0,'GPU_runs':0,'paid_cloud_usage':0,'new_agents':0,
 'local_functional_acceptance':True,'current_batch_runtime_errors':0,'current_batch_hydration_warnings':0,
 'prior_whole_book_hydration_warning_open':True,'whole_book_performance_gate_complete':False,'large_chunk_warning_preserved':True,
 'source_anomalies_resolved':False,'family_complete':False,'public_release':False,'whole_goal_complete':False,
 'next':'按seed-video-formal-v1/adoption-next.md接续Seed实时语音/LiveInterpret/Seed Audio/SeedRealtime及Seed3D必要分支；先核已读范围，未读原文真实通读再正式制作。',
 'limits':['Finite source arithmetic is not model quality replication.','B/C/D training, service and multi-GPU additions are complete designs with unimplemented entrypoints.',
 'No new dynamic video viewing or audio listening.','Source 0.56 scale anomaly,20/22 task distinction and comparison-scope limits remain visible.',
 'Full-book hydration, performance, remaining families/17 directions/Datawhale and final public acceptance remain open.']}
save(D/'final-evidence.json',summary)
save(R/'research/seed-video-formal-acceptance-v1.json',{'summary':summary,'reading':f'reading/{N}.md','evidence':f'{N}/final-evidence.json','formal_lock':f'{N}/formal-lock.json','next':f'{N}/adoption-next.md','public_release':False,'whole_goal_complete':False})
paragraphs=[
 '**最新续作定位（Seed视频正式接入）**：2026-10-27，Goal active，父c54e44af。四正式页（Seed视频、Seedance1.0、联合音画、评价）、三交互、独立CPU伴随包及Lab152/153完整B/C/D增量设计完成局部验收。398正文+7导航，45节24答案5公式；复用三报告63页及两摘要12页，新增论文/Datawhale/动态视频/试听信用均0。',
 '**实际检查**：467测试、32明暗/四宽度/22px布局、24答案、4搜索/收藏/进度恢复、3锚点、53对比度；11组有限核查、13篡改拒绝、隔离解压重跑和实际下载一致。192源/派生摘要、35旧正式文件及旧Lab28,975索引记录保全；72根文件精确、两README只追加。新B/C/D入口未实现，0模型/训练/GPU/云费/代理。原表0.56、20/22口径等保持来源问题。',
 '**下一步**：按seed-video-formal-v1/adoption-next.md接Seed实时语音/LiveInterpret/Seed Audio/SeedRealtime及Seed3D必要分支；本批前端无运行错误，但旧hydration和大chunk性能门仍未闭合。其余家族/17方向/Datawhale与最终公开验收继续；私有push不是全书完成。详reading/seed-video-formal-v1.md和seed-video-formal-acceptance-v1.json。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1
    (R/rel).write_bytes(old[:at]+('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()+old[at:])
    now=(R/rel).read_bytes();assert now[:at]==old[:at] and now.endswith(old[at:]);maintenance.append({'file':record(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-27：Seed视频正式四页、三交互与完整增量设计\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(old);maintenance.append({'file':record(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode();obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');before=copy.deepcopy(seed)
seed['state']='video_formal_four_pages_three_interactions_companion_incremental_design_locally_verified';seed['next']=summary['next'];seed['last_checked']='2026-10-27'
entry=next(x for x in seed['entries'] if x['name']=='Seedance视频与音画生成');entry['state']='fixed_reports_formal_integration_and_incremental_design_done_media_unreviewed';entry['next']=summary['next']
seed['reading_records'] += [f'reading/{N}.md']
seed['seed_video_formal_checkpoint']={'reading':f'reading/{N}.md','acceptance':'seed-video-formal-acceptance-v1.json','evidence':f'{N}/final-evidence.json','formal_lock':f'{N}/formal-lock.json',
 'pages':4,'interactions':3,'finite_groups':11,'table_numeric_cells':2008,'manual_anchor_subset':163,'formal_content':398,'new_reading_credit':0,'incremental_design_complete':True,'new_model_runs':0,'local_functional_acceptance':True,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==before
block=text[start:start+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);new=text[:start]+replacement+text[start+length:]
(R/rel).write_bytes(new.encode());assert json.loads(new)==obj and new[:start]==text[:start] and new[start+len(replacement):]==text[start+length:]
restored=copy.deepcopy(seed)
for key in ['state','next','last_checked','reading_records']:restored[key]=before[key]
del restored['seed_video_formal_checkpoint']
for item in restored['entries']:
    if item['name']==entry['name']:
        original=next(x for x in before['entries'] if x['name']==entry['name'])
        for key in ['state','next']:item[key]=original[key]
assert restored==before
maintenance.append({'file':record(R/rel),'bytes_outside_Seed_preserved':True,'other_entries_and_previous_checkpoints_preserved':True})
save(D/'maintenance-check.json',{'passed':True,'files':maintenance})
files=[R/x['file'] for x in c['pages']]+[R/p for p in local('integration.json')['append_only']]
files += [R/'docs/.vitepress/theme'/p for p in ['index.js','data/catalog.json','components/CausalVideoBudgetLab.vue','components/AVTimelineLab.vue','components/VideoEvidenceLab.vue','components/seed-video-lab.css','utils/seed-video.mjs']]
files += [R/'tests/seed-video.test.mjs',R/'docs/public/labs/seed-video/seed-video-v1.zip']
L=R/'labs/152-turning-boat/seed-video-v1';files+=sorted(p for p in L.rglob('*') if p.is_file())
assert len(files)==38
evidence=[p for p in sorted(D.iterdir()) if p.is_file() and p.suffix in ['.json','.log','.py','.js','.mjs','.md'] and p.name not in ['formal-lock.json','seal-v1.log']]
save(D/'formal-lock.json',{'files':[record(p) for p in files],'screenshots':[record(p) for p in pngs],'evidence_files':[record(p) for p in evidence]})
print(json.dumps({'status':summary['status'],'formal_content':398,'tests':467,'layouts':32,'public_release':False}))
