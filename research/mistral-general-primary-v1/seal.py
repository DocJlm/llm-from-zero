from pathlib import Path
import copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name;N=D.name
def read(p):return json.loads(p.read_bytes())
def local(n):return read(D/n)
def save(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
start=local('start.json');base=start['parent_commit'];counts=local('reading-counts.json');finite=local('finite-checks-v1.json');pres=local('preservation-check.json')
assert git('rev-parse','HEAD').decode().strip()==base
assert not git('diff','HEAD','--name-only').strip() and not git('diff','--cached','--name-only').strip()
assert local('preservation-v1.status.json')['exit_code']==0 and pres['passed']
assert finite['passed'] and finite['finite_groups']==12 and finite['selected_numeric_cells']==127 and all(x['passed'] for x in finite['groups'])
assert counts['full_visible_texts']==26 and counts['full_visible_lines']==2301 and counts['partial_lines']==185 and counts['static_images_viewed']==58
journal_path=R/f'research/reading/{N}.jsonl';journal=[json.loads(x) for x in journal_path.read_text('utf8').splitlines()]
assert len(journal)==counts['journal_records']==90 and len({x['id'] for x in journal})==90
notes=local('text-observations.json');image_notes=local('image-observations.json')
for row in journal:
 if 'path' in row:assert all(rec(R/row['path'])[k]==row[k] for k in ['path','bytes','sha256']),row['id']
 if row['state']=='visible_text_full_read':assert row['observation']==notes['full_visible_texts'][row['id']]
 if row['state']=='original_static_image_viewed':assert row['observation']==image_notes[Path(row['path']).name]
assert not local('acquisition-status.json')['errors'] and not local('model-docs-acquired-status.json')['errors'] and not local('image-mapping.json')['errors']
for name,rel in [('docs','docs/zh-cn'),('labs','labs')]:assert git('ls-files','-s','-z','--',rel)==(D/(name+'-index.bin')).read_bytes()
for rel in start['before_files']:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes(),rel

primary=[];derived=[]
for filename in ['acquired.jsonl','model-docs-acquired.jsonl']:
 for line in (D/filename).read_text('utf8').splitlines():
  x=json.loads(line);primary.append({k:x[k] for k in ['path','url','final_url','bytes','sha256','retrieved_at']});derived.extend(x['derived'])
images=[json.loads(x) for x in (D/'images-acquired.jsonl').read_text('utf8').splitlines()]
assert len(primary)==28 and len(derived)==56 and len(images)==58
for x in primary+derived+images:assert all(rec(R/x['path'])[k]==x[k] for k in ['path','bytes','sha256'])
next_step='按mistral-general-primary-v1/adoption-next.md固定Small/Medium/Large采用卡片、配置、协议、许可和必要实现，核参数/路由/视觉与推理档位，再制正式内容并续Magistral及其他分支和整书。'
summary={'snapshot_date':'2026-10-28','sealed_on':'2026-10-29','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':base,'previous_goal_turn':'progress','goal_status':'active','status':'general_family_primary_disclosures_and_static_figures_read_adopted_code_pending',
 **counts,'new_source_files':142,'cumulative_Mistral_source_files':445,'finite_groups':12,'selected_numeric_cells':127,
 'old_docs_unchanged':423,'formal_content':416,'navigation':7,'old_Lab_index_records_unchanged':67198,
 'existing_modern_formal_files_preserved':35,'new_adopted_code_read':False,'new_formal_pages':0,'site_builds':0,
 'complete_model_forwards':0,'training_steps':0,'GPU_calls':0,'new_agents':0,'new_audio_listening':0,
 'paid_cloud_usage':0,'dependency_installs':0,'local_benchmark_runs':0,'whole_family_complete':False,
 'old_hydration_cause_resolved':False,'whole_book_performance_gate_complete':False,'public_release':False,'whole_goal_complete':False,'next':next_step}
save(D/'summary.json',summary)
save(R/f'research/manifests/{N}.json',{'snapshot_date':'2026-10-28','parent_commit':base,'primary_html':primary,'derived_files':derived,
 'original_images':images,'reading_journal':rec(journal_path),'reading_counts':counts,'new_source_files':142,'prior_sources':303,
 'source_snapshots_committed':False,'adopted_code_read':False,'formal_integration':False})
save(R/'research/mistral-general-primary-acceptance-v1.json',{'passed_bounded_primary_acceptance':True,'summary':summary,
 'journal':f'reading/{N}.jsonl','reading':f'reading/{N}.md','version_matrix':f'{N}/version-matrix.json',
 'finite_checks':f'{N}/finite-checks-v1.json','gaps':f'{N}/disclosure-gaps.md','preservation':f'{N}/preservation-check.json',
 'adopted_code_read':False,'formal_integration':False,'family_complete':False,'whole_goal_complete':False})
paragraphs=[
 '**最新续作定位（Mistral通用分支原文）**：2026-10-29封存，快照2026-10-28，Goal active，父acecbe9f。26份可见文本2301行全读、更新日志185行局部读，旧联合博客123行字节映射；58原图实看/62位置/4同URL别名，90逐项记录、16版本矩阵。不是90篇报告；四动态演示未看，未展开面板与链接源码不算已读。',
 '**实际检查与保全**：12有限组/127打印数值核算通过，保留Small4激活参数、日期/接口状态、空缺图表和宣传概括边界；142新快照与旧303源校验，累计445。423MD、67198Lab索引、现代35正式文件及旧研究/专题锁保全；416正文+7导航不变。本批0模型/训练/GPU/安装/新代理/云费/试听/构建，新报告/Datawhale/采用源码信用0。',
 '**直接下一步**：'+next_step+' 上游快照不提交，私有备份不等于首版验收；旧hydration原因、大chunk性能门与完整公开验收继续。详reading/mistral-general-primary-v1.md与mistral-general-primary-acceptance-v1.json。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
 old=(D/'before'/rel).read_bytes();at=old.index(b'\n')+1
 addition=('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()
 new=old[:at]+addition+old[at:];assert new[:at]+new[at+len(addition):]==old
 (R/rel).write_bytes(new);maintenance.append(rec(R/rel))
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes()
(R/rel).write_bytes(old+('\n\n## 2026-10-29：Mistral通用分支原文与图表核读\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(old);maintenance.append(rec(R/rel))
rel='research/model-source-inbox.json';text=(D/'before'/rel).read_bytes().decode();obj=json.loads(text)
family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
family['state']='modern_small_formal_accepted_general_primary_read_general_adopted_code_pending';family['last_checked']='2026-10-29';family['next']=next_step
entry=next(x for x in family['entries'] if x['name']=='Small、Medium、Large通用与混合推理路线')
entry['state']='primary_release_texts_version_cards_and_static_figures_read_adopted_code_pending';entry['next']=next_step
family['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
key='general_primary_checkpoint';assert key not in family
family[key]={'manifest':f'manifests/{N}.json','acceptance':'mistral-general-primary-acceptance-v1.json',
 'full_visible_texts':26,'full_visible_lines':2301,'partial_lines':185,'static_images':58,'journal_records':90,
 'version_rows':16,'finite_groups':12,'adopted_code_read':False,'formal_integration':False,'family_complete':False}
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
assert restore==before and new[:a]==text[:a] and new[a+len(replacement):]==text[a+length:]
(R/rel).write_bytes(new.encode());maintenance.append(rec(R/rel))
save(D/'maintenance-check.json',{'passed':True,'files':maintenance,'prior_content_bytes_preserved':True,
 'other_family_bytes_and_prior_checkpoints_preserved':True,'family_entries_updated':[entry['name']]})
excluded={'check-lock.json','seal-v1.log','seal-v1.status.json'}
files=[p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]
files += [journal_path,R/f'research/reading/{N}.md',R/f'research/manifests/{N}.json',R/'research/mistral-general-primary-acceptance-v1.json']
save(D/'check-lock.json',{'files':[rec(p) for p in files]+maintenance,'source_files':[rec(R/x['path']) for x in primary+derived+images]})
print(json.dumps({'passed':True,'journal':90,'visible_texts':26,'static_images':58,'finite_groups':12,'source_files':142,'goal_status':'active'}))
