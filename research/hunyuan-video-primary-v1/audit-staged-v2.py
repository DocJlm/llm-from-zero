from pathlib import Path
import subprocess,hashlib,json,io
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
names=git('diff','--cached','--name-only','-z').decode().strip('\0').split('\0')
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/reading/hunyuan-video-primary-v1.md','research/reading/hunyuan-video-primary-files-v1.jsonl','research/reading/hunyuan-video-v6-pages-v1.jsonl','research/reading/hunyuan-video15-v2-pages-v1.jsonl','research/manifests/hunyuan-video-primary-v1.json','research/hunyuan-video-primary-acceptance-v1.json'}
proc=subprocess.run(['git','cat-file','--batch'],cwd=R,input=''.join(':'+name+'\n' for name in names).encode(),stdout=subprocess.PIPE,check=True);stream=io.BytesIO(proc.stdout);records=[]
for name in names:
    assert name in allowed or name.startswith('research/hunyuan-video-primary-v1/'),name
    header=stream.readline().decode().split();assert header[1]=='blob',header;data=stream.read(int(header[2]));assert stream.read(1)==b'\n';assert data==(R/name).read_bytes(),name
    assert Path(name).suffix not in ['.pt','.bin','.safetensors','.pdf','.png','.zip','.pyc'],name
    records.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
assert not stream.read();assert not git('diff','--name-only')
scoped=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/hunyuan-video-primary-v1/before/**',':(exclude)research/hunyuan-video-primary-v1/*.log',':(exclude)research/hunyuan-video-primary-v1/corrections/**'],cwd=R,capture_output=True,text=True,encoding='utf8');assert scoped.returncode==0,scoped.stdout
assert json.loads((D/'delivery-v2.status.json').read_bytes())['exit_code']==0
accept=json.loads((R/'research/hunyuan-video-primary-acceptance-v1.json').read_bytes())
for r in list(accept['evidence'].values())+[accept['preservation'],accept['maintenance']]:assert hashlib.sha256((R/r['path']).read_bytes()).hexdigest()==r['sha256']
out={'passed':True,'files':records,'checked_files':len(records),'checked_bytes':sum(r['bytes'] for r in records),'index_equals_worktree':True,'only_intended_scope_staged':True,'authored_whitespace_passed':True,'preserved_before_snapshots_and_raw_command_logs_excluded_from_style_only':True,'upstream_snapshots_weights_dependencies_excluded':True,'note':'Audit report/log/status are added after this audit; final in-memory index comparison verifies all files before commit.'}
with (D/'staged-audit.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:out[k] for k in ['passed','checked_files','checked_bytes','index_equals_worktree','authored_whitespace_passed']})
