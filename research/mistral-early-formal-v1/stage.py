from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
def read(p):return json.loads(p.read_bytes())
def git(*a,data=None,check=True):return subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.quotePath=false',*a],cwd=R,input=data,capture_output=True,check=check)
start=read(D/'start.json');lock=read(D/'formal-lock.json');locked=sum([lock[k] for k in ['files','screenshots','evidence_files','maintenance_files']],[])
for row in locked:
 b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['path']
assert read(D/'seal-v1.status.json')['exit_code']==0
assert git('rev-parse','HEAD').stdout.decode().strip()==start['parent_commit'] and not git('diff','--cached','--name-only').stdout.strip()
prefixes=['research/'+N+'/','output/playwright/'+N+'/']
files=sorted({x['path'] for x in lock['files']+lock['maintenance_files']}|{f'research/reading/{N}.md',f'research/manifests/{N}.json','research/mistral-early-formal-acceptance-v1.json'})
git('add','--',*prefixes,*files)
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0')
assert all(p in files or any(p.startswith(prefix) for prefix in prefixes) for p in paths)
assert git('ls-files','-s','-z','--','labs').stdout==(D/'labs-index.bin').read_bytes()
assert not git('diff','--cached','--name-only','--','labs').stdout.strip()
def index(raw):return {row.split(b'\t',1)[1].decode():row.split(b'\t',1)[0] for row in raw.split(b'\0') if row}
before=index((D/'docs-index.bin').read_bytes());after=index(git('ls-files','-s','-z','--','docs/zh-cn').stdout)
assert len(before)==416 and len(after)==420
assert all(after[p]==spec for p,spec in before.items() if p not in start['append_only'])
assert set(after)-set(before)=={'docs/zh-cn/'+s+'.md' for s in start['slugs']}
assert not git('ls-files','--','.references').stdout.strip()
for p in paths:
 assert not any(x in {'node_modules','.references','__pycache__'} or x.startswith('.venv') for x in Path(p).parts)
 assert Path(p).name.lower() not in {'auth.json','.env','credentials.json','id_rsa','id_ed25519'}
 assert (R/p).stat().st_size<50*1024*1024,p
check=git('-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check',check=False)
with (D/'staged-whitespace.log').open('xb') as f:f.write(check.stdout+check.stderr)
assert check.returncode==0,(check.stdout+check.stderr).decode('utf8')
result={'passed':True,'locked_records_rehashed':len(locked),'staged_files_with_receipts':len(paths)+2,'old_Lab_records_unchanged':67176,'old_docs_exact':413,'old_docs_append_only':3,'new_pages':4,'whitespace_exit_code':0,'staged_paths_before_receipts':paths}
with (D/'staging-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--',prefixes[0]+'staged-whitespace.log',prefixes[0]+'staging-check.json')
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0');assert len(paths)==result['staged_files_with_receipts']
hashes=git('hash-object','--stdin-paths',data=('\n'.join(paths)+'\n').encode()).stdout.decode().splitlines();state=index(git('ls-files','-s','-z').stdout)
assert len(hashes)==len(paths) and all(state[p].decode().split()[1]==h for p,h in zip(paths,hashes))
print(json.dumps({k:v for k,v in result.items() if k!='staged_paths_before_receipts'}))
