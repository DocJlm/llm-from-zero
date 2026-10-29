from pathlib import Path
import copy,datetime,hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1];N=D.name
def read(p):return json.loads(p.read_bytes())
def save(p,o):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(o,f,ensure_ascii=False,indent=2);f.write('\n')
def rec(p):
 b=p.read_bytes();return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
start=read(D/'start.json');assert git('rev-parse','HEAD').decode().strip()==start['parent_commit']
assert not git('diff','--cached','--name-only').strip()
for rel in start['maintenance']:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()
for label in ['tests-v1','content-v1','content-v2','build-v1','preservation-v1','adoption-v1','download-v1-corrected']:assert read(D/(label+'.status.json'))['exit_code']==0
assert read(D/'download-v1.status.json')['exit_code']==1
assert '# tests 499' in (D/'tests-v1.log').read_text('utf8') and '# fail 0' in (D/'tests-v1.log').read_text('utf8')
assert read(D/'preview-closure-v1.json')['port_closed']
content=read(D/'content-check-v2.json');assert content['sections']==37 and content['answers']==18 and content['strict_formulas']==7
prior={x['path']:x for x in read(D/'build-v1-source-snapshot.json')['files']}
final=read(D/'build-v2-source-snapshot.json')['files'];changed=[]
assert len(prior)==len(final)==13
for x in final:
 assert rec(R/x['path'])==x
 if x!=prior[x['path']]:changed.append(x['path'])
