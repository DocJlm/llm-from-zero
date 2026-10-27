"""Seal bounded primary research and preserve all existing formal content."""
import os as _book_tool_os
from pathlib import Path
import ast, copy, datetime, hashlib, json, subprocess, sys

R=Path(__file__).resolve().parents[2]
D=Path(__file__).resolve().parent
S=R/'.references/mistral-intake-v1'
N=D.name
BASE='d77704aee1cb343b7e1c13f7dd9cfcbecf257298'

def read(p): return json.loads(p.read_bytes())
def rec(p):
    b=p.read_bytes()
    return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def check(rows):
    for x in rows:
        current=rec(R/x['path'])
        assert current['bytes']==x['bytes'] and current['sha256']==x['sha256'],x['path']
    return len(rows)
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:
        json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def git(*a):
    return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)

assert git('rev-parse','HEAD').decode().strip()==BASE
assert not git('diff','HEAD','--name-only').strip()
assert not git('ls-files','--','.references').strip()
start=read(D/'start.json')
for rel in start['before_files']:
    assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes()==git('show',BASE+':'+rel)
for item in start['indexes']:
    assert git('ls-files','-s','-z','--',item['path'])==(D/(item['label']+'-index.bin')).read_bytes()
assert len(list((R/'docs/zh-cn').rglob('*.md')))==416
assert check(read(R/'research/seed-spatial-formal-v1/formal-lock.json')['files'])==36
assert check(read(R/'research/table-reader-font-v1/formal-lock.json')['files'])==41
previous_sources=0
for name,keys in [('seed-spatial-primary-v1',['primary_sources','derived_files']),('seed-spatial-code-v1',['primary_sources','connector_responses'])]:
    m=read(R/f'research/manifests/{name}.json')
    previous_sources+=check([row for key in keys for row in m[key]])
assert previous_sources==238
for p in D.glob('*.py'): ast.parse(p.read_text('utf8'),filename=str(p))
for label,exitcode in [('finite-v1',1),('finite-v2',0),('planning-v1',0)]:
    assert read(D/(label+'.status.json'))['exit_code']==exitcode
finite=read(D/'finite-checks-v2.json')
assert finite['passed'] and finite['groups']==17 and finite['selected_numeric_cells']==217
assert all(x['passed'] for x in finite['checks'])
assert sum(len(row) for t in read(D/'selected-cells.json')['tables'] for row in t['rows'].values())==217
ledger=[json.loads(s) for s in (R/f'research/reading/{N}.jsonl').read_text('utf8').splitlines()]
assert len(ledger)==28
for paper,pages in [('mistral7b-v1',9),('mixtral-v1',13)]:
    rows=[x for x in ledger if x['source']==paper]
    assert [x['page'] for x in rows]==list(range(1,pages+1))
    assert check([x['file'] for x in rows])==pages
    assert len(list((S/paper).glob('p*.txt')))==pages
visual=read(D/'visual-reading.json')
assert visual['count']==check(visual['actually_viewed_pages'])==15
assert visual['numbered_figures_covered']==16 and visual['numbered_tables_covered']==10
for name,lines in [('mistral7b-blog',96),('mixtral-blog',51),('research',172),('news',231),('models',545)]:
    assert len((S/(name+'-visible.txt')).read_text('utf8').splitlines())==lines
