from pathlib import Path
import subprocess,hashlib,json,io
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
names=git('diff','--cached','--name-only','-z').decode().strip('\0').split('\0')
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/reading/hunyuan-video-code-v1.md','research/reading/hunyuan-video-code-files-v1.jsonl','research/manifests/hunyuan-video-code-v1.json','research/hunyuan-video-code-acceptance-v1.json'}
stream=io.BytesIO(subprocess.run(['git','cat-file','--batch'],cwd=R,input=''.join(':'+n+'\n' for n in names).encode(),stdout=subprocess.PIPE,check=True).stdout);rr=[]
for n in names:
    assert n in allowed or n.startswith('research/hunyuan-video-code-v1/'),n
    h=stream.readline().decode().split();assert h[1]=='blob';b=stream.read(int(h[2]));assert stream.read(1)==b'\n' and b==(R/n).read_bytes(),n
    assert Path(n).suffix not in ['.pt','.bin','.safetensors','.pdf','.png','.zip','.pyc'],n
    rr.append({'path':n,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
assert not stream.read() and not git('diff','--name-only')
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/hunyuan-video-code-v1/before/**',':(exclude)research/hunyuan-video-code-v1/*.log'],cwd=R,check=True)
assert json.loads((D/'delivery-v1.status.json').read_bytes())['exit_code']==0
accept=json.loads((R/'research/hunyuan-video-code-acceptance-v1.json').read_bytes())
for r in list(accept['evidence'].values())+[accept['preservation'],accept['maintenance']]:assert hashlib.sha256((R/r['path']).read_bytes()).hexdigest()==r['sha256']
out={'passed':True,'checked_files':len(rr),'checked_bytes':sum(r['bytes'] for r in rr),'index_equals_worktree':True,'only_intended_scope_staged':True,'authored_whitespace_passed':True,'preserved_before_and_command_logs_excluded_from_style_only':True,'files':rr,'note':'Audit report/log/status added after audit; final in-memory index equality verifies all files before commit.'}
with (D/'staged-audit.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:out[k] for k in ['passed','checked_files','checked_bytes','index_equals_worktree','authored_whitespace_passed']})
