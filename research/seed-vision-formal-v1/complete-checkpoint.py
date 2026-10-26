"""Seal private production progress while explicitly retaining two release gates."""
from pathlib import Path
import ast,copy,datetime,hashlib,json,socket,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='98b4ce5d13c536a28a2249d139c41d394a3ddfe1'
def read(rel):return json.loads((R/rel).read_bytes())
def local(name):return read(f'research/{N}/{name}')
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def check(row):assert record(R/row['path'])==row,row['path']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==BASE
evidence=local('final-evidence.json');assert evidence['functional_checks_passed'] and not evidence['runtime_gate_closed']
assert local('final-check-v1.status.json')['exit_code']==0
allowed={'labs/113-unified-multimodal/seed-vision-v1/DESIGN.md','labs/113-unified-multimodal/seed-vision-v1/reference-run/manifest.json','docs/public/labs/seed-vision/seed-vision-v1.zip'}
changed={r['path'] for r in evidence['final_source_files'] if record(R/r['path'])!=r}
assert changed==allowed
assert local('clarify-design-v1.status.json')['exit_code']==local('package-v2.status.json')['exit_code']==0
assert local('design-clarification.json')['finite_results_byte_identical']
assert local('static-public-refresh.json')['html_javascript_css_unchanged']
download=local('download-check-v2.json');assert download['passed'] and download['zip_members']==12
for row in download['files']:check(row)
package=local('package-check-v2.json');assert package['bytes']==42818 and package['isolated_restore_and_fresh_run_passed']
assert local('browser-package-final-v1.json')['passed']
assert "Browser 'seedvision' closed" in (D/'browser-close-v2.log').read_text('utf-8')
assert local('preview-stop-v2.json')['preview_stopped'] and local('preview-stop-v2.json')['identity_verified']
with socket.socket() as s:s.settimeout(2);closed=s.connect_ex(('127.0.0.1',4225))
assert closed!=0
save(f'research/{N}/runtime-closure-v2.json',{'browser_session':'seedvision','browser_closed':True,
 'preview_pid':19192,'preview_port':4225,'preview_closed':True,'port_connection_after_stop':closed,
 'previous_preview_pid4592_also_closed':local('preview-stop.json')['preview_stopped'],'active_build_or_browser_work':False})
screens=local('screenshot-lock.json')['files'];assert len(screens)==85
for row in screens:check(row)
assert local('visual-review.json')['unique_images_actually_viewed']==17
files=[record(R/r['path']) for r in evidence['final_source_files']];assert len(files)==26
evidence['final_source_files']=files;evidence['canonical_package_bytes']=package['bytes'];evidence['canonical_package_sha256']=package['sha256']
evidence['final_package']='package-v2/seed-vision-v1.zip';evidence['final_download_check']='download-check-v2.json'
evidence['static_public_refresh']='static-public-refresh.json';evidence['design_pairing_clarified']=True
evidence['fresh_browser_final_pages']=3;evidence['fresh_browser_final_errors']=0
evidence['open_runtime_issue']['fresh_browser_three_page_recheck_clean']=True
save(f'research/{N}/final-evidence-v2.json',evidence)
save(f'research/{N}/formal-lock-v2.json',{'files':files})
summary={k:v for k,v in evidence.items() if k!='final_source_files'}
summary.update({'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':BASE,'goal_status':'active','previous_goal_turn':'progress',
 'status':'formal_content_and_functional_checks_complete_one_unreproduced_runtime_warning_open',
 'new_source_reading_credit':0,'inherited_full_papers':2,'inherited_report_pages':114,
 'inherited_selected_source_files':13,'final_evidence':f'{N}/final-evidence-v2.json',
 'builds':[{'label':n,**local(n+'.status.json')} for n in ['build-v1','build-v2','build-v3']],
 'full_rebuild_after_final_zip_clarification':False,'static_zip_refresh_and_new_browser_download_verified':True,
 'next':'Seedream/SeedEdit official primary reading after bounded existing-work reconciliation; runtime warning and performance remain whole-book release gates.'})
save(f'research/{N}/production-summary.json',summary)
save(f'research/manifests/{N}.json',{'date':'2026-10-27','parent_commit':BASE,'formal_files':files,
 'reading':f'research/reading/{N}.md','screenshots_manifest':f'research/{N}/screenshot-lock.json',
 'inherited_source_manifests':[f'research/manifests/{n}.json' for n in ['seed-prover-primary-v1','seed-prover-search-v1','seed-vision-primary-v1','seed-vision-code-v1']],
 'source_records_rehashed':636,'new_reading_credit':0,'source_snapshots_committed':False,
 'final_package':record(R/package['path']),'new_public_release':False})
save('research/seed-vision-formal-acceptance-v1.json',{'status':summary['status'],'summary':summary,
 'functional_acceptance':True,'unqualified_runtime_acceptance':False,'whole_book_performance_acceptance':False,
 'evidence':f'{N}/final-evidence-v2.json','reading':f'reading/{N}.md','next':f'{N}/adoption-next.md',
 'runtime_warning':f'{N}/runtime-warning.md','public_release':False,'whole_goal_complete':False})
