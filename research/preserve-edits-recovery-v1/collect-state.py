from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/151-preserve-edits';W=R/'tmp/pe151-recovery-v1/outside/151-preserve-edits/w'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def tensor(p):return any(s.startswith('.pt') for s in p.suffixes)
local=[rec(p) for p in sorted(L.rglob('*')) if p.is_file() and tensor(p)]
for r in local:r['kind']='intentionally_mutated_fixture_may_not_be_loadable' if '/fixtures/' in r['path'] else 'own_checkpoint_or_raw_tensor'
external=[rec(p) for p in sorted(W.rglob('*')) if p.is_file() and tensor(p)]
query='\0'.join(r['path'] for r in local)+'\0';probe=subprocess.run(['git','check-ignore','--stdin','-z'],cwd=R,input=query.encode('utf8'),capture_output=True)
assert probe.returncode==0 and set(probe.stdout.decode('utf8').strip('\0').split('\0'))=={r['path'] for r in local}
save(D/'local-tensor-index.json',{'count':len(local),'bytes':sum(r['bytes'] for r in local),'all_ignored':True,'scope':'Own tensor files plus explicitly marked damaged negative fixtures; not all pt files represent valid tensors. Never treated as downloaded weights.','files':local})
save(D/'outside-tensor-index.json',{'count':len(external),'bytes':sum(r['bytes'] for r in external),'root':str(W),'files':external})
save(D/'lab-file-index.json',[rec(p) for p in sorted(L.rglob('*')) if p.is_file() and not tensor(p) and '__pycache__' not in p.parts])
sources=json.loads((D/'runtime-doc-sources.json').read_bytes())['files'];ledger=[json.loads(x) for x in (R/'research/reading/preserve-edits-runtime-files-v1.jsonl').read_bytes().splitlines()];lookup={r['path']:r for r in ledger};cache=[]
for r in sources:
    p=R/r['path'];assert sha(p)==r['sha256'];entry=lookup[r['path']];assert entry['sha256']==r['sha256']
    cache.append({**rec(p),'reading_status':entry['status'],'read_ranges':entry['ranges'],'source_url':r.get('url'),'installed_parent':r.get('installed_source')})
assert len(cache)==3;save(D/'cache-file-index.json',cache)
print({'local_pt_files_including_negative_fixtures':len(local),'outside_pt_files':len(external),'lab_non_tensor_files':len(json.loads((D/'lab-file-index.json').read_bytes())),'bounded_partial_sources':len(cache),'all_local_pt_ignored':True})
