from pathlib import Path
import copy, datetime, hashlib, json, subprocess

R=Path(__file__).resolve().parents[2]; D=Path(__file__).resolve().parent; N=D.name
def read(p): return json.loads(p.read_bytes())
def local(n): return read(D/n)
def save(p,x):
    if p.exists():
        assert p.name in {'visual-review.json','summary.json'} and read(p)==x,p
        return
    with p.open('x',encoding='utf8',newline='\n') as f:
        json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False); f.write('\n')
def rec(p):
    b=p.read_bytes()
    return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def git(*a): return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)

start=local('start.json'); base=start['parent_commit']
assert git('rev-parse','HEAD').decode().strip()==base
assert not git('diff','--cached','--name-only').strip()
for label in ['content-v3','tests-v3','build-v3','preservation-v1','download-v3']:
    assert local(label+'.status.json')['exit_code']==0,label
test=(D/'tests-v3.log').read_text('utf8')
assert '# tests 495' in test and '# pass 495' in test and '# fail 0' in test
c=local('content-check-v3.json')
assert c['passed'] and (c['sections'],c['answers'],c['strict_formulas'],c['formal_content'],c['markdown_files'])==(37,18,6,416,423)
snapshot=local('build-v3-source-snapshot.json')['files']; assert len(snapshot)==14
for row in snapshot: assert rec(R/row['path'])==row,row['path']
for row in c['pages']: assert rec(R/row['file'])=={'path':row['file'],'bytes':row['bytes'],'sha256':row['sha256']}
for i in range(4):
    x=local(f'browser-layout-{i}-v2.json')
    assert x['passed'] and x['layout_combinations']==8 and x['answers_opened']==6 and x['bookmarks_restored']==1
interaction=local('browser-interactions-v2.json')
assert interaction['passed'] and interaction['keyboard']['left']>0 and interaction['mouse']>0
reader=local('browser-reader-v2.json')
assert reader['passed'] and len(reader['search_queries'])==5 and len(reader['crosslinks'])==6
assert len(reader['anchors'])==2 and all(60<=x['top']<=230 for x in reader['anchors'])
assert reader['favorites']==3 and reader['code_copies']==reader['downloads']==1
assert reader['mobile_navigation'] and reader['sidebar_entry']
visual=local('browser-visual-v2.json'); numeric=local('browser-numeric-v2.json')
assert visual['passed'] and visual['widget_layout_combinations']==16 and visual['contrast_cases']==104
assert numeric['passed'] and numeric['numeric_table_layout_combinations']==16
assert local('browser-details-v2.json')['passed']
final=local('browser-final-v2.json')
assert final['passed'] and final['unexplained_failures']==0 and final['download_navigation_aborts']==1
assert not any(final['audit'][k] for k in ['errors','consoleErrors','consoleWarnings'])
assert local('preview-closure-v3.json')['passed'] and local('dev-smoke-closure.json')['process_exited']
assert local('ports-final-check.json')['passed'] and local('ports-final-check.json')['listening'] is False
assert "Browser 'ministral3' closed" in (D/'browser-close-v2.log').read_text('utf8')
download=local('download-check-v3.json')
assert download['passed'] and download['all_members_verified'] and download['real_browser_download_present']
assert len(download['copies'])==5 and len({(x['bytes'],x['sha256'],x['members']) for x in download['copies']})==1
assert download['copies'][0]['members']==23
pres=local('preservation-check.json')
assert pres['passed'] and pres['protected_Lab_index_records']==67198 and pres['old_Mistral_source_files']==303
assert git('ls-files','-s','-z','--','labs')==(D/'labs-index.bin').read_bytes()
assert not git('diff','HEAD','--name-only','--','labs').strip() and not git('ls-files','--','.references').strip()
for rel in start['maintenance']: assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes(),rel
for rel in start['append_only']: assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes()),rel
assert (R/'docs/.vitepress/theme/index.js').read_bytes()==(D/'before/docs/.vitepress/theme/index.js').read_bytes()
assert set(git('diff','HEAD','--name-only').decode().splitlines())==set(start['append_only']+['docs/.vitepress/theme/data/catalog.json'])

# Observations refer to the twelve images actually viewed in the finishing turn.
seen=[
    ('numeric/parameters-390-light.png','参数数字整行，表格内部滚动，邻近正文未溢出。'),
    ('numeric/parameters-right-390-dark.png','滚动右端显示26/34/40GiB及完整表头，暗色可读。'),
    ('numeric/resources-390-light.png','教师/中小学生参数449952/152256/49488整行可读。'),
    ('numeric/resources-right-390-dark.png','右端KV 62976/41984/20992字节完整可读，说明保留理论下界边界。'),
    ('layout-final/models-mistral-small-models-390-light.png','窄屏初始化来源和固定教师分为两卡，控件与文字无横向溢出。'),
    ('layout-final/papers-ministral3-320-dark.png','320px暗色输入、保留层数和层卡清楚，控件在容器内。'),
    ('visual/layer-1365-light.png','桌面三层与选择/顺序说明清楚，默认原序结果可辨。'),
    ('visual/cascade-1365-dark.png','错误教师对照与警示一致，两个来源卡及预算区清楚。'),
    ('visual/layer-error-390-dark.png','窄屏正确5/7与重排7/3、原因和复位按钮完整可读。'),
    ('visual/cascade-error-390-dark.png','窄屏教师变化警示及预算表清楚，表格有局部滚动范围。'),
    ('details/commands-390-light.png','最终截图确为第2节下载与命令区，代码横向滚动，解释正常换行。'),
    ('details/SwiGLU-formula-390-light.png','公式在独立滚动容器内，FFN配对和矩阵约定讲解可读。')]
