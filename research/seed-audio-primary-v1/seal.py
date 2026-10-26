"""Freeze observed reading, source identities and finite checks; preserve prior project bytes."""
from pathlib import Path
import ast,copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='5100f28ae6e33f050f14f6bfcebf6523abc759b2'
def read(p):return json.loads(p.read_bytes())
def local(n):return read(D/n)
def save(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def rec(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def check(rows):
    for x in rows:
        now=rec(R/x['path']);assert now['bytes']==x['bytes'] and now['sha256']==x['sha256'],x['path']
    return len(rows)
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==BASE
assert not git('diff','HEAD','--name-only').strip()
assert not git('ls-files','.references').strip()
for n in ['discovery-v1','pages-v1','prepare-v1','charts-v1','finite-checks-v4']:
    assert local(n+'.status.json')['exit_code']==0
assert [local(n+'.status.json')['exit_code'] for n in ['finite-checks-v1','finite-checks-v2','finite-checks-v3']]==[1,1,1]
docs=local('pdf-index.json')['documents']
assert [(x['name'],x['version'],x['pages']) for x in docs]==[('seed-tts-v1','2406.02430v1',18),('seed-asr-v2','2407.04675v2',20),('clasi-v2','2407.21646v2',28),('liveinterpret2-v3','2507.17527v3',17)]
primary=[];derived=[]
for doc in docs:
    primary+=doc['primary_sources'];derived+=doc['extra_derived']
    for p in doc['page_records']:derived.extend([p['text'],p['image']])
for x in local('page-acquisition.json')['files']:
    (primary if x['kind']=='HTML' else derived).append(x)
primary+=local('report-discovery.json')['rows']+local('chart-acquisition.json')['files']
assert len(primary)==29 and len(derived)==201
assert check(primary)==29 and check(derived)==201
assert len({x['path'] for x in primary+derived})==230
assert {x['path'] for x in primary+derived}=={p.relative_to(R).as_posix() for p in (R/'.references'/N).rglob('*') if p.is_file()}
journal=[json.loads(s) for s in (D/'reading-progress.jsonl').read_text('utf8').splitlines()]
batches=[]
for p in sorted(D.glob('reading-batch-*.json')):batches+=read(p)
assert journal==batches and len(journal)==len({x['id'] for x in journal})==55
coverage=[]
for doc in docs:
    rows=[x for x in journal if x['source']==doc['name']]
    pages={p for x in rows for p in x['pages']};viewed=sorted({p for x in rows for p in x.get('original_pages_viewed',[])})
    assert pages==set(range(1,doc['pages']+1))
    coverage.append({'source':doc['name'],'version':doc['version'],'pages':doc['pages'],'reading_state':'full_report_read','original_pages_viewed':viewed,'raw_pdf_sha256':doc['primary_sources'][1]['sha256']})
assert sum(x['pages'] for x in coverage)==83 and sum(len(x['original_pages_viewed']) for x in coverage)==52
blogs={x['source']:x['lines'][1] for x in journal if 'lines' in x and x['source'].endswith('-blog')}
assert len(blogs)==4 and sum(blogs.values())==413
for name,n in blogs.items():assert len((R/'.references'/N/'pages'/(name+'.txt')).read_text('utf8').splitlines())==n
chart_views={n for x in journal for n in x.get('charts_viewed',[])}
assert chart_views=={Path(x['path']).name for x in local('chart-acquisition.json')['files']}
shells=[R/'.references'/N/'pages'/(s+'-product.txt') for s in ['seed-audio','seed-realtime','seeduplex','liveinterpret']]
assert len({rec(p)['sha256'] for p in shells})==1 and all(len(p.read_text('utf8').splitlines())==38 for p in shells)
assert all(not x.get('audio_listened',False) and not x.get('video_viewed',False) for x in journal)
finite=local('finite-checks-v4.json');assert finite['groups']==14 and finite['status']=='passed_with_preserved_source_issues'
assert finite['pdf_selected_numeric_cells']==171 and finite['chart_selected_numeric_cells']==71
assert finite['fixture_sha256']==rec(D/'numeric-anchors.json')['sha256']
old=read(R/'research/manifests/seed-video-primary-v1.json');old_count=check(old['primary_sources']+old['derived_files']);assert old_count==192
assert check(read(R/'research/seed-video-formal-v1/formal-lock.json')['files'])==38
assert len(list((R/'docs/zh-cn').rglob('*.md')))==405
for p in D.glob('*.py'):ast.parse(p.read_text('utf8'),filename=str(p))
next_step='按seed-audio-primary-v1/adoption-next.md制作语音家族/四报告/全双工/场景音频7正式页、3聚焦交互及独立CPU附件，闭合既有音频实验增量设计；之后Seed3D等必要分支。'
summary={'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active',
 'status':'four_reports_four_blogs_read_finite_checked_ready_for_formal_authoring','full_reports':4,'report_pages':83,'report_figures':27,'report_tables':40,'coverage':coverage,'original_pages_viewed':52,'official_blog_texts_read':4,'official_blog_text_lines':413,'original_static_charts_viewed':8,'directory_discovery_lines':52,'product_shells_only':4,'product_shell_line_count_each':38,'journal_records':55,'new_Datawhale_credit':0,
 'source_records':230,'primary_sources':29,'derived_files':201,'finite_groups':14,'pdf_selected_numeric_cells':171,'chart_selected_numeric_cells':71,'all_tables_transcribed':False,'final_check':'finite-checks-v4.json',
 'failures_preserved':['v1/v2: seven page locator mistakes; baseline label and android/iOS labels corrected without changing values','v3: strict half-rounding tolerance rejected 2.975 to 2.98; fixed explicit Decimal ROUND_HALF_UP'],
 'source_issues_preserved':True,'model_calls':0,'training_runs':0,'GPU_runs':0,'weight_downloads':0,'upstream_code_executed':0,'dependency_installs':0,'paid_cloud_usage':0,'new_agents':0,'audio_listened':False,'video_viewed':False,
 'previous_video_source_records_rehashed':old_count,'previous_formal_files_rehashed':38,'tracked_docs_and_labs_unchanged':True,'formal_content':398,'navigation':7,'new_formal_pages':0,'new_reader_lab':False,'new_site_build':False,'new_preview':False,
 'prior_hydration_warning_open':True,'whole_book_performance_gate_complete':False,'source_snapshots_committed':False,'formal_integration':False,'family_complete':False,'public_release':False,'whole_goal_complete':False,'next':next_step,
 'limits':['Original text/layout reading and static charts only; no dynamic media or sound quality validation.','Selected numeric occurrence is checked in extracted pages; row/column identity is based on actual original-page viewing, not complete OCR/table extraction.','Original discrete examples are not Seed source implementations or model evaluation.','2025 January realtime blog, linked media and product JS bodies are not read.','Undisclosed code, parameter counts, token rates, reward weights, latency hardware and precise boundary conventions remain unknown.','Formal writing, interaction integration, incremental designs and whole-book release remain pending.']}
save(D/'reading-summary.json',summary)
save(R/f'research/manifests/{N}.json',{'date':'2026-10-27','parent_commit':BASE,'primary_sources':primary,'derived_files':derived,'reading':summary,'journal':f'research/reading/{N}.jsonl','source_snapshots_committed':False})
with (R/f'research/reading/{N}.jsonl').open('xb') as f:f.write((D/'reading-progress.jsonl').read_bytes())
save(D/'preservation-check.json',{'passed':True,'parent_commit':BASE,'previous_video_sources_rehashed':192,'previous_formal_files_rehashed':38,'tracked_docs_labs_tests_unchanged':True,'formal_content':398,'navigation':7,'source_snapshots_untracked':True})
save(R/'research/seed-audio-primary-acceptance-v1.json',{'summary':summary,'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json','checks':[f'{N}/finite-checks-v4.json'],'next':f'{N}/adoption-next.md','formal_integration':False,'family_complete':False,'public_release':False,'whole_goal_complete':False})
paragraphs=[
 '**最新续作定位（Seed语音原文）**：2026-10-27，Goal active，父5100f28a。Seed-TTS v1、Seed-ASR v2、CLASI v2、LiveInterpret2 v3四报告83页（27图40表）全文及附录已读；4官方博客413行、8静态图，实际看52原页。55条阅读观察，Datawhale新增0。详reading/seed-audio-primary-v1.md与seed-audio-primary-acceptance-v1.json。',
 '**实际核查与保全**：14组有限核查最终v4通过，171个PDF选定数值、71个图表数值及公式/分母/奖励反例；7处页码与基线名修复、舍入边界失败日志保留。230来源/派生摘要；旧192视频来源与38正式文件保全。原文图表/百分比/SVIP边界疑点保持未知；产品JS壳不计通读。0模型/训练/GPU/云费/代理/试听/动态视频/新依赖/构建/预览。',
 '**直接下一步**：'+next_step+' 398正文+7导航不变，本批未改docs/labs。其余家族/17方向/Datawhale、旧hydration/性能门与公开终验继续；私有push不是首版验收，未complete。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;at=old.index(b'\n')+1
    (R/rel).write_bytes(old[:at]+('\n'+'\n\n'.join('> '+s for s in paragraphs)+'\n\n').encode()+old[at:])
    new=(R/rel).read_bytes();assert new[:at]==old[:at] and new.endswith(old[at:]);maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
(R/rel).write_bytes(old+('\n\n## 2026-10-27：Seed语音四报告、博客静态图与有限核查\n\n'+'\n'.join('- '+s for s in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(old);maintenance.append({'file':rec(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode();obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');before=copy.deepcopy(seed)
seed['state']='audio_four_reports_four_blogs_static_charts_read_finite_checked_formal_authoring_next';seed['last_checked']='2026-10-27';seed['next']=next_step
entry=next(x for x in seed['entries'] if x['name']=='实时语音、LiveInterpret、Seed Audio与SeedRealtime')
entry['state']='TTS_ASR_CLASI_LiveInterpret2_reports_and_2026_blogs_read_static_charts_checked_media_unreviewed';entry['next']=next_step
seed['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
seed['seed_audio_primary_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json','acceptance':'seed-audio-primary-acceptance-v1.json','reports':4,'report_pages':83,'blogs':4,'blog_lines':413,'original_pages_viewed':52,'static_charts_viewed':8,'finite_groups':14,'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==before
block=text[start:start+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
newtext=text[:start]+replacement+text[start+length:];(R/rel).write_bytes(newtext.encode())
assert json.loads(newtext)==obj and newtext[:start]==text[:start] and newtext[start+len(replacement):]==text[start+length:]
restored=copy.deepcopy(seed)
for key in ['state','last_checked','next','reading_records']:restored[key]=before[key]
del restored['seed_audio_primary_checkpoint']
old_entry=next(x for x in before['entries'] if x['name']==entry['name']);new_entry=next(x for x in restored['entries'] if x['name']==entry['name'])
for key in ['state','next']:new_entry[key]=old_entry[key]
assert restored==before
maintenance.append({'file':rec(R/rel),'bytes_outside_Seed_preserved':True,'other_entries_and_previous_checkpoints_preserved':True})
save(D/'maintenance-check.json',{'passed':True,'files':maintenance})
locked=[p for p in D.glob('*') if p.is_file() and p.suffix in ['.py','.json','.jsonl','.md']]
locked += [R/f'research/reading/{N}.md',R/f'research/reading/{N}.jsonl',R/f'research/manifests/{N}.json',R/'research/seed-audio-primary-acceptance-v1.json']
save(D/'check-lock.json',{'files':[rec(p) for p in locked]})
print(json.dumps({'status':summary['status'],'reports':4,'pages':83,'blogs':4,'charts':8,'journal_records':55,'sources':230,'finite_groups':14,'whole_goal_complete':False}))
