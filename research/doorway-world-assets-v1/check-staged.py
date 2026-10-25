from pathlib import Path
import hashlib,json,re,subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
manifest=json.loads((R/'research/manifests/doorway-world-assets-v1.json').read_text('utf8'))
known={x['path']:x for x in manifest['new_lab_files']+manifest['changed_lab_files']}
weights={x['path']:x for x in manifest['own_copied_weight_files']}
paths=[p for p in subprocess.check_output(['git','diff','--cached','--name-only','-z'],cwd=R).decode().split('\0') if p]
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
         'research/manifests/doorway-world-assets-v1.json','research/reading/doorway-world-assets-v1.md','research/doorway-world-assets-acceptance-v1.json'}
assert paths and all(p in allowed or p.startswith('research/doorway-world-assets-v1/') or p in known for p in paths)
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==manifest['parent_commit']
index={}
for row in subprocess.check_output(['git','ls-files','-s','-z'],cwd=R).decode().split('\0'):
    if row:
        meta,name=row.split('\t',1);index[name]=meta.split()[1]
lint=[]
for name in paths:
    p=R/name;raw=p.read_bytes()
    assert not any(x in p.parts for x in ['.references','node_modules','local-checkpoints','__pycache__']),name
    assert len(raw)<50_000_000,name
    assert not name.endswith(('.pth','.safetensors','.pem','.key')),name
    if name.endswith('.pt'):
        assert name in weights and hashlib.sha256(raw).hexdigest()==weights[name]['sha256'],name
    if name in known:
        assert len(raw)==known[name]['bytes'] and hashlib.sha256(raw).hexdigest()==known[name]['sha256'],name
    assert index[name]==hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),name
    if p.suffix.lower() in {'.md','.json','.jsonl','.txt','.log','.py','.cjs'}:
        assert not re.search(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|sk-proj-[A-Za-z0-9_-]{30,}',raw),name
        if '/before/' not in name and not name.endswith('.log'):lint.append(name)
# Keep each command below the Windows argument limit.
chunks=[];chunk=[];length=0
for name in lint:
    if length+len(name)>12000:chunks.append(chunk);chunk=[];length=0
    chunk.append(name);length+=len(name)+3
if chunk:chunks.append(chunk)
for chunk in chunks:
    result=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--',*chunk],cwd=R,capture_output=True)
    assert result.returncode==0,result.stdout.decode(errors='replace')
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
assert len([p for p in paths if p in known])==len(known)
acceptance=json.loads((R/'research/doorway-world-assets-acceptance-v1.json').read_text('utf8'))
for row in acceptance['evidence']+manifest['files']:
    raw=(R/row['path']).read_bytes()
    assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],row['path']
assert acceptance['passed_asset_batch'] and not acceptance['whole_book_complete'] and not acceptance['public_release']
result={'passed':True,'staged_files':len(paths),'staged_bytes':sum((R/p).stat().st_size for p in paths),
        'new_Lab_files':len(manifest['new_lab_files']),'changed_Lab_files':len(manifest['changed_lab_files']),
        'copied_own_inference_weights':len(weights),'whitespace_checked_files':len(lint),'whitespace_command_batches':len(chunks),
        'acceptance_and_cached_sources_checked':len(acceptance['evidence'])+len(manifest['files']),
        'unexpected_secrets_or_upstream_weights':0,'unstaged_changes':0,
        'scope':'current batch before adding this check record; faithful before snapshots/raw logs excluded from whitespace lint'}
(D/'staged-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(result))
