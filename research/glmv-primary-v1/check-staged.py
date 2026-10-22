"""Verify exact staged bytes and preserved maintenance, without rerunning CPU work."""
from pathlib import Path
import ast
import hashlib
import json
import subprocess

R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
def git(*args):
 p=subprocess.run(['git',*args],cwd=R,capture_output=True);assert p.returncode==0,p.stderr;return p.stdout
paths=git('diff','--cached','--name-only','-z').decode('utf-8').split('\0')[:-1]
assert paths and not any(p.startswith(('.references/','docs/','node_modules/','.venv')) for p in paths)
allowed=['labs/130-glmv-curriculum-sampling/','research/glmv-primary-v1/']
explicit={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/first-edition-remaining-20261021.md','research/acquire-glmv-primary-v1.py',
 'research/fetch-glmv-companions-v1.py','research/glmv-primary-acceptance-v1.json',
 'research/manifests/glmv-primary-v1.json','research/reading/glmv-primary-files-v1.jsonl',
 'research/reading/glmv-primary-v1.md','research/reading/glmv-v6-pages.jsonl'}
assert all(p in explicit or any(p.startswith(a) for a in allowed) for p in paths)
index={}
for row in git('ls-files','-s','-z').split(b'\0'):
 if not row:continue
 left,path=row.split(b'\t',1);mode,blob,stage=left.split();assert stage==b'0'
 index[path.decode('utf-8')]=blob.decode()
records=[]
for path in paths:
 raw=(R/path).read_bytes();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 assert blob==index[path],path
 if path.endswith('.py'):ast.parse(raw.decode(),filename=path)
 records.append({'path':path,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob_sha1':blob})
before=O/'before'
old=(before/'HANDOFF.md').read_bytes();new=(R/'HANDOFF.md').read_bytes();first=old.index(b'\n')+1
assert new.startswith(old[:first]) and new.endswith(old[first:])
assert new[-12558:]==old[-12558:]
assert (R/'research/implementation-log.md').read_bytes().startswith((before/'research/implementation-log.md').read_bytes())
oldj=json.loads((before/'research/model-source-inbox.json').read_bytes());newj=json.loads((R/'research/model-source-inbox.json').read_bytes())
oldj['families']=[x for x in oldj['families'] if x['family']!='GLM'];newj['families']=[x for x in newj['families'] if x['family']!='GLM']
assert oldj==newj
check=git('-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check',
          '--','.',':(exclude)research/glmv-primary-v1/before/**')
assert not check
report={'verified_staged_files':len(records),'files':records,'hashes_match_disk_and_index':True,
 'maintenance_preserved':True,'only_glm_inbox_object_changed':True,'source_cache_staged':False,
 'whitespace_policy':'CRLF recognized; unmodified before snapshots excluded',
 'earlier_unconfigured_check':'A plain git diff --check flagged preserved CR as trailing whitespace; configured cr-at-eol check passes without rewriting evidence.',
 'record_excludes_itself_and_is_added_afterward':True}
(O/'staged-byte-check.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'verified_staged_files':len(records),'hashes_match_disk_and_index':True,'maintenance_preserved':True}))
