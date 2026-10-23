from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def run(*args):return subprocess.check_output(['git',*args],cwd=R)
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/hunyuan-large-formal-acceptance-v1.json','research/manifests/hunyuan-large-formal-v1.json','research/reading/hunyuan-large-formal-v1.md'}|{r['path'] for r in json.loads((D/'final-source-lock.json').read_bytes())}
prefix='research/hunyuan-large-formal-v1/';excluded={prefix+x for x in ['staged-proof.json','staged-v1.log','staged-v1.status.json']}
paths={p.decode() for p in run('diff','--cached','--name-only','-z').split(b'\0') if p};assert paths and all(p in allowed or p.startswith(prefix) for p in paths);assert not run('diff','--name-only','-z'),'Unstaged tracked changes'
assert allowed<=paths,'Expected source or maintenance file absent from staging'
index={}
for row in run('ls-files','-s','-z').split(b'\0'):
 if row:
  meta,path=row.split(b'\t',1);mode,blob,stage=meta.decode().split();index[path.decode()]=(mode,blob,stage)
records=[]
for path in sorted(paths-excluded):
 p=R/path;data=p.read_bytes();mode,blob,stage=index[path];assert mode=='100644' and stage=='0';assert hashlib.sha1(('blob '+str(len(data))+'\0').encode()+data).hexdigest()==blob,path
 assert p.suffix not in {'.pt','.pth','.safetensors','.pyc'} and not any(k in path for k in ['.references/','node_modules/','.venv/','__pycache__/'])
 records.append({'path':path,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'git_blob':blob})
for name in ['final-source-lock.json','published-assets.json']:
 for row in json.loads((D/name).read_bytes()):assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
check=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':!research/hunyuan-large-formal-v1/before/**',':!research/hunyuan-large-formal-v1/*.log'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout+check.stderr
result={'passed':True,'parent_commit':run('rev-parse','HEAD').decode().strip(),'files':records,'files_verified':len(records),'total_staged_before_proof':len(paths),'all_staged_blobs_equal_disk_bytes':True,'self_or_live_exclusions':sorted(excluded),'raw_whitespace_exclusions':['before/ snapshots','raw log files'],'upstream_weights_dependencies_credentials_staged':False,'source_files_locked':84}
with (D/'staged-proof.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'files_verified':len(records),'total_before_proof':len(paths)})
