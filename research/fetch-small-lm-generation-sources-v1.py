from pathlib import Path
import json,hashlib,urllib.request,datetime
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/research-methods/small-lm-generation-v1';OUT.mkdir(parents=True,exist_ok=False)
rows=[]
for name,url in [
    ('rfc3629.txt','https://www.rfc-editor.org/rfc/rfc3629.txt'),
    ('torch-docs.py','https://raw.githubusercontent.com/pytorch/pytorch/v2.9.1/torch/_torch_docs.py')]:
    with urllib.request.urlopen(url,timeout=40) as r:raw=r.read();status=r.status
    (OUT/name).write_bytes(raw)
    rows.append({'path':(OUT/name).relative_to(ROOT).as_posix(),'url':url,'status':status,'bytes':len(raw),
                 'sha256':hashlib.sha256(raw).hexdigest(),'state':'acquired_not_automatically_read'})
with (ROOT/'research/manifests/small-lm-generation-sources-v1.json').open('x',encoding='utf-8') as f:
    json.dump({'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':rows},f,indent=2);f.write('\n')
print(json.dumps({'files':len(rows),'automatic_reading_credit':False}))
