from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*a):return subprocess.check_output(['git',*a],cwd=R)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
names=git('diff','--cached','--name-only','-z').decode('utf8').strip('\0').split('\0')
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/reading/preserve-edits-core-v1.md','research/manifests/preserve-edits-core-v1.json','research/preserve-edits-core-acceptance-v1.json'}
for name in names:
    assert name in allowed or name.startswith(('research/preserve-edits-core-v1/','labs/151-preserve-edits/')),name
    assert Path(name).suffix not in {'.pt','.pyc','.safetensors','.bin','.zip','.pdf'},name
query=''.join(':'+n+'\n' for n in names).encode('utf8');p=subprocess.run(['git','cat-file','--batch'],cwd=R,input=query,capture_output=True);assert p.returncode==0
buf=p.stdout;offset=0;records=[]
for name in names:
    newline=buf.index(b'\n',offset);header=buf[offset:newline].split();assert header[1]==b'blob',header;n=int(header[2]);content=buf[newline+1:newline+1+n];assert content==(R/name).read_bytes(),name
    assert buf[newline+1+n:newline+2+n]==b'\n';offset=newline+2+n;records.append({'path':name,'bytes':n,'sha256':hashlib.sha256(content).hexdigest()})
assert offset==len(buf) and not git('diff','--name-only')
for index in ['lab-file-index.json','final-draft-source-lock.json']:
    for row in json.loads((D/index).read_bytes()):assert sha(R/row['path'])==row['sha256'],row['path']
check=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/preserve-edits-core-v1/before/**',':(exclude)research/preserve-edits-core-v1/before-corrections/**',':(exclude)research/preserve-edits-core-v1/*.log',':(exclude)research/preserve-edits-core-v1/package-commands/**'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout
assert json.loads((D/'delivery-v1.status.json').read_bytes())['exit_code']==0
out={'passed':True,'checked_files':len(records),'checked_bytes':sum(x['bytes'] for x in records),'staged_equals_worktree':True,'authored_whitespace_passed':True,'old_snapshots_raw_process_logs_kept_exact':True,'files':records,'note':'Audit report/log/status staged afterwards; final batch blob equality rechecked before commit.'}
with (D/'staged-audit.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:out[k] for k in ['passed','checked_files','checked_bytes','staged_equals_worktree','authored_whitespace_passed']})
