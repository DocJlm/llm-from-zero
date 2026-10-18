"""Acquire two previously unread Datawhale figures and citation metadata, no paper PDFs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import urllib.request
import urllib.parse

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.references/multimodal-dit/scaling-teaching-v1'
OUT=ROOT/'research/manifests/multimodal-dit-scaling-teaching-v1.json'
assert not DEST.exists() and not OUT.exists()
DEST.mkdir(parents=True)
old=json.loads((ROOT/'research/manifests/datawhalechina--diy-llm.json').read_text(encoding='utf-8'))
assert old['commit']=='3afe8d3883167c1417d796f50c24e1f039f34a01'
targets=[r for r in old['files'] if '9-33-扩散模型' in r['path']]
assert len(targets)==2
report={'started_at':datetime.now(timezone.utc).isoformat(),'scope':'acquisition only; not paper full reading',
        'datawhale_commit':old['commit'],'files':[],'failures':[],'complete':False}
def identity(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
jobs=[]
for i,r in enumerate(targets,1):
    url='https://raw.githubusercontent.com/datawhalechina/diy-llm/'+old['commit']+'/'+urllib.parse.quote(r['path'],safe='/')
    jobs.append((f'datawhale-figure-{i}.png',url,r))
jobs.extend([(f'arxiv-{pid}.html',f'https://arxiv.org/abs/{pid}',None) for pid in ['2305.18619','2305.13048']])
for name,url,entry in jobs:
    try:
        with urllib.request.urlopen(url,timeout=45) as response:data=response.read(500_001)
        assert len(data)<=500_000
        if entry:
            blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
            assert len(data)==entry['bytes'] and blob==entry['blob_sha']
        p=DEST/name;p.write_bytes(data)
        item={'source':identity(p),'url':url,'reading_state':'acquired_not_read'}
        if entry:item.update(original_path=entry['path'],git_blob=blob)
        report['files'].append(item)
        print(json.dumps({'file':name,'bytes':len(data)},ensure_ascii=False),flush=True)
    except Exception as exc:report['failures'].append({'file':name,'error':repr(exc)})
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
report['complete']=len(report['files'])==4 and not report['failures']
report['finished_at']=datetime.now(timezone.utc).isoformat()
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'complete':report['complete'],'files':len(report['files'])}),flush=True)
