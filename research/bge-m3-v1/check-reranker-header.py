"""Validate the fixed v2-m3 reranker head and layer shapes using only its safetensors header."""
import hashlib
import json
from pathlib import Path
import re
from urllib.request import Request,urlopen

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
source=json.loads((ROOT/'research/manifests/bge-m3-20261114.json').read_bytes())
model='bge-reranker-v2-m3'
revision=source['models'][model]
url=f'https://huggingface.co/BAAI/{model}/resolve/{revision}/model.safetensors'
def get(lo,hi):
    # The query key also distinguishes the two ranges in HTTP caches.
    req=Request(url+f'?header-range={lo}-{hi}',headers={'Range':f'bytes={lo}-{hi}'})
    with urlopen(req,timeout=35) as r:
        assert r.status==206
        bounds=r.headers['Content-Range']
        assert bounds.startswith(f'bytes {lo}-{hi}/')
        data=r.read()
    assert len(data)==hi-lo+1
    return data,int(bounds.rsplit('/',1)[1])

prefix,bytes_total=get(0,7)
length=int.from_bytes(prefix,'little')
assert 0<length<5_000_000
raw,total=get(8,7+length)
assert total==bytes_total
directory=ROOT/source['snapshot']/model
(directory/'model.header').write_bytes(prefix+raw)
config=json.loads((directory/'config.json').read_bytes())
tensors={k:v for k,v in json.loads(raw).items() if k!='__metadata__'}
ordered=sorted(v['data_offsets'] for v in tensors.values())
assert ordered[0][0]==0 and all(a[1]==b[0] for a,b in zip(ordered,ordered[1:]))
assert ordered[-1][1]+length+8==bytes_total
size=config['hidden_size']
for i in range(config['num_hidden_layers']):
    base=f'roberta.encoder.layer.{i}.'
    for name in ('query','key','value'):
        assert tensors[base+'attention.self.'+name+'.weight']['shape']==[size,size]
    assert tensors[base+'intermediate.dense.weight']['shape']==[config['intermediate_size'],size]
    assert tensors[base+'output.dense.weight']['shape']==[size,config['intermediate_size']]
head={k:v['shape'] for k,v in tensors.items() if k.startswith('classifier.')}
assert head['classifier.out_proj.weight']==[1,size] and head['classifier.dense.weight']==[size,size]
result=dict(url=url,revision=revision,total_bytes=bytes_total,header_bytes=length+8,
            header_sha256=hashlib.sha256(prefix+raw).hexdigest(),tensors=len(tensors),
            layers=config['num_hidden_layers'],head=head)
(HERE/'reranker-header.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(result)
