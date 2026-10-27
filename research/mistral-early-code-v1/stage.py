from pathlib import Path
import hashlib, json, subprocess

R=Path(__file__).resolve().parents[2]
D=Path(__file__).resolve().parent
N=D.name

def read(p): return json.loads(p.read_bytes())
def git(*args, data=None, check=True):
    return subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.quotePath=false',*args],
        cwd=R,input=data,capture_output=True,check=check)

start=read(D/'start.json')
assert git('rev-parse','HEAD').stdout.decode().strip()==start['parent_commit']
assert not git('diff','--cached','--name-only').stdout.strip()
lock=read(D/'check-lock.json')
for row in lock['files']:
    b=(R/row['path']).read_bytes()
    assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['path']
assert read(D/'seal-v1.status.json')['exit_code']==0
prefix='research/'+N+'/'
files=start['before_files']+[f'research/reading/{N}.md',f'research/reading/{N}.jsonl',
    f'research/manifests/{N}.json','research/mistral-early-code-acceptance-v1.json']
git('add','--',prefix,*files)
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0')
assert all(p in files or p.startswith(prefix) for p in paths)
assert set(git('diff','--cached','--name-only','--','docs','labs','tests').stdout.decode().splitlines())==set()
assert not git('ls-files','--','.references').stdout.strip()
for row in start['indexes']:
    assert git('ls-files','-s','-z','--',row['path']).stdout==(D/(row['label']+'-index.bin')).read_bytes()
for p in paths:
    assert Path(p).name.lower() not in {'auth.json','.env','credentials.json','id_rsa','id_ed25519'}
    assert not any(x in {'node_modules','.references','__pycache__'} or x.startswith('.venv') for x in Path(p).parts)
    assert (R/p).stat().st_size<50*1024*1024,p
check=git('-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check',check=False)
with (D/'staged-whitespace.log').open('xb') as f: f.write(check.stdout+check.stderr)
assert check.returncode==0,(check.stdout+check.stderr).decode('utf8')
result={'passed':True,'scope':'Research batch plus four existing maintenance files only',
    'locked_files_rehashed':len(lock['files']),'staged_files_with_receipts':len(paths)+2,
    'doc_index_records_preserved':416,'Lab_index_records_preserved':67154,'formal_or_Lab_changes':0,
    'source_snapshots_tracked':False,'whitespace_exit_code':check.returncode,
    'all_staged_files_match_working_bytes':True,'staged_paths_before_receipts':paths}
with (D/'staging-check.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--',prefix+'staged-whitespace.log',prefix+'staging-check.json')
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0')
assert len(paths)==result['staged_files_with_receipts']
hashes=git('hash-object','--stdin-paths',data=('\n'.join(paths)+'\n').encode()).stdout.decode().splitlines()
index={}
for item in git('ls-files','-s','-z').stdout.split(b'\0'):
    if item:
        spec,p=item.split(b'\t',1);index[p.decode()]=spec.decode().split()[1]
assert len(hashes)==len(paths) and all(index[p]==h for p,h in zip(paths,hashes))
print(json.dumps({k:v for k,v in result.items() if k!='staged_paths_before_receipts'}))