acquired=[json.loads(s) for s in (D/'acquired.jsonl').read_text('utf8').splitlines()]
assert check(acquired)==10 and all(x['status_code']==200 for x in acquired)
connector=[rec(S/n) for n in ['repository-metadata.json','readme-lines-1-32.json']]
primary_paths={x['path'] for x in acquired+connector}
derived=[rec(p) for p in sorted(S.rglob('*')) if p.is_file() and p.relative_to(R).as_posix() not in primary_paths]
assert len(derived)==66 and len(primary_paths)==12
assert len(read(D/'family-queue.json')['branches'])==10
assert read(D/'repository-discovery.json')['implementation_read'] is False
next_step='按mistral-intake-v1/adoption-next.md固定早期参考实现与模型配置，核滑窗/cache/路由后制作历史专题和实验设计；继续Ministral3及其余关键分支。'
summary={
 'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active',
 'status':'Seed_adoption_reconciled_Mistral_family_mapped_two_historical_reports_read_finite_checked',
 'full_reports':2,'text_pages':22,'original_pages_viewed':15,'numbered_figures':16,'numbered_tables':10,
 'journal_records':28,'historical_blog_visible_lines':147,'index_visible_lines':948,'partial_README_lines':32,
 'source_records':12,'derived_records':66,'source_snapshots_committed':False,
 'family_queue_branches':10,'new_Datawhale_credit':0,'finite_groups':17,'selected_numeric_cells':217,
 'all_tables_transcribed':False,'finite_checks':'finite-checks-v2.json',
 'window_propagation_cases':714,'rolling_cache_prefix_checks':155,'chunk_comparisons':100,'routing_pair_enumerations':3136,
 'formal_content':409,'navigation':7,'new_formal_pages':0,'new_Lab_files':0,
 'old_doc_index_records':416,'old_Lab_index_records':67154,'old_spatial_formal_files_rehashed':36,
 'old_font_formal_files_rehashed':41,'old_spatial_source_records_rehashed':238,
 'all_existing_tracked_work_unchanged_before_maintenance':True,
 'Seed_unread_systems_cues_preserved':True,'historical_inference_commit_pinned':False,'adopted_implementation_read':False,
 'model_forwards':0,'pretrained_weights_loaded':0,'upstream_code_executed':0,'training_steps':0,'GPU_calls':0,
 'new_agents':0,'new_dependency_installs':0,'paid_cloud_usage':0,'new_audio_listening':0,'new_dynamic_media_viewing':0,
 'new_site_build':False,'new_preview':False,'formal_integration':False,'paper_benchmarks_reproduced':False,
 'prior_hydration_warning_open':True,'whole_book_performance_gate_complete':False,
 'family_complete':False,'public_release':False,'whole_goal_complete':False,'next':next_step,
 'boundaries':['Both report versions fully read once; other cited papers are not credited.',
  'Visible blog text, directory labels and partial README have separate scopes.',
  'Original finite arithmetic does not execute a model or certify source implementation.',
  'Window definitions, statistical denominators, cross-report differences and historical aliases stay explicit.',
  'Seed systems cues remain unread where marked; no mandatory product-wide framework audit inferred.']}
save(D/'reading-summary.json',summary)
save(R/f'research/manifests/{N}.json',{'date':'2026-10-27','parent_commit':BASE,
 'primary_sources':acquired,'connector_responses':connector,'derived_files':derived,
 'reading_summary':summary,'journal':f'research/reading/{N}.jsonl','source_snapshots_committed':False,
 'note':'Acquisition state fields remain historical, not current reading status. Use the explicit journal and summary.'})
save(R/'research/mistral-intake-acceptance-v1.json',{'passed_bounded_research_acceptance':True,'summary':summary,
 'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json','checks':f'{N}/finite-checks-v2.json',
 'formal_integration':False,'family_complete':False,'public_release':False,'whole_goal_complete':False})
save(D/'preservation-check.json',{'passed':True,'indexes':start['indexes'],'old_spatial_formal_files':36,
 'old_font_formal_files':41,'old_spatial_sources':238,'docs_Labs_and_frontend_unchanged':True,
 'ignored_weights_rehashed':False,'upstream_snapshots_tracked':False})
