from pathlib import Path
import hashlib,json,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o):
    with p.open('x',encoding='utf8',newline='\n')as f:json.dump(o,f,ensure_ascii=False,indent=2);f.write('\n')
labs={}
for stage in ['belief-query-data-v1','two-counter-run-v1','warehouse-route-queue-v1']:
    files=read(R/'research'/stage/'lab-source-lock.json')['files']
    for row in files:assert sha(R/row['path'])==row['sha256'],row['path']
    labs[stage]=len(files)
source_count=0
for rel,key in [('seed-intake-v1','source_locks'),('seed-rl-adoption-v1','sources_and_derived_files'),('warehouse-route-core-v1','sources'),('warehouse-route-queue-v1','sources'),('seed-formal-v1','new_partial_API_sources'),('seed-oss-primary-v1','sources'),('two-counter-core-v1','sources')]:
    for row in read(R/'research/manifests'/f'{rel}.json')[key]:assert sha(R/row['path'])==row['sha256'];source_count+=1
modern=read(R/'research/manifests/seed-modern-primary-v1.json')
for row in modern['sources']+modern['page_text_raw_and_renders']:assert sha(R/row['path'])==row['sha256']
for rel in ['research/seed-modern-primary-v1/candidates/model-seed-adaptive-agent.md','research/seed-modern-primary-v1/candidates/paper-seed-adaptive-agent.md','research/seed-modern-primary-v1/experiment-design.md','package.json','package-lock.json']:
    assert(R/rel).read_bytes()==subprocess.check_output(['git','show','HEAD:'+rel],cwd=R),rel
for p in(D/'before').rglob('*'):
    if p.is_file():assert p.read_bytes()==subprocess.check_output(['git','show','HEAD:'+p.relative_to(D/'before').as_posix()],cwd=R)
source=R/'labs/159-belief-query/portable/belief-query-reference-v1.zip';public=R/'docs/public/labs/159-belief-query/belief-query-reference-v1.zip'
assert source.read_bytes()==public.read_bytes()
previous=read(R/'research/belief-query-data-v1/portable-v1.json');assert sha(public)==previous['archive']['sha256']
with zipfile.ZipFile(public)as z:
    manifest=json.loads(z.read('PACKAGE_MANIFEST.json'));assert z.testzip()is None and len(z.namelist())==127
    for row in manifest['files']:assert hashlib.sha256(z.read(row['path'])).hexdigest()==row['sha256']
write(D/'package-check.json',{'passed':True,'copied_package_byte_identical':True,'members':127,'member_hashes_verified_now':126,'bytes':public.stat().st_size,
    'previous_external_evidence':'research/belief-query-data-v1/portable-v1.json','previous_data_rebuilt_files':35,'previous_original_id_rows':80,'previous_renamed_id_rows':80,
    'new_external_execution':False,'new_neural_calls':0})
write(D/'preservation-check.json',{'passed':True,'preserved_lab_files':labs,'prior_Seed_source_records':source_count,'prior_modern_source_records':45,
    'prior_modern_derived_records':97,'candidate_design_dependencies_unchanged':True,'before_snapshots_match_parent':True})
print({'labs':labs,'old_sources':source_count,'modern_sources':45,'derived':97,'public_zip_members':127})
