from pathlib import Path
import hashlib,json,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def run(*a):return subprocess.check_output(['git',*a],cwd=R)
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/state-budget-recovery-acceptance-v1.json','research/manifests/state-budget-recovery-v1.json','research/reading/state-budget-recovery-v1.md'}
prefix='research/state-budget-recovery-v1/';lab='labs/147-state-budget/';excluded={prefix+x for x in ['staged-proof.json','staged-v1.log','staged-v1.status.json']}
paths={p.decode('utf8') for p in run('diff','--cached','--name-only','-z').split(b'\0') if p};assert paths and all(p in allowed or p.startswith((prefix,lab)) for p in paths)
assert not run('diff','--name-only','-z'),'Unstaged tracked changes'
untracked={p.decode('utf8') for p in run('ls-files','--others','--exclude-standard','-z').split(b'\0') if p};assert untracked<=excluded,untracked
index={}
for row in run('ls-files','-s','-z').split(b'\0'):
 if row:
  meta,path=row.split(b'\t',1);mode,blob,stage=meta.decode().split();index[path.decode('utf8')]=(mode,blob,stage)
def verify_blob(path):
 p=R/path;data=p.read_bytes();mode,blob,stage=index[path];assert mode=='100644' and stage=='0';assert hashlib.sha1(('blob '+str(len(data))+'\0').encode()+data).hexdigest()==blob,path
 return {'path':path,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'git_blob':blob}
records=[]
for path in sorted(paths-excluded):
 p=R/path;assert p.suffix not in {'.pt','.pth','.safetensors','.bin','.pdf'} and not any(k in path for k in ['.references/','node_modules/','.venv/']);records.append(verify_blob(path))
counts={}
for name in ['lab-file-index.json','final-draft-source-lock.json']:
 rows=json.loads((D/name).read_bytes());counts[name]=len(rows)
 for row in rows:
  assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
  if name=='lab-file-index.json':verify_blob(row['path'])
assert counts=={'lab-file-index.json':105,'final-draft-source-lock.json':16}
assert not run('diff','HEAD','--name-only','--','docs','labs',':!labs/147-state-budget/**')
for row in json.loads((D/'local-tensor-index.json').read_bytes())['files']:
 assert row['path'] not in index and hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
m=json.loads((D/'package-manifest.json').read_bytes());archive=D/'lab147-state-budget-v2.zip';assert hashlib.sha256(archive.read_bytes()).hexdigest()==m['archive_sha256']
with zipfile.ZipFile(archive) as z:
 assert sorted(z.namelist())==sorted(x['name'] for x in m['members'])
 for row in m['members']:assert hashlib.sha256(z.read(row['name'])).hexdigest()==row['sha256']
check=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':!'+prefix+'before/**',':!'+prefix+'*.log',':!'+lab+'**/*.log'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout+check.stderr
r={'passed':True,'parent_commit':run('rev-parse','HEAD').decode().strip(),'files':records,'files_verified':len(records),'all_staged_blobs_equal_disk_bytes':True,'all_lab_files_match_index_and_disk':True,'live_exclusions':sorted(excluded),'raw_whitespace_exclusions':['before/ snapshots','raw logs'],'upstream_dependencies_credentials_or_tensors_staged':False,'local_tensor_count_excluded':14,'old_docs_labs_unchanged':True,'source_lock_counts':counts,'archive_members_verified':m['member_count']}
with (D/'staged-proof.json').open('x',encoding='utf8',newline='\n') as f:json.dump(r,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'files_verified':len(records),'archive_members':m['member_count']})
