from pathlib import Path
import json,subprocess,re,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
raw=subprocess.check_output(['git','diff','--cached','--name-only','-z'],cwd=R);paths=[x for x in raw.decode().split('\0') if x]
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md',
         'research/model-source-inbox.json','research/manifests/hunyuan-world-revisions-v1.json',
         'research/reading/hunyuan-world-revisions-v1.md','research/hunyuan-world-revisions-acceptance-v1.json'}
assert paths and all(p in allowed or p.startswith('research/hunyuan-world-revisions-v1/') for p in paths)
index={}
for row in subprocess.check_output(['git','ls-files','-s','-z'],cwd=R).decode().split('\0'):
    if row:
        meta,name=row.split('\t',1);index[name]=meta.split()[1]
for p in paths:
    assert not any(x in Path(p).parts for x in ['.references','node_modules','.venv-resolution','tmp','output','.playwright-cli']),p
    assert not p.endswith(('.pt','.pth','.safetensors','.pem','.key')),p
    assert (R/p).stat().st_size<50_000_000,p
    if Path(p).suffix.lower() in {'.md','.json','.jsonl','.txt','.log','.py','.mjs','.js','.vue'}:
        b=(R/p).read_bytes()
        assert not re.search(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|sk-proj-[A-Za-z0-9_-]{30,}',b),p
lint=[p for p in paths if '/before/' not in p and not p.endswith('.log') and not p.endswith('.png')]
result=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--',*lint],cwd=R,capture_output=True)
assert result.returncode==0,result.stdout.decode(errors='replace')
for p in paths:
    # Index and working-file bytes must agree before committing.
    staged=index[p]
    local=hashlib.sha1(b'blob '+str((R/p).stat().st_size).encode()+b'\0'+(R/p).read_bytes()).hexdigest()
    assert staged==local,p
unstaged=subprocess.check_output(['git','diff','--name-only'],cwd=R).decode().strip();assert not unstaged,unstaged
record={'passed':True,'staged_files':len(paths),'staged_bytes':sum((R/p).stat().st_size for p in paths),'whitespace_checked_files':len(lint),'excluded_from_whitespace':'faithful before snapshots, raw logs and PNG binaries','unexpected_secret_or_weight_files':0,'unstaged_changes':0,'scope':'current batch before adding this check record'}
(D/'staged-check.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(record))