paragraphs=[
 '**最新续作定位（Seed视觉三正式页与原创附件）**：2026-10-27，Goal active，父98b4ce5d。models/seed-vision、papers/seed-vl与bagel已集成，32节18答案、两交互、Lab113独立包。正式389正文+7导航（180课程/57模型/81原文/70实验/1资源）。新增论文/Datawhale信用0，继承已读两报告114页及13采用文件。详reading/seed-vision-formal-v1.md与seed-vision-formal-acceptance-v1.json。',
 '**实际检查**：453测试、5严格公式/10本地链接；Python648预算、4掩码784格、48时间表1908点，浏览器48预算/全部掩码与时间表一致。24明暗/屏宽22px布局、18答案、3搜索/收藏/进度、复制下载与4锚点通过；85截图实际看17。最终12成员包42818B，bac05aa7…eeee5，四份文件与HTTP同SHA且独立解压运行通过；设计澄清同种子内配对，结果同字节。636源记录/105旧数学Lab/252旧Lab113文件保持，README仅追加。',
 '**未关闭与下一步**：一次hydration不一致警告原因未知；7路由、完整reader、9次追加加载及新浏览器3页未复现，不能写已修复；与既有大chunk一起留全书发布门。三次构建通过，最终ZIP仅静态刷新再下载核验。按seed-vision-formal-v1/adoption-next.md接Seedream/SeedEdit，其余Seed/家族17方向/Datawhale继续；两次seedvision与4225预览已关。0模型训练/GPU/权重/安装/云费/新代理/试听，持续私有备份，未公开/complete。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==before;at=before.index(b'\n')+1
    (R/rel).write_bytes(before[:at]+('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()+before[at:])
    after=(R/rel).read_bytes();assert after[:at]==before[:at] and after.endswith(before[at:])
    maintenance.append({'file':record(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';before=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==before
(R/rel).write_bytes(before+('\n\n## 2026-10-27：Seed视觉正式内容、机制交互与独立包\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(before);maintenance.append({'file':record(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode('utf-8');obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');previous=copy.deepcopy(seed)
seed['state']='prior_formal_groups_and_Seed_vision_locally_functional_checked_runtime_and_full_edition_gates_open'
seed['next']='接seed-vision-formal-v1/adoption-next.md：Seed视觉三正式页/两交互/独立包功能检查完成；一次未复现hydration警告与大chunk留发布门。下一主线Seedream/SeedEdit先对账既有材料再核官方关键原文，其余Seed/家族17方向/Datawhale及全书终验继续。'
entry=next(x for x in seed['entries'] if x['name']=='Seed1.5-VL与统一多模态BAGEL')
entry['state']='reports_selected_code_three_formal_pages_two_interactions_companion_functional_checked_runtime_warning_open'
entry['next']='本分支正式接入及有限机制检查完成；保留SigLIP来源未知、模型/GPU设计未执行、一次未复现hydration警告及全书终验。最终包用seed-vision-formal-v1/package-v2，不重复计已读论文或旧实验。'
seed['reading_records'].append(f'reading/{N}.md')
seed['seed_vision_formal_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json',
 'acceptance':'seed-vision-formal-acceptance-v1.json','formal_pages':3,'interactions':2,'answers':18,'tests':453,
 'Python_budget_cases':648,'browser_budget_cases':48,'mask_cells':784,'schedule_points':1908,
 'formal_content':389,'navigation':7,'new_full_paper_credit':0,'new_Datawhale_credit':0,
 'runtime_warning_unresolved':True,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==previous
block=text[start:start+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
newtext=text[:start]+replacement+text[start+length:];(R/rel).write_bytes(newtext.encode('utf-8'));assert json.loads(newtext)==obj
assert newtext[:start]==text[:start] and newtext[start+len(replacement):]==text[start+length:]
restored=copy.deepcopy(seed)
for key in ['state','next','reading_records']:restored[key]=previous[key]
del restored['seed_vision_formal_checkpoint']
old_entry=next(x for x in previous['entries'] if x['name']==entry['name']);new_entry=next(x for x in restored['entries'] if x['name']==entry['name'])
for key in ['state','next']:new_entry[key]=old_entry[key]
assert restored==previous
maintenance.append({'file':record(R/rel),'bytes_outside_Seed_preserved':True,'other_Seed_entries_and_old_checkpoints_preserved':True})
save(f'research/{N}/maintenance-check.json',{'passed':True,'files':maintenance})
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
for p in D.glob('*.json'):json.loads(p.read_bytes())
assert len(list((R/'docs/zh-cn').rglob('*.md')))==396
print(json.dumps({'status':summary['status'],'formal_content':389,'navigation':7,'source_files':26,
 'new_reading_credit':0,'runtime_warning_open':True,'preview_closed':True,'public_release':False}))
