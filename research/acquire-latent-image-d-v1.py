"""Capture adopted environment/AMP/DDP documentation; no runtime installation."""
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import Request,urlopen
import json,hashlib

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'.references/multimodal-latent-image/d-resources-v1'
MANIFEST=ROOT/'research/manifests/multimodal-latent-image-d-resources-v1.json'
assert not OUT.exists() and not MANIFEST.exists();OUT.mkdir(parents=True)
m=dict(started_at=datetime.now(timezone.utc).isoformat(),files=[],failures=[],complete=False,reading_claim=False,installed=False)
def save():MANIFEST.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
for name,url in [('numpy-1.26.4.html','https://numpy.org/doc/stable/release/1.26.4-notes.html'),
    ('python-3.12.10.html','https://www.python.org/downloads/release/python-31210/'),
    ('amp-2.9.html','https://docs.pytorch.org/docs/2.9/notes/amp_examples.html'),
    ('ddp-2.9.html','https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html'),
    ('torch-init-1.7.0.py','https://raw.githubusercontent.com/pytorch/pytorch/v1.7.0/torch/__init__.py')]:
    try:
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-reading/1.0'}),timeout=40) as r:b=r.read(2000001)
        assert len(b)<=2000000
        p=OUT/name;p.write_bytes(b)
        m['files'].append(dict(path=p.relative_to(ROOT).as_posix(),url=url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),reading_status='acquired_not_read'));save()
    except Exception as exc:m['failures'].append(dict(url=url,error=repr(exc)));save();raise
m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat();save()
print(json.dumps(dict(files=len(m['files']),installed=False)))
