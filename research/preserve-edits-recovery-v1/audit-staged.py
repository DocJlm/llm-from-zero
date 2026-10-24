from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*a):return subprocess.check_output(['git',*a],cwd=R)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
names=git('diff','--cached','--name-only','-z').decode('utf8').strip('\0').split('\0')
allowed={'.gitignore','HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/reading/preserve-edits-recovery-v1.md','research/reading/preserve-edits-runtime-files-v1.jsonl','research/manifests/preserve-edits-recovery-v1.json','research/preserve-edits-recovery-acceptance-v1.json'}
for name in names:
    assert name in allowed or name.startswith(('labs/151-preserve-edits/','research/preserve-edits-recovery-v1/')),name
    assert not any(s.startswith('.pt') for s in Path(name).suffixes) and Path(name).suffix not in {'.pyc','.bin','.safetensors','.zip','.pdf'},name
p=subprocess.run(['git','cat-file','--batch'],cwd=R,input=''.join(':'+n+'\n' for n in names).encode('utf8'),capture_output=True);assert p.returncode==0
buf=p.stdout;offset=0;records=[]
for name in names:
    end=buf.index(b'\n',offset);head=buf[offset:end].split();assert head[1]==b'blob';n=int(head[2]);raw=buf[end+1:end+1+n];assert raw==(R/name).read_bytes(),name;offset=end+n+2;records.append({'path':name,'bytes':n,'sha256':hashlib.sha256(raw).hexdigest()})
assert offset==len(buf) and not git('diff','--name-only')
for name in ['final-draft-source-lock-v2.json','lab-file-index.json','cache-file-index.json']:
    for row in json.loads((D/name).read_bytes()):assert sha(R/row['path'])==row['sha256'],row['path']
for name,row in json.loads((D/'maintenance-preservation.json').read_bytes())['changes'].items():assert sha(R/name)==row['after_sha256'] and sha(D/'before'/name)==row['before_sha256']
style=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/preserve-edits-recovery-v1/before*/**',':(exclude)research/preserve-edits-recovery-v1/*.log',':(exclude)research/preserve-edits-recovery-v1/package-evidence/*.log',':(exclude)labs/151-preserve-edits/results/**/*.log'],cwd=R,capture_output=True,text=True,encoding='utf8');assert style.returncode==0,style.stdout
assert json.loads((D/'delivery-v1.status.json').read_bytes())['exit_code']==0
x={'passed':True,'files_checked':len(records),'bytes_checked':sum(r['bytes'] for r in records),'index_equals_worktree':True,'authored_whitespace_passed':True,'raw_logs_and_before_snapshots_preserved':True,'local_tensors_cache_dependencies_excluded':True,'files':records,'note':'Audit report/log/status staged afterwards, then all index blobs rechecked before commit.'}
with (D/'staged-audit.json').open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:x[k] for k in ['passed','files_checked','bytes_checked','index_equals_worktree','authored_whitespace_passed']})
