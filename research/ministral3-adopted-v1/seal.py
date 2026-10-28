from pathlib import Path
import ast,copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name;S=R/'.references'/N
def read(p):return json.loads(p.read_bytes())
def rows(p):return [json.loads(x) for x in p.read_text('utf8').splitlines()]
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def check(items):
 for x in items:
  actual=rec(R/x['path']);assert all(actual[k]==x[k] for k in ['bytes','sha256']),x['path']
 return len(items)
def save(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
start=read(D/'start.json');base=start['parent_commit']
assert git('rev-parse','HEAD').decode().strip()==base
assert not git('diff','HEAD','--name-only').strip() and not git('ls-files','--','.references').strip()
for rel in start['before_files']:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()==git('show',base+':'+rel)
for x in start['indexes']:
 b=git('ls-files','-s','-z','--',x['path']);assert b==(D/(x['name']+'-index.bin')).read_bytes()
 assert hashlib.sha256(b).hexdigest()==x['sha256'] and len(b.rstrip(b'\0').split(b'\0'))==x['records']
assert len(list((R/'docs/zh-cn').rglob('*.md')))==420
early=read(R/'research/mistral-early-formal-v1/formal-lock.json')
assert check(early['files'])==35
assert sum(x['path'].startswith('labs/160-label-window/') for x in early['files'])==22
catalog=next(x for x in early['maintenance_files'] if x['path'].endswith('/catalog.json'));check([catalog])
assert check([x for x in read(R/'research/seed-spatial-formal-v1/formal-lock.json')['files'] if not x['path'].endswith('/catalog.json')])==35
assert check(read(R/'research/table-reader-font-v1/formal-lock.json')['files'])==41
old=read(R/'research/manifests/mistral-intake-v1.json');assert check(old['primary_sources']+old['connector_responses']+old['derived_files'])==78
old=read(R/'research/manifests/mistral-early-code-v1.json');assert check(sum([old[k] for k in ['code_files','HF_metadata_and_files','images','discovery_responses']],[]))==44
old=read(R/'research/manifests/mistral-successors-primary-v1.json')
assert check(sum([old[k] for k in ['primary_pages_and_report','HF_metadata_and_texts','blog_original_images','derived_files']],[]))==101
oldlocks=[x for x in read(R/'research/mistral-successors-primary-v1/check-lock.json')['files'] if x['path'] not in start['before_files']]
assert check(oldlocks)==38

hf=rows(D/'hf-acquired.jsonl');code=read(D/'code-acquired.json');basecode=read(D/'base-code-acquired.json');collection=read(D/'collection-acquired.json')
all_sources=[collection]+hf+code+basecode
assert check(all_sources)==80 and len(hf)==66 and len(code)==11 and len(basecode)==2
assert {x['path'] for x in all_sources}=={p.relative_to(R).as_posix() for p in S.rglob('*') if p.is_file()}
for x in code+basecode:
 b=(R/x['path']).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['blob_sha']
ledger=rows(R/f'research/reading/{N}.jsonl');counts=read(D/'reading-counts.json');assert len(ledger)==80
assert {x['file']['path'] for x in ledger}=={x['path'] for x in all_sources}
assert check([x['file'] for x in ledger])==80
for x in ledger:
 p=R/x['file']['path']
 if 'lines' in x:
  assert len(p.read_text('utf8').splitlines())==x['lines']
  for a,b in x['ranges_read']:assert 1<=a<=b<=x['lines']
 if x['state']=='byte_identical_alias':assert p.read_bytes()==(R/x['canonical']).read_bytes()
 if 'mapping' in x:
  check([x['mapping']]);m=read(R/x['mapping']['path']);al=(R/m['canonical']).read_text('utf8').splitlines(keepends=True);bl=p.read_text('utf8').splitlines(keepends=True);rebuilt=[]
  for seg in m['ranges']:
   a,b=seg['target_lines'];ca,cb=seg['canonical_lines'];piece=al[ca-1:cb] if seg['kind']=='shared' else bl[a-1:b]
   assert piece==bl[a-1:b]
   if seg['kind']=='changed':assert hashlib.sha256(''.join(piece).encode()).hexdigest()==seg['target_block_sha256']
   rebuilt+=piece
  assert rebuilt==bl
assert counts['HF_full_text_direct_lines']==2644 and counts['shared_new_lines_read']==337
assert counts['code_full_lines']==2392 and counts['code_partial_lines']==915
cpu=read(D/'cpu-checks-v1.json');assert cpu['passed'] and cpu['groups']==13 and all(x['passed'] for x in cpu['checks'])
check([cpu['source_file']]);assert len(cpu['loaded_definitions'])==28
assert cpu['root_calls']=={'text_attention':8,'vision_axial_rope':1,'vision_attention':2,'patch_merger':1,'multimodal_projector':3,'template_render':12}
for x in cpu['loaded_definitions']:
 check([x['file']]);entry=next(e for e in ledger if e['file']['path']==x['file']['path']);a,b=x['lines']
 assert any(lo<=a and b<=hi for lo,hi in entry['ranges_read']),x['definition']
for label in ['cpu-v1','design-v1']:assert read(D/(label+'.status.json'))['exit_code']==0
design=read(D/'design-check.json');assert design['passed'] and design['counterfactual_membership_pairs']==60
assert design['design_sha256']==rec(D/'teaching-design.md')['sha256']
for p in D.glob('*.py'):ast.parse(p.read_text('utf8'),filename=str(p))
existing=[{'file':rec(R/rel),'scope':'full_README_or_design_rechecked','new_primary_reading_credit':0} for rel in ['labs/56-distillation/README.md','labs/160-label-window/DESIGN.md']]
save(D/'existing-reading-check.json',{'files':existing,'purpose':'Keep distinct experiment boundaries; existing papers and results not re-credited.'})
next_step='按ministral3-adopted-v1/teaching-design.md先实现两区门店计数自足CPU包、独立验证与隔离重跑，再接现代小模型家族、Ministral3带读和实验页；其余分支与整书继续。'
state='Ministral3_pinned_variants_adopted_code_bounded_CPU_and_complete_experiment_design_done_formal_pending'
summary={'date':'2026-10-28','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':base,
 'previous_goal_turn':'progress','goal_status':'active','state':state,'reading_counts':counts,
 'transformers_tag':'v5.21','transformers_revision':'dded62b5e641816d552098b1b8de578d17121740',
 'source_files':80,'old_Mistral_source_records':223,'old_successor_locked_files':38,'source_snapshots_committed':False,
 'CPU_groups':13,'AST_definitions_loaded':28,'small_neural_block_root_forwards':14,'axial_RoPE_forwards':1,
 'template_renders':12,'template_positive_cases':7,'template_rejected_cases':5,'YaRN_reference_coordinates':192,
 'parameter_inventory':cpu['checks'][1]['models'],'environment':cpu['environment'],'substitutions':cpu['substitutions'],
 'full_model_forwards':0,'pretrained_weights_loaded':0,'training_steps':0,'GPU_calls':0,'distributed_communications':0,
 'new_dependencies':0,'new_agents':0,'paid_cloud_usage':0,'new_audio_listening':0,'new_dynamic_media_viewing':0,
 'complete_incremental_experiment_design':True,'design_contract_pairs_checked':60,'planned_worlds':2816,'planned_samples':5632,
 'full_new_corpus_generated':False,'new_training_entrypoints_implemented':False,
 'formal_content':413,'navigation':7,'new_formal_pages':0,'new_Lab_files':0,
 'protected_doc_index_records':420,'protected_Lab_index_records':67176,'early_formal_files':35,
 'Lab160_files_within_early_formal':22,'spatial_files_excluding_catalog':35,'font_files':41,'catalog_preserved':True,
 'new_build':False,'new_preview':False,'new_full_suite':False,'full_framework_loader_tested':False,
 'family_complete':False,'formal_integration':False,'public_release':False,'whole_goal_complete':False,
 'prior_hydration_warning_open':True,'whole_book_performance_gate_complete':False,'next':next_step}
save(D/'summary.json',summary)
save(R/f'research/manifests/{N}.json',{'date':'2026-10-28','parent_commit':base,'collection':collection,'HF_files':hf,
 'adopted_code_files':code,'scoped_base_code_files':basecode,'shared_maps':[rec(p) for p in sorted((D/'shared-maps').glob('*.json'))],
 'summary':summary,'journal':f'research/reading/{N}.jsonl','source_snapshots_committed':False})
save(R/'research/ministral3-adopted-acceptance-v1.json',{'passed_bounded_adoption_acceptance':True,'summary':summary,
 'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json','checks':f'{N}/cpu-checks-v1.json','design':f'{N}/teaching-design.md',
 'full_framework_loader_tested':False,'formal_integration':False,'whole_goal_complete':False})
save(D/'preservation-check.json',{'passed':True,'indexes':start['indexes'],'old_Mistral_sources':223,'old_successor_locked_files':38,
 'early_formal_files':35,'Lab160_files_within_early_formal':22,'spatial_files_excluding_catalog':35,'font_files':41,
 'catalog_file':catalog,'all_old_tracked_work_unchanged_before_maintenance':True,'ignored_weights_rehashed':False})
paragraphs=[
 '**最新续作定位（Ministral3采用实现）**：2026-10-28，Goal active，父574bb586。九变体固定卡片/配置/模板完整覆盖；20不同文本2644行直接读，7映射文件2912行中另读337行，29别名继承原范围。Transformers v5.21固定dded62b5，10源码/许可2392行全读、3通用文件915行局部读；80条记录，新论文/Datawhale信用0。',
 '**实际检查与保全**：13组CPU通过，28采用定义，14小神经块根前向、1轴向RoPE、12模板渲染；未加载完整框架/模型/权重。参数/YaRN/图像分隔符及位置温度核对，保留Reasoning128K/256K、外层tied默认与原生字段边界。两区门店计数完整A/B/C/D设计、60构造对/资源账核验；计划2816世界/5632样本，完整数据与训练入口待实现。80新源、旧223源/38研究锁、早期35含Lab160的22份、空间35/字体41及catalog、420MD/67176Lab索引保全；413正文+7导航不变。',
 '**直接下一步**：'+next_step+' 本批0训练/GPU/安装/新代理/云费/新试听/构建；旧hydration/性能及完整公开验收继续。详reading/ministral3-adopted-v1.md与ministral3-adopted-acceptance-v1.json。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
 b=(D/'before'/rel).read_bytes();at=b.index(b'\n')+1;add=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode()
 (R/rel).write_bytes(b[:at]+add+b[at:]);maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';b=(D/'before'/rel).read_bytes()
(R/rel).write_bytes(b+('\n\n## 2026-10-28：Ministral3采用实现与级联实验设计\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(b);maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';text=(D/'before'/rel).read_bytes().decode();obj=json.loads(text)
family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
family.update(state=state,last_checked='2026-10-28',next=next_step)
entry=next(x for x in family['entries'] if x['name']=='NeMo、Ministral2410与Ministral3');entry.update(state=state,next=next_step)
family['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl'];key='Ministral3_adopted_checkpoint';assert key not in family
family[key]={'manifest':f'manifests/{N}.json','acceptance':'ministral3-adopted-acceptance-v1.json','variants':9,'journal_records':80,
 'CPU_groups':13,'small_neural_block_root_forwards':14,'full_model_forwards':0,'complete_experiment_design':True,
 'new_corpus_implemented':False,'new_training_implemented':False,'formal_integration':False,'family_complete':False}
pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a]
lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);new=text[:a]+replacement+text[a+length:]
assert json.loads(new)==obj and new[:a]==text[:a] and new[a+len(replacement):]==text[a+length:]
restored=copy.deepcopy(family)
for k in ['state','last_checked','next','reading_records']:restored[k]=before[k]
del restored[key]
for e in restored['entries']:
 if e['name']==entry['name']:
  old=next(x for x in before['entries'] if x['name']==e['name'])
  for k in ['state','next']:e[k]=old[k]
assert restored==before;(R/rel).write_bytes(new.encode());maintenance.append({'file':rec(R/rel),'bytes_outside_Mistral_preserved':True,'other_entries_and_prior_checkpoints_preserved':True})
save(D/'maintenance-check.json',{'passed':True,'files':maintenance})
assert set(git('diff','HEAD','--name-only').decode().splitlines())==set(start['before_files'])
excluded={'check-lock.json','seal-v1.log','seal-v1.status.json','staged-whitespace.log','staging-check.json'}
locked=[p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]+[R/r for r in start['before_files']]
locked += [R/f'research/reading/{N}.{e}' for e in ['md','jsonl']]+[R/f'research/manifests/{N}.json',R/'research/ministral3-adopted-acceptance-v1.json']
save(D/'check-lock.json',{'parent_commit':base,'files':[rec(p) for p in locked],'note':'Seal/staging receipts excluded; source snapshots stay ignored.'})
print(json.dumps({'passed':True,'source_files':80,'journal_records':80,'CPU_groups':13,'locked_files':len(locked),'whole_goal_complete':False}))
