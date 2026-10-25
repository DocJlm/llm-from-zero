from pathlib import Path
import datetime,hashlib,json,socket,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;sys.path.insert(0,str(R/'labs/157-warehouse-route'))
from route_io import write_json
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
parent='8db965bad79ad3cf9b00a653e0c90b4db91f66ce';assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
maint=json.loads((D/'maintenance-update.json').read_text(encoding='utf8'))['files'];integration=json.loads((D/'integration.json').read_text(encoding='utf8'))
allowed={f['path'] for f in maint}|{r['path'] for r in integration['backlinks']}|{'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json'}
assert set(subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True,encoding='utf8').splitlines())==allowed
for f in maint+integration['backlinks']:
    assert info(R/f['path'])['sha256']==f['after_sha256'];assert hashlib.sha256((D/'before'/f['path']).read_bytes()).hexdigest()==f['before_sha256']
old_lab=json.loads((R/'research/warehouse-route-queue-v1/lab-source-lock.json').read_text(encoding='utf8'))['files']
for f in old_lab:assert info(R/f['path'])['sha256']==f['sha256'],f['path']
old_accept=json.loads((R/'research/warehouse-route-queue-acceptance-v1.json').read_text(encoding='utf8'))
for f in old_accept['evidence']:assert info(R/f['path'])['sha256']==f['sha256']
source_count=0
for rel,key in [('seed-intake-v1','source_locks'),('seed-rl-adoption-v1','sources_and_derived_files'),('warehouse-route-core-v1','sources'),('warehouse-route-queue-v1','sources'),('seed-formal-v1','new_partial_API_sources')]:
    m=json.loads((R/'research/manifests'/f'{rel}.json').read_text(encoding='utf8'))
    for f in m[key]:assert info(R/f['path'])['sha256']==f['sha256'];source_count+=1
# The original two drafts and design remain preserved, even though formal versions now exist.
old_intake=json.loads((R/'research/seed-intake-acceptance-v1.json').read_text(encoding='utf8'))
for f in old_intake['evidence']:assert info(R/f['path'])['sha256']==f['sha256']
for name in ['model-seed-thinking.md','paper-seed-thinking.md']:
    rel='research/seed-intake-v1/candidates/'+name
    original=subprocess.check_output(['git','show',parent+':'+rel],cwd=R);assert original==(R/rel).read_bytes()
content=json.loads((D/'content-check-v1.json').read_text(encoding='utf8'));assert content['passed'] and content['content']==369
for f in content['new_pages']:assert info(R/f['path'])['sha256']==f['sha256']
for f in json.loads((D/'assets.json').read_text(encoding='utf8'))['assets']:assert info(R/f['path'])['sha256']==f['sha256']
for label in ['assets-v1','integrate-v1','catalog-v1','tests-seed-v1','tests-full-v1','content-v1','package-v1','build-v1','served-v1','downloads-v1','review-v1','maintenance-v1']:
    assert json.loads((D/(label+'.status.json')).read_text(encoding='utf8'))['exit_code']==0,label
assert '# pass 409' in (D/'tests-full-v1.log').read_text(encoding='utf8')
for label in ['browser-interactions-v1','browser-layout-v1','browser-search-v1','browser-reader-v1','browser-edge-shots-v1','browser-table-access-v1','browser-intros-v1','browser-formula-theme-v2','browser-final-v2']:
    assert json.loads((D/(label+'.json')).read_text(encoding='utf8'))['passed'],label
layout=json.loads((D/'browser-layout-v1.json').read_text(encoding='utf8'));assert layout['layout_combinations']==24 and layout['bookmarks_restored']==3
search=json.loads((D/'browser-search-v1.json').read_text(encoding='utf8'));assert len(search['queries'])==6
final=json.loads((D/'browser-final-v2.json').read_text(encoding='utf8'));assert final['unexpected_runtime_or_network_errors']==0 and final['expected_download_handoffs']==4
visual=json.loads((D/'visual-review.json').read_text(encoding='utf8'));assert visual['captured']==48 and visual['actually_viewed']==15
for f in visual['screenshots']:assert info(R/f['path'])['sha256']==f['sha256']
closure=json.loads((D/'closure.json').read_text(encoding='utf8'));assert closure['browser_closed'] and closure['preview_port_closed']
with socket.socket() as probe:probe.settimeout(1);assert probe.connect_ex(('127.0.0.1',4217))!=0
untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=R).decode('utf8').split('\0')
prefixes=('research/seed-formal-v1/','docs/public/labs/157-warehouse-route/')
singles={'docs/zh-cn/models/seed-thinking.md','docs/zh-cn/papers/seed-thinking.md','docs/zh-cn/labs/warehouse-route.md',
 'docs/.vitepress/theme/components/WarehouseRouteLab.vue','docs/.vitepress/theme/components/SeedAdvantageLab.vue','docs/.vitepress/theme/components/SeedQueueLab.vue',
 'docs/.vitepress/theme/utils/seed-lab.mjs','docs/.vitepress/theme/data/seed-queue-observation.json','tests/seed-lab.test.mjs',
 'research/reading/seed-formal-v1.md','research/reading/seed-formal-v1.jsonl','research/manifests/seed-formal-v1.json','research/seed-formal-acceptance-v1.json'}
singles.update(f['path'] for f in visual['screenshots'])
singles.update(f['download'] for f in json.loads((D/'download-check.json').read_text(encoding='utf8'))['downloads'])
assert all(not p or p.startswith(prefixes) or p in singles for p in untracked)
assert not any('.references/' in p or '__pycache__/' in p or p.endswith(('.env','.pem','.key')) for p in untracked)
for rel in ['.references/seed-formal-v1/vue-composition-helpers.html']:
    assert subprocess.check_output(['git','check-ignore',rel],cwd=R,text=True).strip()
preservation={'old_Lab157_files_unchanged':len(old_lab),'old_queue_stage_evidence_files':len(old_accept['evidence']),
 'upstream_source_or_derived_files_verified':source_count,'old_candidates_and_design_unchanged':True,
 'old_course_prose_unchanged':5,'related_links_added':7,'unknown_untracked_files':False}
write_json(D/'preservation-check.json',preservation)
evidence=[R/'research/reading/seed-formal-v1.md',R/'research/reading/seed-formal-v1.jsonl',R/'research/manifests/seed-formal-v1.json']
evidence += [p for p in sorted(D.rglob('*')) if p.is_file() and 'before' not in p.relative_to(D).parts]
write_json(R/'research/seed-formal-acceptance-v1.json',{'date':'2026-10-26','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':parent,'goal':'active','three_pages_local_acceptance_passed':True,'formal_content':369,'navigation':7,
 'formal_counts':content['counts'],'new_pages':['models/seed-thinking','papers/seed-thinking','labs/warehouse-route'],
 'new_components':3,'assets':14,'node_tests':409,'strict_formulas':38,'local_links':28,'layout_combinations':24,
 'search_checks':6,'bookmarks':3,'code_copies':1,'downloads':4,'screenshots':48,'actually_viewed_screenshots':15,
 'source_bundle_members':122,'source_bundle_bytes':3606599,'new_model_forward_calls':0,'new_full_paper_reading_credit':0,'new_Datawhale_credit':0,
 'public_release':False,'whole_book_complete':False,'next':'research/seed-formal-v1/adoption-next.md','preservation':preservation,'evidence':[info(p) for p in evidence]})
print(json.dumps({'formal_content':369,'navigation':7,'preservation':preservation,'browser_closed':True,'preview_closed':True},ensure_ascii=False))