assert changed==['docs/.vitepress/theme/components/mistral-general-lab.css'],changed
for label in [f'browser-layout-{i}-v1' for i in range(4)]+['browser-interactions-v1','browser-numeric-v1','browser-reader-v1','browser-details-v1','browser-final-v1']:assert read(D/(label+'.json'))['passed']
assert 'contrast ' in (D/'browser-visual-v1.log').read_text('utf8') and 'contrast ' in (D/'browser-visual-v2.log').read_text('utf8')
assert read(D/'download-check-v1-corrected.json')['all_members_verified_against_manifest_and_lab']
assert read(D/'preservation-check.json')['cumulative_Mistral_sources']==632
assert git('ls-files','-s','-z','--','labs')==(D/'labs-index.bin').read_bytes()
next_step='启动并等待build-v2（不得重复启动已有活进程），沿prepare-production-v2.py已生成脚本做最终浏览器、96对比度、数值表与真实下载检查，实际看图并关闭预览后再封存三页正式验收；随后续Magistral及整书剩余范围。'
summary={'date':'2026-10-29','recorded_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':start['parent_commit'],'goal_status':'active','status':'three_pages_authored_CPU_and_initial_production_checked_contrast_fixed_final_acceptance_pending','pages':3,'sections':37,'answers':18,'strict_formulas':7,'new_widgets':2,'tests_passed':499,'source_snapshot_files':13,'initial_build_passed':True,'initial_build_seconds':read(D/'build-v1.status.json')['seconds'],'initial_page_layouts':32,'initial_numeric_table_layouts':24,'initial_searches':5,'initial_crosslinks':6,'initial_anchors':2,'initial_bookmark_and_progress_pages':4,'initial_download_copies_equal':5,'archive_members':21,'actual_initial_images_viewed':5,'actual_contrast_issue_fixed':True,'after_fix_production_build_passed':False,'final_browser_acceptance':False,'new_paper_credit':0,'Datawhale_read_credit':0,'new_upstream_code_read_credit':0,'cumulative_Mistral_sources':632,'Lab_index_preserved':67218,'content_files_authored':419,'navigation_files':7,'new_pages_formally_accepted':0,'neural_training_implemented':False,'new_model_forwards':0,'training_steps':0,'GPU_calls':0,'new_agents':0,'cloud_cost':0,'dependency_installs':0,'old_hydration_cause_resolved':False,'whole_book_performance_gate_complete':False,'whole_family_complete':False,'whole_goal_complete':False,'public_release':False,'next':next_step}
save(D/'authoring-summary.json',summary)
save(R/'research/mistral-general-authoring-checkpoint-v1.json',{'authoring_and_initial_validation_checkpoint':True,'formal_acceptance':False,'summary':summary,'source_snapshot':f'{N}/build-v2-source-snapshot.json','content':f'{N}/content-check-v2.json','adoption':f'{N}/adoption-check.json','preservation':f'{N}/preservation-check.json','amendments':f'{N}/amendments.md'})
paragraphs=[
 '**最新续作定位（Mistral通用三页写作与初验）**：2026-10-29，Goal active，父81dbb914。家族/原文带读/修订单实验三页37节18答案7公式、两交互与网站ZIP已接入；目录419正文+7导航，本批三页尚未最终正式验收。沿用已有阅读，新论文/Datawhale/上游代码信用0。',
 '**实际检查与待修正验收**：499测试、两次内容检查、初次build-v1成功（1095.49秒）；32页面/24数值表布局、四页收藏进度、5检索6互链2锚点、复制和真实下载通过，五份ZIP/21成员一致。初验发现暗色已读标签对比度4.425，已仅改局部CSS；build-v2及最终浏览器尚待，不能把初验当修正后通过。首轮过渡测量、错误URL及ZIP校验器路径失败均保留。',
 '**保全与直接下一步**：旧632来源、67218Lab索引、423目录对象及原正式锁保全，三处旧正文仅追加。'+next_step+' 本批0模型/训练/GPU/安装/新代理/云费；旧hydration/大chunk性能门继续。详mistral-general-authoring-checkpoint-v1.json与mistral-general-formal-v1/amendments.md。',
]
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
 old=(D/'before'/rel).read_bytes();at=old.index(b'\n')+1;addition=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode();new=old[:at]+addition+old[at:]
 assert new[:at]+new[at+len(addition):]==old;(R/rel).write_bytes(new);maintenance.append(rec(R/rel))
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();(R/rel).write_bytes(old+('\n\n## 2026-10-29：Mistral通用三页写作及初次生产检查\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode());assert (R/rel).read_bytes().startswith(old);maintenance.append(rec(R/rel))
rel='research/model-source-inbox.json';text=(D/'before'/rel).read_bytes().decode();obj=json.loads(text);family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
family['state']='general_three_pages_authored_contrast_fixed_final_production_acceptance_pending';family['last_checked']='2026-10-29';family['next']=next_step
entry=next(x for x in family['entries'] if x['name']=='Small、Medium、Large通用与混合推理路线');entry['state']='formal_pages_authored_initial_production_checked_final_contrast_verification_pending';entry['next']=next_step
family['reading_records']+=[f'reading/{N}-authoring.md'];key='general_formal_authoring_checkpoint';assert key not in family
family[key]={'checkpoint':'mistral-general-authoring-checkpoint-v1.json','pages':3,'sections':37,'answers':18,'tests':499,'initial_build_passed':True,'final_formal_acceptance':False,'family_complete':False}
pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a];lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);new=text[:a]+replacement+text[a+length:];assert json.loads(new)==obj
restore=copy.deepcopy(family)
for k in ['state','last_checked','next','reading_records']:restore[k]=before[k]
del restore[key]
for e in restore['entries']:
 if e['name']==entry['name']:
  oldentry=next(x for x in before['entries'] if x['name']==e['name'])
  for k in ['state','next']:e[k]=oldentry[k]
assert restore==before and new[:a]==text[:a] and new[a+len(replacement):]==text[a+length:]
(R/rel).write_bytes(new.encode());maintenance.append(rec(R/rel))
save(D/'maintenance-authoring-check.json',{'passed':True,'files':maintenance,'old_bytes_or_other_families_preserved':True})
excluded={'authoring-lock.json','seal-authoring-v1.log','seal-authoring-v1.status.json'}
files=[p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]
files += [R/f'research/reading/{N}-authoring.md',R/'research/mistral-general-authoring-checkpoint-v1.json']
screens=sorted((R/'output/playwright/mistral-general-formal-v1/production-v1').rglob('*'));screens=[p for p in screens if p.is_file()]
save(D/'authoring-lock.json',{'files':[rec(p) for p in files]+maintenance+final,'initial_browser_artifacts':[rec(p) for p in screens],'formal_acceptance':False,'note':'Immutable source checkpoint; later final acceptance may append maintenance and research results, but preserve this checkpoint evidence.'})
print(json.dumps({'passed':True,'locked_files':len(files)+len(maintenance)+len(final),'initial_browser_artifacts':len(screens),'formal_acceptance':False,'goal_status':'active'}))
