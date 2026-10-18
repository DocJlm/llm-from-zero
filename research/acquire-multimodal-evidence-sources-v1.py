"""Cache only adopted primary reference pages; acquisition is not reading credit."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,urllib.request

root=Path(__file__).resolve().parents[1]
folder=root/'.references/multimodal-evidence/primary-v1'
folder.mkdir(parents=True,exist_ok=False)
sources=[
 ('annotation-model.html','https://www.w3.org/TR/2017/REC-annotation-model-20170223/'),
 ('media-fragments.html','https://www.w3.org/TR/2012/REC-media-frags-20120925/'),
 ('pillow-12.0.0-tutorial.rst','https://raw.githubusercontent.com/python-pillow/Pillow/12.0.0/docs/handbook/tutorial.rst'),
 ('python313-wave.html','https://docs.python.org/3.13/library/wave.html')]
entries=[]
for name,url in sources:
    request=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-reference/1.0'})
    with urllib.request.urlopen(request,timeout=40) as response:
        data=response.read();final=response.url
    path=folder/name;path.write_bytes(data)
    entries.append({'path':path.relative_to(root).as_posix(),'url':url,'resolved_url':final,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'acquisition_status':'downloaded_not_read'})
out=root/'research/manifests/multimodal-evidence-primary-v1.json'
with out.open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'acquired_utc':datetime.now(timezone.utc).isoformat(),'reading_record':'research/reading/multimodal-evidence-primary-v1.md','files':entries},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'downloaded':len(entries),'manifest':out.relative_to(root).as_posix(),'reading_credit':False}))
