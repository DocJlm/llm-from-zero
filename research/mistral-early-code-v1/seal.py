"""Seal actual adopted code scope, finite CPU checks and unexecuted training design."""
from pathlib import Path
import ast,copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
S=R/'.references'/N;BASE='1c20bac5053d63b9ae262fcfd51647ccce8d296a'
def read(p):return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def check(rows):
    for x in rows:
        now=rec(R/x['path']);assert now['bytes']==x['bytes'] and now['sha256']==x['sha256'],x['path']
    return len(rows)
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==BASE
assert not git('diff','HEAD','--name-only').strip()
assert not git('ls-files','--','.references').strip()
start=read(D/'start.json')
for rel in start['before_files']:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()==git('show',BASE+':'+rel)
for row in start['indexes']:assert git('ls-files','-s','-z','--',row['path'])==(D/(row['label']+'-index.bin')).read_bytes()
assert len(list((R/'docs/zh-cn').rglob('*.md')))==416
assert check(read(R/'research/seed-spatial-formal-v1/formal-lock.json')['files'])==36
assert check(read(R/'research/table-reader-font-v1/formal-lock.json')['files'])==41
prior=read(R/'research/manifests/mistral-intake-v1.json')
assert check(prior['primary_sources']+prior['connector_responses']+prior['derived_files'])==78
oldlocks=[x for x in read(R/'research/mistral-intake-v1/check-lock.json')['files'] if x['path'] not in start['before_files']]
assert check(oldlocks)==42
code=read(D/'acquired-code.json');hf=[json.loads(s) for s in (D/'hf-acquired.jsonl').read_text('utf8').splitlines()]
images=read(D/'acquired-images.json');assert check(code+hf+images)==38
discovery=[rec(p) for p in sorted((S/'discovery').glob('*.json'))];assert len(discovery)==6
allrows=code+hf+images+discovery
assert {x['path'] for x in allrows}=={p.relative_to(R).as_posix() for p in S.rglob('*') if p.is_file()}
assert len(code)==22 and len({x['sha256'] for x in code})==18 and sum(x['lines'] for x in code)==3615
unique={x['sha256']:x for x in code};assert sum(x['lines'] for x in unique.values())==2800
aliases=[]
for sha in unique:
    paths=[x['label']+'/'+x['repository_path'] for x in code if x['sha256']==sha]
    if len(paths)>1:aliases.append({'sha256':sha,'paths':paths,'second_reading_credit':False})
assert len(aliases)==4
for row in code+images:
    b=(R/row['path']).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==row['blob_sha']
ledger=[json.loads(s) for s in (R/f'research/reading/{N}.jsonl').read_text('utf8').splitlines()]
assert len(ledger)==38 and check([x['file'] for x in ledger])==38
assert sum(x['state']=='full_file_text_read' for x in ledger)==24
assert sum(x['total_lines'] for x in ledger if x['state']=='full_file_text_read')==3030
assert sum(x['state']=='original_image_viewed' for x in ledger)==8
for row in ledger:
    if 'total_lines' in row:
        assert len((R/row['file']['path']).read_text('utf8').splitlines())==row['total_lines']
        assert row['ranges']==[[1,row['total_lines']]]
for name in ['cpu-v1','design-v1']:assert read(D/(name+'.status.json'))['exit_code']==0
cpu=read(D/'cpu-checks-v1.json');assert cpu['passed'] and cpu['groups']==18 and len(cpu['loaded_definitions'])==36
assert cpu['loaded_source_files']==10 and all(x['passed'] for x in cpu['checks'])
for row in cpu['loaded_definitions']:
    p=S/row['source'];assert rec(p)['sha256']==row['file_sha256']
    readrow=next(x for x in ledger if x['file']['path']==p.relative_to(R).as_posix())
    assert 1<=row['lines'][0]<=row['lines'][1]<=readrow['total_lines']
rootcalls=cpu['root_call_counts']
assert sum(rootcalls[x] for x in ['MoeLayer.modular','MoeLayer.one_file','FeedForward','RMSNorm'])==8
assert rootcalls['Transformer.forward_capture_layer']==3 and rootcalls['Attention.with_noop_backend']==1
design=read(D/'design-check.json');assert design['passed'] and design['synthetic_contract_pairs_checked']==384
assert rec(D/'teaching-design.md')['sha256']==design['design_sha256']
for row in design['existing_Lab_README_scopes']:
    assert rec(R/row['path'])['sha256']==row['sha256']
