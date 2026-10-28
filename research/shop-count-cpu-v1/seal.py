from pathlib import Path
import ast,copy,datetime,hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name;L=R/'labs/161-shop-count';sys.path.insert(0,str(L))
from common import SOURCE_FILES,OUTPUT_FILES
def read(p):return json.loads(p.read_bytes())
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
 assert hashlib.sha256(b).hexdigest()==x['sha256']
assert len(list((R/'docs/zh-cn').rglob('*.md')))==420
early=read(R/'research/mistral-early-formal-v1/formal-lock.json');assert check(early['files'])==35
assert sum(x['path'].startswith('labs/160-label-window/') for x in early['files'])==22
catalog=next(x for x in early['maintenance_files'] if x['path'].endswith('/catalog.json'));check([catalog])
assert check([x for x in read(R/'research/seed-spatial-formal-v1/formal-lock.json')['files'] if not x['path'].endswith('/catalog.json')])==35
assert check(read(R/'research/table-reader-font-v1/formal-lock.json')['files'])==41
old=read(R/'research/manifests/mistral-intake-v1.json');assert check(old['primary_sources']+old['connector_responses']+old['derived_files'])==78
old=read(R/'research/manifests/mistral-early-code-v1.json');assert check(sum([old[k] for k in ['code_files','HF_metadata_and_files','images','discovery_responses']],[]))==44
old=read(R/'research/manifests/mistral-successors-primary-v1.json');assert check(sum([old[k] for k in ['primary_pages_and_report','HF_metadata_and_texts','blog_original_images','derived_files']],[]))==101
old=read(R/'research/manifests/ministral3-adopted-v1.json');assert check([old['collection']]+old['HF_files']+old['adopted_code_files']+old['scoped_base_code_files'])==80
oldlocks=[x for x in read(R/'research/ministral3-adopted-v1/check-lock.json')['files'] if x['path'] not in start['before_files']];assert check(oldlocks)==47
original=(R/'research/ministral3-adopted-v1/teaching-design.md').read_bytes();assert hashlib.sha256(original).hexdigest()==start['original_design_sha256']
assert (L/'DESIGN.md').read_bytes().endswith(original)
for label in ['reference-v1','controls-v1','package-v1']:assert read(D/(label+'.status.json'))['exit_code']==0
reference=read(D/'reference-check.json');controls=read(D/'controls-check.json');package=read(D/'package-check.json')
assert reference['passed'] and reference['frozen_checked'] and reference['independent_answers']==5632 and reference['independent_rule_predictions']==22528 and reference['score_rows']==260
assert controls['passed'] and controls['negative_cases']==28 and controls['reference_unchanged']
assert package['passed'] and package['members']==23 and all(package['fresh_run_matches_reference'].values())
check([package['archive']]);assert 'Ran 9 tests' in (D/'package-command-4.log').read_text('utf8')
assert all(x['exit_code']==0 for x in package['isolated_commands'])
files=[L/name for name in SOURCE_FILES]+[L/'reference-run'/name for name in OUTPUT_FILES+['manifest.json']]
assert len(files)==22
assert set(files)=={p for p in L.rglob('*') if p.is_file()}
for name,identity in package['member_manifest'].items():
 actual=rec(L/name);assert all(actual[k]==identity[k] for k in ['bytes','sha256'])
for p in [*D.glob('*.py'),*L.glob('*.py')]:ast.parse(p.read_text('utf8'),filename=str(p))
generation=read(L/'reference-run/generation.json');assert generation=={'seed':161,'attempts':2822,'duplicate_attempts':6,'worlds':2816,'examples':5632}
mechanisms=read(L/'reference-run/mechanisms.json');assert len(mechanisms['groups'])==11
next_step='按shop-count-cpu-v1/adoption-next.md接现代小模型家族、Ministral3带读、两区门店实验三正式页与聚焦交互，补早期后续版本及真实ZIP下载验收，再续其他分支与整书。'
state='Ministral3_adopted_sources_and_selfcontained_CPU_companion_accepted_formal_integration_pending'
summary={'date':'2026-10-28','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':base,'previous_goal_turn':'progress','goal_status':'active','state':state,
 'lab':'labs/161-shop-count','source_files':14,'reference_outputs':8,'worlds':2816,'examples':5632,'generation_attempts':2822,'duplicate_attempts':6,
 'rule_predictions':22528,'score_rows':260,'rule_totals':reference['totals'],'mechanism_groups':11,'behavior_tests':9,'negative_controls':28,
 'archive':package['archive'],'archive_members':23,'isolated_fresh_run_all_eight_outputs_equal':True,'original_design_retained':True,
 'full_new_corpus_implemented':True,'new_training_entrypoints_implemented':False,'full_neural_model_forwards':0,'pretrained_weights_loaded':0,
 'training_steps':0,'GPU_calls':0,'distributed_communications':0,'new_dependencies':0,'new_agents':0,'paid_cloud_usage':0,
 'new_audio_listening':0,'new_dynamic_media_viewing':0,'new_paper_full_reading_credit':0,'new_Datawhale_credit':0,'new_upstream_source_files':0,
 'toy_SwiGLU_output_formulas_per_mechanism_report':4,'batch_wide_formula_evaluation_total_not_counted':True,
 'old_Mistral_source_records':303,'old_adopted_locked_files':47,'early_formal_files':35,'Lab160_files_within_early_formal':22,
 'spatial_files_excluding_catalog':35,'font_files':41,'catalog_preserved':True,'protected_doc_index_records':420,'old_Lab_index_records':67176,
 'new_Lab_files':22,'expected_Lab_index_after_staging':67198,'formal_content':413,'navigation':7,'new_formal_pages':0,
 'new_build':False,'new_preview':False,'site_download_integrated':False,'full_training_and_GPU_remain_design':True,
 'family_complete':False,'formal_integration':False,'public_release':False,'whole_goal_complete':False,'prior_hydration_warning_open':True,
 'whole_book_performance_gate_complete':False,'next':next_step}
