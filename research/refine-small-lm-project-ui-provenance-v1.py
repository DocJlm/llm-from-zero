from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/small-lm-project-formal-v1'
TARGET=ROOT/'docs/.vitepress/theme/data/small-lm-project-examples.json'
def identity(path):
    b=(ROOT/path).read_bytes();return {'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
before=TARGET.read_bytes()
assert hashlib.sha256(before).hexdigest()==json.loads((OUT/'ui-provenance.json').read_bytes())['ui']['sha256']
with (OUT/'first-ui-data.json').open('xb') as f:f.write(before)
data=json.loads(before)
for case,path in [('author','labs/121-small-lm-project/results/data-stage-v2/prepared/report.json'),
                  ('public','research/small-lm-project-public-intake-v1/prepared-summary.json')]:
    source=json.loads((ROOT/path).read_bytes())
    row=next(x for x in data['materials'] if x['id']==case)
    assert row['statistics']==source['statistics']
    row['raw_records']=source['raw_records']
    row['exact_groups']=source['audit']['exact_groups']
    row['cross_split_quarantined_ids']=source['audit']['cross_split_quarantined_ids']
    row['copies_removed']=row['statistics']['train-retain']['documents']-row['statistics']['train-dedup']['documents']
    if path not in {x['path'] for x in data['sources']}:data['sources'].append(identity(path))
TARGET.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
with (OUT/'ui-provenance-v2.json').open('x',encoding='utf-8') as f:
    json.dump({'sources':data['sources'],'ui':identity(TARGET.relative_to(ROOT).as_posix()),
               'before_sha256':hashlib.sha256(before).hexdigest(),'scope':'explicitly bind both raw counts and complete exact-group decisions to original preparation reports; displayed values unchanged'},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'sources':len(data['sources']),'displayed_material_values_unchanged':json.loads(before)['materials']==data['materials']}))
