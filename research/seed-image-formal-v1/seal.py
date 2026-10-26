"""Seal verified local integration without re-crediting previous source reading."""
from pathlib import Path
import ast,copy,datetime,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='1a8489b3d98ac94dd76b175cf61f13f64eda460c'
def read(p):return json.loads(p.read_bytes())
def local(n):return read(D/n)
def save(p,obj):
    with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def same(row):
    got=record(R/row.get('path',row.get('file')));assert got['bytes']==row['bytes'] and got['sha256']==row['sha256']
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==BASE
assert not git('diff','--cached','--name-only').strip()
assert not git('ls-files','.references').strip()
for n in ['companion-run-v1','companion-verify-v1','controls-v1','tests-v1','catalog-v2','content-v2','package-v1','build-v1','preservation-v1','download-v1']:
    assert local(n+'.status.json')['exit_code']==0,n
assert local('content-v1.status.json')['exit_code']!=0
tests=(D/'tests-v1.log').read_text('utf-8');assert '# tests 460' in tests and '# pass 460' in tests and '# fail 0' in tests
content=local('content-check-v2.json');assert content['passed'] and content['markdown_files']==401 and content['answers']==30 and content['strict_formulas']==13
assert sum(x['sections'] for x in content['pages'])==51
for row in content['pages']:same(row)
controls=local('companion-controls.json');assert controls['passed'] and len(controls['tampered_record_cases'])==13 and all(x['rejected'] for x in controls['tampered_record_cases'])
assert controls['overwrite_refused_without_changes'] and controls['disabled_assertions_refused_before_output'] and controls['original_record_still_passes']
inter=local('browser-interactions-v1.json');assert inter['passed'] and inter['reward_cases']==14 and inter['cost_cases']==36 and inter['quality_numeric_cells']==78
layout=[local(f'browser-layout-{i}-v1.json') for i in range(5)]
assert all(x['passed'] for x in layout) and sum(x['layout_combinations'] for x in layout)==40
assert sum(x['answers_opened'] for x in layout)==30 and sum(x['bookmarks_restored'] for x in layout)==5
reader=local('browser-reader-v2.json');assert reader['passed'] and len(reader['search_queries'])==5 and len(reader['anchors'])==3 and reader['favorites']==5
assert reader['code_copies']==reader['downloads']==1 and reader['mobile_navigation'] and reader['sidebar_entry']
visual=local('browser-visual-v1.json');final=local('browser-final-v2.json')
assert visual['passed'] and visual['contrast_cases']==33 and final['passed'] and final['warning']['ratio']>=4.5
assert not any(final['audit'][k] for k in ['errors','consoleErrors','consoleWarnings'])
assert final['unexplained_failures']==0 and final['startup_connection_refusals']==3 and final['expected_download_aborts']==2
assert local('preview-closure.json')['passed'] and "Browser 'seedimage' closed" in (D/'browser-close-v1.log').read_text('utf8')
package=local('package-check.json');download=local('download-check.json');assert package['passed'] and download['passed']
assert package['sha256']=='35d5a6aecadd8513cdc659bcdd6690afa4c6cfa091ef5438499789497abb36cb'
for row in download['files']:same(row)
assert download['http']['sha256']==package['sha256'] and download['manifest_members_checked']==19
pres=local('preservation-check.json');assert pres['passed'] and pres['source_records_rehashed']==1004 and pres['old_lab_exact']==5710
companion=R/'labs/151-preserve-edits/seed-image-v1'
cs=read(companion/'reference-run/summary.json');assert cs['groups']==20 and cs['published_numeric_cells']==199 and cs['model_calls']==cs['training_runs']==cs['GPU_runs']==0
pngs=sorted((R/'output/playwright'/N).rglob('*.png'));assert len(pngs)==52
viewed=[
 ('layout/models-seed-image-390-light.png','22px正文和长标题自然换行，阅读工具与前置入口无水平溢出。'),
 ('layout/papers-seedream-320-dark.png','320px深色长标题与正文可读，无裁切；窄屏段落保持连续。'),
 ('layout/papers-rewarddance-390-light.png','40与60的原始概率卡片和标签清楚，控制区适配窄屏。'),
 ('layout/papers-hyper-bagel-1365-dark.png','桌面加速预算和堆叠耗时条清楚，16.67与4.62口径分开。'),
 ('visual/rewarddance-390-dark.png','80与66.7的二类概率和条形在深色窄屏可辨认。'),
 ('visual/hyper-bagel-390-light.png','任务选择、NFE与成本滑块纵向排列，22px文字未挤压控制项。'),
 ('visual/editing-one-mobile.png','质量表横向滚动后负差值仍可读，横向滚动提示保留。'),
 ('visual/empty-denominator-mobile.png','浅色零判断警告清楚；恢复与零GSB控制可见。'),
 ('sidebar-390.png','移动侧栏覆盖层正常，长编名换行，阅读内容没有撑宽窗口。'),
 ('visual/empty-denominator-mobile-dark.png','深色零判断警告与按钮文字清楚，GSB零输入显示正确。')]
