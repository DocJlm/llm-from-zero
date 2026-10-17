"""Acquire only adopted label/preprocessing text and official documentation."""
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import Request,urlopen
import json
import hashlib
import subprocess

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'.references/multimodal-latent-image/c-inputs-v1'
MANIFEST=ROOT/'research/manifests/multimodal-latent-image-c-inputs-v1.json'
assert not OUT.exists() and not MANIFEST.exists();OUT.mkdir(parents=True)
m=dict(started_at=datetime.now(timezone.utc).isoformat(),files=[],failures=[],complete=False,reading_claim=False,
       model_weights_or_image_datasets_downloaded=False)
def save():MANIFEST.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
def record(rel,b,url,blob=None):
    if blob:assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==blob
    p=OUT/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    row=dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),url=url,reading_status='acquired_not_read')
    if blob:row['git_blob_sha1']=blob
    m['files'].append(row);save();return b
def fetch(rel,url,blob=None):
    try:
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-reading/1.0'}),timeout=40) as r:b=r.read(2000001)
        assert len(b)<=2000000
        return record(rel,b,url,blob)
    except Exception as exc:m['failures'].append(dict(path=rel,url=url,error=repr(exc)));save();raise
tree=json.loads((ROOT/'.references/multimodal-latent-image/implementation-v1/ldm/tree.json').read_bytes())
blobs={r['path']:r['sha'] for r in tree['tree'] if r['type']=='blob'}
for p in ['data/index_synset.yaml','data/imagenet_clsidx_to_label.txt']:
    fetch('ldm/'+p,'https://raw.githubusercontent.com/CompVis/latent-diffusion/a506df5756472e2ebaf9078affdde2c4f1502cd4/'+p,blobs[p])
repo='albumentations-team/albumentations';api=f'repos/{repo}/commits/0.4.3'
b=subprocess.check_output(['gh','api',api]);record('albumentations/commit.json',b,'https://api.github.com/'+api);sha=json.loads(b)['sha']
api=f'repos/{repo}/git/trees/{sha}?recursive=1';b=subprocess.check_output(['gh','api',api]);record('albumentations/tree.json',b,'https://api.github.com/'+api)
tree=json.loads(b);assert not tree['truncated'];blobs={r['path']:r['sha'] for r in tree['tree'] if r['type']=='blob'}
for p in ['LICENSE','albumentations/augmentations/transforms.py','albumentations/augmentations/functional.py']:
    fetch('albumentations/'+p,f'https://raw.githubusercontent.com/{repo}/{sha}/{p}',blobs[p])
for p,url in [('imagenet-download.html','https://www.image-net.org/download.php'),
    ('torch-load-2.9.html','https://docs.pytorch.org/docs/2.9/generated/torch.load.html'),
    ('torch-serialization-2.9.html','https://docs.pytorch.org/docs/2.9/notes/serialization.html')]:fetch('docs/'+p,url)
m['albumentations_revision']=sha;m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat();save()
print(json.dumps(dict(files=len(m['files']),albumentations_revision=sha,weights_downloaded=False)))
