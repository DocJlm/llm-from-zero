from pathlib import Path
import argparse,hashlib,json,re,subprocess,zipfile
p=argparse.ArgumentParser();p.add_argument('--record',action='store_true');args=p.parse_args()
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
manifest=read(R/'research/manifests/hunyuan-mt-formal-v1.json');integration=read(D/'integration.json')
known={r['path']:r for k in ['pages','runtime_files','public_files','screenshots'] for r in manifest[k]};known[manifest['test']['path']]=manifest['test']
for r in integration['backlinks']:known[r['path']]={'path':r['path'],'sha256':r['after_sha256'],'bytes':(R/r['path']).stat().st_size}
paths=[p for p in subprocess.check_output(['git','diff','--cached','--name-only','-z'],cwd=R).decode().split('\0') if p]
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
         'research/manifests/hunyuan-mt-formal-v1.json','research/reading/hunyuan-mt-formal-v1.md','research/hunyuan-mt-formal-acceptance-v1.json'}
assert paths and all(p in allowed or p.startswith('research/hunyuan-mt-formal-v1/') or p in known for p in paths)
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==manifest['parent_commit']
snapshots=0
for p in (D/'before').rglob('*'):
    if p.is_file():
        rel=p.relative_to(D/'before').as_posix()
        assert p.read_bytes()==subprocess.check_output(['git','show',manifest['parent_commit']+':'+rel],cwd=R),rel
        snapshots+=1
assert snapshots==11
index={}
for row in subprocess.check_output(['git','ls-files','-s','-z'],cwd=R).decode().split('\0'):
    if row:meta,name=row.split('\t',1);index[name]=meta.split()[1]
lint=[];zips=[]
for name in paths:
    p=R/name;raw=p.read_bytes()
    assert not any(x in p.parts for x in ['.references','node_modules','local-checkpoints','__pycache__']),name
    assert len(raw)<100_000_000 and not name.endswith(('.pt','.pth','.safetensors','.pem','.key')),name
    if name in known:assert len(raw)==known[name]['bytes'] and hashlib.sha256(raw).hexdigest()==known[name]['sha256'],name
    assert index[name]==hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),name
    if p.suffix.lower() in {'.md','.json','.jsonl','.txt','.log','.py','.mjs','.js','.vue'}:
        assert not re.search(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|sk-proj-[A-Za-z0-9_-]{30,}',raw),name
        if '/before/' not in name and not name.endswith('.log'):lint.append(name)
    if p.suffix=='.zip':zips.append(p)
weights={r['sha256'] for r in manifest['old_Lab_locks'] if r['path'].endswith('.pt')}
assert len(zips)==3
archived_own_weights=0
for p in zips:
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        for n in z.namelist():
            parts=Path(n).parts;assert not any(x in parts for x in ['.references','node_modules','local-checkpoints','__pycache__','.env'])
            if n.endswith('.pt'):assert hashlib.sha256(z.read(n)).hexdigest() in weights;archived_own_weights+=1
assert archived_own_weights==7
chunks=[];chunk=[];length=0
for name in lint:
    if length+len(name)>12000:chunks.append(chunk);chunk=[];length=0
    chunk.append(name);length+=len(name)+3
if chunk:chunks.append(chunk)
for chunk in chunks:
    r=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--',*chunk],cwd=R,capture_output=True)
    assert r.returncode==0,r.stdout.decode(errors='replace')
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
assert not subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=R).strip()
assert set(known)<=set(paths)
acceptance=read(R/'research/hunyuan-mt-formal-acceptance-v1.json')
for row in acceptance['evidence']:
    raw=(R/row['path']).read_bytes();assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],row['path']
assert acceptance['passed_formal_local_acceptance'] and not acceptance['whole_book_complete'] and not acceptance['public_release']
result={'passed':True,'staged_files':len(paths),'staged_bytes':sum((R/p).stat().st_size for p in paths),'locked_formal_files':len(known),
        'before_snapshots_match_parent':snapshots,
        'archives':len(zips),'archived_own_weight_copies':archived_own_weights,'whitespace_checked_files':len(lint),'whitespace_command_batches':len(chunks),
        'acceptance_records_checked':len(acceptance['evidence']),'unexpected_secrets_or_upstream_weights':0,'unstaged_changes':0,
        'scope':'current batch before adding this check record; faithful before snapshots/raw logs excluded from whitespace lint'}
if args.record:(D/'staged-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps(result))
