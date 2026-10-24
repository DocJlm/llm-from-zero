from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*a):return subprocess.check_output(['git',*a],cwd=R)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/reading/hunyuan-image-code-files-v1.jsonl','research/reading/hunyuan-image-code-v1.md','research/manifests/hunyuan-image-code-v1.json','research/hunyuan-image-code-acceptance-v1.json'}
paths=git('diff','--cached','--name-only','-z').decode('utf8').strip('\0').split('\0');records=[]
for name in paths:
    assert name in allowed or name.startswith('research/hunyuan-image-code-v1/'),name
    p=R/name;content=git('show',':'+name);assert content==p.read_bytes(),name
    assert p.suffix not in {'.pt','.bin','.safetensors','.pdf','.png','.zip','.pyc'},name
    records.append({'path':name,'bytes':len(content),'sha256':hashlib.sha256(content).hexdigest()})
assert not git('diff','--name-only')
assert not git('diff','HEAD','--name-only','--','docs','labs','tests','package.json','package-lock.json','.gitignore')
check=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/hunyuan-image-code-v1/before/**',':(exclude)research/hunyuan-image-code-v1/before-format/**',':(exclude)research/hunyuan-image-code-v1/*.log'],cwd=R,capture_output=True,text=True,encoding='utf8')
assert check.returncode==0,check.stdout
for name in ['final-draft-source-lock-v2.json','cache-file-index.json']:
    for item in json.loads((D/name).read_bytes()):assert sha(R/item['path'])==item['sha256'],item['path']
accept=json.loads((R/'research/hunyuan-image-code-acceptance-v1.json').read_bytes())
for item in accept['evidence'].values():assert sha(R/item['path'])==item['sha256']
assert json.loads((D/'delivery-v1.status.json').read_bytes())['exit_code']==0
maint=json.loads((D/'maintenance-preservation.json').read_bytes())
for name,item in maint['changes'].items():
    assert sha(R/name)==item['after_sha256']
    assert sha(D/'before'/name)==item['before_sha256']
out={'passed':True,'checked_index_files':len(records),'checked_bytes':sum(x['bytes'] for x in records),'index_equals_worktree':True,'authored_whitespace_check_passed':True,'Windows_CRLF_logs_preserved':True,'upstream_weights_dependencies_excluded':True,'files':records,'scope_note':'Audit report/log/status staged afterwards and final index equality rechecked before commit. Before snapshots and raw process logs kept byte-exact and excluded only from whitespace style checking; blob/hash checks still cover them.'}
with (D/'staged-audit.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:out[k] for k in ['passed','checked_index_files','checked_bytes','index_equals_worktree','authored_whitespace_check_passed']})
