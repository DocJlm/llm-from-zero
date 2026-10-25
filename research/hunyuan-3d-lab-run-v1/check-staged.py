from pathlib import Path
import json,hashlib,subprocess,ast,zipfile
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args,**kwargs):return subprocess.check_output(['git',*args],cwd=R,**kwargs)
parent=read(D/'start.json')['parent_commit'];assert git('rev-parse','HEAD').decode().strip()==parent
paths=git('diff','--cached','--name-only','-z').decode('utf8').split('\0')[:-1];assert paths,'Wait for git add to finish'
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/hunyuan-3d-lab-run-acceptance-v1.json','research/manifests/hunyuan-3d-lab-run-v1.json','research/reading/hunyuan-3d-lab-run-v1.md'}
manifest=read(R/'research/manifests/hunyuan-3d-lab-run-v1.json');lab_paths={x['path'] for x in manifest['new_or_changed_lab_files']}
assert allowed.issubset(paths) and lab_paths.issubset(paths)
for rel in paths:assert rel in allowed or rel in lab_paths or rel.startswith('research/hunyuan-3d-lab-run-v1/'),rel
raw=git('cat-file','--batch',input=''.join(':'+p+'\n' for p in paths).encode('utf8'));offset=0
for rel in paths:
    end=raw.index(b'\n',offset);header=raw[offset:end].rsplit(b' ',2);assert len(header)==3 and header[1]==b'blob',rel
    size=int(header[2]);start=end+1;assert raw[start:start+size]==(R/rel).read_bytes(),rel
    offset=start+size;assert raw[offset:offset+1]==b'\n';offset+=1
assert offset==len(raw)
subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',
 ':(exclude)research/hunyuan-3d-lab-run-v1/before/**',':(exclude)**/*.log'],cwd=R,check=True)
for x in manifest['new_or_changed_lab_files']+manifest['sources']+manifest['snapshots']+[manifest['source_reading'],manifest['next']]:assert sha(R/x['path'])==x['sha256'],x['path']
oldcore=read(R/'research/manifests/hunyuan-3d-lab-core-v1.json');oldassets=read(R/'research/manifests/hunyuan-3d-lab-assets-v1.json')
old={x['path']:x for x in oldcore['files']+oldassets['new_or_changed_lab_files']}
for rel,x in old.items():
    if rel!='labs/154-star-surface/README.md':assert sha(R/rel)==x['sha256'],rel
assert not git('diff','--name-only',parent,'--','docs','labs/154-star-surface/star3d','labs/154-star-surface/star3d_assets','package.json','package-lock.json')
acceptance=read(R/'research/hunyuan-3d-lab-run-acceptance-v1.json')
for x in acceptance['evidence']:assert sha(R/x['path'])==x['sha256'],x['path']
pc=jc=zc=0
for rel in paths:
    p=R/rel
    if '/before/' in rel:continue
    if p.suffix=='.py':ast.parse(p.read_text('utf8'));pc+=1
    elif p.suffix=='.json':read(p);jc+=1
    elif p.suffix=='.zip':
        with zipfile.ZipFile(p) as z:assert z.testzip() is None
        zc+=1
result={'passed':True,'staged_files':len(paths),'lab_file_locks':len(lab_paths),'old_lab_files_preserved':len(old)-1,
    'Python_AST':pc,'JSON_parsed':jc,'ZIP_checked':zc,'all_staged_bytes_equal_files':True,'docs_dependencies_frozen_modules_unchanged':True,
    'whitespace':'passed except faithful before files and raw logs','training_repeated_by_staging_check':False}
with (D/'staged-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result))
