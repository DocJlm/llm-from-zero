from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def git(*args):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],cwd=R)
expected={p.relative_to(D/'before').as_posix() for p in (D/'before').rglob('*') if p.is_file()}
changed=set(git('diff','HEAD','--name-only','--diff-filter=M').decode('utf8').splitlines());assert changed==expected,(changed,expected)
single={'docs/zh-cn/models/seed-oss.md','docs/zh-cn/papers/seed-oss.md','docs/zh-cn/labs/two-counter.md',
 'docs/.vitepress/theme/components/SeedOssShapeLab.vue','docs/.vitepress/theme/components/SeedOssBudgetLab.vue','docs/.vitepress/theme/components/SeedOssRecoveryLab.vue','docs/.vitepress/theme/components/seed-oss-lab.css',
 'docs/.vitepress/theme/data/seed-oss-budget-examples.json','docs/.vitepress/theme/data/seed-oss-observation.json','docs/.vitepress/theme/utils/seed-oss-lab.mjs','tests/seed-oss-lab.test.mjs',
 'research/reading/seed-oss-formal-v1.md','research/reading/seed-oss-formal-v1.jsonl','research/manifests/seed-oss-formal-v1.json','research/seed-oss-formal-acceptance-v1.json'}
prefixes=('research/seed-oss-formal-v1/','docs/public/labs/158-two-counter/','output/playwright/seed-oss-formal/')
new=sorted({x for x in (git('ls-files','--others','--exclude-standard','-z')+git('diff','--cached','--name-only','--diff-filter=A','-z')).decode('utf8').split('\0') if x})
assert all(p in single or p.startswith(prefixes) for p in new),[p for p in new if p not in single and not p.startswith(prefixes)]
assert not any(p.endswith(('.env','.pem','.key','.pyc','.safetensors','.pt')) or '/__pycache__/' in p or '.references/' in p or 'node_modules/' in p for p in new)
accept=json.loads((R/'research/seed-oss-formal-acceptance-v1.json').read_bytes())
for f in accept['evidence']:assert hashlib.sha256((R/f['path']).read_bytes()).hexdigest()==f['sha256'],f['path']
for f in json.loads((R/'research/manifests/seed-oss-formal-v1.json').read_bytes())['formal_pages']:assert hashlib.sha256((R/f['path']).read_bytes()).hexdigest()==f['sha256']
git('add','--',*sorted(expected|single),*prefixes)
paths=[x for x in git('diff','--cached','--name-only','-z').decode('utf8').split('\0') if x];assert set(paths)==expected|set(new)
p=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/seed-oss-formal-v1/before/**',':(exclude)research/seed-oss-formal-v1/browser-close-v1.log',':(exclude)research/seed-oss-formal-v1/browser-page-v1.log'],cwd=R,capture_output=True)
(D/'staged-whitespace.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr)[:3000]
out={'passed':True,'staged_files_before_check_record':len(paths),'new_files':len(new),'tracked_files_changed':len(expected),'acceptance_evidence_hashes':len(accept['evidence']),'unknown_paths':False,'whitespace_exemptions':['byte-exact before snapshots','two raw CLI logs with original extra EOF line: browser-close-v1.log, browser-page-v1.log'],'initial_whitespace_diagnostic_preserved':'staged-whitespace-v1.log'}
(D/'staged-check.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8',newline='\n');git('add','--',str(D.relative_to(R)/'staged-check.json'),str(D.relative_to(R)/'staged-whitespace.log'))
print(json.dumps(out))
