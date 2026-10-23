from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/143-reference-voice';O=R/'.references/reference-voice-lab-v1/runs';dest=L/'smoke-evidence';dest.mkdir();records=[]
for run in json.loads((D/'smoke-runs.json').read_bytes()):
 p=O/run['name']/'training.json';out=dest/(run['name']+'.json');out.write_bytes(p.read_bytes());records.append({'path':out.relative_to(R).as_posix(),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'kind':'training','name':run['name']})
for name in ['ARsample','Flowsample','PVCsample']:
 for folder,filename,label in [(name,'sample.json',name),(name+'-score','scores.json',name+'-scores')]:
  p=O/folder/filename;out=dest/(label+'.json');out.write_bytes(p.read_bytes());records.append({'path':out.relative_to(R).as_posix(),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'kind':'sample' if filename=='sample.json' else 'score','name':label})
(D/'smoke-evidence-index.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8');print({'files':len(records)})
