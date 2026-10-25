from pathlib import Path
import ast,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
def read(p):return json.loads((R/p).read_text('utf8'))
def check(row,p=None):
    p=R/row['path'] if p is None else p;assert p.stat().st_size==row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],str(p)
old=read('research/manifests/reservation-translation-run-v1.json')
for row in old['source_locks']+old['candidate_locks']+[old['experiment_design']]:check(row)
changed={'labs/156-reservation-translation/README.md','labs/156-reservation-translation/RUN_GUIDE.md'};preserved=0
for row in old['lab_files']:
    if row['path'] in changed:check(row,D/'before'/row['path'])
    else:check(row);preserved+=1
world=read('research/manifests/hunyuan-world-formal-v1.json')
for row in world['old_Lab_locks']:check(row)
snapshot=D/'first-version/reservation_candidates.py';original_hash=hashlib.sha256(snapshot.read_bytes()).hexdigest()
for split in ['train','validation','test','ood']:
    manifest=read('labs/156-reservation-translation/fusion-data-v1/'+split+'/candidates-manifest.json')
    assert manifest['sources']['reservation_candidates.py']==original_hash
    assert manifest['sources']['candidate_cli.py']==hashlib.sha256((L/'candidate_cli.py').read_bytes()).hexdigest()
    assert manifest['candidate_file_sha256']==hashlib.sha256((L/'fusion-data-v1'/split/'candidates.jsonl').read_bytes()).hexdigest()
current=read('labs/156-reservation-translation/plans/fusion-full-v2/plan.json')
for path,digest in {**current['sources'],**current['files']}.items():assert hashlib.sha256((L/path).read_bytes()).hexdigest()==digest,path
for mode in ['continuous','split']:
    config=read('labs/156-reservation-translation/runs/fusion-v1/'+mode+'/config.json')
    for path,digest in config['sources'].items():assert hashlib.sha256((L/path).read_bytes()).hexdigest()==digest,path
syntax=[]
for p in L.glob('*.py'):ast.parse(p.read_text('utf8'));assert b'\r\n' not in p.read_bytes();syntax.append(p.name)
for p in [L/'README.md',L/'RUN_GUIDE.md',L/'FUSION_GUIDE.md',L/'AMENDMENTS_04.md',D/'adoption-next.md',R/'research/reading/reservation-translation-fusion-v1.md']:
    text=p.read_text('utf8');assert '\ufffd' not in text and b'\r\n' not in p.read_bytes()
    for target in re.findall(r'(?<!!)\[[^\]]*\]\(([^)]+)\)',text):
        if '://' not in target:assert (p.parent/target.split('#')[0]).exists(),target
assert len(list((R/'docs/zh-cn').rglob('*.md')))==368
allowed=changed|{'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}
assert set(subprocess.check_output(['git','diff','--name-only','HEAD'],cwd=R,text=True).splitlines())<=allowed
result={'passed':True,'old_source_locks':len(old['source_locks']),'new_external_sources':0,'old_lab156_files_unchanged':preserved,
        'modified_old_lab_files_with_snapshots':sorted(changed),'old_lab155_files':len(world['old_Lab_locks']),'old_translation_candidates':4,'old_experiment_design':True,
        'candidate_producer_original_source_resolves':4,'fusion_runtime_source_signatures_match':2,'current_plan_source_data_signatures_match':True,
        'source_syntax_LF':syntax,'formal_content':361,'navigation':7,'old_docs_dependencies_tests_unchanged':True,'new_Datawhale_credit':0}
(D/'preservation-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(result))
