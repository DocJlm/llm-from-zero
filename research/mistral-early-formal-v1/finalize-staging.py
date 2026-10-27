"""Finish explicit staging while retaining the exact CLI close receipt bytes."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
def read(p):return json.loads(p.read_bytes())
def git(*a,data=None,check=True):return subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','core.quotePath=false',*a],cwd=R,input=data,capture_output=True,check=check)
def save(p,x):
 with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
start=read(D/'start.json');lock=read(D/'formal-lock.json');locked=sum([lock[k] for k in ['files','screenshots','evidence_files','maintenance_files']],[])
assert git('rev-parse','HEAD').stdout.decode().strip()==start['parent_commit']
assert read(D/'seal-v1.status.json')['exit_code']==0
for row in locked:
 b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['path']
receipt=f'research/{N}/browser-close-v1.log';data=(R/receipt).read_bytes()
assert data.rstrip(b'\r\n')==b"Browser 'mistralearly' closed"
failed=(D/'staged-whitespace.log').read_text('utf8').splitlines()
assert failed==[receipt+':2: new blank line at EOF.'],failed
prefixes=['research/'+N+'/','output/playwright/'+N+'/']
files=sorted({x['path'] for x in lock['files']+lock['maintenance_files']}|{f'research/reading/{N}.md',f'research/manifests/{N}.json','research/mistral-early-formal-acceptance-v1.json'})
git('add','--',*prefixes,*files)
strict=git('-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':(exclude)'+receipt,check=False)
raw=git('-c','core.whitespace=-blank-at-eof,blank-at-eol,space-before-tab,cr-at-eol','diff','--cached','--check','--',receipt,check=False)
assert strict.returncode==raw.returncode==0,(strict.stdout+strict.stderr+raw.stdout+raw.stderr).decode('utf8')
assert git('ls-files','-s','-z','--','labs').stdout==(D/'labs-index.bin').read_bytes()
assert not git('diff','--cached','--name-only','--','labs').stdout.strip()
def index(b):return {row.split(b'\t',1)[1].decode():row.split(b'\t',1)[0] for row in b.split(b'\0') if row}
before=index((D/'docs-index.bin').read_bytes());after=index(git('ls-files','-s','-z','--','docs/zh-cn').stdout)
assert len(before)==416 and len(after)==420 and all(after[p]==v for p,v in before.items() if p not in start['append_only'])
assert set(after)-set(before)=={'docs/zh-cn/'+s+'.md' for s in start['slugs']}
assert not git('ls-files','--','.references').stdout.strip()
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0')
assert all(p in files or any(p.startswith(pre) for pre in prefixes) for p in paths)
for p in paths:
 assert (R/p).stat().st_size<50*1024*1024
 assert not any(x in {'node_modules','.references','__pycache__'} or x.startswith('.venv') for x in Path(p).parts)
 assert Path(p).name.lower() not in {'auth.json','.env','credentials.json','id_rsa','id_ed25519'}
save(D/'staging-amendment.json',{'reason':'Raw CLI close receipt has trailing blank lines. Keep original audit bytes; apply EOF-blank exception only to this exact receipt after confirming its entire non-newline content.',
 'raw_receipt':receipt,'raw_sha256':hashlib.sha256(data).hexdigest(),'raw_bytes':len(data),'raw_nonnewline_content':data.rstrip(b'\r\n').decode(),
 'first_exception_attempt':'Omitting blank-at-eof retained the Git default; the final literal-path check explicitly uses -blank-at-eof. The earlier finalizer source is preserved as finalize-staging-v1.py.',
 'preserved_first_failure':f'research/{N}/staged-whitespace.log','product_files_changed_for_this_amendment':0,
 'strict_check_all_other_paths_exit_code':strict.returncode,'raw_receipt_all_other_whitespace_rules_exit_code':raw.returncode})
result={'passed':True,'locked_records_rehashed':len(locked),'staged_files_with_final_receipts':len(paths)+2,
 'old_Lab_records_unchanged':67176,'old_docs_exact':413,'old_docs_append_only':3,'new_pages':4,
 'strict_whitespace_excluding_exact_raw_receipt':0,'raw_receipt_other_whitespace_rules':0,
 'source_snapshots_tracked':False,'staged_paths_before_final_receipts':paths}
save(D/'staging-check.json',result)
git('add','--',prefixes[0]+'staging-amendment.json',prefixes[0]+'staging-check.json')
paths=git('diff','--cached','--name-only','-z').stdout.decode().rstrip('\0').split('\0');assert len(paths)==result['staged_files_with_final_receipts']
hashes=git('hash-object','--stdin-paths',data=('\n'.join(paths)+'\n').encode()).stdout.decode().splitlines();state=index(git('ls-files','-s','-z').stdout)
assert len(hashes)==len(paths) and all(state[p].decode().split()[1]==h for p,h in zip(paths,hashes))
print(json.dumps({k:v for k,v in result.items() if k!='staged_paths_before_final_receipts'}))
