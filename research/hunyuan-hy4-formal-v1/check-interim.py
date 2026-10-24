from pathlib import Path
import subprocess,hashlib,json,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def run(*a):return subprocess.check_output(['git',*a],cwd=R)
def read(p):return json.loads(p.read_bytes())
prefix='research/hunyuan-hy4-formal-v1/'
allowed={'HANDOFF.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/Hy4IndexPathLab.vue','docs/.vitepress/theme/components/Hy4FourStreamsLab.vue','docs/.vitepress/theme/utils/hy4-paths.mjs','tests/hy4-paths.test.mjs'}|{x['path'] for x in read(D/'backlink-insertions.json')}|{x['path'] for x in read(D/'published-assets.json')}|{x['path'] for x in read(D/'content-check-v3.json')['new_pages']}
active={prefix+x for x in ['build-v2.log','build-v2.status.json','interim-proof.json','interim-v1.log','interim-v1.status.json']}
screenshots=set(read(D/'pw-model-visual-v1.json')['screenshots'])
paths={p.decode() for p in run('diff','--cached','--name-only','-z').split(b'\0') if p};assert paths and all(p in allowed or p.startswith(prefix) for p in paths);assert not paths&active
assert not run('diff','--name-only','-z'),'Unstaged tracked changes'
untracked={p.decode() for p in run('ls-files','--others','--exclude-standard','-z').split(b'\0') if p};assert untracked<=active|screenshots,untracked-active-screenshots
index={}
for row in run('ls-files','-s','-z').split(b'\0'):
 if row:
  meta,p=row.split(b'\t',1);index[p.decode()]=meta.decode().split()[1]
rows=[]
for name in sorted(paths):
 p=R/name;data=p.read_bytes();assert hashlib.sha1(('blob '+str(len(data))+'\0').encode()+data).hexdigest()==index[name],name
 assert p.suffix not in {'.pt','.pth','.bin','.safetensors'} and not any(s in name for s in ['node_modules/','.references/','.venv/','output/'])
 if p.suffix=='.json':json.loads(data)
 if p.suffix=='.py':ast.parse(data.decode())
 if '/before/' not in name and p.suffix not in ['.zip','.png']:assert not any(x in data for x in [b'-----BEGIN '+b'PRIVATE KEY-----',b'q-signature'+b'=',b'ghp'+b'_',b'github'+b'_pat_']),name
 rows.append({'path':name,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'git_blob':index[name]})
for row in read(D/'published-assets.json')+read(D/'content-check-v3.json')['new_pages']:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
assert read(D/'continuation-state.json')['final_acceptance'] is False
assert read(D/'build-v1.status.json')['exit_code']==0 and read(D/'full-tests-v1.status.json')['exit_code']==0 and read(D/'pw-interactions-v1.json')['passed']
assert not run('diff','HEAD','--name-only','--','labs')
check=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':!'+prefix+'before/**',':!'+prefix+'before-reader-review/**',':!'+prefix+'*.log',':!docs/public/labs/149-index-reuse/**'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout+check.stderr
result={'passed':True,'scope':'Private interim backup, not final page acceptance','files':rows,'files_verified':len(rows),'pending_final_build_and_browser_acceptance':True,'active_unstaged_files':sorted(untracked),'old_labs_unchanged':True,'all_staged_blobs_equal_disk':True}
with (D/'interim-proof.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'files_verified':len(rows),'final_acceptance':False})
