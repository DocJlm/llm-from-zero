from pathlib import Path
import collections,datetime,hashlib,json,re,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/159-belief-query'
parent='e47ffcbd99565bb8ce1358d95d2db70c33c3f0e7'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def write(p,obj):
    with p.open('x',encoding='utf8',newline='\n')as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==parent
maint=read(D/'maintenance-update.json')['files'];assert set(git('diff','--name-only').decode().splitlines())=={x['path']for x in maint}
for f in maint:
    assert sha(R/f['path'])==f['after_sha256']and sha(D/'before'/f['path'])==f['before_sha256']
    assert git('show',parent+':'+f['path'])==(D/'before'/f['path']).read_bytes()
for label in ['data-v1','tests-v1','audit-v1','portable-v1','maintenance-v1']:assert read(D/(label+'.status.json'))['exit_code']==0,label
assert re.search(r'Ran 19 tests', (D/'tests-v1.log').read_text(encoding='utf8'))
data=read(L/'data-v1/manifest.json')
assert data['full_count']==5632 and data['diagnostic_count']==80 and data['intervention_pairs']==24 and len(data['files'])==34
for f in data['files']:assert sha(L/'data-v1'/f['path'])==f['sha256']
avail=read(L/'data-v1/availability.json');assert sum(avail['enumerated_by_n'].values())==2748473 and avail['reserved_contrast_families']==32
audit=read(D/'runs-audit-v1.json');assert audit['passed']and audit['full_reference_verified']==5632 and audit['diagnostic_conditions']==24
full=read(L/'references-v1/full/score.json');assert full['verified_successes']==full['denominator']==5632
negative=read(D/'full-negative-controls-v1.json');assert len(negative)==4 and all(x['denominator']==5632 and x['verified_successes']==0 for x in negative)
diagnostic=read(L/'references-v1/diagnostic/summary.json');assert len(diagnostic)==24 and all(x['denominator']==80 for x in diagnostic)
byname={x['name']:x for x in diagnostic}
assert [byname['minimax-q'+str(q)]['verified_successes']for q in [0,1,2,3,6]]==[20,38,56,72,80]
assert byname['guess-q6']['truth_correct']==40 and byname['guess-q6']['verified_successes']==10
assert [byname['minimax-bounds-t'+str(t)]['verified_successes']for t in [0,16,32,64]]==[0,38,72,80]
assert [byname['minimax-bounds-t'+str(t)]['script_tokens']for t in [0,16,32,64]]==[0,1484,2092,2180]
assert [byname[s+'-q6']['charged_queries']for s in ['minimax','ordered','all']]==[138,151,226]
pairs=read(L/'references-v1/interventions/pairs-score.json');assert len(pairs)==24
assert all(x['answer_changed']is None for x in pairs if x['kind']=='budget')
port=read(D/'portable-v1.json');assert port['passed']and port['members']==127 and port['content_hashes_verified']==126
assert port['data_rebuilt_byte_identical_files']==35 and port['reference_rows_original_ids']==port['reference_rows_renamed_ids']==80
archive=R/port['archive']['path'];assert sha(archive)==port['archive']['sha256']and archive.stat().st_size==2241147
assert all(x['exit_code']==0 for x in port['calls'])
with zipfile.ZipFile(archive)as z:
    pm=json.loads(z.read('PACKAGE_MANIFEST.json'));assert len(z.namelist())==127 and len(pm['files'])==126
    for f in pm['files']:
        assert hashlib.sha256(z.read(f['path'])).hexdigest()==f['sha256']==sha(L/f['path'])
assert (L/'LICENSE.md').read_bytes()==(R/'LICENSE.md').read_bytes()
# The scorer must stay independent of the environment, policy and generator.
scorer=(L/'independent_score.py').read_text(encoding='utf8')
assert not re.search(r'^(?:from|import)\s+(environment|strategies|generate_data)\b',scorer,re.M)
links=0
for p in [L/'README.md',L/'CONTRACT.md',L/'TRAINING_DESIGN.md',R/'research/reading/belief-query-data-v1.md',D/'adoption-next.md',D/'scope-notes.md']:
    txt=p.read_text(encoding='utf8');assert '\ufffd'not in txt and txt.count('```')%2==0
    for target in re.findall(r'\]\(([^)]+)\)',txt):
        if target.startswith('https://'):continue
        assert (p.parent/target).resolve().exists(),(p,target);links+=1
write(D/'documentation-check.json',{'passed':True,'files':6,'local_links':links,'site_build_required_for_this_research_only_stage':False})
# Protect old accepted labs, sources, candidate text and the formal website.
labs={}
for stage in ['two-counter-run-v1','warehouse-route-queue-v1']:
    rows=read(R/'research'/stage/'lab-source-lock.json')['files']
    for f in rows:assert sha(R/f['path'])==f['sha256'],f['path']
    labs[stage]=len(rows)