save(D/'summary.json',summary)
save(R/f'research/manifests/{N}.json',{'date':'2026-10-28','parent_commit':base,'lab_files':[rec(p) for p in files],
 'summary':summary,'original_design':rec(R/'research/ministral3-adopted-v1/teaching-design.md'),'archive':package['archive'],
 'new_reading_credit':0,'upstream_snapshots_committed':False})
save(R/'research/shop-count-cpu-acceptance-v1.json',{'passed_bounded_CPU_companion_acceptance':True,'summary':summary,'reading':f'reading/{N}.md',
 'manifest':f'manifests/{N}.json','checks':f'{N}/reference-check.json','controls':f'{N}/controls-check.json','package':f'{N}/package-check.json',
 'formal_integration':False,'whole_goal_complete':False})
save(D/'preservation-check.json',{'passed':True,'indexes':start['indexes'],'old_Mistral_sources':303,'old_adopted_locked_files':47,
 'early_formal_files':35,'Lab160_files_within_early_formal':22,'spatial_files_excluding_catalog':35,'font_files':41,'catalog_file':catalog,
 'all_old_tracked_work_unchanged_before_maintenance':True,'ignored_weights_rehashed':False})
paragraphs=[
 '**最新续作定位（两区门店CPU包）**：2026-10-28，Goal active，父dc30e9a7。Lab161自足A包落地：2816世界/5632问题，2822尝试拒6重复，22528条规则输出和260统计行独立核对。14源/说明+8参考产物；原报告/采用源码沿用已有阅读，新论文/Datawhale信用0。',
 '**实际检查与保全**：11有限机制、9行为测试、28错误拒绝通过；23成员ZIP隔离解压/新运行/核验，8产物含manifest逐字节一致。B/C/D完整设计原文保留，训练入口未实现。旧303源/47研究锁、早期35含Lab160的22份、空间35/字体41及catalog、420MD/67176旧Lab索引保全；新增22Lab文件，413正文+7导航不变。0完整模型/训练/GPU/安装/代理/云费/新试听/构建。',
 '**直接下一步**：'+next_step+' 本批尚未接正式网页或网站下载，旧hydration/性能与最终公开门继续。详reading/shop-count-cpu-v1.md与shop-count-cpu-acceptance-v1.json。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
 b=(D/'before'/rel).read_bytes();at=b.index(b'\n')+1;add=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode();(R/rel).write_bytes(b[:at]+add+b[at:]);maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';b=(D/'before'/rel).read_bytes();(R/rel).write_bytes(b+('\n\n## 2026-10-28：两区门店CPU包与隔离验证\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode());assert (R/rel).read_bytes().startswith(b);maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';text=(D/'before'/rel).read_bytes().decode();obj=json.loads(text);family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
family.update(state=state,last_checked='2026-10-28',next=next_step);entry=next(x for x in family['entries'] if x['name']=='NeMo、Ministral2410与Ministral3');entry.update(state=state,next=next_step)
family['reading_records'].append(f'reading/{N}.md');key='shop_count_CPU_checkpoint';assert key not in family
family[key]={'manifest':f'manifests/{N}.json','acceptance':'shop-count-cpu-acceptance-v1.json','worlds':2816,'examples':5632,'rule_predictions':22528,
 'mechanism_groups':11,'behavior_tests':9,'negative_controls':28,'archive_members':23,'isolated_rerun_equal':True,
 'neural_training_implemented':False,'formal_integration':False,'family_complete':False}
pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a];lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);new=text[:a]+replacement+text[a+length:]
assert json.loads(new)==obj and new[:a]==text[:a] and new[a+len(replacement):]==text[a+length:]
restored=copy.deepcopy(family)
for k in ['state','last_checked','next','reading_records']:restored[k]=before[k]
del restored[key]
for e in restored['entries']:
 if e['name']==entry['name']:
  previous=next(x for x in before['entries'] if x['name']==e['name'])
  for k in ['state','next']:e[k]=previous[k]
assert restored==before;(R/rel).write_bytes(new.encode());maintenance.append({'file':rec(R/rel),'bytes_outside_Mistral_preserved':True,'other_entries_and_prior_checkpoints_preserved':True})
save(D/'maintenance-check.json',{'passed':True,'files':maintenance});assert set(git('diff','HEAD','--name-only').decode().splitlines())==set(start['before_files'])
excluded={'check-lock.json','seal-v1.log','seal-v1.status.json','staged-whitespace.log','staging-check.json'}
locked=[p for p in sorted(D.rglob('*')) if p.is_file() and 'tmp' not in p.relative_to(D).parts and p.name not in excluded]
locked+=files+[R/r for r in start['before_files']]+[R/f'research/reading/{N}.md',R/f'research/manifests/{N}.json',R/'research/shop-count-cpu-acceptance-v1.json']
save(D/'check-lock.json',{'parent_commit':base,'files':[rec(p) for p in locked],'note':'Temporary/bootstrap trees and seal/staging receipts excluded; no upstream snapshots.'})
print(json.dumps({'passed':True,'lab_files':22,'locked_files':len(locked),'worlds':2816,'examples':5632,'whole_goal_complete':False}))
