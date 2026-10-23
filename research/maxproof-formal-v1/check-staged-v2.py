"""Verify the exact authorized staged scope and raw blob bytes."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def run(*args):return subprocess.check_output(['git',*args],cwd=R)
source=json.loads((D/'final-source-lock.json').read_bytes())
allowed_exact={x['path'] for x in source}|{'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/maxproof-formal-acceptance-v1.json','research/manifests/maxproof-formal-v1.json','research/reading/maxproof-formal-v1.md'}
prefix='research/maxproof-formal-v1/'
excluded={prefix+x for x in ['staged-proof.json','staged-v2.log','staged-v2.status.json']}
paths={p.decode('utf8') for p in run('diff','--cached','--name-only','-z').split(b'\0') if p}
assert paths and all(p in allowed_exact or p.startswith(prefix) for p in paths)
assert not run('diff','--name-only','-z'),'Unstaged tracked changes'
index={}
for row in run('ls-files','-s','-z').split(b'\0'):
 if row:
  meta,path=row.split(b'\t',1);mode,blob,stage=meta.decode().split();index[path.decode('utf8')]=(mode,blob,stage)
records=[]
for path in sorted(paths-excluded):
 p=R/path;data=p.read_bytes();mode,blob,stage=index[path];assert mode=='100644' and stage=='0'
 assert hashlib.sha1(('blob '+str(len(data))+'\0').encode()+data).hexdigest()==blob,path
 assert p.suffix not in {'.pt','.pth','.safetensors'} and not any(t in path for t in ['.references/','node_modules/','.venv/','output/playwright/'])
 records.append({'path':path,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'git_blob':blob})
for row in source:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
check=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':!research/maxproof-formal-v1/before/**',':!research/maxproof-formal-v1/*.log',':!research/maxproof-formal-v1/browser-paper-snapshot.txt',':!research/maxproof-formal-v1/pw-search-v1.js.txt'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout+check.stderr
value={'passed':True,'parent_commit':run('rev-parse','HEAD').decode().strip(),'scope':'MaxProof andLab144 formal integration, local acceptance andfour maintenance updates','files':records,'files_verified':len(records),'total_staged_files_before_proof':len(paths),'recursive_or_live_exclusions':sorted(excluded),'whitespace_check_exclusions':['raw before/ snapshots','raw logs','raw browser snapshot andoriginal failed search script'],'all_staged_blobs_equal_disk_bytes':True,'upstream_snapshots_dependencies_credentials_staged':False}
with (D/'staged-proof.json').open('x',encoding='utf8',newline='\n') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'files_verified':len(records),'total_before_proof':len(paths)})
