from pathlib import Path
import collections,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/132-bebop-rejection'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
m=read(R/'research/manifests/glm-next-primary-v1.json')
for row in m['sources']+m['browser_captures']:
 p=R/row['path'];assert sha(p)==row['sha256'] and p.stat().st_size==row['bytes']
cache=read(D/'cache-inventory.json')
for row in cache:assert sha(R/row['path'])==row['sha256']
assert len(cache)==185
pages=[json.loads(x) for x in (R/'research/reading/glm-next-primary-pages-v1.jsonl').read_text(encoding='utf-8').splitlines()]
files=[json.loads(x) for x in (R/'research/reading/glm-next-primary-files-v1.jsonl').read_text(encoding='utf-8').splitlines()]
assert [x['page'] for x in pages]==list(range(1,31)) and sum(x['original_png_viewed'] for x in pages)==26
assert len(files)==32
for row in pages+files:
 assert sha(R/row['path'])==row['sha256'] and row['notes']
 for a,b in row.get('actual_line_ranges') or []:assert 1<=a<=b<=row['lines']
for row in files:
 if row['status']=='byte_identical_previously_read':assert (R/row['path']).read_bytes()==(R/row['duplicate_or_diff_anchor']).read_bytes()
cpu=read(D/'cpu-checks.json');assert [x['exit_code'] for x in cpu['commands']]==[0,2,2,2]
assert sha(L/'run.py')==cpu['script_sha256']==read(L/'cpu-run-v1/provenance.json')['script_sha256']
assert sha(L/'cpu-run-v1/results.json')==sha(D/'cpu-external-v1/results.json')==cpu['results_sha256']
results=read(L/'cpu-run-v1/results.json');assert results['exact_grid_pairs']==2025 and len(results['gradients']['rows'])==192
assert results['gradients']['backward_calls']==195 and results['gradients']['finite_difference_components']==576
assert results['chain']['conditional_vs_marginal']['correct_EL']=='28/25'
assert results['chain']['wrong_bonus_max_joint_error']=='33/160'
for case in range(48):
 ce,kl=results['gradients']['rows'][case*4:case*4+2]
 assert ce['gradient']==kl['gradient']
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
assert sha(R/'research/reading/systems-batch35-self05.jsonl')==read(D/'datawhale-reconciliation.json')[0]['ledger_sha256']
assert hashlib.sha256((R/'HANDOFF.md').read_bytes()[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert len(read(R/'docs/.vitepress/theme/data/catalog.json'))==292
ignored=subprocess.run(['git','check-ignore','--',m['sources'][0]['path']],cwd=R,capture_output=True);assert ignored.returncode==0
arith=read(D/'arithmetic-and-config-checks.json');assert arith['indexer_full_layers']==[0,1,2]+list(range(6,78,4))
assert arith['training_design_parameters']==3432 and arith['planned_node_presentations']==28704768
report={'scope':'selected primary reading, two candidates and original CPU experiment; not full edition acceptance',
 'parent_commit':m['parent_commit'],'source_objects_sha256_verified':len(m['sources']),
 'source_http200_recorded':sum(x.get('status')==200 for x in m['sources']),
 'note_http':'one successful urllib body fetch did not record status; no invented status assigned',
 'browser_captures_sha256_verified':len(m['browser_captures']),'cache_files_sha256_verified':len(cache),
 'reading':read(D/'reading-summary.json'),'cpu':cpu,'content':read(D/'content-checks.json'),
 'maintenance':read(D/'maintenance-preservation.json'),'arithmetic':arith,
 'catalog_rows':292,'formal_content_pages':285,'new_formal_pages':0,'site_builds':0,'new_frontend_tests':0,
 'browser_scope':'public source reading only; glmnextresearch closed; no local preview',
 'unread':'IndexCache full paper, GLM5.1 video, GLM5.3/Flash, linked deployment/media and unselected backend code',
 'new_subagents':0,'public_release':False,'full_edition_acceptance':False,'goal_status':'active'}
(R/'research/glm-next-primary-acceptance-v1.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'sources':len(m['sources']),'cache':len(cache),'pages':30,'files':32,'cpu_runs':2,'formal_content':285,'passed':True}))