vr={'generated_screenshots':len(pngs),'actually_viewed_count':len(viewed),'actually_viewed':[{'file':record(R/'output/playwright'/N/p),'observation':o} for p,o in viewed],
    'all_screenshots_manually_viewed':False,'automated_contrast_cases':34,'passed':True}
save(D/'visual-review.json',vr)
summary={'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active',
 'status':'five_pages_two_interactions_companion_and_incremental_design_locally_verified',
 'new_formal_pages':5,'new_interactions':2,'formal_content':394,'navigation':7,'sections':51,'answers':30,'strict_formulas':13,'local_body_links':20,
 'new_paper_reading_credit':0,'new_Datawhale_reading_credit':0,'new_video_viewing_credit':0,'new_audio_listening_credit':0,'adopted_previous_reports':7,'adopted_previous_report_pages':130,'product_disclosure_pages_separate':7,
 'finite_groups':20,'published_numeric_cells':199,'tamper_rejections':13,'isolated_package_restore_and_fresh_run':True,
 'package_sha256':package['sha256'],'package_bytes':35516,'package_members':20,'manifest_members':19,'browser_download_and_HTTP_identity':True,
 'node_tests_passed':460,'node_tests_failed':0,'build_passed':True,'build_seconds':local('build-v1.status.json')['seconds'],
 'browser_layouts':40,'browser_font_px':22,'browser_answers_opened':30,'browser_bookmark_restores':5,'search_queries':5,'favorites':5,'anchors':3,'cross_links':5,'code_copies':1,
 'browser_reward_cases':14,'browser_empty_modes':2,'browser_GSB_cases':7,'browser_cost_cases':36,'browser_quality_cells':78,'keyboard_ranges':2,'contrast_cases':34,'screenshots':52,'screenshots_actually_viewed':10,
 'runtime_errors':0,'runtime_warnings':0,'startup_connection_refusals':3,'expected_download_aborts':2,'unexplained_request_failures':0,
 'owned_browser_closed':True,'owned_preview_closed':True,'prior_whole_book_hydration_warning_open':True,'whole_book_performance_gate_complete':False,
 'old_source_records_rehashed':1004,'old_Lab_files_unchanged':5710,'old_Lab_READMEs_append_only':2,'old_formal_files_unchanged':20,'old_catalog_entries_preserved':396,'existing_entrances_append_only':6,
 'model_calls':0,'training_runs':0,'GPU_runs':0,'weight_downloads':0,'paid_cloud_usage':0,'new_agents':0,'new_dependency_installs':0,
 'incremental_B_C_D_design_complete':True,'new_B_C_D_entrypoints_implemented':False,'new_B_C_D_model_runs':0,
 'source_snapshots_committed':False,'formal_integration':True,'local_functional_acceptance':True,'family_complete':False,'public_release':False,'whole_goal_complete':False,
 'next':'Seedance关键官方报告固定与实际通读；媒体按实际观看与听核范围单独记录，继续其余Seed/家族/17方向/Datawhale与全书终验。',
 'limits':['Finite arithmetic and known-answer verification are not model quality replication or independent proof.',
 'B/C/D model, service and multi-GPU extensions are complete designs; their new entrypoints are not implemented or run.',
 'Previous whole-book hydration warning and performance gates remain open despite a clean local browser batch.',
 'Public release and whole-goal completion remain pending.'],
 'retained_harness_failures':['content-v1: YAML Date versus serialized string, fixed in v2','browser-reader-v1: zero-height anchor visibility, v2 checks attachment and actual viewport position','browser-final-v1: toggled already-enabled empty state; v2 resets first','browser-goto-v1: preview startup refused; same owned process became ready without restart']}
