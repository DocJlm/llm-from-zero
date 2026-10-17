"""Acquire small official documentation/source snapshots only, never model weights."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-video/d-resources-v1'
ITEMS=[
 ('ddp-2.9.html','https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html'),
 ('fsdp2-2.9.html','https://docs.pytorch.org/docs/2.9/distributed.fsdp.fully_shard.html'),
 ('qwen3vl-4.57.3.html','https://huggingface.co/docs/transformers/v4.57.3/en/model_doc/qwen3_vl'),
 ('loss_utils.py','https://raw.githubusercontent.com/huggingface/transformers/47b0e478f324b54f177ea7998a0791870fdd0324/src/transformers/loss/loss_utils.py'),
]


def main():
    if OUT.exists(): raise SystemExit('Preserve existing acquisition directory')
    OUT.mkdir(parents=True)
    manifest={'acquired_at':datetime.now(timezone.utc).isoformat(),'scope':'Versioned official documentation and pinned causal loss source; acquisition does not mean full reading','weights_requested':False,'files':[]}
    for name,url in ITEMS:
        request=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-audit/1.0'})
        with urllib.request.urlopen(request,timeout=30) as response:
            data=response.read(2000001)
            if len(data)>2000000: raise ValueError('Unexpectedly large documentation asset')
            effective=response.url
        path=OUT/name
        with path.open('xb') as stream:stream.write(data)
        manifest['files'].append(dict(path=path.relative_to(ROOT).as_posix(),url=url,effective_url=effective,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),reading_state='not_read'))
    path=ROOT/'research/manifests/multimodal-video-d-resources-v1.json'
    with path.open('xb') as stream:stream.write((json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({'files':len(manifest['files']),'bytes':sum(x['bytes'] for x in manifest['files']),'weights_requested':False}))


if __name__=='__main__':main()
