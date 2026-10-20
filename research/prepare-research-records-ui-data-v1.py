from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/research-records-ui-data-v1';OUT.mkdir(exist_ok=False)
paths=['labs/120-research-records/'+p for p in [
    'record-spec-v1.json','author-resources-v1.json','record_packet_v1.py',
    'results/explanatory-variants-v1/report.json','results/explanatory-variants-v1/confirmed-end-input.json']]
sources=[{'path':p,'bytes':len((ROOT/p).read_bytes()),'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths]
report=json.loads((ROOT/paths[3]).read_bytes())
assert report['passed'] and report['source_script_sha256']==sources[2]['sha256']
cases=[]
for case in report['integrity_cases']:
    folder=ROOT/case['folder'];raw=(folder/'manifest.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==case['manifest_sha256']
    manifest=json.loads(raw);entry=next(x for x in manifest['files'] if x['path']=='inspection.json')
    b=(folder/'inspection.json').read_bytes()
    cases.append({**case,'inspection':{'actual':{'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()},'listed':entry}})
fixtures=[json.loads((ROOT/paths[i]).read_bytes()) for i in [1,4]]
spec=json.loads((ROOT/paths[0]).read_bytes())
for a in spec['artifacts']:
    b=(ROOT/'labs/120-research-records'/a['path']).read_bytes()
    assert len(b)==a['bytes'] and hashlib.sha256(b).hexdigest()==a['sha256']
data={'scope':'view retained real file checks and two authored resource states; no browser verification, model or recovery execution',
      'anchor':report['anchor_retained_before_changes'],'integrity_cases':cases,
      'resource_states':[{**row,'fixture':fixtures[i]} for i,row in enumerate(report['resource_states'])],
      'archive_spec':spec,'sources':sources}
target=ROOT/'docs/.vitepress/theme/data/research-records-examples.json'
with target.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
result={'passed':True,'integrity_cases':3,'retained_verifications':6,'authored_resource_states':2,
        'source_bindings':sources,'data_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
        'new_verifier_or_model_execution':False}
with (OUT/'record.json').open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result,ensure_ascii=False))
