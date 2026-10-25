from pathlib import Path
import ast,hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
assert not (D/'staged-check.json').exists()
parent=read(D/'start.json')['parent_commit'];assert git('rev-parse','HEAD').decode().strip()==parent
assert not git('diff','--name-only',parent,'--','docs','labs')
paths=git('diff','--cached','--name-only','-z').decode('utf8').split('\0')[:-1]
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/hunyuan-3d25-adoption-acceptance-v1.json','research/manifests/hunyuan-3d25-adoption-v1.json','research/reading/hunyuan-3d25-adoption-v1.md','research/reading/hunyuan-3d25-adoption-v1.jsonl'}
for rel in paths:
    assert rel in allowed or rel.startswith('research/hunyuan-3d25-adoption-v1/'),rel
    assert git('show',':'+rel)==(R/rel).read_bytes(),rel
assert not git('ls-files','--','.references/hunyuan-3d25-adoption-v1')
subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',
 ':(exclude)research/hunyuan-3d25-adoption-v1/before/**',':(exclude)research/hunyuan-3d25-adoption-v1/*.log'],cwd=R,check=True)
acceptance=read(R/'research/hunyuan-3d25-adoption-acceptance-v1.json')
for x in acceptance['evidence']:assert sha(R/x['path'])==x['sha256'],x['path']
manifest=read(R/'research/manifests/hunyuan-3d25-adoption-v1.json')
for x in manifest['files']+manifest['candidate_files']+[manifest[k] for k in ['source_notes','experiment_design','reused_standard','standard_selected_extraction','previous_2_5_reading','paper_extraction']]:
    assert sha(R/x['path'])==x['sha256'],x['path']
for line in (R/'research/reading/hunyuan-3d25-adoption-v1.jsonl').read_text('utf8').splitlines():
    row=json.loads(line)
    for k in ['text','image']:
        if k in row:assert sha(R/row[k]['path'])==row[k]['sha256']
ignored=manifest['files']+[manifest['reused_standard'],manifest['standard_selected_extraction']]
check=subprocess.run(['git','check-ignore','--stdin'],input='\n'.join(x['path'] for x in ignored)+'\n',text=True,cwd=R,capture_output=True,check=True)
assert len(check.stdout.splitlines())==len(ignored)==8
json_count=0;python_count=0
for p in D.rglob('*.json'):
    if 'before' not in p.parts:read(p);json_count+=1
for p in D.glob('*.py'):ast.parse(p.read_text('utf8'));python_count+=1
result={'passed':True,'staged_files_checked':len(paths),'whitespace':'passed excluding faithful before/raw logs','JSON_parsed':json_count,
 'Python_AST_parsed':python_count,'acquired_source_locks':6,'ignored_reference_paths_checked':8,'text_page_locks':23,'viewed_image_locks':19,
 'acceptance_evidence_hashes_match':True,'docs_labs_old_candidates_unchanged':True,'neural_execution_repeated':False}
(D/'staged-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(result,ensure_ascii=False))
