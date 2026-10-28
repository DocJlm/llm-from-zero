from pathlib import Path
import hashlib,json,re,subprocess

R=Path(__file__).resolve().parents[2]; D=Path(__file__).resolve().parent; N=D.name
def read(p): return json.loads(p.read_bytes())
def git(*a,data=None,check=True):
    return subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.quotePath=false',*a],cwd=R,input=data,capture_output=True,check=check)
def index(raw): return {row.split(b'\t',1)[1].decode():row.split(b'\t',1)[0] for row in raw.split(b'\0') if row}

start=read(D/'start.json'); lock=read(D/'formal-lock.json')
locked=sum([lock[k] for k in ['files','screenshots','downloaded_artifacts','evidence_files','maintenance_files']],[])
for row in locked:
    b=(R/row['path']).read_bytes()
    assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['path']
assert read(D/'seal-v3.status.json')['exit_code']==0
assert git('rev-parse','HEAD').stdout.decode().strip()==start['parent_commit'] and not git('diff','--cached','--name-only').stdout.strip()
prefixes=['research/'+N+'/','output/playwright/'+N+'/']
files=sorted({x['path'] for x in lock['files']+lock['maintenance_files']}|
    {f'research/reading/{N}.md',f'research/manifests/{N}.json','research/ministral3-formal-acceptance-v1.json'})
git('add','--',*prefixes,*files)
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0')
assert all(p in files or any(p.startswith(prefix) for prefix in prefixes) for p in paths)
assert git('ls-files','-s','-z','--','labs').stdout==(D/'labs-index.bin').read_bytes()
assert not git('diff','--cached','--name-only','--','labs').stdout.strip()
before=index((D/'docs-index.bin').read_bytes()); after=index(git('ls-files','-s','-z','--','docs/zh-cn').stdout)
assert len(before)==420 and len(after)==423
assert all(after[p]==spec for p,spec in before.items() if p not in start['append_only'])
assert set(after)-set(before)=={'docs/zh-cn/'+s+'.md' for s in start['slugs']}
assert not git('ls-files','--','.references').stdout.strip()
for p in paths:
    assert not any(x in {'node_modules','.references','__pycache__'} or x.startswith('.venv') for x in Path(p).parts)
    assert Path(p).name.lower() not in {'auth.json','.env','credentials.json','id_rsa','id_ed25519'}
    assert (R/p).stat().st_size<50*1024*1024,p

strict='blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol'
check=git('-c','core.whitespace='+strict,'diff','--cached','--check',check=False)
with (D/'staged-whitespace.log').open('xb') as f: f.write(check.stdout+check.stderr)
exceptions=[]
if check.returncode:
    assert check.returncode==2
    for line in (check.stdout+check.stderr).decode('utf8').splitlines():
        if line in {'','+'}: continue
        match=re.fullmatch(r'(.+):(\d+): new blank line at EOF\.',line)
        assert match,line
        p=match[1]; assert p.startswith(prefixes[0]) and p.endswith('.log') and p in paths,p
        exceptions.append(p)
    exceptions=sorted(set(exceptions)); assert exceptions
rest=git('-c','core.whitespace='+strict,'diff','--cached','--check','--','.',*[':(exclude)'+p for p in exceptions],check=False)
raw=git('-c','core.whitespace=blank-at-eol,space-before-tab,cr-at-eol,-blank-at-eof','diff','--cached','--check','--',*exceptions,check=False) if exceptions else None
for label,result in [('staged-whitespace-strict-rest.log',rest),('staged-whitespace-raw-logs.log',raw)]:
    with (D/label).open('xb') as f:
        if result: f.write(result.stdout+result.stderr)
assert rest.returncode==0 and (raw is None or raw.returncode==0)
result={'passed':True,'locked_records_rehashed':len(locked),'staged_files_with_receipts':len(paths)+4,
    'old_Lab_records_unchanged':67198,'old_docs_exact':417,'old_docs_append_only':3,'new_pages':3,
    'initial_strict_whitespace_exit_code':check.returncode,'raw_logs_only_blank_EOF_exceptions':exceptions,
    'strict_other_files_exit_code':rest.returncode,'raw_logs_all_other_whitespace_exit_code':None if raw is None else raw.returncode,
    'raw_log_bytes_preserved':True,'staged_paths_before_receipts':paths}
with (D/'staging-check.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump(result,f,ensure_ascii=False,indent=2); f.write('\n')
git('add','--',*[prefixes[0]+p for p in ['staged-whitespace.log','staged-whitespace-strict-rest.log','staged-whitespace-raw-logs.log','staging-check.json']])
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0')
assert len(paths)==result['staged_files_with_receipts']
hashes=git('hash-object','--stdin-paths',data=('\n'.join(paths)+'\n').encode()).stdout.decode().splitlines()
state=index(git('ls-files','-s','-z').stdout)
assert len(hashes)==len(paths) and all(state[p].decode().split()[1]==h for p,h in zip(paths,hashes))
print(json.dumps({k:v for k,v in result.items() if k!='staged_paths_before_receipts'}))
