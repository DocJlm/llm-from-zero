"""Cache the pinned official pure-Python wheel; no pip install or environment mutation."""
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import datetime,hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/cola-code-v1/einops'
C.mkdir(exist_ok=False);op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[]
def fetch(rel,url):
    with op.open(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as resp:b=resp.read()
    p=C/rel
    with p.open('xb') as f:f.write(b)
    rows.append({'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(b),
                 'sha256':hashlib.sha256(b).hexdigest(),'kind':'dependency_source','status_at_acquisition':'not_read'})
    return p,b
_,raw=fetch('pypi-0.8.1.json','https://pypi.org/pypi/einops/0.8.1/json')
meta=json.loads(raw);wheels=[x for x in meta['urls'] if x['filename'].endswith('py3-none-any.whl')]
assert len(wheels)==1
w=wheels[0];path,b=fetch(w['filename'],w['url']);assert hashlib.sha256(b).hexdigest()==w['digests']['sha256']
assert not meta['info'].get('requires_dist'),meta['info'].get('requires_dist')
derived=[];target=C/'unpacked';target.mkdir()
with zipfile.ZipFile(path) as archive:
    for info in archive.infolist():
        if info.is_dir():continue
        dst=(target/info.filename).resolve();assert dst.is_relative_to(target.resolve())
        dst.parent.mkdir(parents=True,exist_ok=True);content=archive.read(info)
        with dst.open('xb') as f:f.write(content)
        derived.append({'path':dst.relative_to(R).as_posix(),'bytes':len(content),'sha256':hashlib.sha256(content).hexdigest(),
                        'status_at_acquisition':'not_read'})
(D/'einops-acquisition.json').write_text(json.dumps({'version':'0.8.1','retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'files':rows,'derived_files':derived,'environment_installs':0},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({'version':'0.8.1','wheel_bytes':len(b),'unpacked_files':len(derived),'environment_installs':0}))
