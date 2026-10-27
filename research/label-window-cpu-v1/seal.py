from pathlib import Path
import ast,copy,datetime,hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name;L=R/'labs/160-label-window'
sys.path.insert(0,str(L))
from common import read,identity,SOURCE_FILES,OUTPUT_FILES
from verify_saved import verify
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
def record(p):return {'path':p.relative_to(R).as_posix(),**identity(p)}
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def check(rows):
    for row in rows:
        now=identity(R/row['path']);assert all(now[k]==row[k] for k in ['bytes','sha256']),row['path']
    return len(rows)
start=read(D/'start.json');base=start['parent_commit']
assert git('rev-parse','HEAD').decode().strip()==base
assert not git('diff','HEAD','--name-only').strip()
for rel in start['before_files']:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()==git('show',base+':'+rel)
for x in start['indexes']:assert git('ls-files','-s','-z','--',x['path'])==(D/(x['name']+'-index.bin')).read_bytes()
assert not git('ls-files','--','.references').strip()
assert len(list((R/'docs/zh-cn').rglob('*.md')))==416
preserved={}
for folder,count in [('seed-spatial-formal-v1',36),('table-reader-font-v1',41)]:
    preserved[folder]=check(read(R/f'research/{folder}/formal-lock.json')['files']);assert preserved[folder]==count
for folder in ['mistral-intake-v1','mistral-early-code-v1']:
    preserved[folder+'-files']=check([x for x in read(R/f'research/{folder}/check-lock.json')['files'] if x['path'] not in start['before_files']])
old=read(R/'research/manifests/mistral-intake-v1.json')
preserved['Mistral-report-sources']=check(old['primary_sources']+old['connector_responses']+old['derived_files']);assert preserved['Mistral-report-sources']==78
old=read(R/'research/manifests/mistral-early-code-v1.json')
preserved['Mistral-code-sources']=check(old['code_files']+old['HF_metadata_and_files']+old['images']+old['discovery_responses']);assert preserved['Mistral-code-sources']==44
for label in ['bootstrap-v1','reference-v1','verify-reference-v1','controls-v1','package-v1']:assert read(D/(label+'.status.json'))['exit_code']==0
verified=verify(L/'reference-run');assert verified['passed'] and verified['frozen_checked']
controls=read(D/'controls-check.json');assert controls['passed'] and controls['negative_cases']==25
package=read(D/'package-check.json');assert package['passed'] and package['members']==23 and all(package['fresh_run_matches_reference'].values())
assert identity(R/package['archive']['path'])=={k:package['archive'][k] for k in ['bytes','sha256']}
assert {p.relative_to(L).as_posix() for p in L.rglob('*') if p.is_file()}==set(SOURCE_FILES+['reference-run/'+n for n in OUTPUT_FILES+['manifest.json']])
design=R/'research/mistral-early-code-v1/teaching-design.md';assert (L/'DESIGN.md').read_bytes().endswith(design.read_bytes())
# Independent import/dependency inspection and document links.
allowed={'common','corpus','oracle','rules','mechanisms','argparse','platform','sys','pathlib','collections','hashlib','json','math','random','fractions','itertools','unittest'}
imports=set()
for p in list(L.glob('*.py'))+list(D.glob('*.py')):ast.parse(p.read_text('utf8'),filename=str(p))
for p in L.glob('*.py'):
    tree=ast.parse(p.read_text('utf8'))
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):imports.update(x.name.split('.')[0] for x in node.names)
        elif isinstance(node,ast.ImportFrom):imports.add(node.module.split('.')[0])
assert imports<=allowed,imports-allowed
data_files=[record(p) for p in sorted(L.rglob('*')) if p.is_file()]
assert len(data_files)==22
next_step='按label-window-cpu-v1/adoption-next.md接早期Mistral家族、7B/Mixtral带读、抽屉标签实验页及两交互，完成网站与真实下载验收，再续Ministral3等现代分支。'
summary={'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':base,
 'previous_goal_turn':'progress','goal_status':'active','status':'standalone_label_window_CPU_package_accepted_formal_integration_pending',
 'Lab':'labs/160-label-window','new_Lab_files':22,'source_files':14,'reference_output_files':8,
 'worlds':2112,'examples':4224,'rule_predictions':16896,'independently_checked_score_rows':52,
 'finite_mechanism_groups':10,'direct_window_rows':2400,'receptive_field_cases':9600,'cache_prefixes':256,'exact_rational_chunk_cases':2592,
 'behavior_unit_tests':7,'negative_controls':25,'archive_members':23,'archive':package['archive'],'isolated_fresh_run_byte_equal':True,
 'training_design_complete':True,'new_neural_training_entrypoints_implemented':False,
 'full_model_forwards':0,'training_steps':0,'GPU_calls':0,'distributed_communications':0,'new_dependency_installs':0,
 'new_agents':0,'paid_cloud_usage':0,'new_audio_listening':0,'new_report_reading_credit':0,'new_Datawhale_credit':0,
 'neural_or_paper_benchmark_results':False,'formal_content':409,'navigation':7,'new_formal_pages':0,
 'formal_integration':False,'new_build':False,'new_browser_preview':False,'site_download_tested':False,
 'protected_doc_index_records':416,'protected_existing_Lab_index_records':67154,'preserved':preserved,
 'prior_hydration_warning_open':True,'whole_book_performance_gate_complete':False,'family_complete':False,'public_release':False,'whole_goal_complete':False,'next':next_step}
