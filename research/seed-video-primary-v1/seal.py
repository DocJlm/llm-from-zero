"""Seal actual Seedance reading and finite checks, preserving all prior book work."""
from pathlib import Path
import ast,copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='e7c09e5ab952fc151e576fbaa81792a483067097'
def read(p):return json.loads(p.read_bytes())
def local(n):return read(D/n)
def save(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p,kind=None):
    b=p.read_bytes();out={'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
    if kind:out['kind']=kind
    return out
def check(rows):
    for row in rows:
        now=record(R/row['path']);assert now['bytes']==row['bytes'] and now['sha256']==row['sha256'],row['path']
    return len(rows)
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==BASE
assert not git('diff','HEAD','--name-only').strip()
assert not git('ls-files','.references').strip()
for n in ['prepare-v1','pages-v1','tables-v3','finite-checks-v1','disclosures-v1','disclosure-checks-v1']:
    assert local(n+'.status.json')['exit_code']==0
reports=local('pdf-index.json')['documents'];disclosures=local('disclosure-index.json')['documents']
assert [(x['name'],x['version'],x['pages']) for x in reports]==[('seedance1-v2','2506.09113v2',26),('seedance15-v3','2512.13507v3',11),('seedance2-v1','2604.14148v1',26)]
assert [x['pages'] for x in disclosures]==[6,6]
primary=[];derived=[]
for doc in reports+disclosures:
    primary+=doc['primary_sources'];derived+=doc['extra_derived']
    for row in doc['page_records']:derived += [row['text'],row['image']]
for row in local('page-acquisition.json')['files']+local('disclosure-index.json')['index']:
    (primary if row['kind'] in ['HTML','PDF'] else derived).append(row)
for name in ['all-table-mode.txt','table-mode-page7.txt']:
    derived.append(record(R/'.references'/N/'text/seedance2-v1'/name,'derived_table_text'))
assert len(primary)==14 and len(derived)==178
assert check(primary)==14 and check(derived)==178
assert len({x['path'] for x in primary+derived})==192
assert {x['path'] for x in primary+derived}=={p.relative_to(R).as_posix() for p in (R/'.references'/N).rglob('*') if p.is_file()}
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text('utf8').splitlines()]
batches=[]
for p in sorted(D.glob('reading-batch-*.json')):batches+=read(p)
assert journal==batches and len(journal)==len({r['id'] for r in journal})==46
coverage=[]
for doc in reports+disclosures:
    rows=[r for r in journal if r['source']==doc['name']]
    pages={p for r in rows for p in r['pages']};viewed=sorted({p for r in rows for p in r.get('original_pages_viewed',[])})
    status='full_report_read' if doc in reports else 'full_disclosure_read'
    assert pages==set(range(1,doc['pages']+1)) and any(r['status']==status and set(r['pages'])==pages for r in rows)
    coverage.append({'source':doc['name'],'pages':doc['pages'],'original_pages_viewed':viewed,'reading_state':status})
assert sum(len(r['original_pages_viewed']) for r in coverage)==54
webs=[r for r in journal if 'lines' in r];assert len(webs)==6 and sum(r['lines'][1] for r in webs)==363
for r in webs:assert len((R/'.references'/N/'pages'/(r['source']+'.txt')).read_text('utf8').splitlines())==r['lines'][1]
finite=local('finite-checks-v1.json');assert finite['status']=='passed_with_preserved_source_issues' and finite['groups']==10 and finite['tables_numeric_cells_checked']==2008
assert finite['independent_manual_numeric_anchors']==163 and finite['support_cells']==80
assert finite['tables_fixture_sha256']==record(D/'tables-extracted-v3.json')['sha256']
assert finite['anchor_fixture_sha256']==record(D/'numeric-anchors.json')['sha256']
assert not finite['results']['thresholds_and_mean']['conditional_integer_rating_mean_exceptions']
dc=local('disclosure-checks-v1.json');assert dc['groups']==1 and dc['numeric_bounds_checked']==10
old_sources=0
for name in ['seed-prover-primary-v1','seed-prover-search-v1','seed-vision-primary-v1','seed-vision-code-v1','seed-image-primary-v1','seed-image-support-v1']:
    m=read(R/f'research/manifests/{name}.json');old_sources+=check(m['primary_sources']+m['derived_files'])