versions={'python':sys.version,'executed_neural_frameworks':[]}
for key,path in [('pdftotext','C:/Program Files/Git/mingw64/bin/pdftotext.exe'),
                 ('pdftoppm',(_book_tool_os.environ.get('LLM_BOOK_PDFTOPPM') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe'))]:
    p=subprocess.run([path,'-v'],capture_output=True)
    versions[key]={'path':path,'exit_code':p.returncode,'output':(p.stdout+p.stderr).decode('utf8',errors='replace')}
save(D/'environment.json',versions)

paragraphs=[
 '**最新续作定位（Mistral早期原文与家族入口）**：2026-10-27，Goal active，父d77704ae。Seed系统既有采用已对账，未读线索如实保留；转Mistral/Ministral，7B v1与Mixtral v1两报告22页全文/附录已读，实际看15原页，覆盖16图10表。两历史博客147行、三目录948行只按文字/发现记账，README仅1–32行；28观察、10分支队列，Datawhale新增0。',
 '**实际检查与保全**：17组有限核查及217选定数值通过，含714窗口档、155cache前缀、100分块对照和3136路由对。保留窗口下界、NQ反例、BOLD与统计分母差异；早期仓库入口现为归档mistral-inference，历史实现未固定。78源/派生记录、旧238源、36空间正式/41字体文件及416MD/67154Lab索引保全。0模型/训练/GPU/云费/代理/新构建，409正文+7导航不变。',
 '**直接下一步**：'+next_step+' 其余家族、17方向、Datawhale、旧hydration/性能与公开终验继续；本批未正式整合，私有push不等于首版验收。详reading/mistral-intake-v1.md与mistral-intake-acceptance-v1.json。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();at=old.index(b'\n')+1
    addition=('\n'+'\n\n'.join('> '+s for s in paragraphs)+'\n\n').encode()
    (R/rel).write_bytes(old[:at]+addition+old[at:])
    assert (R/rel).read_bytes()==old[:at]+addition+old[at:]
    maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes()
(R/rel).write_bytes(old+('\n\n## 2026-10-27：Seed系统采用对账与Mistral早期原文\n\n'+'\n'.join('- '+s for s in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(old)
maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();text=raw.decode();obj=json.loads(text)
oldobj=copy.deepcopy(obj)
seed=next(x for x in obj['families'] if x['family']=='Seed')
seed['state']='selected_formal_branches_integrated_existing_systems_adoption_reconciled_release_audit_pending'
seed['last_checked']='2026-10-27'
seed['next']='按mistral-intake-v1既有采用对账保留未读系统线索，后续实际采用时再核读；当前主线转Mistral/Ministral，其余全书验收继续。'
entry=next(x for x in seed['entries'] if x['name']=='系统、环境学习及其他官方线索')
entry['state']='existing_verl_and_DCP_adoption_reconciled_unread_external_cues_retained'
entry['next']='HybridFlow原文/ByteCheckpoint实现及其他线索仍未读；既有正文采用固定verl/PyTorch，不新增相关性能结论。按实际教学采用再补读，避免扩成产品全审。'
seed['reading_records'] += [f'reading/{N}.md']
seed['systems_adoption_reconciliation']={'record':f'{N}/existing-reading-map.json','new_upstream_reading_credit':0,
    'previous_unread_cues_preserved':True,'full_framework_audit':False,'family_complete':False}
mistral=next(x for x in obj['families'] if x['family']=='Mistral/Ministral')
assert mistral['entries']==[]
mistral['entries']=read(D/'family-queue.json')['branches']
mistral['state']='two_historical_reports_read_family_primary_queue_mapped_adopted_code_and_formal_pending'
mistral['last_checked']='2026-10-27';mistral['next']=next_step
mistral['reading_records']=[f'reading/{N}.md',f'reading/{N}.jsonl']
mistral['existing_reading_mapping']=f'{N}/existing-reading-map.json'
mistral['family_queue']=f'{N}/family-queue.json'
mistral['historical_primary_checkpoint']={'manifest':f'manifests/{N}.json','acceptance':'mistral-intake-acceptance-v1.json',
    'full_reports':2,'text_pages':22,'original_pages':15,'finite_groups':17,'selected_numeric_cells':217,
    'adopted_code_read':False,'formal_integration':False,'family_complete':False,'public_release':False}
replacements=[]
for family in ['Seed','Mistral/Ministral']:
    old=next(x for x in oldobj['families'] if x['family']==family)
    new=next(x for x in obj['families'] if x['family']==family)
    pos=text.index('"family": "'+family+'"');a=text.rfind('{',0,pos)
    decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==old
    block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a]
    lines=json.dumps(new,ensure_ascii=False,indent=2).splitlines()
    replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
    replacements.append((a,length,replacement,block))
newtext=text
for a,length,replacement,_ in sorted(replacements,reverse=True):
    newtext=newtext[:a]+replacement+newtext[a+length:]
assert json.loads(newtext)==obj
# Reversing only the two known new objects must recover all original bytes exactly.
restored=newtext
for family in ['Mistral/Ministral','Seed']:
    pos=restored.index('"family": "'+family+'"');a=restored.rfind('{',0,pos)
    _,length=json.JSONDecoder().raw_decode(restored[a:])
    oldblock=next(block for _,_,_,block in replacements if json.loads(block)['family']==family)
    restored=restored[:a]+oldblock+restored[a+length:]
assert restored==text
for old,new in zip(oldobj['families'],obj['families']):
    if old['family'] not in ['Seed','Mistral/Ministral']: assert old==new
(R/rel).write_bytes(newtext.encode())
maintenance.append({'file':rec(R/rel),'bytes_outside_Seed_and_Mistral_preserved':True})
save(D/'maintenance-check.json',{'passed':True,'files':maintenance})
assert set(git('diff','HEAD','--name-only').decode().splitlines())==set(start['before_files'])
excluded={'check-lock.json','seal-v1.log','seal-v1.status.json'}
locked=[p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]
locked += [R/rel for rel in start['before_files']]
locked += [R/f'research/reading/{N}.{ext}' for ext in ['md','jsonl']]
locked += [R/f'research/manifests/{N}.json',R/'research/mistral-intake-acceptance-v1.json']
save(D/'check-lock.json',{'parent_commit':BASE,'files':[rec(p) for p in locked],
    'note':'Source snapshots remain ignored; seal and subsequent staging receipts excluded.'})
print(json.dumps({'passed':True,'reports':2,'text_pages':22,'original_pages':15,'finite_groups':17,
    'source_and_derived_records':78,'locked_files':len(locked),'formal_content':409,'whole_goal_complete':False}))
