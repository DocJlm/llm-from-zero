"""Selected preprocessing and pinned Lightning 1.4.2 execution dependencies."""
from pathlib import Path
from urllib.request import Request, urlopen
from datetime import datetime, timezone
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-latent-image'
OUT=BASE/'execution-deps-v1'
MANIFEST=ROOT/'research/manifests/multimodal-latent-image-execution-deps-v1.json'
assert not OUT.exists() and not MANIFEST.exists()
OUT.mkdir(parents=True)


def ident(p):
    b=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


specs=[('taming','CompVis/taming-transformers','3ba01b241669f5ade541ce990f7650a3b8f65318',
        BASE/'implementation-v1/taming/tree.json',['taming/data/imagenet.py','taming/data/base.py','taming/data/utils.py']),
       ('lightning','Lightning-AI/pytorch-lightning','b845c449a89f72c78570462aa1a0d05d2f91a6b4',
        BASE/'lightning-v1/tree.json',['pytorch_lightning/loops/batch/training_batch_loop.py',
                                    'pytorch_lightning/loops/epoch/training_epoch_loop.py',
                                    'pytorch_lightning/plugins/precision/native_amp.py',
                                    'pytorch_lightning/plugins/training_type/ddp.py',
                                    'pytorch_lightning/trainer/connectors/checkpoint_connector.py'])]
m=dict(started_at=datetime.now(timezone.utc).isoformat(),repositories=[],files=[],failures=[],complete=False,
       reading_claim=False,model_assets_downloaded=False,installed=False)
for label,repo,sha,tree_path,paths in specs:
    tree_json=json.loads(tree_path.read_bytes());assert not tree_json.get('truncated')
    tree={r['path']:r for r in tree_json['tree'] if r['type']=='blob'}
    m['repositories'].append(dict(repository=repo,revision=sha,tree=ident(tree_path),selected_paths=paths))
    for rel in paths:
        url=f'https://raw.githubusercontent.com/{repo}/{sha}/{rel}'
        try:
            with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-reading/1.0'}),timeout=30) as response:
                b=response.read(1000001)
            assert len(b)<=1000000
            assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==tree[rel]['sha']
            p=OUT/label/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            m['files'].append(dict(**ident(p),url=url,git_blob_sha1=tree[rel]['sha'],lines=len(b.decode('utf-8').splitlines()),reading_status='acquired_not_read'))
        except Exception as exc:
            m['failures'].append(dict(path=rel,error=repr(exc)));raise
        finally:MANIFEST.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat()
MANIFEST.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps(dict(complete=True,files=[dict(path=r['path'],lines=r['lines']) for r in m['files']],reading_claim=False)))
