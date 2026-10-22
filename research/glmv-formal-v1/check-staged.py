"""Verify the exact meaningful batch, immutable evidence, and maintenance preservation."""
from pathlib import Path
import ast,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
def git(*args):
 p=subprocess.run(['git',*args],cwd=R,capture_output=True);assert p.returncode==0,p.stderr;return p.stdout
paths=git('diff','--cached','--name-only','-z').decode().split('\0')[:-1]
assert len(paths)>=212
assert not any(p.startswith(('.references/','node_modules/','.venv','.playwright-cli/','docs/.vitepress/dist/')) for p in paths)
assert not any(p.startswith('labs/130-glmv-curriculum-sampling/') for p in paths)
assert all(p.startswith(('docs/','research/','tests/','output/playwright/glmv-formal/')) or p in ['HANDOFF.md','README.md'] for p in paths)
index={}
for row in git('ls-files','-s','-z').split(b'\0'):
 if not row:continue
 left,path=row.split(b'\t',1);mode,blob,stage=left.split();assert stage==b'0';index[path.decode()]=blob.decode()
files=[]
for name in paths:
 b=(R/name).read_bytes();sha=hashlib.sha256(b).hexdigest();blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert blob==index[name],name
 if name.endswith('.py') and '/before/' not in name:ast.parse(b.decode('utf-8'),filename=name)
 files.append({'path':name,'bytes':len(b),'sha256':sha,'git_blob_sha1':blob})
old=(O/'before/HANDOFF.md').read_bytes();new=(R/'HANDOFF.md').read_bytes();i=old.index(b'\n')+1
assert new.startswith(old[:i]) and new.endswith(old[i:])
assert hashlib.sha256(new[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert (R/'research/implementation-log.md').read_bytes().startswith((O/'before/research/implementation-log.md').read_bytes())
oldj=json.loads((O/'before/research/model-source-inbox.json').read_bytes());newj=json.loads((R/'research/model-source-inbox.json').read_bytes())
oldj['families']=[x for x in oldj['families'] if x['family']!='GLM'];newj['families']=[x for x in newj['families'] if x['family']!='GLM'];assert oldj==newj
for row in json.loads((O/'lab-before.json').read_bytes()):assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
assert not git('-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',
 ':(exclude)research/glmv-formal-v1/before/**',':(exclude)research/glmv-formal-v1/*.log',
 ':(exclude)research/glmv-formal-v1/package-check/*.log',':(exclude)research/glmv-formal-v1/model-built-before-font-fix.html')
for row in json.loads((O/'final-ui-source-lock.json').read_bytes()):assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
assert not git('diff','--name-only'), 'tracked unstaged edits exist'
report={'verified_staged_files':len(files),'files':files,'disk_and_index_match':True,
 'five_scientific_originals_unchanged':True,'handoff_history_and_log_prefix_preserved':True,
 'font_helper_and_config_included':all(p in paths for p in ['docs/.vitepress/font-preload.mjs','docs/.vitepress/config.mjs']),
 'evidence_policy':'raw logs, before snapshots and before-built HTML preserved rather than whitespace-normalized',
 'this_index_not_self_hashed':True}
(R/'research/glmv-formal-index-v1.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({k:v for k,v in report.items() if k!='files'},ensure_ascii=False))
