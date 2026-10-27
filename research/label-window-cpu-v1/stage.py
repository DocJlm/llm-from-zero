from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
def read(p):return json.loads(p.read_bytes())
def git(*a,data=None,check=True):return subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.quotePath=false',*a],cwd=R,input=data,capture_output=True,check=check)
start=read(D/'start.json');assert git('rev-parse','HEAD').stdout.decode().strip()==start['parent_commit']
assert not git('diff','--cached','--name-only').stdout.strip()
assert read(D/'seal-v1.status.json')['exit_code']==0
lock=read(D/'check-lock.json')
for row in lock['files']:
    b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['path']
prefixes=['research/'+N+'/','labs/160-label-window/']
files=start['before_files']+[f'research/reading/{N}.md',f'research/manifests/{N}.json','research/label-window-cpu-acceptance-v1.json']
git('add','--',*prefixes,*files)
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0')
assert all(p in files or any(p.startswith(prefix) for prefix in prefixes) for p in paths)
assert not git('diff','--cached','--name-only','--','docs','tests').stdout.strip()
assert not git('ls-files','--','.references').stdout.strip()
assert git('ls-files','-s','-z','--','docs/zh-cn').stdout==(D/'docs-index.bin').read_bytes()
indexed=git('ls-files','-s','-z','--','labs').stdout
old=b''.join(x+b'\0' for x in indexed.split(b'\0') if x and not x.split(b'\t',1)[1].startswith(b'labs/160-label-window/'))
assert old==(D/'labs-index.bin').read_bytes()
assert len(indexed.rstrip(b'\0').split(b'\0'))==67176
for p in paths:
    assert Path(p).name.lower() not in {'auth.json','.env','credentials.json','id_rsa','id_ed25519'}
    assert not any(x in {'node_modules','.references','__pycache__'} or x.startswith('.venv') for x in Path(p).parts)
    assert (R/p).stat().st_size<50*1024*1024,p
test=git('-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check',check=False)
with (D/'staged-whitespace.log').open('xb') as f:f.write(test.stdout+test.stderr)
assert test.returncode==0,(test.stdout+test.stderr).decode('utf8')
result={'passed':True,'scope':'Lab160 original CPU package, research evidence and four existing maintenance files',
    'locked_files_rehashed':len(lock['files']),'staged_files_with_receipts':len(paths)+2,'old_doc_index_records':416,
    'old_Lab_index_records':67154,'new_Lab_index_records':22,'total_Lab_index_records':67176,
    'source_snapshots_tracked':False,'whitespace_exit_code':0,'staged_paths_before_receipts':paths}
with (D/'staging-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--',prefixes[0]+'staged-whitespace.log',prefixes[0]+'staging-check.json')
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0');assert len(paths)==result['staged_files_with_receipts']
hashes=git('hash-object','--stdin-paths',data=('\n'.join(paths)+'\n').encode()).stdout.decode().splitlines()
index={}
for row in git('ls-files','-s','-z').stdout.split(b'\0'):
    if row:
        spec,p=row.split(b'\t',1);index[p.decode()]=spec.decode().split()[1]
assert len(hashes)==len(paths) and all(index[p]==h for p,h in zip(paths,hashes))
print(json.dumps({k:v for k,v in result.items() if k!='staged_paths_before_receipts'}))
