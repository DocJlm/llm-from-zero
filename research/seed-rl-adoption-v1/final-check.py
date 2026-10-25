from pathlib import Path
import ast,datetime,hashlib,json,re,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route'
sys.path.insert(0,str(L))
from route_io import write_json
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
parent='8ba0552d6b74daede8ae3c1f4d57cb0d7dc509c2'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
maint=json.loads((D/'maintenance-update.json').read_text(encoding='utf8'))['files']
allowed={x['path'] for x in maint}
changed=set(subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True,encoding='utf8').splitlines())
assert changed==allowed,changed
for row in maint:
    assert info(R/row['path'])['sha256']==row['after_sha256']
    assert hashlib.sha256((D/'before'/row['path']).read_bytes()).hexdigest()==row['before_sha256']
old_manifest=json.loads((R/'research/manifests/seed-intake-v1.json').read_text(encoding='utf8'))
for f in old_manifest['source_locks']:assert info(R/f['path'])['sha256']==f['sha256']
old_accept=json.loads((R/'research/seed-intake-acceptance-v1.json').read_text(encoding='utf8'))
for f in old_accept['evidence']:assert info(R/f['path'])['sha256']==f['sha256']
source_manifest=json.loads((R/'research/manifests/seed-rl-adoption-v1.json').read_text(encoding='utf8'))
for f in source_manifest['sources_and_derived_files']+[source_manifest['external_reused_code']]:assert info(R/f['path'])['sha256']==f['sha256']
assert subprocess.check_output(['git','check-ignore','.references/seed-rl-adoption-v1/2504.05118v3.pdf'],cwd=R,text=True).strip()
untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=R).decode('utf8').split('\0')
prefixes=('labs/157-warehouse-route/','research/seed-rl-adoption-v1/')
single={'research/reading/seed-rl-adoption-v1.md','research/reading/seed-rl-adoption-v1.jsonl',
        'research/manifests/seed-rl-adoption-v1.json','research/seed-rl-adoption-acceptance-v1.json'}
assert all(not p or p.startswith(prefixes) or p in single for p in untracked)
assert not any('.references/' in p or '__pycache__/' in p or p.endswith(('.env','.pem','.key')) for p in untracked)
python_count=0
for p in list(L.glob('*.py'))+list(D.glob('*.py')):
    ast.parse(p.read_text(encoding='utf8'));python_count+=1
# Strict independence of the grader, in addition to actual standalone process checks.
imports=[]
for node in ast.walk(ast.parse((L/'independent_score.py').read_text(encoding='utf8'))):
    if isinstance(node,ast.ImportFrom):imports.append(node.module)
    if isinstance(node,ast.Import):imports.extend(x.name for x in node.names)
assert set(imports)=={'collections','route_io'}
links=[]
for p in [L/'README.md',L/'AMENDMENTS_01.md',R/'research/reading/seed-rl-adoption-v1.md',D/'adoption-next.md']:
    for dest in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
        if not dest.startswith(('http:','https:','#')):
            target=(p.parent/dest.split('#')[0]).resolve();assert target.exists(),str(target);links.append(str(target))
for label in ['acquire-v1','dapo-identity-v1','controls-v1','data-v1','audit-v1','adoption-check-v1','portable-v2','reading-v1','maintenance-v2']:
    assert json.loads((D/(label+'.status.json')).read_text(encoding='utf8'))['exit_code']==0,label
assert json.loads((D/'portable-v1.status.json').read_text(encoding='utf8'))['exit_code']==1
audit=json.loads((D/'data-audit.json').read_text(encoding='utf8'));assert audit['full_tasks']==2816
adoption=json.loads((D/'adoption-checks.json').read_text(encoding='utf8'));assert adoption['count']==25
portable=json.loads((D/'portable-check.json').read_text(encoding='utf8'));assert portable['regenerated_equal_files']==21
preservation={'old_source_locks':len(old_manifest['source_locks']),'old_evidence_files':len(old_accept['evidence']),
 'tracked_changes_only_four_maintenance_files':True,'formal_docs_changed':False,'old_lab_files_changed':False,
 'new_source_files_verified':len(source_manifest['sources_and_derived_files']),'python_ast_files':python_count,
 'local_markdown_links':len(links),'independent_grader_imports':imports,'unknown_untracked_files':False}
write_json(D/'preservation-check.json',preservation)
write_json(D/'execution-summary.json',{'model_forward_calls':0,'model_backward_calls':0,'optimizer_updates':0,
 'upstream_weights_downloaded':0,'dependency_installs':0,'model_API_calls':0,'GPU_runs':0,
 'new_agents':0,'new_listening_requests':0,'full_CPU_training_executed':False,'public_deployments':0,
 'test_methods':11,'finite_sequence_agreement_cases':19608,'uniform_enumeration_cases':16807,'scalar_adoption_checks':25,
 'data_full_count':2816,'diagnostic_subset_count':40,'analytical_planner_count':2816,'standalone_score_processes':2,
 'portable_failure_before_package':1,'maintenance_tool_errors':'tool-events.json'})
write_json(D/'lab-source-lock.json',{'files':[info(p) for p in sorted(L.rglob('*')) if p.is_file()],
 'claim':'Current original data-stage source, inputs, hidden truth, analytical outputs and scorer package; not neural weights.'})
evidence=[R/'research/manifests/seed-rl-adoption-v1.json',R/'research/reading/seed-rl-adoption-v1.md',R/'research/reading/seed-rl-adoption-v1.jsonl']
evidence += [p for p in sorted(D.rglob('*')) if p.is_file() and 'before' not in p.relative_to(D).parts]
write_json(R/'research/seed-rl-adoption-acceptance-v1.json',{'date':'2026-10-26','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':parent,'goal':'active','stage_checks_passed':True,'formal_acceptance':False,
 'formal_content':366,'navigation':7,'new_full_paper_reading_credit':1,'new_Datawhale_credit':0,
 'Lab157_data_scoring_analytic_baselines_implemented':True,'Lab157_neural_implemented':False,
 'Lab157_queue_implemented':False,'whole_book_complete':False,'public_release':False,
 'next':'research/seed-rl-adoption-v1/adoption-next.md','preservation':preservation,'evidence':[info(p) for p in evidence]})
print(json.dumps(preservation,ensure_ascii=False))
