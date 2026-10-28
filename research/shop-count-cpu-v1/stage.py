from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def git(*a,data=None,check=True):return subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.quotePath=false',*a],cwd=R,input=data,capture_output=True,check=check)
start=read(D/'start.json');lock=read(D/'check-lock.json')
for x in lock['files']:
 b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
assert read(D/'seal-v1.status.json')['exit_code']==0
assert git('rev-parse','HEAD').stdout.decode().strip()==start['parent_commit'] and not git('diff','--cached','--name-only').stdout.strip()
files=sorted({x['path'] for x in lock['files']}|{(D/n).relative_to(R).as_posix() for n in ['check-lock.json','seal-v1.log','seal-v1.status.json']})
assert not any('/tmp/' in p for p in files)
git('add','--',*files)
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0');assert set(paths)==set(files)
assert git('ls-files','-s','-z','--','docs/zh-cn').stdout==(D/'docs-index.bin').read_bytes()
def index(b):return {row.split(b'\t',1)[1].decode():row.split(b'\t',1)[0] for row in b.split(b'\0') if row}
old=index((D/'labs-index.bin').read_bytes());new=index(git('ls-files','-s','-z','--','labs').stdout)
assert len(old)==67176 and len(new)==67198 and all(new[p]==v for p,v in old.items())
assert len(set(new)-set(old))==22 and all(p.startswith('labs/161-shop-count/') for p in set(new)-set(old))
assert not git('ls-files','--','.references').stdout.strip()
for p in paths:
 assert not any(x in {'node_modules','.references','__pycache__','tmp'} or x.startswith('.venv') for x in Path(p).parts)
 assert Path(p).name.lower() not in {'auth.json','.env','credentials.json','id_rsa','id_ed25519'} and (R/p).stat().st_size<50*1024*1024
w=git('-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check',check=False)
with (D/'staged-whitespace.log').open('xb') as f:f.write(w.stdout+w.stderr)
assert w.returncode==0,(w.stdout+w.stderr).decode('utf8')
result={'passed':True,'locked_records_rehashed':len(lock['files']),'staged_files_with_receipts':len(paths)+2,'old_docs_unchanged':420,
 'old_Lab_records_unchanged':67176,'new_Lab_files':22,'Lab_records_after':67198,'whitespace_exit_code':0,'staged_paths_before_receipts':paths}
with (D/'staging-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--',str((D/'staged-whitespace.log').relative_to(R)),str((D/'staging-check.json').relative_to(R)))
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0');assert len(paths)==result['staged_files_with_receipts']
hashes=git('hash-object','--stdin-paths',data=('\n'.join(paths)+'\n').encode()).stdout.decode().splitlines();state=index(git('ls-files','-s','-z').stdout)
assert len(hashes)==len(paths) and all(state[p].decode().split()[1]==h for p,h in zip(paths,hashes))
print(json.dumps({k:v for k,v in result.items() if k!='staged_paths_before_receipts'}))