vr={'passed':True,'scope':'Final build-v3, browser-v2; actual image views only','actually_viewed_images':12,
    'preliminary_actually_viewed_images':10,'all_generated_images_claimed_viewed':False,
    'files':[dict(rec(R/f'output/playwright/{N}/final-v3/{p}'),observation=o) for p,o in seen]}
screens=sorted((R/f'output/playwright/{N}').rglob('*.png'))
final_screens=sorted((R/f'output/playwright/{N}/final-v3').rglob('*.png'))
assert len(screens)==138 and len(final_screens)==78 and len(local('visual-preliminary-review.json')['rows'])==10
save(D/'visual-review.json',vr)
next_step='按ministral3-formal-v1/adoption-next.md继续Small/Medium/Large与Magistral的一手原文和采用实现，再续其他分支、17方向、Datawhale和全书终验。'
checked_at=local('summary.json')['checked_at'] if (D/'summary.json').exists() else datetime.datetime.now(datetime.timezone.utc).isoformat()
summary={'date':'2026-10-28','checked_at':checked_at,'parent_commit':base,
    'previous_goal_turn':'progress','goal_status':'active','status':'modern_small_formal_pages_widgets_and_existing_CPU_package_locally_accepted',
    'new_pages':3,'formal_content':416,'navigation':7,'sections':37,'answers':18,'strict_formulas':6,'local_links':14,
    'new_widgets':2,'new_local_numeric_table_wrapper':1,'route_local_static_imports':True,'global_theme_index_preserved':True,
    'old_pages_append_only':3,'new_Lab_files':0,'existing_Lab':'labs/161-shop-count','existing_CPU_worlds':2816,
    'existing_CPU_examples':5632,'existing_rule_predictions':22528,'existing_negative_controls':28,
    'CPU_package_reused_byte_exact':True,'package_members':23,'download_copies_equal':5,'actual_browser_and_HTTP_download_passed':True,
    'unit_tests_passed':495,'layer_finite_inputs':294,'final_build':'build-v3','build_seconds':local('build-v3.status.json')['seconds'],
    'final_browser_batch':'v2','page_layout_combinations':32,'widget_layout_combinations':16,'numeric_table_layout_combinations':16,
    'text_contrast_cases':104,'large_reader_font_px':22,'widget_and_numeric_table_font_px':19.8,'search_queries':5,
    'favorite_and_progress_pages':4,'crosslinks_clicked':6,'crosspage_anchors':2,'code_copy_checks':1,
    'screenshots_created':138,'preliminary_screenshots':60,'final_screenshots':78,'preliminary_screenshots_actually_viewed':10,
    'final_screenshots_actually_viewed':12,'new_primary_reading_credit':0,'new_Datawhale_credit':0,'source_records_preserved':303,
    'existing_Lab_index_records_preserved':67198,'new_neural_training_entrypoints_implemented':False,
    'complete_training_and_GPU_design_preserved':True,'full_neural_model_forwards':0,'training_steps':0,'GPU_calls':0,
    'new_agents':0,'new_audio_listening':0,'paid_cloud_usage':0,'dependency_installs':0,'current_browser_errors':0,
    'prior_hydration_cause_resolved':False,'whole_book_performance_gate_complete':False,'family_complete':False,
    'public_release':False,'whole_goal_complete':False,'next':next_step}
save(D/'summary.json',summary)
formal=[R/x['path'] for x in snapshot if x['path']!='docs/.vitepress/theme/data/catalog.json']
formal += [R/x['path'] for x in read(R/'research/manifests/shop-count-cpu-v1.json')['lab_files']]
assert len(formal)==35 and len(set(formal))==35
save(R/f'research/manifests/{N}.json',{'parent_commit':base,'files':[rec(p) for p in formal],
    'adopted_source_manifests':['mistral-successors-primary-v1.json','ministral3-adopted-v1.json','shop-count-cpu-v1.json'],
    'final_source_snapshot':f'{N}/build-v3-source-snapshot.json','new_reading_credit':0,'source_snapshots_committed':False})
