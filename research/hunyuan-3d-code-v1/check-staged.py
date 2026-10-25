from pathlib import Path
import ast,hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_text('utf8'))
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert not (D/'staged-check.json').exists()
parent=read(D/'start.json')['parent_commit']
assert git('rev-parse','HEAD').decode().strip()==parent
assert not git('diff','--name-only','--','docs','labs')
assert not git('diff','--cached','--name-only','--','docs','labs')
paths=git('diff','--cached','--name-only','-z').decode('utf8').split('\0')[:-1]
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/hunyuan-3d-code-acceptance-v1.json','research/manifests/hunyuan-3d-code-v1.json',
 'research/reading/hunyuan-3d-code-v1.jsonl','research/reading/hunyuan-3d-code-v1.md'}
for rel in paths:
    assert rel in allowed or rel.startswith('research/hunyuan-3d-code-v1/'),rel
    assert git('show',':'+rel)==(R/rel).read_bytes(),rel
assert not git('ls-files','--','.references/hunyuan-3d-code-v1')
subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',
 ':(exclude)research/hunyuan-3d-code-v1/before/**',':(exclude)research/hunyuan-3d-code-v1/*.log'],cwd=R,check=True)
acceptance=read(R/'research/hunyuan-3d-code-acceptance-v1.json')
for x in acceptance['evidence']:assert sha(R/x['path'])==x['sha256'],x['path']
manifest=read(R/'research/manifests/hunyuan-3d-code-v1.json')
for x in manifest['files']+manifest['prior_cache_licenses_now_read']+manifest['candidate_files']+manifest['reading_notes']:
    assert sha(R/x['path'])==x['sha256'],x['path']
ignored=subprocess.run(['git','check-ignore','--stdin'],input='\n'.join(x['path'] for x in manifest['files'])+'\n',text=True,cwd=R,capture_output=True,check=True)
assert len(ignored.stdout.splitlines())==56
json_count=0;python_count=0
for p in D.rglob('*.json'):
    if 'before' not in p.parts:read(p);json_count+=1
for p in D.glob('*.py'):ast.parse(p.read_text('utf8'));python_count+=1
unread=[x['path'] for x in manifest['files'] if x['reading'] in ['downloaded_not_read','identity_metadata_only']]
result={'passed':True,'staged_files_checked':len(paths),'whitespace_check':'passed with faithful before/raw log exclusions',
        'new_JSON_parsed':json_count,'Python_AST_parsed':python_count,'locked_files_checked':56,'all_snapshots_ignored':True,
        'acceptance_evidence_hashes_match':True,'docs_labs_unchanged':True,'unread_or_identity_only':unread,
        'neural_tests_repeated':False,'scope':'staging/integrity only; no extra model execution'}
(D/'staged-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(result,ensure_ascii=False))