assert old_sources==1004
assert check(read(R/'research/seed-image-formal-v1/formal-lock.json')['files'])==38
assert len(list((R/'docs/zh-cn').rglob('*.md')))==401
for p in D.glob('*.py'):ast.parse(p.read_text('utf8'),filename=str(p))
summary={'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active',
 'status':'three_reports_two_data_summaries_read_finite_checked_ready_for_formal_authoring','full_reports':3,'report_pages':63,'training_data_disclosures':2,'data_disclosure_pages':12,
 'coverage':coverage,'original_report_pages_viewed':42,'original_disclosure_pages_viewed':12,'original_pages_viewed_total':54,'report_figures_read':26,'report_tables_read':28,'additional_unnumbered_static_gallery':1,
 'official_web_texts_read':6,'official_web_text_lines':363,'journal_records':46,'new_Datawhale_credit':0,
 'source_records':192,'primary_sources':14,'derived_files':178,'finite_groups':11,'table_numeric_cells_checked':2008,'manual_numeric_anchors':163,'support_cells_checked':80,'data_summary_numeric_bounds':10,
 'final_table_extraction':'tables-extracted-v3.json','source_scale_anomaly_0_56_preserved':True,'source_scope_and_denominator_questions_preserved':True,
 'model_calls':0,'training_runs':0,'GPU_runs':0,'weight_downloads':0,'upstream_code_executed':0,'dependency_installs':0,'paid_cloud_usage':0,'new_agents':0,'video_viewed':False,'audio_listened':False,
 'old_source_records_rehashed':old_sources,'previous_formal_files_rehashed':38,'tracked_docs_and_labs_unchanged':True,'formal_content':394,'navigation':7,'new_formal_pages':0,'new_reader_lab':False,'new_site_build':False,'new_preview':False,
 'prior_hydration_warning_open':True,'whole_book_performance_gate_complete':False,'source_snapshots_committed':False,'formal_integration':False,'family_complete':False,'public_release':False,'whole_goal_complete':False,
 'next':'按adoption-next.md制作4正式页、3聚焦交互和独立CPU附件，闭合Lab152/153完整增量设计，再做本地网站验收；不重复本批原文信用。',
 'limits':['No dynamic video viewing, audio listening, quality replication or model timing.',
 'Two thousand eight numeric cells are extracted facts with structural/range checks; 163 independently entered numeric anchors, not all cells retyped.',
 'Conditional integer-rating and common-population bounds are explicitly assumptions.',
 'Source scale anomaly and 20-visible/22-prose task distinction remain unresolved.',
 'Data summaries disclose ranges and provider statements, not independent data audits or architecture details.',
 'Reader pages, incremental experiment design and full-book release remain pending.']}
