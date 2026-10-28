from pathlib import Path
import copy,datetime,hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1];N=D.name
def read(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,obj):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
start=read(D/'start.json');counts=read(D/'reading-counts-phase1.json');cpu=read(D/'cpu-checks-v1.json');design=read(D/'design-checks-v1.json');pres=read(D/'preservation-check.json')
assert git('rev-parse','HEAD').decode().strip()==start['parent_commit']
assert not git('diff','HEAD','--name-only').strip() and not git('diff','--cached','--name-only').strip()
assert pres['passed'] and pres['old_sources_preserved']==445 and pres['cumulative_Mistral_sources']==608
assert cpu['passed'] and cpu['groups']==10 and cpu['root_forward_count']==9 and cpu['successful_template_renders']==11
assert design['passed'] and design['micro_cases']==1024 and not design['whole_planned_dataset_generated']
for label in ['cpu-attempt2','design-attempt1','journal-attempt1','preservation-attempt1']:assert read(D/(label+'.status.json'))['exit_code']==0
assert counts['physical_sources']==163 and counts['full_text_files']==56 and counts['mapped_files']==18 and counts['states']['acquired_unread']==6
journal_path=R/f'research/reading/{N}-phase1.jsonl';journal=[json.loads(x) for x in journal_path.read_text('utf8').splitlines()]
for x in journal:assert all(rec(R/x['path'])[k]==x[k] for k in ['path','bytes','sha256'])
for name,rel in [('docs','docs/zh-cn'),('labs','labs')]:assert git('ls-files','-s','-z','--',rel)==(D/(name+'-index.bin')).read_bytes()
for rel in start['before_files']:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()
relocation=read(D/'source-relocation.json')
assert rec(D/'cpu-checks.py')['sha256']==relocation['current_script_sha256']
for x in relocation['sources']:assert all(rec(R/x['path'])[k]==x[k] for k in ['path','bytes','sha256'])
next_step='按mistral-general-adopted-v1/adoption-next.md核vLLM必要实现、Medium原生图像序列化与EAGLE，再落地Lab162修订单CPU包并接正式家族/带读/实验；继续Magistral及全书剩余范围。'
summary={'date':'2026-10-29','sealed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':start['parent_commit'],'goal_status':'active','status':'cards_configuration_HF_mechanisms_phase1_accepted_backend_chain_pending',**counts,'cumulative_Mistral_sources':608,'CPU_groups':10,'root_small_module_forwards':9,'successful_template_renders':11,'expected_template_rejections':9,'design_micro_worlds':256,'design_micro_cases':1024,'complete_lab_generated':False,'GPU_experiment_design_complete':True,'training_entrypoints_implemented':False,'old_docs_unchanged':423,'old_Lab_index_records_unchanged':67198,'formal_content':416,'navigation':7,'new_formal_pages':0,'site_builds':0,'full_models_loaded':0,'full_model_forwards':0,'training_steps':0,'GPU_calls':0,'new_agents':0,'new_audio_listening':0,'cloud_cost':0,'dependency_installs':0,'six_backend_source_files_pending':True,'native_Medium_image_boundary_resolved':False,'whole_family_complete':False,'whole_goal_complete':False,'public_release':False,'old_hydration_cause_resolved':False,'whole_book_performance_gate_complete':False,'next':next_step}
save(D/'phase1-summary.json',summary)
save(R/'research/mistral-general-adopted-phase1-acceptance-v1.json',{'bounded_phase1_accepted':True,'summary':summary,'manifest':f'manifests/{N}-phase1.json','journal':f'reading/{N}-phase1.jsonl','report':f'reading/{N}-phase1.md','CPU':f'{N}/cpu-checks-v1.json','design':f'{N}/teaching-design.md','micro_check':f'{N}/design-checks-v1.json','preservation':f'{N}/preservation-check.json','full_backend_integration':False,'formal_integration':False})
paragraphs=[
 '**最新续作定位（Mistral通用采用第一阶段）**：2026-10-29，Goal active，父6223ef00。18模型卡固定；56文本4871行全读（含7源码2111行），18映射7499行另读2559变化，3内嵌模板完整读、23token配置局部读；12卡片原图实看。4旧processor/15当前别名去重，新论文/Datawhale信用0。',
 '**实际检查与保全**：10组CPU/9小模块根前向/11成功模板渲染通过；修订单完整A/B/C/D设计与256世界1024微案例核查完成，完整Lab162及训练入口待做。旧445源+新163源累计608校验，423MD/67198Lab索引与正式锁保全，416正文+7导航不变；0完整模型/训练/GPU/依赖安装/代理/云费/新试听/构建。',
 '**未完成与直接下一步**：6份vLLM已下载未读完，Medium图像原生-1分隔符与EAGLE融合待核；Large2407配置401后尊重门禁，Large4集合空，不作权重已发布证明。'+next_step+' 私有备份不等于首版验收；旧hydration/大chunk性能门继续。详reading/mistral-general-adopted-v1-phase1.md与mistral-general-adopted-phase1-acceptance-v1.json。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
 old=(D/'before'/rel).read_bytes();at=old.index(b'\n')+1;addition=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode()
 new=old[:at]+addition+old[at:];assert new[:at]+new[at+len(addition):]==old
 (R/rel).write_bytes(new);maintenance.append(rec(R/rel))
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes()
(R/rel).write_bytes(old+('\n\n## 2026-10-29：Mistral通用模型卡与HF机制第一阶段\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode());assert (R/rel).read_bytes().startswith(old);maintenance.append(rec(R/rel))
rel='research/model-source-inbox.json';text=(D/'before'/rel).read_bytes().decode();obj=json.loads(text)
family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
family['state']='modern_small_formal_accepted_general_HF_phase1_accepted_backend_pending';family['last_checked']='2026-10-29';family['next']=next_step
entry=next(x for x in family['entries'] if x['name']=='Small、Medium、Large通用与混合推理路线')
entry['state']='primary_and_pinned_cards_read_HF_bounded_CPU_accepted_backend_chain_pending';entry['next']=next_step
family['reading_records'] += [f'reading/{N}-phase1.md',f'reading/{N}-phase1.jsonl']
key='general_adopted_phase1_checkpoint';assert key not in family
family[key]={'manifest':f'manifests/{N}-phase1.json','acceptance':'mistral-general-adopted-phase1-acceptance-v1.json','model_cards':18,'full_text_files':56,'full_text_lines':4871,'mapped_files':18,'changed_lines_read':2559,'full_code_files':7,'full_code_lines':2111,'viewed_card_figures':12,'CPU_groups':10,'design_micro_cases':1024,'backend_source_files_pending':6,'formal_integration':False,'family_complete':False}
pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a]
lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);new=text[:a]+replacement+text[a+length:];assert json.loads(new)==obj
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
excluded={'check-lock-phase1.json','seal-attempt1.stdout.txt','seal-attempt1.stderr.txt','seal-attempt1.status.json'}
files=[p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]
files += [journal_path,R/f'research/reading/{N}-phase1.md',R/f'research/manifests/{N}-phase1.json',R/'research/mistral-general-adopted-phase1-acceptance-v1.json']
save(D/'check-lock-phase1.json',{'files':[rec(p) for p in files]+maintenance,'source_files':[{k:x[k] for k in ['path','bytes','sha256']} for x in journal]})
print(json.dumps({'passed':True,'phase':1,'source_files':163,'CPU_groups':10,'formal_pages_added':0,'backend_chain_pending':True,'goal_status':'active'}))