for p in D.glob('*.py'):ast.parse(p.read_text('utf8'),filename=str(p))
next_step='按mistral-early-code-v1/adoption-next.md制作早期家族与两报告三正式页、聚焦交互及自足CPU伴随包，接抽屉标签完整实验设计；再继续Ministral3等现代分支。'
summary={'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active',
 'status':'early_Mistral_Mixtral_adopted_code_and_metadata_read_CPU_diagnostics_and_complete_training_design_ready',
 'repository':start['repository'],'commits':start['commits'],
 'repository_mapped_files':22,'repository_distinct_texts_read':18,'repository_mapped_lines':3615,'repository_distinct_lines_read':2800,
 'HF_full_text_files':6,'HF_text_lines':230,'unique_full_text_files_read':24,'unique_full_text_lines_read':3030,
 'alias_records':4,'metadata_scoped_records':2,'original_images_viewed':8,'journal_records':38,
 'source_records':44,'source_snapshots_committed':False,'new_report_full_reading_credit':0,'new_Datawhale_credit':0,
 'CPU_groups':18,'loaded_AST_source_files':10,'loaded_AST_definitions':36,
 'instrumented_random_neural_block_root_forwards':8,'capture_layer_forward_calls':3,'noop_attention_spy_calls':1,
 'successful_controlled_generation_calls':2,'expected_exhausted_prompt_calls':2,'signature_only_rejection_calls':1,
 'full_neural_model_forwards':0,'full_xformers_backend_tested':False,'pretrained_weights_loaded':0,
 'training_steps':0,'backward_calls':0,'GPU_calls':0,'distributed_communications':0,'new_dependency_installs':0,
 'new_agents':0,'paid_cloud_usage':0,'new_audio_listening':0,'new_dynamic_media_viewing':0,
 'parameter_inventory_on_meta_only':{'total':46702792704,'active_convention':12879925248},
 'environment':cpu['environment'],'substitutions':cpu['substitutions'],
 'complete_incremental_experiment_design':True,'design_contract_pairs_checked':384,
 'planned_worlds':2112,'planned_examples':4224,'full_new_dataset_created':False,'new_training_entrypoints_implemented':False,
 'new_formal_pages':0,'new_Lab_files':0,'formal_content':409,'navigation':7,'formal_integration':False,
 'protected_doc_index_records':416,'protected_Lab_index_records':67154,'old_Mistral_source_records':78,
 'old_Mistral_locked_files':42,'old_spatial_formal_files':36,'old_font_formal_files':41,
 'new_build':False,'new_preview':False,'whole_package_integration_tested':False,'paper_benchmarks_reproduced':False,
 'prior_hydration_warning_open':True,'whole_book_performance_gate_complete':False,
 'family_complete':False,'public_release':False,'whole_goal_complete':False,'next':next_step}
save(D/'reading-summary.json',summary)
save(R/f'research/manifests/{N}.json',{'date':'2026-10-27','parent_commit':BASE,
 'code_files':code,'HF_metadata_and_files':hf,'images':images,'discovery_responses':discovery,
 'aliases':aliases,'reading_summary':summary,'journal':f'research/reading/{N}.jsonl',
 'source_snapshots_committed':False,'note':'Acquisition states are historical; explicit journal controls current read/duplicate/viewed scope.'})
save(R/'research/mistral-early-code-acceptance-v1.json',{'passed_bounded_adopted_code_acceptance':True,'summary':summary,
 'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json','checks':f'{N}/cpu-checks-v1.json',
 'design':f'{N}/teaching-design.md','formal_integration':False,'family_complete':False,'whole_goal_complete':False})
save(D/'preservation-check.json',{'passed':True,'indexes':start['indexes'],'old_Mistral_sources':78,'old_Mistral_locked_files':42,
 'old_spatial_formal_files':36,'old_font_formal_files':41,'all_existing_work_unchanged_before_maintenance':True,
 'ignored_weights_rehashed':False,'upstream_snapshots_tracked':False})

