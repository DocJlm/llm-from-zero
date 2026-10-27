from pathlib import Path
import copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
def read(p):return json.loads(p.read_bytes())
def local(name):return read(D/name)
def save(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
start=local('start.json');base=start['parent_commit']
assert git('rev-parse','HEAD').decode().strip()==base
assert not git('diff','--cached','--name-only').strip()
for name in ['catalog-v1','content-v1','tests-v1','build-v1','claims-v1','preservation-v2','download-v1']:
 assert local(name+'.status.json')['exit_code']==0,name
test=(D/'tests-v1.log').read_text('utf8');assert '# tests 491' in test and '# pass 491' in test and '# fail 0' in test
c=local('content-check.json');assert c['passed'] and c['formal_content']==413 and c['sections']==41 and c['answers']==24 and c['strict_formulas']==6
for x in c['pages']:assert rec(R/x['file'])=={'path':x['file'],'bytes':x['bytes'],'sha256':x['sha256']}
for i in range(4):
 x=local(f'browser-layout-{i}-v1.json');assert x['passed'] and x['layout_combinations']==8 and x['answers_opened']==6 and x['bookmarks_restored']==1
interaction=local('browser-interactions-v1.json');assert interaction['passed'] and interaction['keyboard']['left']>0 and interaction['mouse']>0
reader=local('browser-reader-v1.json');assert reader['passed'] and len(reader['search_queries'])==4 and len(reader['crosslinks'])==7
assert len(reader['anchors'])==2 and all(0<=x['top']<280 for x in reader['anchors'])
assert reader['favorites']==4 and reader['code_copies']==reader['downloads']==1
visual=local('browser-visual-v1.json');assert visual['passed'] and visual['widget_layout_combinations']==16 and visual['contrast_cases']==120
assert local('browser-details-v1.json')['passed']
final=local('browser-final-v1.json');assert final['passed'] and final['unexplained_failures']==0
assert not any(final['audit'][k] for k in ['errors','consoleErrors','consoleWarnings'])
assert local('preview-closure.json')['passed']
assert "Browser 'mistralearly' closed" in (D/'browser-close-v1.log').read_text('utf8')
download=local('download-check.json');assert download['passed'] and download['all_five_copies_equal']
claims=local('claims-check.json');assert claims['passed'] and claims['original_source_records']==78 and claims['code_source_records']==44 and claims['CPU_Lab_files_preserved']==22
pres=local('preservation-check.json');assert pres['passed'] and pres['protected_Lab_index_records']==67176
vr=local('visual-review.json');assert vr['passed'] and len(vr['files'])>=8
for row in vr['files']:assert all(rec(R/row['path'])[k]==row[k] for k in ['bytes','sha256'])
assert git('ls-files','-s','-z','--','labs')==(D/'labs-index.bin').read_bytes() and not git('diff','HEAD','--name-only','--','labs').strip()
assert not git('ls-files','--','.references').strip()
for rel in start['maintenance']:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()
for rel in start['append_only']:assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes())
assert set(git('diff','HEAD','--name-only').decode().splitlines())==set(start['append_only']+['docs/.vitepress/theme/data/catalog.json'])
next_step='按mistral-early-formal-v1/adoption-next.md继续7B后续/8x22B及NeMo、Ministral3必要原文与采用配置，再续现代分支；全书17方向、Datawhale与公开终验继续。'
summary={'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':base,'previous_goal_turn':'progress','goal_status':'active',
 'status':'early_Mistral_formal_pages_widgets_and_existing_CPU_package_locally_accepted','new_pages':4,'formal_content':413,'navigation':7,'sections':41,'answers':24,'strict_formulas':6,
 'new_widgets':2,'route_local_static_imports':True,'global_theme_index_preserved':True,'old_course_append_only':3,'new_Lab_files':0,
 'existing_Lab':'labs/160-label-window','existing_CPU_worlds':2112,'existing_CPU_examples':4224,'existing_rule_predictions':16896,'existing_negative_controls':25,
 'CPU_package_reused_byte_exact':True,'package_members':23,'actual_browser_and_HTTP_download_passed':True,
 'unit_tests_passed':491,'Python_JS_window_cases':512,'Python_JS_routing_cases':76,'page_layout_combinations':32,'widget_layout_combinations':16,'text_contrast_cases':120,
 'large_reader_font_px':22,'widget_table_font_px':19.8,'search_queries':4,'favorite_and_progress_pages':4,'crosslinks_clicked':7,'crosspage_anchors':2,'code_copy_checks':1,
 'screenshots_created':len(list((R/f'output/playwright/{N}').rglob('*.png'))),'screenshots_actually_viewed':len(vr['files']),
 'new_primary_reading_credit':0,'new_Datawhale_credit':0,'source_records_preserved':122,'existing_Lab_index_records_preserved':67176,
 'new_neural_training_entrypoints_implemented':False,'complete_training_and_GPU_design_preserved':True,
 'full_neural_model_forwards':0,'training_steps':0,'GPU_calls':0,'new_agents':0,'new_audio_listening':0,'paid_cloud_usage':0,'dependency_installs':0,
 'current_browser_errors':0,'prior_hydration_cause_resolved':False,'whole_book_performance_gate_complete':False,'family_complete':False,'public_release':False,'whole_goal_complete':False,'next':next_step}
