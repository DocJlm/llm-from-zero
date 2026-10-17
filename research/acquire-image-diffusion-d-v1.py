"""Cache adopted PyTorch resource/precision contracts and two fixed source files."""
from pathlib import Path
from datetime import datetime,timezone
import urllib.request,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-image-diffusion/d-resources-v1';BASE.mkdir(parents=True,exist_ok=False)
rows=[]
def get(url,name):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=35) as r:b=r.read();final=r.url
    p=BASE/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    row={'path':p.relative_to(ROOT).as_posix(),'url':url,'final_url':final,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
         'lines':len(b.decode('utf-8').splitlines()),'reading_status':'acquired_not_read'};rows.append(row)
    return b,row
manifest={'started_at':datetime.now(timezone.utc).isoformat(),'completed':False,'files':rows,'weights_or_data_downloaded':False}
try:
    raw,_=get('https://api.github.com/repos/pytorch/pytorch/commits/v2.9.1','torch-commit.json');commit=json.loads(raw);sha=commit['sha']
    for name in ['torch/amp/grad_scaler.py','torch/nn/parallel/distributed.py']:
        raw,row=get(f'https://raw.githubusercontent.com/pytorch/pytorch/{sha}/{name}',name)
        meta,_=get(f'https://api.github.com/repos/pytorch/pytorch/contents/{name}?ref={sha}',name.replace('/','-')+'.metadata.json')
        info=json.loads(meta);blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        assert blob==info['sha'];row['git_blob_sha1']=blob
    for name,url in [
      ('amp.html','https://docs.pytorch.org/docs/2.9/notes/amp_examples.html'),
      ('distributed.html','https://docs.pytorch.org/docs/2.9/distributed.html'),
      ('checkpoint.html','https://docs.pytorch.org/docs/2.9/checkpoint.html'),
      ('cuda.html','https://docs.pytorch.org/docs/2.9/notes/cuda.html'),
      ('reproducibility.html','https://docs.pytorch.org/docs/2.9/notes/randomness.html'),
      ('profiler.html','https://docs.pytorch.org/docs/2.9/profiler.html'),
      ('sdpa.html','https://docs.pytorch.org/docs/2.9/generated/torch.nn.attention.sdpa_kernel.html'),
      ('deterministic.html','https://docs.pytorch.org/docs/2.9/generated/torch.use_deterministic_algorithms.html')]:get(url,name)
    manifest.update(completed=True,finished_at=datetime.now(timezone.utc).isoformat(),torch_version='2.9.1',torch_commit=sha,
                    torch_commit_date=commit['commit']['committer']['date'],git_blobs_verified=2,
                    reused_ddp_document='.references/multimodal-video/d-resources-v1/ddp-2.9.html')
finally:
    with (ROOT/'research/manifests/multimodal-image-diffusion-d-resources-v1.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'assets':len(rows),'bytes':sum(r['bytes'] for r in rows),'torch_commit':sha,'weights_or_datasets':False}))
