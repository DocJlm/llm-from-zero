from pathlib import Path
import collections,datetime,hashlib,json,re,subprocess,sys,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import read_jsonl,write_json
parent='122772380892b2d99cb6841b2429bd4a42fe0899'
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def read(p):return json.loads(p.read_text(encoding='utf8'))
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
maint=read(D/'maintenance-update.json')['files'];assert set(subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True).splitlines())=={f['path'] for f in maint}
for f in maint:
    assert info(R/f['path'])['sha256']==f['after_sha256'];assert info(D/'before'/f['path'])['sha256']==f['before_sha256']
lock=read(D/'lab-source-lock.json')['files'];assert len(lock)==102
for f in lock:assert info(R/f['path'])['sha256']==f['sha256'],f['path']
audit=read(D/'data-audit-v2.json');assert audit['passed'] and audit['full_tasks']==2816 and audit['reproduced_data_files']==24
assert audit['direct_controls_passed']==audit['full_trace_controls_passed']==2816
assert sum(audit['negative_controls'].values())==11264 and audit['intervention_pairs']==16
assert 'Ran 29 tests' in (D/'tests-v2.log').read_text(encoding='utf8') and (D/'tests-v2.log').read_text(encoding='utf8').rstrip().endswith('OK')
review=read(D/'controls-review-v2.json');assert review['passed'] and review['scripted_responses']==208 and review['scripted_emitted_tokens_in_13_conditions']==6587
assert review['actual_neural_calls']==review['actual_backwards']==review['actual_optimizer_updates']==0
assert read(L/'references-v2/score.json')['successes']==2816 and read(L/'references-v2/score.json')['expected_policy']['mode']=='U'
assert read(L/'fixtures-v2/summary.json')['false_report_absolute_error']==3
portable=read(D/'portable-check-v2.json');assert portable['passed'] and portable['members']==6 and portable['positive_score_runs']==26 and portable['policy_forgery_rejected_rows']==16
assert info(R/portable['package'])['sha256']==portable['package_sha256'] and portable['package_bytes']==7666
with zipfile.ZipFile(R/portable['package']) as z:
    manifest=json.loads(z.read('manifest.json'))
    for f in manifest['files']:
        assert hashlib.sha256(z.read(f['name'])).hexdigest()==f['sha256']
        if f['name'].endswith('.py'):assert z.read(f['name'])==(L/f['name']).read_bytes()
gap=read(D/'policy-binding-gap-v1.json');assert gap['old_successes']==16
for f in gap['source_snapshots']:assert info(R/f['snapshot'])['sha256']==f['sha256']
# Raw producer outputs did not change during the policy-binding fix; only checking/aggregation became stricter.
for old in (L/'controls-v1').glob('*.responses.jsonl'):assert old.read_bytes()==(L/'controls-v2'/old.name).read_bytes()
assert (L/'references-v1/responses.jsonl').read_bytes()==(L/'references-v2/responses.jsonl').read_bytes()
for label in ['data-v1','tests-v1','audit-v1','reference-v1','controls-v1','fixtures-v1','portable-v1','review-v1','policy-gap-v1',
              'tests-v2','audit-v2','reference-v2','controls-v2','fixtures-v2','portable-v2','review-v2','record-v1','maintenance-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
for rel in ['README.md','AMENDMENTS_01.md']:
    for link in re.findall(r'\]\(([^)]+)\)',(L/rel).read_text(encoding='utf8')):
        if not link.startswith(('http:','https:','#')):assert (L/link).resolve().exists()
old_lab=read(R/'research/warehouse-route-queue-v1/lab-source-lock.json')['files']
for f in old_lab:assert info(R/f['path'])['sha256']==f['sha256']
old_sources=0
for rel,key in [('seed-intake-v1','source_locks'),('seed-rl-adoption-v1','sources_and_derived_files'),('warehouse-route-core-v1','sources'),('warehouse-route-queue-v1','sources'),('seed-formal-v1','new_partial_API_sources'),('seed-oss-primary-v1','sources')]:
    for f in read(R/'research/manifests'/f'{rel}.json')[key]:assert info(R/f['path'])['sha256']==f['sha256'];old_sources+=1
old_primary=read(R/'research/seed-oss-primary-acceptance-v1.json')
for f in old_primary['evidence']:assert info(R/f['path'])['sha256']==f['sha256'],f['path']
for f in read(R/'research/seed-formal-v1/content-check-v1.json')['new_pages']:assert info(R/f['path'])['sha256']==f['sha256']
for f in read(R/'research/seed-formal-v1/assets.json')['assets']:assert info(R/f['path'])['sha256']==f['sha256']
catalog=read(R/'docs/.vitepress/theme/data/catalog.json');counts=collections.Counter(x['kind'] for x in catalog);assert len(catalog)==376 and counts['navigation']==7
untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=R).decode('utf8').split('\0')
singles={'research/reading/two-counter-data-v1.md','research/reading/two-counter-data-v1.jsonl','research/manifests/two-counter-data-v1.json','research/two-counter-data-acceptance-v1.json'}
assert all(not p or p.startswith(('labs/158-two-counter/','research/two-counter-data-v1/')) or p in singles for p in untracked)
assert not any(p.endswith(('.pem','.key','.env','.pyc','.safetensors','.pt')) or '/__pycache__/' in p for p in untracked)
preservation={'old_Lab157_files_unchanged':len(old_lab),'prior_Seed_source_records_verified':old_sources,'old_Seed_OSS_evidence_unchanged':len(old_primary['evidence']),
 'old_two_candidates_and_design_unchanged':True,'formal_content':369,'navigation':7,'formal_counts':dict(counts),'old_site_and_dependencies_unchanged':True,'unknown_untracked_files':False}
write_json(D/'preservation-check.json',preservation)
evidence=[R/'research/reading/two-counter-data-v1.md',R/'research/reading/two-counter-data-v1.jsonl',R/'research/manifests/two-counter-data-v1.json']
evidence += [p for p in sorted(D.rglob('*')) if p.is_file() and 'before' not in p.relative_to(D).parts and 'before-policy-fix' not in p.relative_to(D).parts and p.name not in ['final-v1.log','final-v1.status.json']]
write_json(R/'research/two-counter-data-acceptance-v1.json',{'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active',
 'data_and_budget_audit_checks_passed':True,'full_tasks':2816,'diagnostic_subset':40,'intervention_pairs':16,'vocabulary':38,'max_input':40,'max_reference_target':103,'unit_test_methods':29,
 'scripted_responses_current_v2':208,'scripted_generated_tokens_current_v2':6587,'current_forced_tokens':82,'current_prefill_tokens':32,'fixtures':12,'policy_binding_gap_fixed':True,
 'historical_v1_preserved':True,'portable_members':6,'portable_bytes':7666,'portable_positive_runs':26,'portable_policy_forgery_rejections':16,'actual_model_forward_calls':0,'actual_backwards':0,'optimizer_updates':0,
 'new_full_paper_credit':0,'new_Datawhale_credit':0,'neural_core_implemented':False,'formal_integration':False,'public_release':False,'whole_book_complete':False,
 'preservation':preservation,'next':'research/two-counter-data-v1/adoption-next.md','evidence':[info(p) for p in evidence]})
print(json.dumps({'passed':True,'lab_files':len(lock),'preservation':preservation,'checks':29,'goal':'active'},ensure_ascii=False))
