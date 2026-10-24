from pathlib import Path
import subprocess,hashlib,json,io
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
names=git('diff','--cached','--name-only','-z').decode().strip('\0').split('\0')
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/reading/turning-boat-core-v1.md','research/manifests/turning-boat-core-v1.json','research/turning-boat-core-acceptance-v1.json'}
stream=io.BytesIO(subprocess.run(['git','cat-file','--batch'],cwd=R,input=''.join(':'+n+'\n' for n in names).encode(),stdout=subprocess.PIPE,check=True).stdout);rows=[]
lab_expected={r['path']:r for r in json.loads((D/'lab-file-index.json').read_bytes())};lab_seen=set()
for name in names:
    assert name in allowed or name.startswith(('research/turning-boat-core-v1/','labs/152-turning-boat/')),name
    h=stream.readline().decode().split();assert h[1]=='blob';b=stream.read(int(h[2]));assert stream.read(1)==b'\n' and b==(R/name).read_bytes(),name
    assert Path(name).suffix in ['.py','.md','.json','.jsonl','.log','.png','.gif'],name
    if Path(name).suffix in ['.png','.gif']:assert name.startswith('labs/152-turning-boat/'),name
    row={'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()};rows.append(row)
    if name.startswith('labs/152-turning-boat/'):
        assert row==lab_expected[name],name;lab_seen.add(name)
assert lab_seen==set(lab_expected)
assert not stream.read() and not git('diff','--name-only')
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/turning-boat-core-v1/before/**',':(exclude)research/turning-boat-core-v1/*.log'],cwd=R,check=True)
assert json.loads((D/'delivery-v1.status.json').read_bytes())['exit_code']==0
accept=json.loads((R/'research/turning-boat-core-acceptance-v1.json').read_bytes())
for row in list(accept['evidence'].values())+[accept['preservation'],accept['maintenance']]:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
report={'passed':True,'checked_files':len(rows),'checked_bytes':sum(r['bytes'] for r in rows),'index_equals_worktree':True,'only_intended_scope_staged':True,'authored_whitespace_passed':True,'preserved_before_and_logs_excluded_from_style_only':True,'files':rows,'note':'Audit outputs appended after this audit; verify their blobs and an empty unstaged diff before commit.'}
with (D/'staged-audit.json').open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:report[k] for k in ['passed','checked_files','checked_bytes','index_equals_worktree','authored_whitespace_passed']})
