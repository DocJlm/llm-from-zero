from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
def read(p):return json.loads(p.read_bytes())
def git(*a,data=None,check=True):return subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.quotePath=false',*a],cwd=R,input=data,capture_output=True,check=check)
start=read(D/'start.json');lock=read(D/'check-lock.json')
for row in lock['files']+lock['source_files']:
 b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['path']
assert read(D/'seal-v1.status.json')['exit_code']==0
assert git('rev-parse','HEAD').stdout.decode().strip()==start['parent_commit'] and not git('diff','--cached','--name-only').stdout.strip()
prefix='research/'+N+'/'
files=start['before_files']+[f'research/reading/{N}.md',f'research/reading/{N}.jsonl',f'research/manifests/{N}.json','research/mistral-general-primary-acceptance-v1.json']
git('add','--',prefix,*files)
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0')
assert all(p in files or p.startswith(prefix) for p in paths)
for name,rel in [('docs','docs/zh-cn'),('labs','labs')]:
 assert git('ls-files','-s','-z','--',rel).stdout==(D/(name+'-index.bin')).read_bytes()
 assert not git('diff','HEAD','--name-only','--',rel).stdout.strip()
assert not git('ls-files','--','.references').stdout.strip()
for p in paths:
 assert not any(x in {'node_modules','.references','__pycache__'} or x.startswith('.venv') for x in Path(p).parts)
 assert Path(p).name.lower() not in {'auth.json','.env','credentials.json','id_rsa','id_ed25519'}
 assert (R/p).stat().st_size<50*1024*1024,p
check=git('-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check',check=False)
with (D/'staged-whitespace.log').open('xb') as f:f.write(check.stdout+check.stderr)
assert check.returncode==0,(check.stdout+check.stderr).decode('utf8')
result={'passed':True,'staged_files_with_receipts':len(paths)+2,'research_lock_records_rehashed':len(lock['files']),
 'source_records_rehashed':len(lock['source_files']),'old_docs_unchanged':423,'old_Lab_records_unchanged':67198,
 'source_snapshots_staged':False,'whitespace_exit_code':0,'staged_paths_before_receipts':paths}
with (D/'staging-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--',prefix+'staged-whitespace.log',prefix+'staging-check.json')
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0');assert len(paths)==result['staged_files_with_receipts']
hashes=git('hash-object','--stdin-paths',data=('\n'.join(paths)+'\n').encode()).stdout.decode().splitlines()
state={row.split(b'\t',1)[1].decode():row.split(b'\t',1)[0].decode().split()[1] for row in git('ls-files','-s','-z').stdout.split(b'\0') if row}
assert len(hashes)==len(paths) and all(state[p]==h for p,h in zip(paths,hashes))
print(json.dumps({k:v for k,v in result.items() if k!='staged_paths_before_receipts'}))
