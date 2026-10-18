"""Four new UI states checked against the existing finite Python counting function."""
from pathlib import Path
import copy,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[1];lab=ROOT/'labs/115-research-question';out=ROOT/'research/research-question-ui-oracles-v1';out.mkdir(exist_ok=False)
spec=importlib.util.spec_from_file_location('lab115_summary',lab/'summarize_v1.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
data=json.loads((lab/'author-cases-v1.json').read_text(encoding='utf-8'))
states={'timeout':{'state':'timeout','success':None},'not_run':{'state':'not_run','success':None},'success':{'state':'complete','success':True},'failure':{'state':'complete','success':False}}
results=[]
for key,value in states.items():
    case=copy.deepcopy(data);next(r for r in case['cases'] if r['question_id']=='Q6')['B']=value;results.append({'state':key,'summary':mod.summarize(case)})
sources=[]
for name in ['author-cases-v1.json','summarize_v1.py']:
    raw=(lab/name).read_bytes();(out/name).write_bytes(raw);sources.append({'path':(lab/name).relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
report={'scope':'Four pure finite counting calls for new frontend comparison; no file CLI/model/re-run of old validation matrix','sources':sources,'cases':results}
(out/'oracles.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
dest=ROOT/'docs/.vitepress/theme/data/research-question-examples.json';assert not dest.exists();dest.write_text(json.dumps({'input':data,'sources':sources},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'states':len(results),'model_execution':False,'source_files':len(sources)}))
