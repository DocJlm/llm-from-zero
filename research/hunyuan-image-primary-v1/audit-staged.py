from pathlib import Path
import subprocess,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
paths=git('diff','--cached','--name-only','-z').decode('utf8').strip('\0').split('\0')
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/reading/hunyuan-image-primary-files-v1.jsonl','research/reading/hunyuan-image-primary-v1.md','research/manifests/hunyuan-image-primary-v1.json','research/hunyuan-image-primary-acceptance-v1.json'}
records=[]
for name in paths:
    assert name in allowed or name.startswith('research/hunyuan-image-primary-v1/'),name
    content=git('show',':'+name);p=R/name;assert content==p.read_bytes(),name
    assert p.suffix not in {'.pt','.bin','.safetensors','.pdf','.png','.zip','.pyc'},name
    records.append({'path':name,'bytes':len(content),'sha256':hashlib.sha256(content).hexdigest()})
assert not git('diff','--name-only')
all_check=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check'],cwd=R,capture_output=True,text=True,encoding='utf8')
issues=[x for x in all_check.stdout.splitlines() if ': new blank line at EOF.' in x or ': trailing whitespace.' in x or ': space before tab in indent.' in x]
assert len(issues)==1 and 'before-format/research/implementation-log.md' in issues[0],issues
scoped=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/hunyuan-image-primary-v1/before/**',':(exclude)research/hunyuan-image-primary-v1/before-format/**'],cwd=R,capture_output=True,text=True,encoding='utf8')
assert scoped.returncode==0,scoped.stdout
accept=json.loads((R/'research/hunyuan-image-primary-acceptance-v1.json').read_bytes())
for item in accept['evidence'].values():assert hashlib.sha256((R/item['path']).read_bytes()).hexdigest()==item['sha256']
assert json.loads((D/'delivery-v1.status.json').read_bytes())['exit_code']==0
out={'passed':True,'checked_index_files':len(records),'checked_bytes':sum(x['bytes'] for x in records),'index_equals_worktree':True,'scope_excludes_all_upstream_snapshots_weights_dependencies':True,'Windows_CRLF_logs_preserved':True,'whitespace_note':'Unconfigured git diff --cached --check flags CRLF as trailing whitespace. With cr-at-eol, one pre-format backup blank EOF remains; exact-byte evidence intentionally preserved. All current authored/maintenance files pass.','historical_whitespace_exception':issues,'authored_whitespace_check_passed':True,'files':records,'note':'This audit report and its run log/status are staged after this check; a final index equality check follows before commit.'}
with (D/'staged-audit.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:out[k] for k in ['passed','checked_index_files','checked_bytes','index_equals_worktree','authored_whitespace_check_passed']})
