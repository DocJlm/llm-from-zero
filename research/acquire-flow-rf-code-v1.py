"""Selected author RF control flow and configs; never execute the upstream code."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request,urlopen
import hashlib,json
import fitz
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-flow/rf-guide-v1'
OUT=ROOT/'research/manifests/multimodal-flow-rf-code-v1.json'
assert not OUT.exists()
prior=json.loads((ROOT/'research/manifests/multimodal-flow-rf-guide-v1.json').read_bytes())
tree={r['path']:r for r in json.loads((BASE/'rf-tree.json').read_bytes())['tree'] if r['type']=='blob'}
paths=['README.md','ImageGeneration/main.py','ImageGeneration/losses.py','ImageGeneration/sde_lib.py',
       'ImageGeneration/sampling.py','ImageGeneration/run_lib_reflow.py','ImageGeneration/utils.py',
       'ImageGeneration/configs/default_cifar10_configs.py']
paths += [p for p in tree if p.startswith('ImageGeneration/configs/rectified_flow/cifar10')]
m={'started_at':datetime.now(timezone.utc).isoformat(),'commit':prior['commit'],'repository':prior['repository'],
   'scope':'selected RF image training/reflow/sampling entry and configs; no execution or whole-repository credit',
   'files':[],'derived':[],'failures':[],'complete':False,'model_runs':0,
   'license_named_paths_in_tree':[p for p in tree if 'license' in p.lower()]}
def ident(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save():OUT.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
for name in paths:
    p=BASE/'rf-repo'/name;assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True)
    url=f'https://raw.githubusercontent.com/{m["repository"]}/{m["commit"]}/{name}'
    try:
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-research/1.0'}),timeout=45) as r:b=r.read(2000001)
        assert len(b)<=2000000
        blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert blob==tree[name]['sha']
        p.write_bytes(b);row=dict(**ident(p),url=url,upstream_path=name,blob_sha=blob,lines=len(b.decode().splitlines()),reading_state='acquired_not_read')
        m['files'].append(row);save();print(json.dumps({'file':name,'lines':row['lines']}),flush=True)
    except Exception as e:m['failures'].append({'path':name,'error':str(e)});save();raise
# Only selected Guide ranges will be read; keep the rest visibly pending.
doc=fitz.open(BASE/'guide-v1.pdf');selected=list(range(25,35))+list(range(71,76))
for n in selected:
    p=BASE/'guide-v1'/f'page-{n:02}.png';assert not p.exists()
    doc[n-1].get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(p);m['derived'].append(ident(p))
m['guide_additionally_rendered_pages']=selected;m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat();save()
print(json.dumps({'complete':True,'files':len(m['files']),'guide_pages_rendered':selected,'read':False}),flush=True)
