"""Fetch adopted data readers and one training config at the pinned LDM revision."""
from pathlib import Path
from urllib.request import Request, urlopen
from datetime import datetime, timezone
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-latent-image/data-v1'
MANIFEST=ROOT/'research/manifests/multimodal-latent-image-data-v1.json'
assert not OUT.exists() and not MANIFEST.exists()
OUT.mkdir(parents=True)
sha='a506df5756472e2ebaf9078affdde2c4f1502cd4'
tree_path=ROOT/'.references/multimodal-latent-image/implementation-v1/ldm/tree.json'
old=json.loads((ROOT/'research/manifests/multimodal-latent-image-implementation-v1.json').read_bytes())
tree_identity=next(r for r in old['files'] if r['path']==tree_path.relative_to(ROOT).as_posix())
assert hashlib.sha256(tree_path.read_bytes()).hexdigest()==tree_identity['sha256']
tree={r['path']:r for r in json.loads(tree_path.read_bytes())['tree'] if r['type']=='blob'}


def ident(p):
    b=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


m=dict(started_at=datetime.now(timezone.utc).isoformat(),repository='CompVis/latent-diffusion',revision=sha,
       tree=ident(tree_path),files=[],failures=[],complete=False,reading_claim=False,model_assets_downloaded=False)
for rel in ['ldm/data/base.py','ldm/data/imagenet.py','ldm/data/lsun.py','configs/latent-diffusion/cin-ldm-vq-f8.yaml']:
    url=f'https://raw.githubusercontent.com/CompVis/latent-diffusion/{sha}/{rel}'
    try:
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-reading/1.0'}),timeout=30) as response:
            b=response.read(1000001)
        assert len(b)<=1000000
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==tree[rel]['sha']
        p=OUT/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        m['files'].append(dict(**ident(p),url=url,git_blob_sha1=tree[rel]['sha'],lines=len(b.decode('utf-8').splitlines()),reading_status='acquired_not_read'))
    except Exception as exc:
        m['failures'].append(dict(path=rel,error=repr(exc)));raise
    finally:MANIFEST.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat()
MANIFEST.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(dict(complete=True,files=[dict(path=r['path'],lines=r['lines']) for r in m['files']],reading_claim=False)))
