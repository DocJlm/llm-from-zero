from pathlib import Path
import hashlib,json,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def run(*a):return subprocess.check_output(['git',*a],cwd=R)
prefix='research/rule-drafts-core-v1/';lab='labs/148-rule-drafts/'
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/rule-drafts-core-acceptance-v1.json','research/manifests/rule-drafts-core-v1.json','research/reading/rule-drafts-core-v1.md'}
excluded={prefix+x for x in ['staged-proof.json','staged-v1.log','staged-v1.status.json']}
paths={p.decode() for p in run('diff','--cached','--name-only','-z').split(b'\0') if p};assert paths and all(p in allowed or p.startswith(prefix) or p.startswith(lab) for p in paths)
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
 if '/before/' not in name and p.suffix!='.zip':assert not any(x in data for x in [b'-----BEGIN '+b'PRIVATE KEY-----',b'q-signature'+b'=',b'ghp'+b'_',b'github'+b'_pat_']),name
 records.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'git_blob':blob})
lock=json.loads((D/'final-draft-source-lock.json').read_bytes());assert len(lock)==8
for row in lock:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
lab_rows=json.loads((D/'lab-file-index.json').read_bytes());assert len(lab_rows)==43
for row in lab_rows:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
for v in [3,4]:
 manifest=json.loads((D/f'package-manifest-v{v}.json').read_bytes());archive=D/f'lab148-rule-drafts-core-v{v}.zip';assert hashlib.sha256(archive.read_bytes()).hexdigest()==manifest['archive_sha256']
 with zipfile.ZipFile(archive) as z:
  assert set(z.namelist())=={x['name'] for x in manifest['members']}
  for row in manifest['members']:assert hashlib.sha256(z.read(row['name'])).hexdigest()==row['sha256']
assert not run('diff','HEAD','--name-only','--','docs','labs/145-expert-cache','labs/146-mode-boundaries','labs/147-state-budget')
check=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':!'+prefix+'before/**',':!'+prefix+'*.log'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout+check.stderr
result={'passed':True,'parent_commit':run('rev-parse','HEAD').decode().strip(),'files':records,'files_verified':len(records),'all_staged_blobs_equal_disk':True,'source_lock_count':8,'new_lab_files':43,'both_archives_hashes_verified':True,'live_exclusions':sorted(excluded),'upstream_snapshots_dependencies_credentials_or_tensors_staged':False,'formal_docs_and_old_labs_unchanged':True}
with (D/'staged-proof.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'files_verified':len(records),'source_lock':8,'new_lab_files':43,'formal_docs_and_old_labs_unchanged':True})
