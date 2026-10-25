from pathlib import Path
import ast,hashlib,json,re,subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
def read(p):return json.loads(p.read_text('utf8'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(row,p=None):
    p=R/row['path'] if p is None else p
    assert p.stat().st_size==row['bytes'] and digest(p)==row['sha256'],str(p)
old=read(R/'research/manifests/reservation-translation-fusion-v1.json')
new=read(D/'sources.json')
for row in old['source_locks']+old['candidate_locks']+[old['experiment_design']]+new:check(row)
changed={'labs/156-reservation-translation/'+name for name in ['README.md','FUSION_GUIDE.md','NEURAL_GUIDE.md','RUN_GUIDE.md','reservation_report.py']}
preserved=0
for row in old['lab_files']:
    if row['path'] in changed:check(row,D/'before'/row['path'])
    else:check(row);preserved+=1
assert preserved==504 and len(old['lab_files'])==509
world=read(R/'research/manifests/hunyuan-world-formal-v1.json')
for row in world['old_Lab_locks']:check(row)
current=read(L/'plans/ptq-full-v1/plan.json')
for path,sha in {**current['sources'],**current['files']}.items():assert digest(L/path)==sha,path
queue_signatures=0
for parent in ['runs/ptq-probes-v1','runs/ptq-evaluation-v1']:
    for p in (L/parent).rglob('manifest.json'):
        x=read(p)
        if not isinstance(x,dict) or 'payload' not in x:continue
        signature=x['payload'].get('signature',{})
        if signature.get('version')!='reservation-backend-queue-1':continue
        for name,sha in signature['sources'].items():assert digest(L/name)==sha,name
        queue_signatures+=1
assert queue_signatures>=12
report_count=0
for p in (L/'runs/ptq-evaluation-v2').glob('*-report.json'):
    x=read(p)
    for name,sha in {**x['scorer_sources'],**x['backend_report_sources']}.items():assert digest(L/name)==sha,name
    assert x['summary']['total']==16 and x['summary']['joint_rate']==0
    report_count+=1
assert report_count==6
old_report=D/'before/labs/156-reservation-translation/reservation_report.py'
routes=read(D/'report-routing-checks.json')
assert digest(old_report)==routes['old_report_source_sha256'] and digest(L/'reservation_report.py')==routes['new_report_source_sha256']
def function_dump(path,name):
    return ast.dump(next(n for n in ast.parse(path.read_text('utf8')).body if isinstance(n,ast.FunctionDef) and n.name==name),include_attributes=False)
assert function_dump(old_report,'build_report')==function_dump(L/'reservation_report.py','build_report')
syntax=[]
for p in list(L.glob('*.py'))+list(D.glob('*.py')):
    ast.parse(p.read_text('utf8'));assert b'\r\n' not in p.read_bytes(),str(p);syntax.append(p.relative_to(R).as_posix())
docs=[L/name for name in ['README.md','FUSION_GUIDE.md','NEURAL_GUIDE.md','RUN_GUIDE.md','PTQ_GUIDE.md','AMENDMENTS_05.md']]
docs += [D/'adoption-next.md',R/'research/reading/reservation-translation-ptq-v1.md']
for p in docs:
    text=p.read_text('utf8');assert '\ufffd' not in text and b'\r\n' not in p.read_bytes(),str(p)
    for target in re.findall(r'(?<!!)\[[^\]]*\]\(([^)]+)\)',text):
        if '://' not in target:assert (p.parent/target.split('#')[0]).exists(),target
assert len(list((R/'docs/zh-cn').rglob('*.md')))==368
allowed=changed|{'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}
assert set(subprocess.check_output(['git','diff','--name-only','HEAD'],cwd=R,text=True).splitlines())<=allowed
snapshots=0
for p in (D/'before').rglob('*'):
    if p.is_file():
        rel=p.relative_to(D/'before').as_posix()
        assert p.read_bytes()==subprocess.check_output(['git','show','HEAD:'+rel],cwd=R),rel
        snapshots+=1
assert snapshots==9
result={'passed':True,'old_source_locks':len(old['source_locks']),'new_partial_source_locks':len(new),'total_source_locks':len(old['source_locks'])+len(new),
        'old_lab156_files_unchanged':preserved,'modified_old_lab_files_with_snapshots':sorted(changed),'old_lab155_files':len(world['old_Lab_locks']),
        'old_translation_candidates':4,'old_experiment_design':True,'original_FP32_model_files_unchanged':True,'queue_source_signatures_match':queue_signatures,
        'current_plan_source_data_signatures_match':True,'current_reports_source_signatures_match':report_count,'build_report_AST_unchanged':True,
        'source_syntax_LF':syntax,'before_snapshots_match_parent':snapshots,'formal_content':361,'navigation':7,'old_docs_dependencies_tests_unchanged':True,
        'new_full_reading_credit':0,'new_Datawhale_credit':0}
(D/'preservation-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({k:v for k,v in result.items() if k!='source_syntax_LF'},ensure_ascii=False))
