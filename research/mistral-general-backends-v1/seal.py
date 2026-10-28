from pathlib import Path
import copy,datetime,hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1];N=D.name
def read(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,o):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(o,f,ensure_ascii=False,indent=2);f.write('\n')
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
start=read(D/'start.json');counts=read(D/'reading-counts.json');cpu=read(D/'cpu-checks-v1.json');protocol=read(D/'protocol-checks-v1.json');pres=read(D/'preservation-check.json')
assert git('rev-parse','HEAD').decode().strip()==start['parent_commit']
assert not git('diff','HEAD','--name-only').strip() and not git('diff','--cached','--name-only').strip()
assert pres['passed'] and pres['old_sources_preserved']==608 and pres['cumulative_Mistral_sources']==632
assert cpu['passed'] and cpu['groups']==8 and protocol['passed'] and protocol['groups']==4
for label in ['cpu-attempt2','protocol-attempt1','journal-attempt1','preservation-attempt1']:assert read(D/(label+'.status.json'))['exit_code']==0
assert read(D/'cpu-attempt1.status.json')['exit_code']==1
assert rec(D/'cpu-checks.py')['sha256']==read(D/'cpu-attempt2.status.json')['script_sha256']
assert rec(D/'protocol-checks.py')['sha256']==read(D/'protocol-attempt1.status.json')['script_sha256']
assert counts['full_code_files']==16 and counts['full_code_lines']==3794 and counts['scoped_code_files']==9 and counts['scoped_code_lines']==3625
journal_path=R/f'research/reading/{N}.jsonl';journal=[json.loads(x) for x in journal_path.read_text('utf8').splitlines()];assert len(journal)==30
for x in journal:assert all(rec(R/x['path'])[k]==x[k] for k in ['path','bytes','sha256'])
for defs in [cpu['definitions'],protocol['definitions']]:
 for x in defs:assert rec(R/x['path'])['sha256']==x['sha256']