save(R/'research/ministral3-formal-acceptance-v1.json',{'passed_bounded_formal_acceptance':True,'summary':summary,
    'content':f'{N}/content-check-v3.json','source_binding':f'{N}/build-v3-source-snapshot.json','preservation':f'{N}/preservation-check.json',
    'runtime':f'{N}/browser-final-v2.json','download':f'{N}/download-check-v3.json','visual':f'{N}/visual-review.json',
    'reading':f'reading/{N}.md','family_complete':False,'whole_goal_complete':False})
paragraphs=[
    '**最新续作定位（Ministral3正式接入）**：2026-10-28，Goal active，父7ddfaa3f。现代小模型家族、Ministral3带读、两区门店实验三正式页与两交互、两张局部滚动数值表验收。416正文+7导航，37节18答案6公式；三旧页仅追加，原420目录对象保全。沿用已读资料与Lab161，新通读信用0。',
    '**实际检查与保全**：最终495测试与build-v3通过（917.63秒），32页面/16交互/16数值表布局、104对比度、5搜索、6互链2锚点、四页收藏/进度及复制/真实下载通过。最终78截图实际看12，初版60看10，修正与中间构建状态均留证。23成员ZIP五份字节一致；303来源与67198 Lab索引保全。完整神经训练仍设计，0完整模型/训练/GPU/安装/新代理/云费/新试听。',
    '**直接下一步**：'+next_step+' 本批浏览器与预览已关闭；旧hydration原因及大chunk性能门未关闭，私有push不等于首版验收。详reading/ministral3-formal-v1.md与ministral3-formal-acceptance-v1.json。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes(); at=old.index(b'\n')+1
    addition=('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()
    new=old[:at]+addition+old[at:]; assert new[:at]+new[at+len(addition):]==old
    (R/rel).write_bytes(new); maintenance.append(rec(R/rel))
rel='research/implementation-log.md'; old=(D/'before'/rel).read_bytes()
(R/rel).write_bytes(old+('\n\n## 2026-10-28：Ministral3三正式页、交互与实验下载\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(old); maintenance.append(rec(R/rel))
rel='research/model-source-inbox.json'; text=(D/'before'/rel).read_bytes().decode(); obj=json.loads(text)
family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral'); before=copy.deepcopy(family)
family['state']='modern_small_formal_topics_widgets_and_CPU_companion_locally_accepted_other_branches_pending'
family['last_checked']='2026-10-28'; family['next']=next_step
changes={'7B后续版本与Mixtral8x22B':'pinned_version_differences_formally_integrated_append_only',
    'NeMo、Ministral2410与Ministral3':'modern_small_sources_formal_topics_widgets_and_CPU_companion_locally_accepted'}
for e in family['entries']:
    if e['name'] in changes: e['state']=changes[e['name']]; e['next']=next_step
family['reading_records'].append(f'reading/{N}.md'); key='modern_small_formal_checkpoint'; assert key not in family
family[key]={'manifest':f'manifests/{N}.json','acceptance':'ministral3-formal-acceptance-v1.json',
    'pages':[x['id'] for x in c['pages']],'widgets':2,'numeric_table_wrapper':1,'tests':495,
    'real_browser_download':True,'neural_training_implemented':False,'family_complete':False}
pos=text.index('"family": "Mistral/Ministral"'); a=text.rfind('{',0,pos)
decoded,length=json.JSONDecoder().raw_decode(text[a:]); assert decoded==before
block=text[a:a+length]; nl='\r\n' if '\r\n' in block else '\n'; prefix=text[text.rfind('\n',0,a)+1:a]
lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines(); replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
new=text[:a]+replacement+text[a+length:]; assert json.loads(new)==obj
restore=copy.deepcopy(family)
for k in ['state','last_checked','next','reading_records']: restore[k]=before[k]
del restore[key]
for e in restore['entries']:
    if e['name'] in changes:
        previous=next(x for x in before['entries'] if x['name']==e['name'])
        for k in ['state','next']: e[k]=previous[k]
assert restore==before
assert new[:a]==text[:a] and new[a+len(replacement):]==text[a+length:]
(R/rel).write_bytes(new.encode()); maintenance.append(rec(R/rel))
save(D/'maintenance-check.json',{'passed':True,'files':maintenance,'prior_content_bytes_preserved':True,
    'other_family_bytes_and_prior_checkpoints_preserved':True,'entries_updated':list(changes)})
excluded={'formal-lock.json','seal-v3.log','seal-v3.status.json'}
evidence=[p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]
evidence += [R/f'research/reading/{N}.md',R/f'research/manifests/{N}.json',R/'research/ministral3-formal-acceptance-v1.json']
save(D/'formal-lock.json',{'files':[rec(p) for p in formal],'screenshots':[rec(p) for p in screens],
    'downloaded_artifacts':[rec(p) for p in sorted((R/f'output/playwright/{N}').rglob('*.zip'))],
    'evidence_files':[rec(p) for p in evidence],'maintenance_files':maintenance+[rec(R/'docs/.vitepress/theme/data/catalog.json')]})
print(json.dumps({'passed':True,'formal_files':35,'content':416,'tests':495,'final_screenshots_viewed':12,'goal_status':'active'}))
