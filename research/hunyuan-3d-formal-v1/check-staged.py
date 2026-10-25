from pathlib import Path
import json,hashlib,subprocess,ast,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args,**kw):return subprocess.check_output(['git',*args],cwd=R,**kw)
parent=read(D/'start.json')['parent_commit'];assert git('rev-parse','HEAD').decode().strip()==parent
paths=[x for x in git('diff','--cached','--name-only','-z').decode('utf8').split('\0') if x];assert paths,'Wait for git add terminal'
manifest=read(R/'research/manifests/hunyuan-3d-formal-v1.json');formal={x['path'] for x in manifest['formal_source_files']}
assets={'docs/public/labs/154-star-surface/'+x['path'] for x in manifest['assets']['assets']}|{'docs/public/labs/154-star-surface/SHA256SUMS.txt'}
allowed=formal|assets|{'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/reading/hunyuan-3d-formal-v1.md','research/manifests/hunyuan-3d-formal-v1.json','research/hunyuan-3d-formal-acceptance-v1.json'}
assert allowed.issubset(paths)
for rel in paths:assert rel in allowed or rel.startswith('research/hunyuan-3d-formal-v1/'),rel
raw=git('cat-file','--batch',input=''.join(':'+p+'\n' for p in paths).encode('utf8'));offset=0
for rel in paths:
    end=raw.index(b'\n',offset);head=raw[offset:end].rsplit(b' ',2);assert len(head)==3 and head[1]==b'blob',rel
    size=int(head[2]);start=end+1;assert raw[start:start+size]==(R/rel).read_bytes(),rel;offset=start+size+1
assert offset==len(raw)
subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',
 ':(exclude)research/hunyuan-3d-formal-v1/before/**',':(exclude)research/hunyuan-3d-formal-v1/before-refinement/**',':(exclude)**/*.log'],cwd=R,check=True)
for row in manifest['formal_source_files']+manifest['source_locks']+manifest['candidate_locks']+[manifest['reading'],manifest['next']]:assert sha(R/row['path'])==row['sha256'],row['path']
A=R/'docs/public/labs/154-star-surface'
for row in manifest['assets']['assets']:assert sha(A/row['path'])==row['sha256'],row['path']
checksums=''.join(f"{x['sha256']}  {x['path']}\n" for x in manifest['assets']['assets']);assert (A/'SHA256SUMS.txt').read_text('utf8')==checksums
assert {p.relative_to(R).as_posix() for p in A.rglob('*') if p.is_file()}==assets
assert not git('diff','--name-only',parent,'--','labs/154-star-surface','research/hunyuan-3d25-adoption-v1/candidates','package.json','package-lock.json')
acceptance=read(R/'research/hunyuan-3d-formal-acceptance-v1.json')
for row in acceptance['evidence']:assert sha(R/row['path'])==row['sha256'],row['path']
for key in ['current_images_actually_viewed','initial_images_actually_viewed']:
    for row in read(D/'visual-review.json')[key]:assert sha(R/row['path'])==row['sha256']
for row in read(D/'artifact-relocation.json')['moves']:assert sha(R/row['current'])==row['sha256']
ignored=[x['path'] for x in manifest['source_locks'] if x['path'].startswith('.references/')]+['tmp/hunyuan-3d-formal-v1/downloaded-lab154.zip']
reply=subprocess.run(['git','check-ignore','--stdin'],cwd=R,input='\n'.join(ignored)+'\n',text=True,capture_output=True,check=True);assert len(reply.stdout.splitlines())==len(ignored)
pc=jc=zc=0
for rel in paths:
    p=R/rel
    if '/before/' in rel or '/before-refinement/' in rel:continue
    if p.suffix=='.py':ast.parse(p.read_text('utf8'));pc+=1
    elif p.suffix=='.json':read(p);jc+=1
    elif p.suffix=='.zip':
        with zipfile.ZipFile(p) as z:assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
        zc+=1
result={'passed':True,'staged_files':len(paths),'formal_sources':len(formal),'static_assets':len(assets),'Python_AST':pc,'JSON_parsed':jc,'ZIP_integrity_checks':zc,
 'all_staged_bytes_equal_files':True,'frozen_Lab_candidates_dependencies_unchanged':True,'upstream_and_duplicate_download_ignored':True,
 'whitespace':'passed except faithful before snapshots and raw logs','training_repeated_by_staging_check':False}
with (D/'staged-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result))
