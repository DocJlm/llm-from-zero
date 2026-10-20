from pathlib import Path
import json,hashlib,datetime,urllib.request
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/research-methods/small-lm-torch-v1'
OUT.mkdir(parents=True,exist_ok=False)
files=[]
for name in ['torch/random.py','torch/serialization.py','docs/source/notes/randomness.rst']:
    url='https://raw.githubusercontent.com/pytorch/pytorch/v2.9.1/'+name
    with urllib.request.urlopen(url,timeout=40) as r:raw=r.read();status=r.status
    path=OUT/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    files.append({'path':path.relative_to(ROOT).as_posix(),'url':url,'status':status,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'state':'acquired_not_automatically_read'})
dest=ROOT/'research/manifests/small-lm-torch-sources-v1.json'
with dest.open('x',encoding='utf-8') as f:json.dump({'tag':'v2.9.1','retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':files},f,indent=2);f.write('\n')
print(json.dumps({'files':len(files),'tag':'v2.9.1'}))
