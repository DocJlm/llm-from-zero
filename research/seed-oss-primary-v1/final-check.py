from pathlib import Path
import collections,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parent='ac880faf08bcad7c60799e385872e49eb627bcc8'
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,data):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
maint=read(D/'maintenance-update.json')['files'];allowed={x['path'] for x in maint}
assert set(subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True).splitlines())==allowed
for f in maint:
    assert info(R/f['path'])['sha256']==f['after_sha256'];assert info(D/'before'/f['path'])['sha256']==f['before_sha256']
manifest=read(R/'research/manifests/seed-oss-primary-v1.json')
assert len(manifest['sources'])==45
for f in manifest['sources']:assert info(R/f['path'])['sha256']==f['sha256'],f['path']
reading=[json.loads(x) for x in (R/'research/reading/seed-oss-primary-v1.jsonl').read_text(encoding='utf8').splitlines()]
assert reading==manifest['sources']
assert sum(x['new_full_paper_credit'] for x in reading)==sum(x['new_Datawhale_credit'] for x in reading)==0
assert not any(p.suffix in ['.safetensors','.pt','.pth','.bin'] for p in (R/'.references/seed-oss-primary-v1').rglob('*'))
summary=read(D/'checks-v1/summary.json');assert summary['all_passed'] and summary['checks']==43
checks=read(D/'checks-v1/checks.json');assert len(checks)==43 and all(x['pass'] for x in checks)
lock=read(D/'checks-v1/source-lock.json');assert info(D/'check-adopted.py')['sha256']==lock['script_sha256']
for f in lock['inputs']:assert info(R/f['path'])['sha256']==f['sha256']
tiny=read(D/'checks-v1/tiny-forwards.json');assert len(tiny)==13 and sum(x['input_token_positions'] for x in tiny)==63
assert len(read(D/'checks-v1/template-budget-cases.json'))==19
writing=read(D/'writing-check-v1.json');assert writing['passed'] and writing['strict_formulas']==11 and writing['local_links']==9
for f in writing['records']:assert info(R/f['path'])['sha256']==f['sha256']
for label in ['acquire-v1','checks-v1','import-probe-v1','writing-v1','reading-v1','maintenance-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
# Protect the previous accepted material and all fixed sources in the Seed chain.
old_lab=read(R/'research/warehouse-route-queue-v1/lab-source-lock.json')['files']
for f in old_lab:assert info(R/f['path'])['sha256']==f['sha256']
old_sources=0
for rel,key in [('seed-intake-v1','source_locks'),('seed-rl-adoption-v1','sources_and_derived_files'),('warehouse-route-core-v1','sources'),('warehouse-route-queue-v1','sources'),('seed-formal-v1','new_partial_API_sources')]:
    for f in read(R/'research/manifests'/f'{rel}.json')[key]:assert info(R/f['path'])['sha256']==f['sha256'];old_sources+=1
oldformal=read(R/'research/seed-formal-acceptance-v1.json')
for f in oldformal['evidence']:assert info(R/f['path'])['sha256']==f['sha256'],f['path']
for f in read(R/'research/seed-formal-v1/content-check-v1.json')['new_pages']:assert info(R/f['path'])['sha256']==f['sha256']
for f in read(R/'research/seed-formal-v1/assets.json')['assets']:assert info(R/f['path'])['sha256']==f['sha256']
catalog=read(R/'docs/.vitepress/theme/data/catalog.json');counts=collections.Counter(x['kind'] for x in catalog)
assert len(catalog)==376 and counts['navigation']==7
assert not any((R/'labs').glob('158-*'))
changed_untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=R).decode('utf8').split('\0')
single={'research/reading/seed-oss-primary-v1.md','research/reading/seed-oss-primary-v1.jsonl','research/manifests/seed-oss-primary-v1.json','research/seed-oss-primary-acceptance-v1.json'}
assert all(not p or p.startswith('research/seed-oss-primary-v1/') or p in single for p in changed_untracked)
assert not any(p.endswith(('.pem','.key','.env','.pyc','.safetensors','.pt')) or '/__pycache__/' in p for p in changed_untracked)
assert subprocess.check_output(['git','check-ignore','.references/seed-oss-primary-v1/hf/Seed-OSS-36B-Instruct/tokenizer.json'],cwd=R,text=True).strip()
preservation={'old_Lab157_files_unchanged':len(old_lab),'old_Seed_source_locks_verified':old_sources,'old_formal_stage_evidence_unchanged':len(oldformal['evidence']),'formal_counts':dict(counts),'formal_content':369,'navigation':7,'old_site_and_dependencies_unchanged':True,'Lab158_created':False,'unknown_untracked_files':False}
write(D/'preservation-check.json',preservation)
evidence=[R/'research/reading/seed-oss-primary-v1.md',R/'research/reading/seed-oss-primary-v1.jsonl',R/'research/manifests/seed-oss-primary-v1.json']
evidence += [p for p in sorted(D.rglob('*')) if p.is_file() and 'before' not in p.relative_to(D).parts and p.name not in ['final-v1.log','final-v1.status.json']]
write(R/'research/seed-oss-primary-acceptance-v1.json',{'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active','primary_scope_and_candidates_checked':True,'formal_integration':False,'whole_book_complete':False,'public_release':False,'source_locks':45,'candidate_pages':2,'candidate_answers':12,'experiment_design_sections':8,'strict_formulas':11,'local_links':9,'actual_checks':summary,'new_full_paper_credit':0,'new_Datawhale_credit':0,'preservation':preservation,'next':'research/seed-oss-primary-v1/adoption-next.md','evidence':[info(p) for p in evidence]})
print(json.dumps({'passed':True,'preservation':preservation,'source_locks':45,'checks':43,'candidate_pages':2,'goal':'active'},ensure_ascii=False))
