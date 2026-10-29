from pathlib import Path
import copy,datetime,hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references'/D.name;N=D.name
def read(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def save(p,o):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(o,f,ensure_ascii=False,indent=2);f.write('\n')
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
parent=git('rev-parse','HEAD').decode().strip();assert parent.startswith('c4b66f7a')
assert not git('diff','HEAD','--name-only').strip() and not git('diff','--cached','--name-only').strip()
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
prior=read(D/'partial-lock.json')
for x in prior['files']:
 if x['path'] not in maintenance:assert rec(R/x['path'])==x
for x in prior['source_files']:assert rec(R/x['path'])==x
journals=[R/'research/reading/magistral-primary-v1.jsonl',R/'research/reading/magistral-primary-v1-visual.jsonl']
rows=[json.loads(x) for p in journals for x in p.read_text('utf8').splitlines()]
assert len(rows)==45 and len({x['id'] for x in rows})==45
for x in rows:assert all(rec(R/x['path'])[k]==x[k] for k in ['path','bytes','sha256'])
assert sum(x.get('new_full_report_credit',x.get('full_report_credit',0)) for x in rows)==1
progress=read(D/'reading-progress-full-report.json');assert progress['text_pages_read']==23 and len(progress['material_original_pages_viewed'])==18 and progress['new_full_report_credit']==1
finite=read(D/'finite-checks-v1.json');assert finite['passed'] and finite['groups']==9
assert finite['numerical_cells_sha256']==rec(D/'numerical-cells.json')['sha256']
save(D/'finite-run-v1.json',{'command':'.venv-resolution/Scripts/python.exe -B -X utf8 research/magistral-primary-v1/finite-checks.py','observed_tool_chunk':'5968f4','observed_exit_code':0,'script':rec(D/'finite-checks.py'),'result':rec(D/'finite-checks-v1.json'),'scope':'Actual standard-library scalar/numeric checks, no model training; no runtime or GPU cost inferred.'})
primary=[json.loads(x) for x in (D/'acquired.jsonl').read_text('utf8').splitlines()]
supplement=read(D/'visual-supplements.json');primary.append(supplement['blog_plot'])
primary_paths={x['path'] for x in primary};derived=[rec(p) for p in sorted(S.rglob('*')) if p.is_file() and p.relative_to(R).as_posix() not in primary_paths]
assert len(primary)==4 and len(derived)==49
for x in primary:assert all(rec(R/x['path'])[k]==x[k] for k in ['path','bytes','sha256'])
formal=read(R/'research/mistral-general-formal-v1/formal-lock.json')['files'];assert len(formal)==33
for x in formal:assert rec(R/x['path'])==x
assert not git('diff','HEAD','--name-only','--','docs','labs').strip() and not git('ls-files','--','.references').strip()
assert git('ls-files','-s','-z','--','labs')==(R/'research/mistral-general-formal-v1/labs-index.bin').read_bytes()
next_step='固定并核读Magistral Small/Medium的2506、2507、2509等具体公开版本、许可/模板/必要采用实现；先排重已有Small3.1/Pixtral来源，再把奖励、归一化、异步与评测边界转成完整原创实验设计和正式家族/带读/实验页。'
summary={'date':'2026-10-29','sealed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal_status':'active','status':'fixed_v1_report_and_visible_release_read_finite_checks_accepted_adoption_pending','full_reports_new':1,'report_pages':23,'material_original_pages_viewed':18,'figures':16,'tables':6,'high_resolution_detail_views':1,'visible_release_texts':1,'release_static_images_viewed':1,'embedded_videos_viewed':0,'journal_rows':45,'new_snapshot_files_before_Magistral':53,'initial_partial_snapshots_preserved':51,'additional_since_partial':2,'earlier_Mistral_snapshot_count':632,'cumulative_Mistral_snapshot_count':685,'finite_check_groups':9,'table_numeric_cells':84,'explicit_missing_cells':13,'scoped_figure_printed_cells':36,'clip_scalar_cases':28,'Datawhale_full_read_credit':0,'upstream_implementation_read_credit':0,'full_model_forwards':0,'training_steps':0,'GPU_calls':0,'dependency_installs':0,'new_agents':0,'cloud_cost':0,'current_general_formal_files_protected':33,'Lab_index_unchanged':67218,'formal_content':419,'navigation':7,'new_formal_pages':0,'new_site_builds':0,'whole_family_complete':False,'whole_goal_complete':False,'public_release':False,'old_hydration_cause_resolved':False,'whole_book_performance_gate_complete':False,'next':next_step}
save(D/'summary.json',summary)
manifest={'report':'arXiv:2506.10910v1','primary_sources':primary,'derived_and_connector_files':derived,'journal_files':[rec(p) for p in journals],'reading_scope':progress,'source_snapshot_files':53,'partial_manifest':rec(R/'research/manifests/magistral-primary-v1-partial.json'),'license_boundary':'ArXiv non-exclusive distribution license is not the Apache2.0 model-weight license; upstream snapshots are excluded from Git.'}
save(R/f'research/manifests/{N}.json',manifest)
save(R/'research/magistral-primary-acceptance-v1.json',{'bounded_primary_reading_and_finite_checks_acceptance':True,'summary':summary,'manifest':f'manifests/{N}.json','report':f'reading/{N}.md','numeric_cells':f'{N}/numerical-cells.json','finite_checks':f'{N}/finite-checks-v1.json','implementation_or_formal_adoption':False})
with (D/'adoption-next.md').open('x',encoding='utf8',newline='\n') as f:f.write('# 下一步：具体版本和采用实现\n\n'+next_step+'\n\n本报告v1已经完成23页文字、18材料原页、16图6表和图1细节；博客可见正文/静态图已读，三个视频未看。不要重计这些阅读。图1/表2的43.3/43.4仍未解释，Small3/3.1称呼以实际卡片再核。版本沿革不能只按API目录改日期，后续视觉输入、thinking协议及上下文需要各自证据。\n\n训练栈未完整公开的地方保留未知，有限算例不是作者代码复现。关注组token归一、序列微批advantage归一、正负advantage裁剪、奖励完整值、零advantage筛组、异步策略与旧KV以及基准选模。原创实验需有完整A/B/C/D设计和可独立核查的CPU部分，不默认租云GPU。\n\n保全新完成通用三页33文件formal-lock与67218Lab索引；旧632来源加本批53快照累计685，初次51已含在53内，不重复加。并行正式页已验收并关闭预览；旧hydration/大chunk性能、其他家族、17方向、Datawhale逐篇和最终公开首版仍需继续。\n')
paragraphs=[
 '**最新原文续作（Magistral v1）**：2026-10-29，父c4b66f7a，Goal active。23页文字及18材料原页完整实读看，16图6表另补图1细节；博客正文/1静态图已读看，3视频未看。45条具体记录，新增完整报告信用1，Datawhale/采用源码信用0。',
 '**实际检查与保全**：9组标准库有限检查通过，84表格数值/13缺失格、36图标注值、28裁剪算例；无模型/训练/GPU/安装/新代理/云费。图表43.3/43.4、Small3/3.1及指标下降等边界保留。初次51快照保全，新增2共53，既有632加本批累计685；通用三页33正式文件/67218Lab索引保全，419正文+7导航不变。',
 '**直接下一步**：'+next_step+' 实施/正式接入仍待，旧hydration和大chunk性能、其余家族/17方向/Datawhale/最终公开验收继续。详reading/magistral-primary-v1.md与magistral-primary-acceptance-v1.json。',
]
records=[]
for rel in maintenance:
 old=(R/rel).read_bytes();p=D/'before-full'/rel;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(old)
 if rel.endswith('.md'):
  if rel.endswith('implementation-log.md'):new=old+('\n\n## 2026-10-29：Magistral原文与有限检查\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode();assert new.startswith(old)
  else:
   at=old.index(b'\n')+1;addition=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode();new=old[:at]+addition+old[at:];assert new[:at]+new[at+len(addition):]==old
 else:
  text=old.decode();obj=json.loads(text);family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
  family['next']=next_step;entry=next(x for x in family['entries'] if x['name']=='Magistral推理');entry['state']='v1_full_primary_reading_and_finite_checks_accepted_versions_and_adoption_pending';entry['next']=next_step
  family['reading_records']+=[f'reading/{N}.md',f'reading/{N}-visual.jsonl'];key='magistral_primary_checkpoint';assert key not in family
  family[key]={'manifest':f'manifests/{N}.json','acceptance':'magistral-primary-acceptance-v1.json','full_report_credit':1,'report_pages':23,'material_original_pages_viewed':18,'finite_groups':9,'embedded_videos_viewed':0,'implementation_adoption':False,'formal_integration':False,'family_complete':False}
  pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
  block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a];lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);out=text[:a]+replacement+text[a+length:];assert json.loads(out)==obj
  restore=copy.deepcopy(family)
  for k in ['next','reading_records']:restore[k]=before[k]
  del restore[key]
  for e in restore['entries']:
   if e['name']==entry['name']:
    previous=next(x for x in before['entries'] if x['name']==e['name'])
    for k in ['state','next']:e[k]=previous[k]
  assert restore==before and out[:a]==text[:a] and out[a+len(replacement):]==text[a+length:];new=out.encode()
 (R/rel).write_bytes(new);records.append(rec(R/rel))
save(D/'maintenance-full-check.json',{'passed':True,'files':records,'other_entries_and_formal_checkpoint_preserved':True})
files=[p for p in sorted(D.rglob('*')) if p.is_file()]+journals+[R/f'research/reading/{N}.md',R/f'research/manifests/{N}.json',R/'research/magistral-primary-acceptance-v1.json']
save(D/'check-lock.json',{'files':[rec(p) for p in files]+records,'source_files':[{k:x[k] for k in ['path','bytes','sha256']} for x in primary]+derived,'full_report_credit':1,'implementation_or_formal_adoption':False})
print(json.dumps({'passed':True,'full_report_credit':1,'journal_rows':45,'source_snapshots':53,'finite_groups':9,'current_formal_files_protected':33,'goal_status':'active'}))
