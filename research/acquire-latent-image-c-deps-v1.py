"""Use the verified PyPI0.4.3 sdist after the missing Git tag; no installation."""
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import Request,urlopen
import hashlib
import json
import tarfile

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'.references/multimodal-latent-image/c-deps-v1'
MANIFEST=ROOT/'research/manifests/multimodal-latent-image-c-deps-v1.json'
assert not OUT.exists() and not MANIFEST.exists();OUT.mkdir(parents=True)
m=dict(started_at=datetime.now(timezone.utc).isoformat(),files=[],failures=[],complete=False,reading_claim=False,
    previous_attempt=dict(manifest='research/manifests/multimodal-latent-image-c-inputs-v1.json',tool='eac40a',
        terminal_error='GitHub422: no commit for0.4.3; two label files acquired before failure'),
    package_installed=False,model_weights_or_image_datasets_downloaded=False)
def save():MANIFEST.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
def put(rel,b,**extra):
    p=OUT/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    m['files'].append(dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),reading_status='acquired_not_read',**extra));save();return p
def fetch(rel,url,limit=2000000):
    try:
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-reading/1.0'}),timeout=40) as r:b=r.read(limit+1)
        assert len(b)<=limit
        return put(rel,b,url=url)
    except Exception as exc:m['failures'].append(dict(path=rel,url=url,error=repr(exc)));save();raise
meta=fetch('albumentations-pypi0.4.3.json','https://pypi.org/pypi/albumentations/0.4.3/json')
release=json.loads(meta.read_bytes());source=next(r for r in release['urls'] if r['filename']=='albumentations-0.4.3.tar.gz')
assert source['digests']['sha256']=='358318cc2f8b5ef5a2cb9834d751172cc4c64fa1ef9c8ed9bb9a0ac7afa25b87'
archive=fetch(source['filename'],source['url'],5000000)
assert archive.stat().st_size==source['size'] and hashlib.sha256(archive.read_bytes()).hexdigest()==source['digests']['sha256']
with tarfile.open(archive) as tar:
    names=tar.getnames();m['sdist_member_count']=len(names)
    for name in ['LICENSE','albumentations/augmentations/transforms.py','albumentations/augmentations/functional.py']:
        member='albumentations-0.4.3/'+name
        with tar.extractfile(member) as f:b=f.read()
        put('albumentations/'+name,b,sdist_member=member,archive_sha256=source['digests']['sha256'])
for p,url in [('imagenet-download.html','https://www.image-net.org/download.php'),
    ('torch-load-2.9.html','https://docs.pytorch.org/docs/2.9/generated/torch.load.html'),
    ('torch-serialization-2.9.html','https://docs.pytorch.org/docs/2.9/notes/serialization.html')]:fetch('docs/'+p,url)
m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat();save()
print(json.dumps(dict(files=len(m['files']),sdist_members=m['sdist_member_count'],installed=False)))
