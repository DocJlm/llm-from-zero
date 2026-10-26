"""Seal completed reading and finite checks, with exact preservation of earlier work."""
from pathlib import Path
import ast, copy, datetime, hashlib, json, subprocess
R=Path(__file__).resolve().parents[2]; D=Path(__file__).resolve().parent; N=D.name
BASE='2d4b7e505627e2b7c78f6a6c8e69277c5ec871fd'

def read(rel): return json.loads((R/rel).read_bytes())
def local(name): return read(f'research/{N}/{name}')
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2); f.write('\n')
def record(path):
    raw=path.read_bytes()
    return {'path':path.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def check(rows):
    for row in rows:
        got=record(R/row['path'])
        assert got['sha256']==row['sha256'],row['path']
        if 'bytes' in row: assert got['bytes']==row['bytes'],row['path']
    return len(rows)
def git(*args): return subprocess.check_output(['git',*args],cwd=R)

assert git('rev-parse','HEAD').decode().strip()==BASE
assert not git('diff','HEAD','--name-only').strip()
assert not git('ls-files','.references').strip()
assert local('prepare-v1.status.json')['exit_code']==1
for name in ['prepare-v2','finite-checks-v1','finite-checks-v2']:
    assert local(name+'.status.json')['exit_code']==0
index=local('pdf-index.json')['documents']
assert [(x['name'],x['pages']) for x in index]==[('seedream2-v1',33),('rewarddance-v1',19),('hyper-bagel-v1',15)]
primary=[];derived=[]
for doc in index:
    primary+=doc['primary_sources'];derived+=doc['extra_derived']
    for row in doc['page_records']: derived += [row['text'],row['image']]
for row in local('project-acquisition.json')['files']:
    (primary if row['kind']=='HTML' else derived).append(row)
assert check(primary)==7 and check(derived)==146
cache=R/'.references'/N
assert {r['path'] for r in primary+derived}=={p.relative_to(R).as_posix() for p in cache.rglob('*') if p.is_file()}
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
batches=[]
for path in sorted(D.glob('reading-batch-*.json')): batches+=json.loads(path.read_bytes())
assert journal==batches and len(journal)==len({x['id'] for x in journal})==44
coverage=[]
for doc in index:
    rows=[x for x in journal if x['source']==doc['name']]
    pages={p for x in rows for p in x['pages']}
    viewed={p for x in rows for p in x.get('original_pages_viewed',[])}
    assert pages==set(range(1,doc['pages']+1))
    assert any(x['status']=='full_report_read' and set(x['pages'])==pages for x in rows)
    assert set(doc.get('affected_pages',[]))<=viewed
    coverage.append({'source':doc['name'],'version':doc['version'],'pages':doc['pages'],
                     'original_pages_viewed':sorted(viewed),'decode_error_pages':doc.get('affected_pages',[])})
assert sum(x['pages'] for x in coverage)==67
assert sum(len(x['original_pages_viewed']) for x in coverage)==44
assert len((cache/'pages/hyper-bagel-project.txt').read_text('utf-8').splitlines())==44
result=local('finite-checks-v2.json')
assert result['status']=='passed' and result['groups']==10 and result['published_numeric_cells_checked']==94
assert result['fixture_sha256']==record(D/'numeric-fixtures.json')['sha256']
assert result['model_calls']==result['training_runs']==result['GPU_runs']==result['upstream_code_executed']==0

old_sources=0
for name in ['seed-prover-primary-v1','seed-prover-search-v1','seed-vision-primary-v1',
             'seed-vision-code-v1','seed-image-primary-v1']:
    manifest=read(f'research/manifests/{name}.json')
    old_sources+=check(manifest['primary_sources']+manifest['derived_files'])
assert old_sources==851
assert check(read('research/seed-vision-formal-v1/formal-lock-v2.json')['files'])==26
assert check(read('research/seed-prover-formal-v1/lab-preservation.json'))==105
old_lab113=read('research/seed-vision-formal-v1/lab113-preservation.json')
assert check([x for x in old_lab113 if x['path']!='labs/113-unified-multimodal/README.md'])==252
assert check(list(read('research/seed-image-primary-v1/check-lock.json').values()))==5
assert len(list((R/'docs/zh-cn').rglob('*.md')))==396
for path in D.glob('*.py'): ast.parse(path.read_text('utf-8'),filename=str(path))

summary={'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active',
 'status':'three_support_reports_read_finite_checks_passed_ready_for_formal_authoring',
 'full_report_credit':3,'report_pages':67,'coverage':coverage,'original_pages_actually_viewed':44,
 'figures_read':43,'tables_read':14,'official_project_text_pages':1,'web_media_viewed':False,
 'journal_observations':44,'new_Datawhale_credit':0,'source_records':153,
 'primary_sources':7,'derived_files':146,'primary_source_bytes':sum(x['bytes'] for x in primary),
 'finite_groups':10,'published_numeric_cells_checked':94,'final_finite_result':'finite-checks-v2.json',
 'v1_passed_but_v2_added_explicit_all_fixture_coverage':True,
 'model_calls':0,'training_runs':0,'GPU_runs':0,'upstream_code_execution':0,
 'dependency_installs':0,'weight_downloads':0,'paid_cloud_usage':0,'new_agents':0,'new_audio_listening':0,
 'old_source_records_rehashed':851,'old_formal_files_rehashed':26,'old_Lab63_64_files_rehashed':105,
 'old_Lab113_exact_files_rehashed':252,'old_finite_evidence_files_rehashed':5,
 'docs_labs_changed':False,'formal_content':389,'navigation':7,'new_formal_pages':0,
 'site_rebuild':False,'new_preview':False,'source_snapshots_committed':False,
 'prior_hydration_warning_open':True,'whole_book_performance_gate_complete':False,
 'formal_integration':False,'family_complete':False,'public_release':False,'whole_goal_complete':False,
 'next':'Author five Seed image family/report pages, two original interactions and standalone finite companion; close adopted Lab151/113 incremental contracts, then local site acceptance.',
 'limits':['No quality replication or measured model speedup.',
 'Original figures inspected; not every gallery microtext or cultural detail exhaustively verified.',
 'Video evidence consists only of static paper frames.',
 'Project page code-template link is not inference code; no universal claim of code absence.',
 'Unknown loss mappings and training details remain unknown; B/C/D contracts still need implementation.']}
save(f'research/{N}/reading-summary.json',summary)
save(f'research/manifests/{N}.json',{'date':'2026-10-27','parent_commit':BASE,
 'primary_sources':primary,'derived_files':derived,'reading':summary,
 'journal':f'research/reading/{N}.jsonl','source_snapshots_committed':False})
with (R/f'research/reading/{N}.jsonl').open('xb') as f: f.write((D/'reading-progress.jsonl').read_bytes())
save(f'research/{N}/check-lock.json',{'files':[record(D/name) for name in [
 'check-mechanisms-v1.py','check-mechanisms.py','numeric-fixtures.json',
 'finite-checks-v1.json','finite-checks-v1.log','finite-checks-v1.status.json',
 'finite-checks-v2.json','finite-checks-v2.log','finite-checks-v2.status.json']]})
save(f'research/{N}/preservation-check.json',{'passed':True,'parent_commit':BASE,
 'old_sources':851,'old_formal_files':26,'Lab63_64_files':105,'Lab113_exact_files':252,
 'Lab113_README_and_companion_in_formal_lock':True,'old_finite_evidence_files':5,
 'docs_labs_unchanged':True,'formal_content':389,'navigation':7})
save('research/seed-image-support-acceptance-v1.json',{'summary':summary,
 'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json',
 'checks':f'{N}/finite-checks-v2.json','next':f'{N}/adoption-next.md',
 'formal_integration':False,'family_complete':False,'public_release':False,'whole_goal_complete':False})

paragraphs=[
 '**最新续作定位（Seed图像支撑报告）**：2026-10-27，Goal active，父2d4b7e50。Seedream2 v1/RewardDance v1/Hyper-BAGEL v1三报告67页全文、43图14表已读，实际看44原页；另项目页44行仅文字。新增44条具体观察、0 Datawhale信用。与上批合计7报告130页，5Pro披露另7页。详reading/seed-image-support-v1.md与seed-image-support-acceptance-v1.json。',
 '**实际核查与保全**：10组原创标准库检查最终finite-checks-v2通过，94公开数值转录与范围/差值、概率归一、冻结裁判梯度、GSB、方差、KL+CE、元查询、ODE及缓存边界反例；0模型/训练/上游代码/GPU/云费/新代理/试听/预览。新153来源/派生摘要，旧851源/26正式/105旧数学Lab/252旧Lab113/5旧核查证据保持；README由当前正式锁保护。PDF非法UTF8原始字节保留，受影响原页已核。',
 '**直接下一步**：按seed-image-support-v1/adoption-next.md进入5正式页、2原创交互与独立CPU附件；本批已有采用证据，不再把全部参考文献扩成前置阅读。Lab151/113增量合同仍须闭合，模型未公开loss/shape保留未知。389正文+7导航不变；旧hydration/性能门、其余Seed分支/全部家族17方向/Datawhale及公开终验继续，私有备份，未complete。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    at=old.index(b'\n')+1
    (R/rel).write_bytes(old[:at]+('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()+old[at:])
    new=(R/rel).read_bytes();assert new[:at]==old[:at] and new.endswith(old[at:])
    maintenance.append({'file':record(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-27：Seed图像三支撑报告与机制核查\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(old);maintenance.append({'file':record(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode();obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');before=copy.deepcopy(seed)
seed['state']='image_generation_editing_seven_reports_read_finite_checked_formal_authoring_next'
seed['next']='按seed-image-support-v1/adoption-next.md直接制作Seed图像5正式页/2交互/独立CPU附件，闭合Lab151/113增量；7报告130页+5Pro披露7页已读不重计。其余Seed/家族17方向/Datawhale与全书终验继续。'
seed['last_checked']='2026-10-27'
entry=next(x for x in seed['entries'] if x['name']=='Seedream与SeedEdit图像生成/编辑')
entry['state']='seven_adopted_reports_and_data_disclosure_read_finite_checked_formal_authoring_next';entry['next']=seed['next']
seed['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
seed['seed_image_support_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json',
 'acceptance':'seed-image-support-acceptance-v1.json','full_reports':3,'report_pages':67,
 'original_pages_viewed':44,'journal_observations':44,'finite_groups':10,'final_result':f'{N}/finite-checks-v2.json',
 'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos)
decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==before
block=text[start:start+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,start)+1:start]
assert not prefix.strip();lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines()
replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);newtext=text[:start]+replacement+text[start+length:]
(R/rel).write_bytes(newtext.encode());assert json.loads(newtext)==obj
assert newtext[:start]==text[:start] and newtext[start+len(replacement):]==text[start+length:]
restored=copy.deepcopy(seed)
for key in ['state','next','last_checked','reading_records']:restored[key]=before[key]
del restored['seed_image_support_checkpoint']
old_entry=next(x for x in before['entries'] if x['name']==entry['name']);new_entry=next(x for x in restored['entries'] if x['name']==entry['name'])
for key in ['state','next']:new_entry[key]=old_entry[key]
assert restored==before
maintenance.append({'file':record(R/rel),'bytes_outside_Seed_preserved':True,'other_Seed_entries_and_old_checkpoints_preserved':True})
save(f'research/{N}/maintenance-check.json',{'passed':True,'files':maintenance})
print(json.dumps({'status':summary['status'],'reports':3,'pages':67,'original_pages':44,
 'observations':44,'sources':153,'old_sources':851,'finite_groups':10,'formal_content':389,'public_release':False}))
