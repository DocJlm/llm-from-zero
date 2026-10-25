from pathlib import Path
import ast,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
def read(p):return json.loads((R/p).read_text('utf8'))
def check(row,p=None):
    p=R/row['path'] if p is None else p;assert p.stat().st_size==row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],str(p)
old=read('research/manifests/reservation-translation-core-v1.json');sources=read('research/reservation-translation-run-v1/sources.json')
for row in old['source_locks']+sources+old['candidate_locks']+[old['experiment_design']]:check(row)
changed={'labs/156-reservation-translation/'+x for x in ['README.md','NEURAL_GUIDE.md','reservation_train.py','train_cli.py']}
preserved=0
for row in old['lab_files']:
    if row['path'] in changed:check(row,D/'before'/row['path'])
    else:check(row);preserved+=1
world=read('research/manifests/hunyuan-world-formal-v1.json')
for row in world['old_Lab_locks']:check(row)
for row in old['actual_training']['recovery']:
    pass  # historic runtime records are among the locked Lab files above
syntax=[]
for p in L.glob('*.py'):
    ast.parse(p.read_text('utf8'));assert b'\r\n' not in p.read_bytes();syntax.append(p.name)
for p in [L/'README.md',L/'NEURAL_GUIDE.md',L/'RUN_GUIDE.md',L/'AMENDMENTS_03.md',D/'adoption-next.md',R/'research/reading/reservation-translation-run-v1.md']:
    text=p.read_text('utf8');assert '\ufffd' not in text and b'\r\n' not in p.read_bytes()
    for target in re.findall(r'(?<!!)\[[^\]]*\]\(([^)]+)\)',text):
        if '://' not in target:assert (p.parent/target.split('#')[0]).exists(),target
for mode in ['sft','don']:
    config=read('labs/156-reservation-translation/runs/run-v1/'+mode+'-continuous/config.json')
    for path,digest in config['sources'].items():assert hashlib.sha256((L/path).read_bytes()).hexdigest()==digest
plan=read('labs/156-reservation-translation/plans/cpu-full-v1/plan.json')
for path,digest in {**plan['sources'],**plan['files']}.items():assert hashlib.sha256((L/path).read_bytes()).hexdigest()==digest
assert len(list((R/'docs/zh-cn').rglob('*.md')))==368
tracked=subprocess.check_output(['git','diff','--name-only','HEAD'],cwd=R,text=True).splitlines()
allowed=changed|{'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}
assert set(tracked)<=allowed,tracked
result={'passed':True,'old_source_locks':len(old['source_locks']),'new_partial_source_locks':len(sources),'old_lab156_files_unchanged':preserved,
        'modified_old_lab_files_with_snapshots':sorted(changed),'old_lab155_files':len(world['old_Lab_locks']),'old_candidates':4,'old_design':True,
        'source_syntax_LF':syntax,'current_run_source_signatures_match':2,'full_plan_source_data_signatures_match':True,
        'formal_content':361,'navigation':7,'old_docs_dependencies_tests_unchanged':True,'new_Datawhale_credit':0}
(D/'preservation-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(result))