for name,rel in [('docs','docs/zh-cn'),('labs','labs')]:assert git('ls-files','-s','-z','--',rel)==(D/(name+'-index.bin')).read_bytes()
for rel in start['before_files']:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()
next_step='按mistral-general-backends-v1/adoption-next.md实现Lab162修订单完整CPU自足包与独立核验，再接通用Mistral家族/原文带读/实验正式页；续Magistral及整书剩余范围。'
summary={'date':'2026-10-29','sealed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':start['parent_commit'],'goal_status':'active','status':'bounded_backend_paths_accepted_complete_revision_lab_pending',**counts,'cumulative_Mistral_sources':632,'CPU_mechanism_groups':8,'protocol_groups':4,'successful_run_small_module_forwards':1,'total_small_module_forwards_including_failed_attempt':2,'native_Medium_image_ID_path_resolved':True,'Small4_HF_native_literal_score_ratio':2.2058280296038424,'pretrained_output_equivalence_proven':False,'complete_backend_run':False,'full_tokenizer_runs':0,'pretrained_weights_loaded':0,'full_model_forwards':0,'training_steps':0,'GPU_calls':0,'new_agents':0,'cloud_cost':0,'dependency_installs':0,'old_docs_unchanged':423,'old_Lab_index_records_unchanged':67198,'formal_content':416,'navigation':7,'new_formal_pages':0,'site_builds':0,'whole_family_complete':False,'whole_goal_complete':False,'public_release':False,'old_hydration_cause_resolved':False,'whole_book_performance_gate_complete':False,'next':next_step}
save(D/'summary.json',summary)
save(R/'research/mistral-general-backends-acceptance-v1.json',{'bounded_source_path_acceptance':True,'summary':summary,'manifest':f'manifests/{N}.json','journal':f'reading/{N}.jsonl','report':f'reading/{N}.md','interpretation':f'{N}/interpretation.md','CPU':f'{N}/cpu-checks-v1.json','protocol':f'{N}/protocol-checks-v1.json','preservation':f'{N}/preservation-check.json','full_runtime_acceptance':False,'formal_integration':False})
paragraphs=[
 '**最新续作定位（Mistral通用后台路径）**：2026-10-29，Goal active，父041516f5。16源码3794行全读、9源码3625行局部读，含上批6待读快照；common v1.13.0固定df71fdd0，vLLM v0.32.0沿用5df63a72。原生词表只核配置/三个标记，130072普通词条未读；新论文/Datawhale信用0。',
 '**实际检查与保全**：8机制+4协议组通过；成功版1次小patch merge根前向，计首轮日志字段冲突失败累计2次。Medium图像10/12/13来源、EAGLE架构/共享IO/长度路径已核；Small4固定HF/native score比2.205828保留为范围限制，不称预训练输出不等价。旧608源+新24累计632校验，旧423MD/67198Lab索引及正式锁保全，416正文+7导航不变。',
 '**直接下一步**：'+next_step+' 本批0完整框架服务/模型/完整tokenizer/训练/GPU/安装/代理/云费/新试听/构建；私有push不等于首版验收，旧hydration/大chunk性能门继续。详reading/mistral-general-backends-v1.md与mistral-general-backends-acceptance-v1.json。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
 old=(D/'before'/rel).read_bytes();at=old.index(b'\n')+1;addition=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode();new=old[:at]+addition+old[at:]
 assert new[:at]+new[at+len(addition):]==old;(R/rel).write_bytes(new);maintenance.append(rec(R/rel))
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();(R/rel).write_bytes(old+('\n\n## 2026-10-29：Mistral原生图像与后台路径核查\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode());assert (R/rel).read_bytes().startswith(old);maintenance.append(rec(R/rel))
rel='research/model-source-inbox.json';text=(D/'before'/rel).read_bytes().decode();obj=json.loads(text);family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
family['state']='modern_small_formal_accepted_general_bounded_adoption_accepted_CPU_package_pending';family['last_checked']='2026-10-29';family['next']=next_step
entry=next(x for x in family['entries'] if x['name']=='Small、Medium、Large通用与混合推理路线');entry['state']='primary_cards_HF_and_native_paths_bounded_accepted_formal_and_CPU_package_pending';entry['next']=next_step
family['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl'];key='general_backend_checkpoint';assert key not in family
family[key]={'manifest':f'manifests/{N}.json','acceptance':'mistral-general-backends-acceptance-v1.json','full_code_files':16,'full_code_lines':3794,'scoped_code_files':9,'scoped_code_lines':3625,'CPU_mechanism_groups':8,'protocol_groups':4,'native_image_ID_path_resolved':True,'full_runtime_validation':False,'formal_integration':False,'family_complete':False}
pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a];lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);new=text[:a]+replacement+text[a+length:];assert json.loads(new)==obj
restore=copy.deepcopy(family)
for k in ['state','last_checked','next','reading_records']:restore[k]=before[k]
del restore[key]
for e in restore['entries']:
 if e['name']==entry['name']:
  prev=next(x for x in before['entries'] if x['name']==e['name'])
  for k in ['state','next']:e[k]=prev[k]
assert restore==before and new[:a]==text[:a] and new[a+len(replacement):]==text[a+length:]
(R/rel).write_bytes(new.encode());maintenance.append(rec(R/rel))
save(D/'maintenance-check.json',{'passed':True,'files':maintenance,'prior_content_bytes_preserved':True,'other_families_and_prior_checkpoints_preserved':True})
excluded={'check-lock.json','seal-attempt1.stdout.txt','seal-attempt1.stderr.txt','seal-attempt1.status.json'}
files=[p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]+[journal_path,R/f'research/reading/{N}.md',R/f'research/manifests/{N}.json',R/'research/mistral-general-backends-acceptance-v1.json']
manifest=read(R/f'research/manifests/{N}.json')
save(D/'check-lock.json',{'files':[rec(p) for p in files]+maintenance,'source_files':[{k:x[k] for k in ['path','bytes','sha256']} for x in manifest['sources']],'reused_reading_sources':manifest['reused_previously_unread_snapshots']})
print(json.dumps({'passed':True,'full_code_files':16,'scoped_code_files':9,'new_sources':24,'CPU_and_protocol_groups':12,'full_runtime_acceptance':False,'goal_status':'active'}))
