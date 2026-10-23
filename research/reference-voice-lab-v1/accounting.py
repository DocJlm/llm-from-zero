from pathlib import Path
from collections import Counter
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/143-reference-voice';runtime=R/'.references/reference-voice-lab-v1/runs';external=json.loads((D/'external-check.json').read_bytes());entries=[]
def add(name,p):
 x=json.loads(p.read_bytes());entries.append({'name':name,'path':str(p.relative_to(R)) if p.is_relative_to(R) else str(p),'calls':x['calls']})
add('original-bounded-checks',L/'model-check-v1/execution.json')
for p in sorted(runtime.glob('*/training.json')):add(p.parent.name,p)
for p in sorted(runtime.glob('*/sample.json')):add(p.parent.name,p)
add('external-bounded-checks',Path(external['external_cwd'])/'rerun-model/execution.json');total=Counter()
for x in entries:total.update(x['calls'])
assert total['optimizer_updates']==104 and total['backward']==144
report={'scope':'All actual neural calls inthis batch,including original/external boundedchecks,12CLI training commands and3short samples;component calls nest within parent calls','entries':entries,'total':dict(total),'longest_contiguous_training_updates_per_variant':3,'full_training':False,'real_MiniMax_calls':0,'GPU_calls':0};(D/'actual-call-accounting.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
rows=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(runtime.rglob('*')) if p.is_file()];(D/'runtime-file-index.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({'total':dict(total),'runtime_files':len(rows),'counter_groups':len(entries)})