paragraphs=[
 '**最新续作定位（Mistral早期实现）**：2026-10-27，Goal active，父1c20bac5。固定7B发布日85448190与Mixtral初始支持eb3d6c27；22文件映射去重为18份/2800行，加HF六文本230行，共24份3030行全读，8原图实际看、38记录。四内容别名不重复计读，两报告22页沿用，新增论文/Datawhale信用0。',
 '**实际检查与保全**：18组CPU核查通过，10源文件36 AST定义，8小块根前向；3捕获层/1零后端spy/受控生成另外记账，无完整模型/xformers/GPU/训练。meta参数46702792704及激活约定12879925248；抽屉标签A/B/C/D完整设计及384构造对/资源与分母核查完成，完整数据与训练入口未实现。44来源、旧78源/42研究文件、36空间/41字体文件及416MD/67154Lab索引保全；409正文+7导航不变。',
 '**直接下一步**：'+next_step+' 保留历史mask、无cache、签名、长度预算与依赖边界，不把替身或设计当完整验证。其余家族、17方向、Datawhale、hydration/性能与最终公开验收继续；私有push不等于首版验收。详reading/mistral-early-code-v1.md与mistral-early-code-acceptance-v1.json。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();at=old.index(b'\n')+1
    addition=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode()
    (R/rel).write_bytes(old[:at]+addition+old[at:]);assert (R/rel).read_bytes()==old[:at]+addition+old[at:]
    maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes()
(R/rel).write_bytes(old+('\n\n## 2026-10-27：Mistral早期实现核读与抽屉标签实验设计\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(old);maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';text=(D/'before'/rel).read_text('utf8',newline='') if False else (D/'before'/rel).read_bytes().decode()
obj=json.loads(text);family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
family['state']='historical_reports_adopted_code_CPU_diagnostics_complete_experiment_design_ready_formal_pending'
family['last_checked']='2026-10-27';family['next']=next_step
entry=next(x for x in family['entries'] if x['name']=='Mistral7B与Mixtral早期开放路线')
entry['state']='two_reports_pinned_early_code_and_finite_checks_read_complete_experiment_design_formal_pending';entry['next']=next_step
family['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
key='historical_code_checkpoint';assert key not in family
family[key]={'manifest':f'manifests/{N}.json','acceptance':'mistral-early-code-acceptance-v1.json',
 'commits':start['commits'],'unique_full_text_files':24,'unique_lines':3030,'images':8,'CPU_groups':18,
 'small_block_root_forwards':8,'full_model_forwards':0,'complete_experiment_design':True,
 'new_training_implemented':False,'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a]
lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
new=text[:a]+replacement+text[a+length:];assert json.loads(new)==obj
assert new[:a]==text[:a] and new[a+len(replacement):]==text[a+length:]
restored=copy.deepcopy(family)
for k in ['state','last_checked','next','reading_records']:restored[k]=before[k]
del restored[key]
for e in restored['entries']:
    if e['name']==entry['name']:
        old=next(x for x in before['entries'] if x['name']==e['name'])
        for k in ['state','next']:e[k]=old[k]
assert restored==before
(R/rel).write_bytes(new.encode());maintenance.append({'file':rec(R/rel),'bytes_outside_Mistral_preserved':True,'all_other_entries_and_previous_checkpoints_preserved':True})
save(D/'maintenance-check.json',{'passed':True,'files':maintenance})
assert set(git('diff','HEAD','--name-only').decode().splitlines())==set(start['before_files'])
excluded={'check-lock.json','seal-v1.log','seal-v1.status.json'}
locked=[p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]
locked += [R/rel for rel in start['before_files']]+[R/f'research/reading/{N}.{e}' for e in ['md','jsonl']]
locked += [R/f'research/manifests/{N}.json',R/'research/mistral-early-code-acceptance-v1.json']
save(D/'check-lock.json',{'parent_commit':BASE,'files':[rec(p) for p in locked],
    'note':'Seal/staging receipts excluded; original sources stay ignored.'})
print(json.dumps({'passed':True,'unique_text_files':24,'unique_lines':3030,'CPU_groups':18,
    'source_records':44,'locked_files':len(locked),'formal_content':409,'whole_goal_complete':False}))
