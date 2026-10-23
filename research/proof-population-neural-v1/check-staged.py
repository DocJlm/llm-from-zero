"""Bind staged blobs to disk bytes without recursively hashing this proof file."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def run(*args):return subprocess.check_output(['git',*args],cwd=R)
allowed_exact={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/proof-population-neural-acceptance-v1.json','research/manifests/proof-population-neural-v1.json','research/reading/proof-population-neural-v1.md'}
prefixes=('labs/144-proof-population/','research/proof-population-neural-v1/')
excluded={'research/proof-population-neural-v1/staged-proof.json','research/proof-population-neural-v1/staged-v1.log','research/proof-population-neural-v1/staged-v1.status.json'}
paths={p.decode('utf8') for p in run('diff','--cached','--name-only','-z').split(b'\0') if p}
assert paths and all(p in allowed_exact or p.startswith(prefixes) for p in paths)
assert not run('diff','--name-only','-z'), 'Unstaged tracked changes remain'
index={}
for row in run('ls-files','-s','-z').split(b'\0'):
 if not row:continue
 meta,path=row.split(b'\t',1);mode,blob,stage=meta.decode().split();index[path.decode('utf8')]=(mode,blob,stage)
records=[]
for path in sorted(paths-excluded):
 p=R/path;data=p.read_bytes();mode,blob,stage=index[path];assert mode=='100644' and stage=='0'
 actual=hashlib.sha1(('blob '+str(len(data))+'\0').encode()+data).hexdigest();assert actual==blob,path
 assert p.suffix not in {'.pt','.pth','.safetensors'}
 assert '.references/' not in path and '/node_modules/' not in path and '/.venv' not in path
 records.append({'path':path,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'git_blob':blob})
for lock in ['lab-file-index.json','final-source-lock.json']:
 for row in json.loads((D/lock).read_text(encoding='utf8')):assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
check=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':!research/proof-population-neural-v1/before/**',':!research/proof-population-neural-v1/*.log'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout+check.stderr
result={'passed':True,'parent_commit':run('rev-parse','HEAD').decode().strip(),'scope':'Neural training stage, three lab documents and four maintenance files','files':records,'files_verified':len(records),'total_staged_files_before_proof':len(paths),'recursive_or_live_exclusions':sorted(excluded),'whitespace_check_exclusions':['raw prior snapshots in before/','raw .log evidence'],'whitespace_policy':'Accept CRLF line endings; still check blank-at-eol,blank-at-eof,space-before-tab','new_upstream_or_dependencies_staged':False,'all_staged_blobs_equal_disk_bytes':True}
with (D/'staged-proof.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'files_verified':len(records),'total_before_proof':len(paths)})
