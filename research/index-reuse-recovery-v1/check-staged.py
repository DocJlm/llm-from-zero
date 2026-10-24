from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def run(*a):return subprocess.check_output(['git',*a],cwd=R)
prefix='research/index-reuse-recovery-v1/'
labprefix='labs/149-index-reuse/'
allowed={'.gitignore','HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/index-reuse-recovery-acceptance-v1.json','research/manifests/index-reuse-recovery-v1.json','research/reading/index-reuse-recovery-v1.md'}
excluded={prefix+x for x in ['staged-proof.json','staged-v1.log','staged-v1.status.json']}
paths={p.decode() for p in run('diff','--cached','--name-only','-z').split(b'\0') if p};assert paths and all(p in allowed or p.startswith(prefix) or p.startswith(labprefix) for p in paths)
assert not run('diff','--name-only','-z'),'Unstaged tracked changes'
untracked={p.decode() for p in run('ls-files','--others','--exclude-standard','-z').split(b'\0') if p};assert untracked<=excluded,untracked
index={}
for row in run('ls-files','-s','-z').split(b'\0'):
 if row:
  meta,path=row.split(b'\t',1);index[path.decode()]=meta.decode().split()
records=[]
for name in sorted(paths-excluded):
 p=R/name;data=p.read_bytes();mode,blob,stage=index[name];assert mode=='100644' and stage=='0';assert hashlib.sha1(('blob '+str(len(data))+'\0').encode()+data).hexdigest()==blob,name
 assert p.suffix not in {'.pt','.bin','.safetensors','.pdf','.jpg','.png'} and not any(x in name for x in ['.references/','node_modules/','.venv/'])
 if '/before/' not in name and '/before-final-review/' not in name:assert not any(x in data for x in [b'-----BEGIN '+b'PRIVATE KEY-----',b'q-signature'+b'=',b'ghp'+b'_',b'github'+b'_pat_']),name
 records.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'git_blob':blob})
lock=json.loads((D/'final-draft-source-lock.json').read_bytes());assert len(lock)==8
for row in lock:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
assert not run('diff','HEAD','--name-only','--','docs')
labfiles=json.loads((D/'lab-file-index.json').read_bytes());assert len(labfiles)==119
for row in labfiles:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
check=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':!'+prefix+'before/**',':!'+prefix+'before-final-review/**',':!'+prefix+'*.log'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout+check.stderr
accept=json.loads((R/'research/index-reuse-recovery-acceptance-v1.json').read_bytes())
for row in accept['evidence'].values():assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
result={'passed':True,'parent_commit':run('rev-parse','HEAD').decode().strip(),'files':records,'files_verified':len(records),'all_staged_blobs_equal_disk':True,'source_lock_count':8,'lab_files_locked':119,'design_revision':5,'live_exclusions':sorted(excluded),'upstream_snapshots_dependencies_credentials_or_tensors_staged':False,'formal_docs_unchanged':True,'other_labs_unchanged':True}
with (D/'staged-proof.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'files_verified':len(records),'source_lock':8,'lab_files':119,'design_revision':5,'formal_docs_unchanged':True})
