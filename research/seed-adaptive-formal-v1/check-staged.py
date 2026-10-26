from pathlib import Path
import collections,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def git(*args):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],cwd=R)
expected={p.relative_to(D/'before').as_posix()for p in(D/'before').rglob('*')if p.is_file()}
changed=set(git('diff','HEAD','--name-only','--diff-filter=M').decode('utf8').splitlines());assert changed==expected,(changed,expected)
single={'docs/zh-cn/models/seed-adaptive.md','docs/zh-cn/papers/seed-adaptive.md','docs/zh-cn/labs/belief-query.md',
 'docs/.vitepress/theme/components/SeedAdaptiveChoiceLab.vue','docs/.vitepress/theme/components/SeedBeliefEvidenceLab.vue','docs/.vitepress/theme/components/SeedBeliefBudgetLab.vue','docs/.vitepress/theme/components/seed-adaptive-lab.css',
 'docs/.vitepress/theme/data/seed-adaptive-observations.json','docs/.vitepress/theme/utils/seed-adaptive-lab.mjs','tests/seed-adaptive-lab.test.mjs',
 'research/reading/seed-adaptive-formal-v1.md','research/reading/seed-adaptive-formal-v1.jsonl','research/manifests/seed-adaptive-formal-v1.json','research/seed-adaptive-formal-acceptance-v1.json'}
prefixes=('research/seed-adaptive-formal-v1/','docs/public/labs/159-belief-query/','output/playwright/seed-adaptive-formal/','output/playwright/seed-adaptive-formal-v2/')
new=sorted({x for x in(git('ls-files','--others','--exclude-standard','-z')+git('diff','--cached','--name-only','--diff-filter=A','-z')).decode('utf8').split('\0')if x})
assert all(x in single or x.startswith(prefixes)for x in new),[x for x in new if x not in single and not x.startswith(prefixes)]
assert not any(x.endswith(('.env','.pem','.key','.pyc','.safetensors','.pt'))or'/__pycache__/'in x or'.references/'in x or'node_modules/'in x for x in new)
accept=json.loads((R/'research/seed-adaptive-formal-acceptance-v1.json').read_bytes())
for f in accept['evidence']:assert hashlib.sha256((R/f['path']).read_bytes()).hexdigest()==f['sha256'],f['path']
manifest=json.loads((R/'research/manifests/seed-adaptive-formal-v1.json').read_bytes())
for f in manifest['formal_pages']+manifest['assets']+manifest['new_original_components']:
    assert hashlib.sha256((R/f['path']).read_bytes()).hexdigest()==f['sha256'],f['path']
git('add','--',*sorted(expected|single),*prefixes)
names=[x for x in git('diff','--cached','--name-only','-z').decode('utf8').split('\0')if x];assert set(names)==expected|set(new)
for name in names:assert git('show',':'+name)==(R/name).read_bytes(),name
diagnostic=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check'],cwd=R,capture_output=True)
(D/'staged-whitespace-all.log').write_bytes(diagnostic.stdout+diagnostic.stderr)
exempt=set();warnings=[]
for line in diagnostic.stdout.decode('utf8').splitlines():
    m=re.match(r'^(.+):(\d+): (trailing whitespace\.|new blank line at EOF\.|space before tab in indent\.)$',line)
    if m:
        name=m.group(1)
        assert name.startswith('research/seed-adaptive-formal-v1/before/')or(name.startswith('research/seed-adaptive-formal-v1/browser-')and name.endswith('.log')),line
        exempt.add(name);warnings.append({'path':name,'line':int(m.group(2)),'reason':m.group(3)})
focused=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',*[':(exclude)'+name for name in sorted(exempt)]],cwd=R,capture_output=True)
(D/'staged-whitespace.log').write_bytes(focused.stdout+focused.stderr);assert focused.returncode==0,(focused.stdout+focused.stderr)[:2000]
result={'passed':True,'staged_files_before_check_record':len(names),'new_files':len(new),'tracked_files_changed':len(expected),'acceptance_evidence_hashes':len(accept['evidence']),
        'index_matches_worktree':True,'unknown_paths':False,'whitespace_exemptions':sorted(exempt),'preserved_raw_evidence_warnings':warnings,'public_release':False}
with(D/'staged-check.json').open('x',encoding='utf8',newline='\n')as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--',*(str(D.relative_to(R)/x)for x in ['staged-check.json','staged-whitespace.log','staged-whitespace-all.log']))
print(json.dumps({k:v for k,v in result.items()if k!='preserved_raw_evidence_warnings'},ensure_ascii=False))
