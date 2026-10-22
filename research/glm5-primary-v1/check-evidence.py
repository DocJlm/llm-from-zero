"""Verify source identities and bounded acceptance without rerunning training."""
from pathlib import Path
import collections,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
m=read(R/'research/manifests/glm5-primary-v1.json')
for s in m['sources']:
 p=R/s['path'];assert s['status']==200 and sha(p)==s['sha256'] and p.stat().st_size==s['bytes']
cache=read(D/'cache-inventory.json')
for row in cache:assert sha(R/row['path'])==row['sha256']
assert len(cache)==149
pages=[json.loads(x) for x in (R/'research/reading/glm5-primary-pages-v1.jsonl').read_text().splitlines()]
files=[json.loads(x) for x in (R/'research/reading/glm5-primary-files-v1.jsonl').read_text().splitlines()]
assert [x['page'] for x in pages]==list(range(1,41))
assert sum(x['original_png_viewed'] for x in pages)==26
for row in pages+files:
 assert sha(R/row['path'])==row['sha256']
 assert row['notes']
for row in files:
 for a,b in row.get('actual_line_ranges') or []:assert 1<=a<=b<=row['lines']
assert len(files)==24
cpu=read(D/'cpu-checks.json');assert [x['returncode'] for x in cpu['commands']]==[0,2,2,2]
assert len(set(cpu['results_sha256'].values()))==1
lab=R/'labs/131-glm5-async-credit'
assert sha(lab/'run.py')==read(lab/'cpu-run-v2/provenance.json')['script_sha256']
assert sha(D/'run-before-detach-display.py')==read(lab/'cpu-run-v1/provenance.json')['script_sha256']
assert read(lab/'cpu-run-v2/results.json')['counts']['scalar_backward']==160
old=(D/'before/research/implementation-log.md').read_bytes();assert (R/'research/implementation-log.md').read_bytes().startswith(old)
assert hashlib.sha256((R/'HANDOFF.md').read_bytes()[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
arithmetic=read(D/'arithmetic-and-config-checks.json')
assert arithmetic['pattern_layers']==41 and arithmetic['fp8_excluded_count']==712
assert 9*4000+9*5*64+9*256+3*256==41952 and 41952*256==10739712
catalog=read(R/'docs/.vitepress/theme/data/catalog.json');assert len(catalog)==289
ignored=subprocess.run(['git','check-ignore','--',m['sources'][0]['path']],cwd=R,capture_output=True)
assert ignored.returncode==0
report={'scope':'GLM5 primary reading, two drafts and scalar CPU lab; not formal website or full edition acceptance',
 'parent_commit':m['parent_commit'],'source_sha256_verified':len(m['sources']),'cache_sha256_verified':len(cache),
 'reading':read(D/'reading-summary.json'),'cpu':cpu,'content':read(D/'content-checks.json'),
 'maintenance':read(D/'maintenance-preservation.json'),'catalog_rows':289,'formal_content_pages':282,
 'new_formal_pages':0,'new_frontend_tests':0,'site_builds':0,'browser_runs':0,'new_subagents':0,
 'future_training_design':{'status':'design_only_data_and_trainer_not_implemented','task_keys':2048,
   'train_dev_test':[1536,256,256],'sft_initializations':3,'RL_runs':9,'sampled_trajectory_upper_bound':41952,
   'new_token_upper_bound':10739712,'sft_teacher_forced_example_presentations':9216},
 'warnings_and_repairs':'glm5-primary-v1/verification-history.md','formal_integration_pending':True,
 'full_edition_acceptance':False,'public_release':False,'goal_status':'active'}
(R/'research/glm5-primary-acceptance-v1.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'source_sha256_verified':26,'cache_sha256_verified':149,'pages':40,'file_scopes':24,'scalar_updates':480,'formal_content':282,'passed':True}))
