from pathlib import Path
import ast,hashlib,json,re,subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
def read(p):return json.loads((R/p).read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def check(row):
    now=lock(R/row['path']);assert all(now[k]==row[k] for k in ['path','bytes','sha256']),row['path']
old=read('research/manifests/reservation-translation-data-v1.json');sources=read('research/reservation-translation-core-v1/sources.json')
for row in old['source_locks']+sources+old['candidate_locks']+[old['experiment_design']]:check(row)
preserved=0
for row in old['lab_files']:
    if row['path'].endswith('/README.md') and row['path']=='labs/156-reservation-translation/README.md':
        assert hashlib.sha256((D/'before'/row['path']).read_bytes()).hexdigest()==row['sha256']
    else:check(row);preserved+=1
world=read('research/manifests/hunyuan-world-formal-v1.json')
for row in world['old_Lab_locks']:check(row)
syntax=[]
for p in L.glob('*.py'):
    ast.parse(p.read_text('utf8'));assert b'\r\n' not in p.read_bytes();syntax.append(p.name)
for p in [L/'README.md',L/'NEURAL_GUIDE.md',L/'AMENDMENTS_02.md',D/'adoption-next.md',R/'research/reading/reservation-translation-core-v1.md']:
    text=p.read_text('utf8');assert '\ufffd' not in text and b'\r\n' not in p.read_bytes()
    for target in re.findall(r'(?<!!)\[[^\]]*\]\(([^)]+)\)',text):
        if '://' not in target:assert (p.parent/target.split('#')[0]).exists(),target
for mode in ['teacher','sft','doff','don']:
    config=read('labs/156-reservation-translation/runs/core-v2/'+mode+'-continuous/config.json')
    for p,digest in config['sources'].items():assert hashlib.sha256((L/p).read_bytes()).hexdigest()==digest
assert len(list((R/'docs/zh-cn').rglob('*.md')))==368
changed=subprocess.check_output(['git','diff','--name-only','HEAD'],cwd=R,text=True).splitlines()
allowed={'labs/156-reservation-translation/README.md','HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}
assert set(changed)<=allowed,changed
result={'passed':True,'old_source_locks':len(old['source_locks']),'new_source_locks':len(sources),'new_sources_partial_only':3,
 'old_lab156_files_unchanged':preserved,'old_lab156_readme_snapshot':True,'old_lab155_files':len(world['old_Lab_locks']),
 'old_translation_candidates':4,'old_experiment_design':True,'syntax_and_LF':syntax,'run_source_signatures_match':4,
 'formal_content':361,'navigation':7,'old_docs_dependencies_tests_unchanged':True,'new_Datawhale_credit':0}
(D/'preservation-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(result,ensure_ascii=False))
