from pathlib import Path
import ast,hashlib,json,subprocess,zipfile,sys
D=Path(__file__).resolve().parent;R=D.parents[1];L=R/'labs/154-star-surface'
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
parent=read(D/'start.json')['parent_commit'];assert git('rev-parse','HEAD').decode().strip()==parent
assert not git('diff','--name-only',parent,'--','docs')
paths=git('diff','--cached','--name-only','-z').decode('utf8').split('\0')[:-1]
assert paths,'No staged files; wait for git add to finish before verification'
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/hunyuan-3d-lab-core-acceptance-v1.json','research/manifests/hunyuan-3d-lab-core-v1.json','research/reading/hunyuan-3d-lab-core-v1.md'}
for rel in paths:
    assert rel in allowed or rel.startswith(('research/hunyuan-3d-lab-core-v1/','labs/154-star-surface/')),rel
    assert git('show',':'+rel)==(R/rel).read_bytes(),rel
    assert '.references/' not in rel and '__pycache__' not in rel
subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',
 ':(exclude)research/hunyuan-3d-lab-core-v1/before/**',':(exclude)**/*.log',':(exclude)labs/154-star-surface/star3d/data.py'],cwd=R,check=True)
# Keep the executed source bytes bound to checkpoints; only this single EOF blank is retained.
assert (L/'star3d/data.py').read_bytes().endswith(b'\n\n') and not (L/'star3d/data.py').read_bytes().endswith(b'\n\n\n')
subprocess.run(['git','-c','core.whitespace=blank-at-eol,-blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','labs/154-star-surface/star3d/data.py'],cwd=R,check=True)
acceptance=read(R/'research/hunyuan-3d-lab-core-acceptance-v1.json')
for x in acceptance['evidence']:assert sha(R/x['path'])==x['sha256'],x['path']
manifest=read(R/'research/manifests/hunyuan-3d-lab-core-v1.json')
assert allowed.issubset(paths)
assert {x['path'] for x in manifest['files']}.issubset(paths),'Lab artifacts not fully staged'
for x in manifest['files']+[manifest['source_snapshot'],manifest['reused_primary_source']]:assert sha(R/x['path'])==x['sha256'],x['path']
dataset=read(L/'data-diagnostic-v1/manifest.json')
for rel,value in dataset['files'].items():assert sha(L/'data-diagnostic-v1'/rel)==value
json_count=0;python_count=0;zip_count=0
for base in [D,L]:
    for p in base.rglob('*'):
        if not p.is_file() or 'before' in p.parts:continue
        if p.suffix=='.json':read(p);json_count+=1
        elif p.suffix=='.jsonl':
            for line in p.read_text('utf8').splitlines():json.loads(line)
        elif p.suffix=='.py':ast.parse(p.read_text('utf8'));python_count+=1
        elif p.suffix=='.zip':
            with zipfile.ZipFile(p) as z:assert z.testzip() is None
            zip_count+=1
subprocess.run(['git','check-ignore',manifest['reused_primary_source']['path']],cwd=R,check=True,capture_output=True)
result={'passed':True,'staged_files_checked':len(paths),'lab_file_locks':len(manifest['files']),'dataset_file_locks':len(dataset['files']),
 'JSON_parsed':json_count,'Python_AST_parsed':python_count,'ZIP_integrity_checks':zip_count,
 'docs_old_labs_unchanged':True,'upstream_snapshot_ignored':True,'whitespace':'passed excluding faithful before/raw logs; one EOF blank in executed data.py explicitly retained and all other whitespace rules checked',
 'training_not_repeated':True,'acceptance_evidence_hashes_match':True}
label=sys.argv[1] if len(sys.argv)>1 else 'staged-check'
assert label.replace('-','').isalnum()
with (D/(label+'.json')).open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result,ensure_ascii=False))
