"""Pin public ViT checkpoint metadata for a future experiment design; no weights."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-vit/hf-vit-b16-v1'
REPO='google/vit-base-patch16-224'


def fetch(url,path):
    with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-source-research/1.0'}),timeout=35) as response:
        raw=response.read(4_000_001)
        if len(raw)>4_000_000:raise RuntimeError('metadata byte limit')
        result=dict(url=url,effective_url=response.url,http_status=response.status,content_type=response.headers.get('Content-Type'))
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
    result['identity']=dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    return raw,result


def main():
    if OUT.exists():raise RuntimeError('preserve existing metadata acquisition')
    records=[]
    raw,meta=fetch(f'https://huggingface.co/api/models/{REPO}?blobs=true',OUT/'model-info.json');records.append(meta)
    info=json.loads(raw);revision=info['sha']
    for name in ['README.md','config.json','preprocessor_config.json']:
        _,meta=fetch(f'https://huggingface.co/{REPO}/resolve/{revision}/{name}',OUT/name);records.append(meta)
    weights=[r for r in info.get('siblings',[]) if r['rfilename']=='model.safetensors']
    if len(weights)!=1 or 'lfs' not in weights[0]:raise RuntimeError('weight metadata unavailable')
    record=dict(date_utc=datetime.now(timezone.utc).isoformat(),repository=REPO,revision=revision,files=records,
                remote_weight_metadata=weights[0],weight_bytes_downloaded=0,model_executed=False,
                status='metadata_acquired_not_read',reading_scope_pending='model card text and processor/architecture fields; label-map entries need not be enumerated for numeric design')
    manifest=ROOT/'research/manifests/multimodal-vit-checkpoint-v1.json'
    with manifest.open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(dict(revision=revision,weight_metadata=weights[0],metadata_files=[r['identity'] for r in records]),ensure_ascii=False))


if __name__=='__main__':main()