old_sources=0
for rel,key in [('seed-intake-v1','source_locks'),('seed-rl-adoption-v1','sources_and_derived_files'),('warehouse-route-core-v1','sources'),('warehouse-route-queue-v1','sources'),('seed-formal-v1','new_partial_API_sources'),('seed-oss-primary-v1','sources'),('two-counter-core-v1','sources')]:
    for f in read(R/'research/manifests'/f'{rel}.json')[key]:assert sha(R/f['path'])==f['sha256'];old_sources+=1
assert old_sources==125 and list(labs.values())==[287,228]
modern=read(R/'research/manifests/seed-modern-primary-v1.json')
for f in modern['sources']+modern['page_text_raw_and_renders']:assert sha(R/f['path'])==f['sha256']
old=read(R/'research/seed-modern-primary-acceptance-v1.json')
for f in old['evidence']:assert sha(R/f['path'])==f['sha256'],f['path']
for f in read(R/'research/seed-oss-formal-acceptance-v1.json')['evidence']:assert sha(R/f['path'])==f['sha256']
assert sha(R/'research/seed-modern-primary-v1/experiment-design.md')==read(D/'start.json')['prior_design_sha256']
for rel in ['package.json','package-lock.json']:assert git('show','HEAD:'+rel)==(R/rel).read_bytes()
catalog=read(R/'docs/.vitepress/theme/data/catalog.json');counts=collections.Counter(x['kind']for x in catalog)
assert len(catalog)==379 and counts=={'navigation':7,'resource':1,'paper':71,'course':180,'lab':69,'model':51}
untracked=[x for x in git('ls-files','--others','--exclude-standard','-z').decode('utf8').split('\0')if x]
singles={'research/reading/belief-query-data-v1.md','research/reading/belief-query-data-v1.jsonl','research/manifests/belief-query-data-v1.json','research/belief-query-data-acceptance-v1.json'}
assert all(x.startswith(('labs/159-belief-query/','research/belief-query-data-v1/'))or x in singles for x in untracked)
assert not any(x.endswith(('.pem','.key','.env','.pyc','.safetensors','.pt'))or'/__pycache__/'in x for x in untracked)
assert not git('ls-files','.references/').strip()
preservation={'passed':True,'old_Lab_files':labs,'prior_Seed_source_records':125,'prior_modern_source_records':45,'prior_modern_derived_records':97,
              'old_candidates_design_and_accepted_evidence_unchanged':True,'formal_counts':dict(counts),'formal_content':372,'navigation':7,
              'old_site_dependencies_unchanged':True,'no_upstream_snapshots_tracked':True}
write(D/'preservation-check.json',preservation)
lab_files=[info(p)for p in sorted(L.rglob('*'))if p.is_file()];assert len(lab_files)==128
write(D/'lab-source-lock.json',{'files':lab_files,'count':len(lab_files)})
manifest={'date':'2026-10-26','parent_commit':parent,'sources':[],'new_external_sources':0,'new_full_paper_credit':0,'new_Datawhale_credit':0,
          'adopted_prior_design':info(R/'research/seed-modern-primary-v1/experiment-design.md'),'lab_files':lab_files,'data_manifest':info(L/'data-v1/manifest.json'),
          'originality':'original finite boxes and source code; no upstream task data or weights','neural_forward_calls':0,'backward_calls':0,'optimizer_updates':0,
          'GPU_runs':0,'API_calls':0,'dependency_installs':0,'new_agents':0,'media_listening_or_playback':False,'public_release':False}
write(R/'research/manifests/belief-query-data-v1.json',manifest)
evidence=[R/'research/reading/belief-query-data-v1.md',R/'research/reading/belief-query-data-v1.jsonl',R/'research/manifests/belief-query-data-v1.json']
evidence += [p for p in sorted(D.rglob('*'))if p.is_file()and'before'not in p.relative_to(D).parts and p.name not in ['final-v1.log','final-v1.status.json']]
write(R/'research/belief-query-data-acceptance-v1.json',{'date':'2026-10-26','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,
          'goal':'active','standard_library_reference_checked':True,'formal_integration':False,'whole_book_complete':False,'public_release':False,
          'tests':19,'two_box_states':3600,'budget_combinations':81,'actual_runs':audit,'portable':port,'documentation_local_links':links,
          'persistent_recovery_implemented':False,'neural_training_implemented':False,'complete_neural_CPU_to_multiGPU_design':True,
          'new_full_paper_credit':0,'new_Datawhale_credit':0,'preservation':preservation,'next':'research/belief-query-data-v1/adoption-next.md',
          'evidence':[info(p)for p in evidence]})
print(json.dumps({'passed':True,'lab_files':len(lab_files),'links':links,'preservation':preservation,'goal':'active'},ensure_ascii=False))
