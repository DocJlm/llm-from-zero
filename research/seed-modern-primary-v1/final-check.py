from pathlib import Path
import collections,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent='22fb6b6a060b2b261b04953365f198c5e23ff096'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==parent
maint=read(D/'maintenance-update.json')['files']
assert set(git('diff','--name-only').decode().splitlines())=={x['path'] for x in maint}
for f in maint:
    assert sha(R/f['path'])==f['after_sha256']
    assert sha(D/'before'/f['path'])==f['before_sha256']
    assert git('show',parent+':'+f['path'])==(D/'before'/f['path']).read_bytes()
manifest=read(R/'research/manifests/seed-modern-primary-v1.json')
assert len(manifest['sources'])==45 and len(manifest['page_text_raw_and_renders'])==97
for f in manifest['sources']+manifest['page_text_raw_and_renders']:
    assert sha(R/f['path'])==f['sha256'] and (R/f['path']).stat().st_size==f['bytes'],f['path']
for key,expected in [('new_full_model_card_credit',1),('new_full_technical_article_work_credit',1),('new_launch_article_body_credit',1),('new_full_research_paper_credit',0),('new_Datawhale_credit',0)]:
    assert sum(x[key] for x in manifest['sources'])==expected
sources={x['path']:x for x in manifest['sources']}
rows=[json.loads(x) for x in (R/'research/reading/seed-modern-primary-v1.jsonl').read_text(encoding='utf8').splitlines()]
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text(encoding='utf8').splitlines()]
assert len(rows)==len(journal)==63
for n,(row,old) in enumerate(zip(rows,journal),1):
    assert row['journal_sequence']==n and all(row[k]==v for k,v in old.items())
    assert row['observation'] and row['source_sha256']==sources[row['source_path']]['sha256']
    for k in ['derived_text','rendered_page']:
        if k in row:assert sha(R/row[k]['path'])==row[k]['sha256']