save(D/'summary.json',summary)
formal=[R/x['file'] for x in c['pages']]+[R/rel for rel in start['append_only']]+[R/'docs/.vitepress/theme/components'/n for n in ['MistralWindowLab.vue','MistralRouterLab.vue','mistral-early-lab.css']]
formal += [R/'docs/.vitepress/theme/utils/mistral-early.mjs',R/'tests/mistral-early.test.mjs',R/'docs/public/labs/label-window/label-window-v1.zip']
formal += [R/x['path'] for x in read(R/'research/manifests/label-window-cpu-v1.json')['Lab_files']]
assert len(formal)==35
save(R/f'research/manifests/{N}.json',{'parent_commit':base,'files':[rec(p) for p in formal],
 'adopted_source_manifests':['mistral-intake-v1.json','mistral-early-code-v1.json','label-window-cpu-v1.json'],'new_reading_credit':0,'source_snapshots_committed':False})
save(R/'research/mistral-early-formal-acceptance-v1.json',{'passed_bounded_formal_acceptance':True,'summary':summary,'content':f'{N}/content-check.json','claims':f'{N}/claims-check.json',
 'runtime':f'{N}/browser-final-v1.json','download':f'{N}/download-check.json','reading':f'reading/{N}.md','family_complete':False,'whole_goal_complete':False})
paragraphs=[
 '**最新续作定位（Mistral早期正式接入）**：2026-10-27，Goal active，父33cc53f7。早期家族、7B带读、Mixtral带读、抽屉标签实验四正式页与两交互局部验收。413正文+7导航，41节24答案6公式；复用已读两报告22页、3030行采用文本和Lab160包，新增论文/Datawhale信用0。',
 '**实际检查与保全**：491测试、生产构建、512窗口/76路由跨语言、32页面及16交互布局、120文字对比度、4搜索/收藏/进度、7互链2锚点、复制和真实下载通过。23成员CPU包五份SHA一致，旧122来源与67176 Lab索引保全，三课程仅追加。完整神经训练/GPU仍设计；0模型/训练/GPU/安装/代理/云费/新试听。',
 '**直接下一步**：'+next_step+' 当前批浏览器无运行错误，旧hydration原因及大chunk性能门继续；早期专题不等于整个家族完成，私有push不等于首版验收。详reading/mistral-early-formal-v1.md与mistral-early-formal-acceptance-v1.json。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
 old=(D/'before'/rel).read_bytes();at=old.index(b'\n')+1;addition=('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()
 (R/rel).write_bytes(old[:at]+addition+old[at:]);maintenance.append(rec(R/rel))
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes()
(R/rel).write_bytes(old+('\n\n## 2026-10-27：Mistral早期专题与窗口/路由交互正式接入\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode());maintenance.append(rec(R/rel))
rel='research/model-source-inbox.json';text=(D/'before'/rel).read_bytes().decode();obj=json.loads(text)
family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
family['state']='early_Mistral7B_Mixtral_formal_topics_and_CPU_experiment_accepted_modern_branches_pending';family['last_checked']='2026-10-27';family['next']=next_step
entry=next(x for x in family['entries'] if x['name']=='Mistral7B与Mixtral早期开放路线');entry['state']='early_reports_code_formal_topics_widgets_and_CPU_companion_locally_accepted';entry['next']='完整训练仍设计；现代后续版本与家族分支继续，最终公开前复核采用资料。'
family['reading_records'].append(f'reading/{N}.md');key='early_formal_checkpoint';assert key not in family
family[key]={'manifest':f'manifests/{N}.json','acceptance':'mistral-early-formal-acceptance-v1.json','pages':[x['id'] for x in c['pages']],
 'widgets':2,'tests':491,'real_browser_download':True,'neural_training_implemented':False,'family_complete':False}
pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a]
lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
new=text[:a]+replacement+text[a+length:];assert json.loads(new)==obj
restore=copy.deepcopy(family)
for k in ['state','last_checked','next','reading_records']:restore[k]=before[k]
del restore[key]
for e in restore['entries']:
 if e['name']==entry['name']:
  previous=next(x for x in before['entries'] if x['name']==e['name'])
  for k in ['state','next']:e[k]=previous[k]
assert restore==before
(R/rel).write_bytes(new.encode());maintenance.append(rec(R/rel))
save(D/'maintenance-check.json',{'passed':True,'files':maintenance,'prior_content_bytes_preserved':True,'other_family_bytes_and_prior_checkpoints_preserved':True})
excluded={'formal-lock.json','seal-v1.log','seal-v1.status.json'}
evidence=[p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]
evidence += [R/f'research/reading/{N}.md',R/f'research/manifests/{N}.json',R/'research/mistral-early-formal-acceptance-v1.json']
save(D/'formal-lock.json',{'files':[rec(p) for p in formal],
 'screenshots':[rec(p) for p in sorted((R/f'output/playwright/{N}').rglob('*.png'))],
 'evidence_files':[rec(p) for p in evidence],'maintenance_files':maintenance+[rec(R/'docs/.vitepress/theme/data/catalog.json')]})
print(json.dumps({'passed':True,'formal_files':len(formal),'content':413,'tests':491,'screenshots_viewed':len(vr['files']),'goal_status':'active'}))
