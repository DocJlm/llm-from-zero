"""Confront the published Large 4 topology with the fixed index and file headers, without tensor data."""
from argparse import ArgumentParser
from collections import Counter
from importlib import import_module
import json
from pathlib import Path

checks=import_module('mistral-five-20261229')
get,io=checks.get,checks.io
SELF=Path(__file__).resolve()
OUT=SELF.parents[1]/'manifests'/(SELF.stem+'.json')
REPO='mistralai/Mistral-Large-4-1T-A52B'
PIN='6c0166e17ab8a3d504ff1553804abec9fb0993dc'
PAPER='assets/technical_report.pdf'
INDEX='consolidated.safetensors.index.json'


def inspect():
    meta=json.loads(get(f'https://huggingface.co/api/models/{REPO}/revision/{PIN}?blobs=true'))
    assert (meta['id'],meta['sha'])==(REPO,PIN)
    info={f['rfilename']:f for f in meta['siblings']}
    base=f'https://huggingface.co/{REPO}/resolve/{PIN}/'
    files={}
    for n in ['params.json','config.json',INDEX,'README.md','LICENSE',PAPER]:
        raw=get(base+n)
        files[n]=dict(git=info[n]['blobId'],size=len(raw),sha256=io.checked(raw,info[n]))
        if n=='params.json':
            native=json.loads(raw)
        if n=='config.json':
            cfg=json.loads(raw)['text_config']
        if n==INDEX:
            idx=json.loads(raw)
        if n==PAPER:
            assert files[n]['sha256']=='29e174cbd28b8ed85fa964dc2ab87fc5bf8b266a1672be7501e4a4b17d6a2b56'
        if n=='LICENSE':
            assert raw.decode().splitlines()[0].strip()=='Mistral Ecosystem Open-Weight License'
    n=native['n_layers']
    assert n==cfg['num_hidden_layers']==72
    kv=[int(x) for x in native['kv_sharing']['source_layers_str'].split(',')]
    indexer=native['dsa']['sharing'].split(',')
    assert kv==cfg['kv_source_layers'] and indexer==cfg['indexer_types']
    assert n==len(kv)==len(indexer)
    assert native['dsa']['topk']==cfg['index_topk']==2048
    assert native['kv_lora_rank']==cfg['kv_lora_rank']==512
    assert native['dim']==cfg['hidden_size']==6144
    assert native['moe']['num_experts']==cfg['n_routed_experts']==128
    assert native['moe']['num_experts_per_tok']==cfg['num_experts_per_tok']==4
    assert native['moe']['num_shared_experts']==cfg['n_shared_experts']==1
    assert native['moe']['expert_hidden_dim']==cfg['moe_intermediate_size']==6144
    assert native['moe']['first_k_dense_replace']==1
    m=idx['weight_map']
    shards=sorted(k for k in info if k.endswith('.safetensors'))
    assert len(shards)==54 and set(shards)==set(m.values())
    probes={}
    for field in ['wq.weight','wkv_a_with_mqa.weight','kv_a_norm.weight','wkv_b.weight','indexer.wq_b.weight']:
        probes[field]=[i for i in range(n) if f'layers.{i}.attention.{field}' in m]
    assert probes['wq.weight']==probes['wkv_b.weight']==list(range(n))
    assert probes['wkv_a_with_mqa.weight']==probes['kv_a_norm.weight']==[i for i in range(n) if i==kv[i]]
    assert probes['indexer.wq_b.weight']==[i for i in range(n) if indexer[i]=='full']
    assert sum('.experts.' in k for k in m)==71*128*6
    print('index',len(m),Counter(indexer),len(set(kv)),flush=True)
    tensors={}
    meta_headers={}
    for i,name in enumerate(shards,1):
        url=base+name
        size=info[name]['size']
        lead=get(url,(0,7,size))
        count=int.from_bytes(lead,'little')
        assert 0<count<12_000_000 and count+8<size
        data=lead+get(url,(8,count+7,size))
        entries=io.audit_header(data,size,{k for k,v in m.items() if v==name})
        assert not tensors.keys() & entries.keys()
        tensors.update(entries)
        meta_headers[name]=dict(size=size,header=len(data),header_sha256=io.digest(data),entries=len(entries))
        if i%5==0 or i==len(shards):
            print('headers',i,len(tensors),flush=True)
    assert tensors.keys()==m.keys()
    payload=sum(h['size']-h['header'] for h in meta_headers.values())
    assert payload==idx['metadata']['total_size']
    for layer in range(1,n):
        for e in [f'experts.{k}' for k in range(128)]+['shared_experts']:
            for proj in ['w1','w2','w3']:
                prefix=f'layers.{layer}.{e}.{proj}.'
                for suffix,dtype,size in [('weight','F8_E4M3',6144),('qscale_weight','F32',48)]:
                    v=tensors[prefix+suffix]
                    assert v['dtype']==dtype and v['shape']==[size,size],(prefix,suffix,v)
    shapes={}
    for field,ids in probes.items():
        dims=Counter(tuple(tensors[f'layers.{l}.attention.{field}']['shape']) for l in ids)
        shapes[field]=[[list(k),v] for k,v in sorted(dims.items())]
    return dict(repo=REPO,revision=PIN,files=files,layers=n,kv=kv,indexer=indexer,probes=probes,shapes=shapes,
                entries=len(m),payload=payload,headers=meta_headers,cardOrReportNotMeasurement=True)


def derive(result):
    shared=[i for i,v in enumerate(result['kv']) if i!=v]
    missing=[i for i,v in enumerate(result['indexer']) if v=='shared']
    assert shared==list(range(39,72,4)) and set(result['kv'][i] for i in shared)=={35}
    assert missing==[i for i in range(16,72) if i%4 in (1,2)]
    assert not set(missing)&set(shared)
    assert result['probes']['wkv_a_with_mqa.weight']==[i for i in range(72) if i not in shared]
    assert result['probes']['indexer.wq_b.weight']==[i for i in range(72) if i not in missing]
    assert len(result['headers'])==54
    assert sum(h['entries'] for h in result['headers'].values())==result['entries']
    assert sum(h['size']-h['header'] for h in result['headers'].values())==result['payload']
    return dict(kvProducers=72-len(shared),kvConsumers=shared,indexerWeights=72-len(missing),
                sharedIndexLayers=missing,routed=71*128*3*6144**2,perTokenRouted=71*4*3*6144**2,
                sharedExpert=71*3*6144**2,scaleBytes=71*128*3*48*48*4)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser=ArgumentParser()
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--fetch',action='store_true')
    args=parser.parse_args()
    inputs={f.name:io.digest(f.read_bytes()) for f in (SELF,checks.FILE,Path(io.__file__))}
    if args.fetch:
        result=inspect()
        result.update(programs=inputs,counts=derive(result))
        raw=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode()
        if args.write:
            OUT.write_bytes(raw)
        assert raw==OUT.read_bytes()
    else:
        assert not args.write
        result=json.loads(OUT.read_bytes())
    assert result['programs']==inputs and result['revision']==PIN and result['counts']==derive(result)
    print(result['counts'],result['shapes'])
