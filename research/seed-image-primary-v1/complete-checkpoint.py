"""Seal actual source-reading scope, preserving all prior production artifacts."""
from pathlib import Path
import ast,copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name;C=R/'.references'/N
BASE='7d8ad62315f84dcdd95e1394abdefc5913d01dc2'
def read(rel):return json.loads((R/rel).read_bytes())
def local(name):return read(f'research/{N}/{name}')
def save(rel,obj):
    with (R/rel).open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def record(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def check(rows):
    for row in rows:
        got=record(R/row['path']);assert got['sha256']==row['sha256'],row['path']
        if 'bytes' in row:assert got['bytes']==row['bytes'],row['path']
    return len(rows)
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==BASE
assert not git('diff','--name-only').strip() and not git('diff','--cached','--name-only').strip()
assert not git('ls-files','.references').strip()
for name in ['acquisition-v1','prepare-pdfs-v2','finite-checks-v1']:assert local(name+'.status.json')['exit_code']==0
assert local('prepare-pdfs-v1.status.json')['exit_code']==1
acq=local('acquisition.json');assert not acq['failures']
rows=acq['files']+local('acquisition-support.json')['files'];assert check(rows)==65
primary=[r for r in rows if r['kind'] in ['HTML','PDF']];derived=[r for r in rows if r['kind'].startswith('derived_')]
assert len(primary)==20 and len(derived)==45
index=local('pdf-index.json')['documents'];assert len(index)==5 and sum(r['pages'] for r in index)==70
for doc in index:
    check([doc['pdf']]);derived+=doc['extra_derived']
    for p in doc['page_records']:derived += [p['text'],p['image']]
assert check(derived)==195 and len({r['path'] for r in primary+derived})==215
assert {p.relative_to(R).as_posix() for p in C.rglob('*') if p.is_file()}=={r['path'] for r in primary+derived}
journal=[json.loads(line) for line in (D/'reading-progress.jsonl').read_text('utf-8').splitlines()]
batches=[]
for p in sorted(D.glob('reading-batch-*.json')):batches+=json.loads(p.read_bytes())
assert journal==batches and len(journal)==len({r['id'] for r in journal})==61
assert all(r['observation'].strip() for r in journal)
coverage=[]
for doc in index:
    name=doc['name'];records=[r for r in journal if r['source']==name]
    pages={p for r in records for p in r.get('pages',[])};viewed={p for r in records for p in r.get('original_pages_viewed',[])}
    assert pages==set(range(1,doc['pages']+1))
    status='full_disclosure_read' if 'summary' in name else 'full_report_read'
    assert any(r['status']==status and set(r['pages'])==pages for r in records)
    coverage.append({'source':name,'status':status,'pages':doc['pages'],'original_pages_viewed':sorted(viewed),'original_page_count':len(viewed)})
assert sum(r['original_page_count'] for r in coverage)==48
assert sum(r['pages'] for r in coverage if r['status']=='full_report_read')==63
web=[r for r in journal if r['status']=='official_page_text_read'];assert len(web)==10
assert len([r for r in web if r['source'] not in ['visual-index','transparency']])==8
assert len([r for r in journal if r['status']=='official_page_partial_read'])==1
for row in web:
    text=(C/f"pages/{row['source']}.txt").read_text('utf-8');assert row['lines']==[1,len(text.splitlines())],row['source']
    assert row['media_viewed'] is False
result=local('finite-checks-v1.json');assert result['status']=='passed' and result['groups']==10 and result['published_numeric_cells_checked']==105
assert result['fixture_sha256']==record(D/'numeric-fixtures.json')['sha256']
assert result['model_calls']==result['training_runs']==result['GPU_runs']==result['upstream_code_executed']==0
old_sources=0
for name in ['seed-prover-primary-v1','seed-prover-search-v1','seed-vision-primary-v1','seed-vision-code-v1']:
    m=read(f'research/manifests/{name}.json');old_sources+=check(m['primary_sources']+m['derived_files'])
assert old_sources==636
assert check(read('research/seed-vision-formal-v1/formal-lock-v2.json')['files'])==26
assert check(read('research/seed-prover-formal-v1/lab-preservation.json'))==105
lab113=read('research/seed-vision-formal-v1/lab113-preservation.json')
assert check([r for r in lab113 if r['path']!='labs/113-unified-multimodal/README.md'])==252
assert not git('diff','HEAD','--name-only','--','docs','labs').strip()
assert len(list((R/'docs/zh-cn').rglob('*.md')))==396
summary={'date':'2026-10-27','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':BASE,
 'previous_goal_turn':'progress','goal_status':'active','status':'four_core_reports_and_disclosure_read_finite_checks_passed_formal_pending',
 'full_report_credit':4,'report_pages':63,'full_data_disclosure_credit':1,'disclosure_pages':7,'total_PDF_pages_read':70,
 'PDF_coverage':coverage,'original_pages_actually_viewed':48,'report_figures_reviewed':50,'report_tables_reviewed':2,
 'official_substantive_pages_text_read':8,'official_index_pages_text_read':2,'shell_page_partial_read':1,
 'web_images_or_videos_viewed':0,'web_media_reading_claimed':False,'journal_observations':61,'new_Datawhale_credit':0,
 'primary_sources':20,'derived_files':195,'all_source_records':215,'primary_source_bytes':sum(r['bytes'] for r in primary),
 'finite_groups':10,'published_numeric_cells_checked':105,'model_calls':0,'training_runs':0,'GPU_runs':0,'upstream_code_execution':0,
 'weight_downloads':0,'dependency_installs':0,'paid_cloud_usage':0,'new_agents':0,'new_audio_listening':0,
 'formal_content':389,'navigation':7,'new_formal_pages':0,'docs_labs_changed':False,
 'old_source_records_rehashed':636,'old_formal_files_rehashed':26,'old_Lab63_64_files_rehashed':105,'old_Lab113_files_rehashed':252,
 'Lab113_README_and_new_companion_protected_by_current_formal_lock':True,
 'site_rebuild':False,'new_browser_or_preview':False,'source_snapshots_committed':False,
 'open_runtime_warning_from_prior_batch':True,'whole_book_performance_gate_complete':False,'family_complete':False,
 'public_release':False,'whole_goal_complete':False,
 'next':'Read adopted Seedream2 history, RewardDance and Hyper-BAGEL mechanisms; then author original family/report content and close incremental experiment contracts using Lab151/113.',
 'limits':['No independent API/model quality replication.',
 'Public showcase media not separately inspected; paper microtext not exhaustively OCR-audited.',
 'Seedream5 disclosure is not a technical architecture report.',
 'No claim of worldwide absence of a newer report or implementation based on bounded discovery.',
 'B/C/D incremental experiment concepts still need complete executable contracts.']}
save(f'research/{N}/reading-summary.json',summary)
save(f'research/manifests/{N}.json',{'date':'2026-10-27','parent_commit':BASE,'primary_sources':primary,'derived_files':derived,
 'reading':summary,'journal':f'research/reading/{N}.jsonl','source_snapshots_committed':False})
with (R/f'research/reading/{N}.jsonl').open('xb') as f:f.write((D/'reading-progress.jsonl').read_bytes())
save(f'research/{N}/check-lock.json',{'script':record(D/'check-finite-mechanisms.py'),'fixture':record(D/'numeric-fixtures.json'),
 'result':record(D/'finite-checks-v1.json'),'log':record(D/'finite-checks-v1.log'),'status':record(D/'finite-checks-v1.status.json')})
save(f'research/{N}/preservation-check.json',{'passed':True,'baseline':BASE,'docs_labs_unchanged':True,
 'old_source_records':636,'old_formal_files':26,'old_Lab63_64_files':105,'old_Lab113_exact_files':252,
 'Lab113_README_and_new_companion_current_lock_valid':True,'formal_content':389,'navigation':7,'source_snapshots_not_tracked':True})
save('research/seed-image-primary-acceptance-v1.json',{'status':summary['status'],'summary':summary,
 'reading':f'reading/{N}.md','checks':f'{N}/finite-checks-v1.json','gaps':f'{N}/source-gaps.md',
 'next':f'{N}/adoption-next.md','formal_integration':False,'family_complete':False,'public_release':False,'whole_goal_complete':False})
paragraphs=[
 '**最新续作定位（Seed图像四核心报告）**：2026-10-27，Goal active，父7d8ad623。SeedEdit2024v1/Seedream3v3/SeedEdit3v2/Seedream4v3（含4.5节）4篇63页全文已读；5.0 Pro数据披露另7页，实际看48原页。8官方正文页仅文字、2索引与1旧tech壳范围另记；61观察、0新增Datawhale信用。正式389正文+7导航不变。详reading/seed-image-primary-v1.md与seed-image-primary-acceptance-v1.json。',
 '**实际检查**：10组原创标准库有限核查，105公开数值单元与分母/挑优、文字距离、mask梯度、flow/奖励符号、方程等反例通过。新215源/派生摘要；旧636源、26正式文件、105旧数学Lab及252旧Lab113文件保持，README/新附件由当前锁保护。原始资料不提交，0模型/训练/上游代码/GPU/权重/安装/云费/新代理/试听/预览。',
 '**直接下一与边界**：按seed-image-primary-v1/adoption-next.md补Seedream2历史、RewardDance及Hyper-BAGEL采用机制，再接专题/带读与Lab151/113增量合同。四报告和数据披露不可重复计信用；5.0架构/配方未知，网页展示媒体未看。1.8/1.4秒等原文差异保留，B/C/D候选尚未闭合完整执行方案；上批hydration与大chunk门仍在。其余Seed/家族17方向/Datawhale及公开终验继续，私有备份，未complete。']
maintenance=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    b=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==b;at=b.index(b'\n')+1
    (R/rel).write_bytes(b[:at]+('\n'+'\n\n'.join('> '+p for p in paragraphs)+'\n\n').encode()+b[at:])
    new=(R/rel).read_bytes();assert new[:at]==b[:at] and new.endswith(b[at:]);maintenance.append({'file':record(R/rel),'all_old_bytes_preserved':True})
rel='research/implementation-log.md';b=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==b
(R/rel).write_bytes(b+('\n\n## 2026-10-27：Seed图像四核心报告、数据披露与有限核查\n\n'+'\n'.join('- '+p for p in paragraphs)+'\n').encode())
assert (R/rel).read_bytes().startswith(b);maintenance.append({'file':record(R/rel),'all_old_bytes_preserved':True})
rel='research/model-source-inbox.json';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
text=raw.decode('utf-8');obj=json.loads(text);seed=next(x for x in obj['families'] if x['family']=='Seed');before=copy.deepcopy(seed)
seed['state']='prior_formal_groups_checked_image_generation_editing_four_reports_read_adopted_support_and_formal_pending'
seed['next']='按seed-image-primary-v1/adoption-next.md接Seedream2/RewardDance/Hyper-BAGEL采用机制，再做图像专题/带读与Lab151/113增量；四核心报告63页和5Pro披露7页已读不重计。其余Seed/家族17方向/Datawhale与全书终验继续。'
entry=next(x for x in seed['entries'] if x['name']=='Seedream与SeedEdit图像生成/编辑')
entry['state']='four_core_reports_and_5Pro_data_disclosure_read_10_finite_groups_checked_formal_pending'
entry['next']=seed['next'];seed['reading_records'] += [f'reading/{N}.md',f'reading/{N}.jsonl']
seed['seed_image_primary_checkpoint']={'reading':f'reading/{N}.md','manifest':f'manifests/{N}.json',
 'acceptance':'seed-image-primary-acceptance-v1.json','full_reports':4,'report_pages':63,'data_disclosure_pages':7,
 'original_pages_viewed':48,'official_substantive_text_pages':8,'journal_observations':61,'finite_groups':10,
 'new_Datawhale_credit':0,'formal_integration':False,'family_complete':False,'public_release':False}
pos=text.index('"family": "Seed"');start=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[start:]);assert decoded==before
block=text[start:start+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,start)+1:start];assert not prefix.strip()
lines=json.dumps(seed,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:])
newtext=text[:start]+replacement+text[start+length:];(R/rel).write_bytes(newtext.encode());assert json.loads(newtext)==obj
assert newtext[:start]==text[:start] and newtext[start+len(replacement):]==text[start+length:]
restored=copy.deepcopy(seed)
for k in ['state','next','reading_records']:restored[k]=before[k]
del restored['seed_image_primary_checkpoint']
old_entry=next(x for x in before['entries'] if x['name']==entry['name']);new_entry=next(x for x in restored['entries'] if x['name']==entry['name'])
for k in ['state','next']:new_entry[k]=old_entry[k]
assert restored==before
maintenance.append({'file':record(R/rel),'bytes_outside_Seed_preserved':True,'other_Seed_entries_and_old_checkpoints_preserved':True})
save(f'research/{N}/maintenance-check.json',{'passed':True,'files':maintenance})
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
print(json.dumps({'status':summary['status'],'reports':4,'PDF_pages':70,'original_pages':48,'observations':61,
 'new_source_records':215,'old_source_records':636,'finite_groups':10,'formal_content':389,'public_release':False}))
