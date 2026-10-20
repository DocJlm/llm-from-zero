from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/120-research-records'
target=LAB/'archived-evidence';target.mkdir(exist_ok=False)
artifacts=[]
for role,source,name in [
    ('input','labs/119-failure-evidence/normal-scenarios-v1.json','normal-scenarios-v1.json'),
    ('program','labs/119-failure-evidence/interpret_v1.py','interpret_v1.py'),
    ('result','labs/119-failure-evidence/results/reference-v1/execution/report.json','report.json')]:
    b=(ROOT/source).read_bytes()
    with (target/name).open('xb') as f:f.write(b)
    artifacts.append({'id':role,'path':'archived-evidence/'+name,'original_project_path':source,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
spec={'schema':'research-records-spec-v1','provenance':'archived_lab119_execution_not_rerun',
      'artifacts':artifacts,'activity':{'id':'lab119-retained-conditional-arithmetic','kind':'archived_conditional_arithmetic','uses':['input','program'],'generates':['result']},
      'limits':['Original run observation only; no rerun in Lab120','Hashes bind bytes, not scientific meaning','Resource scenario is separate and not the cost of this archived execution']}
with (LAB/'record-spec-v1.json').open('x',encoding='utf-8') as f:json.dump(spec,f,ensure_ascii=False,indent=2);f.write('\n')
out=ROOT/'research/research-records-intake-v1';out.mkdir(exist_ok=False)
with (out/'archive-bindings.json').open('x',encoding='utf-8') as f:json.dump(artifacts,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'copied_artifacts':3,'old_program_executed':False}))
