from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def run(*a):return subprocess.check_output(['git',*a],cwd=R)
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/hunyuan-dense-a13b-formal-acceptance-v1.json','research/manifests/hunyuan-dense-a13b-formal-v1.json','research/reading/hunyuan-dense-a13b-formal-v1.md'}
lock=json.loads((D/'final-source-lock.json').read_bytes());assert len(lock)==90
allowed.update(x['path'] for x in lock)
prefix='research/hunyuan-dense-a13b-formal-v1/';excluded={prefix+x for x in ['staged-proof.json','staged-v2.log','staged-v2.status.json']}
paths={p.decode('utf8') for p in run('diff','--cached','--name-only','-z').split(b'\0') if p};assert paths and all(p in allowed or p.startswith(prefix) for p in paths)
assert not run('diff','--name-only','-z'),'Unstaged tracked changes'
untracked={p.decode('utf8') for p in run('ls-files','--others','--exclude-standard','-z').split(b'\0') if p};assert untracked<=excluded,untracked
index={}
for row in run('ls-files','-s','-z').split(b'\0'):
 if row:
  meta,path=row.split(b'\t',1);mode,blob,stage=meta.decode().split();index[path.decode('utf8')]=(mode,blob,stage)
records=[]
for path in sorted(paths-excluded):
 p=R/path;data=p.read_bytes();mode,blob,stage=index[path];assert mode=='100644' and stage=='0'
 assert hashlib.sha1(('blob '+str(len(data))+'\0').encode()+data).hexdigest()==blob,path
 assert p.suffix not in {'.pt','.pth','.safetensors','.bin'} and not any(k in path for k in ['.references/','node_modules/','.venv/','output/'])
 records.append({'path':path,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'git_blob':blob})
for row in lock:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
check=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':!'+prefix+'before/**',':!'+prefix+'*.log',':!docs/public/labs/146-mode-boundaries/**.log'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout+check.stderr
r={'passed':True,'parent_commit':run('rev-parse','HEAD').decode().strip(),'files':records,'files_verified':len(records),'total_staged_before_proof':len(paths),'all_staged_blobs_equal_disk_bytes':True,'source_lock_files':len(lock),'all_other_untracked_are_live_proof_outputs':True,'live_exclusions':sorted(excluded),'raw_whitespace_exclusions':['before/ snapshots','raw logs'],'upstream_dependencies_credentials_staged':False,'old_labs_unchanged':not bool(run('diff','HEAD','--name-only','--','labs'))}
with (D/'staged-proof.json').open('x',encoding='utf8',newline='\n') as f:json.dump(r,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'files_verified':len(records),'total_before_proof':len(paths)})