assert len({x['page'] for x in rows if x['source']=='seed1.8-card'})==48
visual=read(D/'visual-progress.json');assert len(visual['seed1.8_pdf_pages_actually_viewed'])==23
duplicates=read(D/'duplicate-map.json');assert len(duplicates['byte_identical_images'])==3
for f in duplicates['byte_identical_images']:assert sha(R/f['duplicate'])==sha(R/f['canonical'])==f['sha256']
assert len(read(D/'discrepancies.json')['items'])==19
assert [x['status'] for x in manifest['sources'] if x['path'].endswith(('seed2.0-card.pdf','seed2.1-card.pdf'))]==['cached_unread','cached_unread']
assert not any(p.suffix in ['.safetensors','.pt','.pth','.bin'] for p in (R/'.references/seed-modern-primary-v1').rglob('*'))
summary=read(D/'checks-v2/summary.json');checks=read(D/'checks-v2/checks.json')
assert summary['passed'] and summary['grouped_checks']==len(checks)==20 and all(x['passed'] for x in checks)
assert summary['states']==84672 and summary['world_evaluations_for_support']==392000 and summary['fixture_episodes']==4455
assert summary['neural_calls']==summary['backward_calls']==summary['optimizer_updates']==0
for f in read(D/'checks-v2/source-lock.json'):assert sha(D/f['path'])==f['sha256']
old_lock=read(D/'checks-v1/source-lock.json')
assert sha(D/'script-versions/check-proof-v1.py')==next(x['sha256'] for x in old_lock if x['path']=='check-proof.py')
v1=read(D/'checks-v1/fixture-episodes.json');v2=read(D/'checks-v2/fixture-episodes.json')
assert v1==v2 and len(v2)==4455
assert 'Claude4Opus' not in (D/'checks-v2/checks.json').read_text(encoding='utf8')
assert 'Claude-Sonnet-4' in (D/'checks-v2/checks.json').read_text(encoding='utf8')
writing=read(D/'writing-check-v1.json')
assert writing['passed'] and writing['strict_formulas']==10 and writing['local_links']==7 and writing['cached_primary_external_anchors']==1
for f in writing['records']:assert sha(R/f['path'])==f['sha256']
for label in ['acquire-v3','render-v1','extra-v1','proof-v1','proof-v2','writing-v1','reading-v2','maintenance-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
for label in ['acquire-v1','acquire-v2','reading-v1']:assert read(D/(label+'.status.json'))['exit_code']!=0,label
# Previously accepted artifacts remain identical, including all Lab files and the fixed Seed source chain.
labs={}
for stage in ['two-counter-run-v1','warehouse-route-queue-v1']:
    files=read(R/'research'/stage/'lab-source-lock.json')['files']
    for f in files:assert sha(R/f['path'])==f['sha256'],f['path']
    labs[stage]=len(files)
assert list(labs.values())==[287,228]
old_sources=0
for rel,key in [('seed-intake-v1','source_locks'),('seed-rl-adoption-v1','sources_and_derived_files'),('warehouse-route-core-v1','sources'),('warehouse-route-queue-v1','sources'),('seed-formal-v1','new_partial_API_sources'),('seed-oss-primary-v1','sources'),('two-counter-core-v1','sources')]:
    for f in read(R/'research/manifests'/f'{rel}.json')[key]:assert sha(R/f['path'])==f['sha256'];old_sources+=1
assert old_sources==125
oldformal=read(R/'research/seed-oss-formal-acceptance-v1.json')
for f in oldformal['evidence']:assert sha(R/f['path'])==f['sha256'],f['path']
for rel in ['package.json','package-lock.json','research/seed-oss-primary-v1/candidates/model-seed-oss.md','research/seed-oss-primary-v1/candidates/paper-seed-oss.md','research/seed-oss-primary-v1/experiment-design.md']:
    assert git('show','HEAD:'+rel)==(R/rel).read_bytes()
catalog=read(R/'docs/.vitepress/theme/data/catalog.json');counts=collections.Counter(x['kind'] for x in catalog)
assert len(catalog)==379 and counts=={'navigation':7,'resource':1,'paper':71,'course':180,'lab':69,'model':51}
assert not list((R/'labs').glob('159-*'))
names=[x for x in git('ls-files','--others','--exclude-standard','-z').decode('utf8').split('\0') if x]
single={'research/reading/seed-modern-primary-v1.md','research/reading/seed-modern-primary-v1.jsonl','research/manifests/seed-modern-primary-v1.json','research/seed-modern-primary-acceptance-v1.json'}
assert all(x.startswith('research/seed-modern-primary-v1/') or x in single for x in names)
assert not any(x.endswith(('.pem','.key','.env','.pyc','.safetensors','.pt')) or '/__pycache__/' in x for x in names)
assert git('check-ignore','.references/seed-modern-primary-v1/pages/seed1.6-tech-en.html').strip()
assert not git('ls-files','.references/seed-modern-primary-v1/').strip()
inbox=read(R/'research/model-source-inbox.json')
preservation={'passed':True,'old_Lab_files':labs,'prior_source_records':old_sources,'prior_formal_evidence':len(oldformal['evidence']),
              'formal_counts':dict(counts),'formal_content':372,'navigation':7,'old_site_dependencies_and_candidates_unchanged':True,
              'Lab159_complete':False,'unknown_untracked_files':False,'upstream_snapshots_ignored':True}
write(D/'preservation-check.json',preservation)
evidence=[R/'research/reading/seed-modern-primary-v1.md',R/'research/reading/seed-modern-primary-v1.jsonl',R/'research/manifests/seed-modern-primary-v1.json']
evidence += [p for p in sorted(D.rglob('*')) if p.is_file() and 'before' not in p.relative_to(D).parts and p.name not in ['final-v1.log','final-v1.status.json']]
write(R/'research/seed-modern-primary-acceptance-v1.json',{
    'date':'2026-10-26','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active',
    'primary_scope_candidates_and_finite_math_checked':True,'formal_integration':False,'whole_book_complete':False,'public_release':False,
    'source_records':45,'derived_records':97,'reading_observations':63,'new_full_model_card_credit':1,'new_full_technical_article_work_credit':1,
    'new_launch_article_body_credit':1,'new_full_research_paper_credit':0,'new_Datawhale_credit':0,'Seed2_0_2_1_read':False,
    'candidate_pages':2,'candidate_answers':12,'experiment_design_sections':8,'strict_formulas':10,'local_links':7,
    'current_checks':summary,'original_failures_and_own_label_correction_preserved':True,'no_new_media_playback':True,'no_new_agents':True,
    'preservation':preservation,'next':'research/seed-modern-primary-v1/adoption-next.md','evidence':[info(p) for p in evidence]})
print(json.dumps({'passed':True,'preservation':preservation,'sources':45,'checks':20,'candidate_pages':2,'goal':'active'},ensure_ascii=False))
