from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/failure-evidence-ui-data-v1';OUT.mkdir(exist_ok=False)
paths=['labs/119-failure-evidence/'+p for p in [
    'archived-cases-v1.json','normal-scenarios-v1.json','interpret_v1.py','results/reference-v1/execution/report.json']]
sources=[{'path':p,'bytes':len((ROOT/p).read_bytes()),'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths]
archive=json.loads((ROOT/paths[0]).read_bytes())
for case in archive['cases']:
    for evidence in case['evidence']:
        b=(ROOT/evidence['path']).read_bytes()
        assert len(b)==evidence['bytes'] and hashlib.sha256(b).hexdigest()==evidence['sha256']
report=json.loads((ROOT/paths[-1]).read_bytes())
assert report['sources']['input_sha256']==sources[1]['sha256']
assert report['sources']['script_sha256']==sources[2]['sha256']
assert report['observations_collected'] is False and report['model_executed'] is False
data={'scope':'View retained archives and authored conditional normal scenarios; no rerun, model outcomes or automatic diagnosis',
      'archive':archive,'report':report,'sources':sources}
target=ROOT/'docs/.vitepress/theme/data/failure-evidence-examples.json'
with target.open('x',encoding='utf-8') as f:f.write(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
record={'passed':True,'historical_cases':3,'conditional_scenarios':5,'historical_bindings_checked':6,
        'new_execution':False,'sources':sources,'data_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
(OUT/'record.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(record,ensure_ascii=False))
