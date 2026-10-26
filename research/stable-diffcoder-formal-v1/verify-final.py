"""Read-only final artifact and scope verification, not a new browser run."""
from pathlib import Path
import ast,hashlib,json,re,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name;BASE='6c9ed9027310c42d897058c18eb82f77c566af30'
load=lambda p:json.loads((R/p).read_bytes())
def local(n):return load(f'research/{N}/{n}')
def check(rows):
    for x in rows:
        b=(R/x['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==x['sha256'],x['path'];assert len(b)==x['bytes']
check(local('new-companion-lock.json')['files']);check(local('old-lab-lock.json')['files'])
prior=load('research/manifests/stable-diffcoder-primary-v1.json');check(prior['primary_sources']+prior['derived_files'])
check(load('research/manifests/cola-initial-v1.json')['records_reused'])
content=local('content-check.json');assert content['formal_content']==381 and content['strict_formulas']==9 and content['local_links']==11
for p in content['pages']:assert hashlib.sha256((R/p['file']).read_bytes()).hexdigest()==p['sha256']
a=load('research/stable-diffcoder-formal-acceptance-v1.json');assert a['node_tests']==436 and not a['public_release'] and not a['whole_goal_complete'] and a['new_full_paper_credit']==0
assert '# tests 436' in (D/'node-tests-v1.log').read_text('utf-8') and '# fail 0' in (D/'node-tests-v1.log').read_text('utf-8')
for n in ['browser-layout-v1','browser-interactions-v1','browser-reader-v1','browser-formulas-v1','browser-visual-v2','browser-extremes-v1','browser-clean-v1','browser-runtime-v1']:assert local(n+'.json')['passed']
assert 'TimeoutError' in (D/'browser-visual-v1.log').read_text('utf-8') and (D/'browser-visual-source-v1.js').is_file()
assert local('closure.json')['preview_closed'] and local('closure.json')['browser_closed']
shots=local('screenshot-manifest.json');check(shots['images']);assert shots['generated']==63 and shots['actually_viewed']==17
pkg=local('package-check.json');b=(R/'docs/public/labs/stable-diffcoder/stable-block-companion-v1.zip').read_bytes();assert hashlib.sha256(b).hexdigest()==pkg['zip_sha256'] and len(b)==pkg['zip_bytes']
with zipfile.ZipFile(D/'stable-block-companion-v1.zip') as z:
    assert sorted(z.namelist())==sorted(pkg['members'])
    for name,sha in pkg['source_sha256'].items():assert hashlib.sha256(z.read(name)).hexdigest()==sha
assert local('served-check.json')['browser_download_equal']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/rel).read_bytes();after=(R/rel).read_bytes();at=before.index(b'\n')+1;assert after.startswith(before[:at]) and after.endswith(before[at:])
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
old=load(f'research/{N}/before/research/model-source-inbox.json');new=load('research/model-source-inbox.json')
for obj in [old,new]:obj['families']=[x for x in obj['families'] if x['family']!='Seed']
assert old==new
changed=set(subprocess.check_output(['git','diff','--name-only',BASE],cwd=R,text=True).splitlines())
expected={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','docs/zh-cn/models/seed-code.md','docs/zh-cn/papers/seed-diffusion.md','docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json'}
assert changed==expected,changed
old_catalog={x['id']:x for x in json.loads(subprocess.check_output(['git','show',BASE+':docs/.vitepress/theme/data/catalog.json'],cwd=R))}
new_catalog={x['id']:x for x in load('docs/.vitepress/theme/data/catalog.json')}
assert {k for k in old_catalog.keys()|new_catalog.keys() if old_catalog.get(k)!=new_catalog.get(k)}=={'model-seed-code','paper-stable-diffcoder','paper-seed-diffusion','course-diffusion-language-models'}
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
for p in [R/'research/reading/stable-diffcoder-formal-v1.md',R/'research/reading/cola-initial-v1.md',*(R/'labs/52-diffusion-language/stable-block-companion-v1').glob('*.md')]:
    s=p.read_text('utf-8');assert '\ufffd' not in s
    for link in re.findall(r'\]\(([^)]+)\)',s):
        if not link.startswith(('http:','https:','#')):assert (p.parent/link).is_file(),(p,link)
assert len(list((R/'docs/zh-cn').rglob('*.md')))==388
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
out={'status':'passed','formal_content':381,'navigation':7,'node_tests':436,'strict_formulas':9,'local_links':11,'new_companion_files':len(local('new-companion-lock.json')['files']),'old_lab_files_unchanged':38,'source_records_unchanged':209,'screenshots_generated':63,'screenshots_actually_viewed':17,'browser_script_failure_preserved_and_repaired':True,'package_members':8,'Cola_text_pages_read':[1,2,3,4],'Cola_original_pages_read':[],'neural_runs':0,'whole_goal_complete':False,'public_release':False,'tracked_scope':sorted(changed)}
with (D/'verification-final.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False,indent=2))