save(D/'summary.json',summary)
save(D/'preservation-check.json',{'passed':True,'indexes':start['indexes'],'files':preserved,'original_design_bytes_preserved':True,
 'existing_tracked_work_unchanged_before_maintenance':True,'upstream_snapshots_tracked':False,'standalone_imports':sorted(imports)})
save(R/f'research/manifests/{N}.json',{'date':'2026-10-27','parent_commit':base,'Lab_files':data_files,'package':package['archive'],
 'adopted_primary_manifests':['research/manifests/mistral-intake-v1.json','research/manifests/mistral-early-code-v1.json'],
 'original_design':record(design),'new_primary_reading_credit':0,'new_Datawhale_credit':0,'upstream_materials_bundled':False})
save(R/'research/label-window-cpu-acceptance-v1.json',{'passed_bounded_CPU_package_acceptance':True,'summary':summary,
 'checks':f'{N}/controls-check.json','package':f'{N}/package-check.json','reading':f'reading/{N}.md',
 'manifest':f'manifests/{N}.json','formal_integration':False,'whole_goal_complete':False})
paragraphs=[
 '**最新续作定位（抽屉标签CPU包）**：2026-10-27，Goal active，父3a59e4d7。Lab160数据与独立标准库A包已落地：2112世界/4224样本，16896条规则输出、52组统计独立核对。14源/文档+8参考产物；两报告和早期源码沿用已有阅读，新增论文/Datawhale信用0。',
 '**实际检查与保全**：10组有限机制、7行为测试、25错误拒绝通过；23成员ZIP隔离解压/新生成/核验，8产物含manifest逐字节一致。原B/C/D完整设计全文保留并加实施状态，新增神经训练入口仍未实现。旧78+44来源、两批研究锁、36空间/41字体文件、416MD/67154旧Lab索引保全；409正文+7导航不变。0模型/训练/GPU/安装/代理/云费/新试听/新构建。',
 '**直接下一步**：'+next_step+' 本批尚未接正式网页或网站下载，不把隔离重跑当浏览器验收；旧hydration/性能、其余家族/17方向/Datawhale及公开首版验收继续。详reading/label-window-cpu-v1.md与label-window-cpu-acceptance-v1.json。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();at=old.index(b'\n')+1;addition=('\n'+'\n\n'.join('> '+s for s in paragraphs)+'\n\n').encode()
    (R/rel).write_bytes(old[:at]+addition+old[at:]);assert (R/rel).read_bytes()==old[:at]+addition+old[at:]
    maintenance.append({'file':record(R/rel),'old_bytes_preserved':True})
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes()
(R/rel).write_bytes(old+('\n\n## 2026-10-27：抽屉标签独立CPU数据与规则包\n\n'+'\n'.join('- '+s for s in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(old);maintenance.append({'file':record(R/rel),'old_bytes_preserved':True})
rel='research/model-source-inbox.json';text=(D/'before'/rel).read_bytes().decode();obj=json.loads(text)
family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
family['state']='historical_reports_code_read_and_standalone_CPU_companion_accepted_formal_pending';family['last_checked']='2026-10-27';family['next']=next_step
entry=next(x for x in family['entries'] if x['name']=='Mistral7B与Mixtral早期开放路线')
entry['state']='reports_code_and_original_CPU_Lab160_ready_formal_integration_pending';entry['next']=next_step
family['reading_records'].append(f'reading/{N}.md')
key='label_window_CPU_checkpoint';assert key not in family
family[key]={'manifest':f'manifests/{N}.json','acceptance':'label-window-cpu-acceptance-v1.json','worlds':2112,'examples':4224,
 'rule_predictions':16896,'mechanism_groups':10,'behavior_tests':7,'negative_controls':25,'archive_members':23,
 'isolated_rerun_equal':True,'neural_training_implemented':False,'formal_integration':False,'family_complete':False}
pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a]
lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+s for s in lines[1:])
new=text[:a]+replacement+text[a+length:];assert json.loads(new)==obj
assert new[:a]==text[:a] and new[a+len(replacement):]==text[a+length:]
restore=copy.deepcopy(family)
for k in ['state','last_checked','next','reading_records']:restore[k]=before[k]
del restore[key]
for e in restore['entries']:
    if e['name']==entry['name']:
        prev=next(x for x in before['entries'] if x['name']==e['name'])
        for k in ['state','next']:e[k]=prev[k]
assert restore==before
(R/rel).write_bytes(new.encode());maintenance.append({'file':record(R/rel),'other_family_bytes_and_prior_checkpoints_preserved':True})
save(D/'maintenance-check.json',{'passed':True,'files':maintenance})
assert set(git('diff','HEAD','--name-only').decode().splitlines())==set(start['before_files'])
exclude={'check-lock.json','seal-v1.log','seal-v1.status.json'}
locked=[p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in exclude]
locked += [p for p in sorted(L.rglob('*')) if p.is_file()]+[R/rel for rel in start['before_files']]
locked += [R/f'research/reading/{N}.md',R/f'research/manifests/{N}.json',R/'research/label-window-cpu-acceptance-v1.json']
save(D/'check-lock.json',{'parent_commit':base,'files':[record(p) for p in locked],'note':'Seal and staging receipts excluded; tmp mutation and restored copies not tracked.'})
print(json.dumps({'passed':True,'Lab_files':22,'preserved':preserved,'locked_files':len(locked),'formal_content':409,'goal_status':'active'}))
