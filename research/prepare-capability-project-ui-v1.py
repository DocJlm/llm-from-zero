from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/122-capability-project'
OUT=ROOT/'research/capability-project-formal-v1'
OUT.mkdir(exist_ok=False)
source=LAB/'results/project-report-v1/reader-evidence.json'
data=json.loads(source.read_bytes())
def entry(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
sources=[entry(source)]
questions={}
for role in ['train','validation','confirmation']:
    p=LAB/f'results/data-stage-v1/prepared/cpu-old-{role}.jsonl'
    sources.append(entry(p))
    for line in p.read_bytes().splitlines():
        r=json.loads(line);assert r['id'] not in questions
        questions[r['id']]={k:r[k] for k in ['id','parent_id','split','task','user','answer']}
fields=['id','task','parent_id','score','normal_end','stop_reason','text','raw_hex','illegal_protocol_ids','sampled_ids']
rows={model:{role:[{k:r[k] for k in fields} for r in records] for role,records in roles.items()}
      for model,roles in data['old_records'].items()}
payload={'schema':'lab122-viewer-v1','scope':'saved original CPU measurements only; no live model',
         'model_order':data['model_order'],'models':data['models'],'old_records':rows,
         'pairs':data['paired_old_records'],'questions':questions,'sources':sources}
target=ROOT/'docs/.vitepress/theme/data/capability-project-examples.json'
raw=(json.dumps(payload,ensure_ascii=False,separators=(',',':'))+'\n').encode()
with target.open('xb') as f:f.write(raw)
with (OUT/'ui-provenance.json').open('x',encoding='utf-8') as f:
    json.dump({'source':entry(Path(__file__)),'output':entry(target),'sources':sources,
               'old_rows':sum(len(v) for rs in rows.values() for v in rs.values()),'questions':len(questions),
               'filtering':'all seven models, all five summaries, all 560 old outputs; omitted trace remains at sources',
               'model_calls':0},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'bytes':len(raw),'old_rows':560,'questions':len(questions)}))
