from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def run(*a):return subprocess.check_output(['git',*a],cwd=R)
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/hunyuan-turbos-primary-acceptance-v1.json','research/manifests/hunyuan-turbos-primary-v1.json','research/reading/hunyuan-turbos-primary-v1.md','research/reading/hunyuan-turbos-pages-v1.jsonl','research/reading/hunyuan-turbos-files-v1.jsonl'}
prefix='research/hunyuan-turbos-primary-v1/';excluded={prefix+x for x in ['staged-proof.json','staged-v1.log','staged-v1.status.json']}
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
 assert p.suffix not in {'.pt','.pth','.safetensors','.bin','.pdf'} and not any(k in path for k in ['.references/','node_modules/','.venv/'])
 records.append({'path':path,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'git_blob':blob})
counts={}
for name in ['cache-file-index.json','final-draft-source-lock.json']:
 rows=json.loads((D/name).read_bytes());counts[name]=len(rows)
 for row in rows:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
assert counts=={'cache-file-index.json':221,'final-draft-source-lock.json':17}
assert not run('diff','HEAD','--name-only','--','docs','labs')
check=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':!'+prefix+'before/**',':!'+prefix+'*.log'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout+check.stderr
r={'passed':True,'parent_commit':run('rev-parse','HEAD').decode().strip(),'files':records,'files_verified':len(records),'total_staged_before_proof':len(paths),'all_staged_blobs_equal_disk_bytes':True,'all_other_untracked_are_live_proof_outputs':True,'live_exclusions':sorted(excluded),'raw_whitespace_exclusions':['before/ snapshots','raw logs'],'upstream_dependencies_credentials_staged':False,'docs_labs_unchanged':True,'source_lock_counts':counts}
with (D/'staged-proof.json').open('x',encoding='utf8',newline='\n') as f:json.dump(r,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'files_verified':len(records),'total_before_proof':len(paths)})