save(D/'reading-summary.json',summary)
save(R/f'research/manifests/{N}.json',{'date':'2026-10-27','parent_commit':BASE,'primary_sources':primary,'derived_files':derived,'reading':summary,'journal':f'research/reading/{N}.jsonl','source_snapshots_committed':False})
with (R/f'research/reading/{N}.jsonl').open('xb') as f:f.write((D/'reading-progress.jsonl').read_bytes())
save(D/'preservation-check.json',{'passed':True,'parent_commit':BASE,'old_sources_rehashed':1004,'previous_formal_files_rehashed':38,'tracked_docs_and_labs_unchanged':True,'formal_content':394,'navigation':7,'source_snapshots_untracked':True})
save(R/'research/seed-video-primary-acceptance-v1.json',{'summary':summary,'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json','checks':[f'{N}/finite-checks-v1.json',f'{N}/disclosure-checks-v1.json'],'next':f'{N}/adoption-next.md','formal_integration':False,'family_complete':False,'public_release':False,'whole_goal_complete':False})
paragraphs=[
 '**最新续作定位（Seedance原文与评价核查）**：2026-10-27，Goal active，父e7c09e5a。1.0 v2/1.5Pro v3/2.0 v1三报告63页、26图28表及附录全部已读；另2.0/2.5数据摘要各6页、六官方网页文字363行。实际看54原页，46条范围与观察，Datawhale新增0。详reading/seed-video-primary-v1.md与seed-video-primary-acceptance-v1.json。',
 '**实际核查与边界**：11组有限核查通过：2008原表数值、163独立手工校验值、80支持标记与10数据区间边界；VAE首帧、时空/条件mask、时间身份错配、门槛联合界与分阶段耗时反例。最终表格tables-extracted-v3；原文0.56量表异常、20可见行/22项口径等保持未解，不擅自修正。192来源/派生摘要；旧1004源与38正式文件保全。0模型/训练/GPU/云费/代理/试听/动态观看/新依赖/预览。',
 '**直接下一步**：按seed-video-primary-v1/adoption-next.md制作Seed视频4正式页、3聚焦交互及独立CPU附件，闭合Lab152/153完整增量设计；已读不重计。394正文+7导航不变，本批未改docs/labs。其余Seed/家族17方向/Datawhale、旧hydration/性能门与公开终验继续；持续私有备份，未complete。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1
    (R/rel).write_bytes(old[:at]+('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()+old[at:])
    new=(R/rel).read_bytes();assert new[:at]==old[:at] and new.endswith(old[at:]);maintenance.append({'file':record(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-27：Seedance三报告、数据摘要及评价核查\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(old);maintenance.append({'file':record(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode();obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');before=copy.deepcopy(seed)
seed['state']='video_three_reports_and_two_data_disclosures_read_finite_checked_formal_authoring_next';seed['last_checked']='2026-10-27';seed['next']=summary['next']
entry=next(x for x in seed['entries'] if x['name']=='Seedance视频与音画生成')
entry['state']='1_0v2_1_5prov3_2_0v1_reports_and_2_0_2_5_data_summaries_read_finite_checked_media_unreviewed'
entry['next']=summary['next']
seed['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
seed['seed_video_primary_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json','acceptance':'seed-video-primary-acceptance-v1.json','reports':3,'report_pages':63,'data_disclosures':2,'data_pages':12,'original_pages_viewed':54,'finite_groups':11,'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==before
block=text[start:start+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);newtext=text[:start]+replacement+text[start+length:]
(R/rel).write_bytes(newtext.encode());assert json.loads(newtext)==obj and newtext[:start]==text[:start] and newtext[start+len(replacement):]==text[start+length:]
restored=copy.deepcopy(seed)
for key in ['state','last_checked','next','reading_records']:restored[key]=before[key]
del restored['seed_video_primary_checkpoint']
old_entry=next(x for x in before['entries'] if x['name']==entry['name']);new_entry=next(x for x in restored['entries'] if x['name']==entry['name'])
for key in ['state','next']:new_entry[key]=old_entry[key]
assert restored==before
maintenance.append({'file':record(R/rel),'bytes_outside_Seed_preserved':True,'other_entries_and_previous_checkpoints_preserved':True})
save(D/'maintenance-check.json',{'passed':True,'files':maintenance})
locked=[D/n for n in ['extract-tables.py','extract-tables-v1.py','extract-tables-v2.py','tables-extracted-v1.json','tables-extracted-v2.json','tables-extracted-v3.json','numeric-anchors.json','check-evidence.py','finite-checks-v1.json','check-disclosures.py','disclosure-checks-v1.json','reading-progress.jsonl','reading-summary.json']]
save(D/'check-lock.json',{'files':[record(p) for p in locked]})
print(json.dumps({'status':summary['status'],'reports':3,'report_pages':63,'data_summary_pages':12,'original_pages_viewed':54,'observations':46,'sources':192,'old_sources':1004,'finite_groups':11,'public_release':False}))