save(D/'final-evidence.json',summary)
save(R/'research/seed-image-formal-acceptance-v1.json',{'summary':summary,'reading':'reading/seed-image-formal-v1.md','evidence':f'{N}/final-evidence.json','formal_lock':f'{N}/formal-lock.json','visual_review':f'{N}/visual-review.json','package_check':f'{N}/package-check.json','download_check':f'{N}/download-check.json','next':f'{N}/adoption-next.md','family_complete':False,'public_release':False,'whole_goal_complete':False})
paragraphs=[
 '**最新续作定位（Seed图像正式接入）**：2026-10-27，Goal active，父1a8489b3。五正式页（Seed图像总览、Seedream、SeedEdit、RewardDance、Hyper-BAGEL）、两原创交互、独立CPU附件及Lab151/113的B/C/D完整增量设计已局部验收。394正文+7导航，新增51节30答案；复用既有7报告130页及5Pro披露7页，新增论文/Datawhale/媒体阅读信用为0。详reading/seed-image-formal-v1.md和seed-image-formal-acceptance-v1.json。',
 '**实际核验与边界**：460测试通过、生产构建通过；20有限组199公开数值、13篡改拒绝、ZIP隔离重跑与网站/浏览器/HTTP下载一致。40布局、34对比度、5搜索/收藏/书签、3锚点、代码复制通过；52截图实际看10。1004来源摘要、5710旧Lab原样/2README仅追加、20旧正式文件保全。新模型/训练/GPU/云费/代理/试听均0；B/C/D新入口尚未实现或执行。专属预览及浏览器已关闭。',
 '**直接下一步**：按seed-image-formal-v1/adoption-next.md进入Seedance关键报告固定与逐页阅读，动态媒体另记真实观看/听核；不重复本批或旧阅读。全书既有hydration/性能门、其余Seed/全部家族17方向/Datawhale及公开终验仍继续。仓库保持私有，尚未complete。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    at=old.index(b'\n')+1;(R/rel).write_bytes(old[:at]+('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()+old[at:])
    new=(R/rel).read_bytes();assert new[:at]==old[:at] and new.endswith(old[at:])
    maintenance.append({'file':record(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-27：Seed图像五正式页、交互与可复核附件\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(old);maintenance.append({'file':record(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode();obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');before=copy.deepcopy(seed)
seed['state']='image_branch_five_pages_two_interactions_companion_locally_checked_other_branches_pending'
seed['next']=summary['next'];seed['last_checked']='2026-10-27'
entry=next(x for x in seed['entries'] if x['name']=='Seedream与SeedEdit图像生成/编辑')
entry['state']='seven_reports_five_pages_two_interactions_companion_and_B_C_D_design_locally_checked'
entry['next']='正式接入及有限机制复核完成；B/C/D新模型/服务/多卡入口仍为设计，未运行。保留全书来源、hydration、性能及公开终验。'
seed['reading_records'] += [f'reading/{N}.md']
seed['seed_image_formal_checkpoint']={'reading':f'reading/{N}.md','acceptance':'seed-image-formal-acceptance-v1.json','evidence':f'{N}/final-evidence.json','formal_lock':f'{N}/formal-lock.json',
 'pages':5,'interactions':2,'finite_groups':20,'published_numeric_cells':199,'package_sha256':package['sha256'],'formal_content':394,'new_reading_credit':0,'incremental_design_complete':True,'new_model_runs':0,'local_functional_acceptance':True,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==before
block=text[start:start+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);newtext=text[:start]+replacement+text[start+length:]
(R/rel).write_bytes(newtext.encode());assert json.loads(newtext)==obj and newtext[:start]==text[:start] and newtext[start+len(replacement):]==text[start+length:]
restored=copy.deepcopy(seed)
for key in ['state','next','last_checked','reading_records']:restored[key]=before[key]
del restored['seed_image_formal_checkpoint']
oldentry=next(x for x in before['entries'] if x['name']==entry['name']);newentry=next(x for x in restored['entries'] if x['name']==entry['name'])
for key in ['state','next']:newentry[key]=oldentry[key]
assert restored==before
maintenance.append({'file':record(R/rel),'bytes_outside_Seed_preserved':True,'other_Seed_entries_and_old_checkpoints_preserved':True})
save(D/'maintenance-check.json',{'passed':True,'files':maintenance})
integration=local('integration.json')
paths=[R/row['file'] for row in content['pages']]+[R/p for p in integration['append_only_existing']]
paths += [R/p for p in ['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/RewardContractLab.vue','docs/.vitepress/theme/components/ImageAccelerationLab.vue','docs/.vitepress/theme/components/seed-image-lab.css','docs/.vitepress/theme/utils/seed-image.mjs','tests/seed-image.test.mjs','docs/public/labs/seed-image/seed-image-v1.zip']]
paths += sorted(p for p in companion.rglob('*') if p.is_file());assert len(paths)==38
save(D/'formal-lock.json',{'parent_commit':BASE,'files':[record(p) for p in paths],'screenshots':[record(p) for p in pngs],
 'evidence_files':[record(p) for p in sorted(D.glob('*.json')) if p.name not in {'lab-preservation.json','formal-lock.json'}],
 'source_reading_credit':0,'local_acceptance_only':True,'public_release':False})
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
print(json.dumps({'passed':True,'formal_pages':394,'new_pages':5,'tests':460,'layouts':40,'screenshots_viewed':10,'formal_locked_files':len(paths),'whole_goal_complete':False},ensure_ascii=False))
