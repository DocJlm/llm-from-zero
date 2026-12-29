"""Inspect pinned file listings, project files and bounded headers only. Never load model tensors."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
from math import prod
from pathlib import Path
import re
from time import sleep

io=import_module('family-december-20261228')
FILE=Path(__file__).resolve()
OUT=FILE.parents[1]/'manifests'/(FILE.stem+'.json')
SPECS=[
    ('Nano','mistralai/NemoChonk-Nano-95B-A7B-Preview','001e8a39c5a0559a4da5683056bcc5547f0a2a18',4,'95.2','6.7'),
    ('Flash','mistralai/NemoChonk-Flash-422B-A24B-Preview','5941d164b2d55751022d52304750b9878eafac29',13,'422.1','24.1')
]
INDEX='consolidated.safetensors.index.json'


def get(url,span=None):
    import requests
    for attempt in range(3):
        try:
            return io.read(url,span)
        except requests.RequestException as e:
            if attempt==2 or getattr(e.response,'status_code',None) in (401,403,404):
                raise RuntimeError('metadata unavailable: '+url.rsplit('/',1)[-1]) from None
            sleep(2+attempt)


def inspect(spec):
    key,repo,rev,num,total,active=spec
    meta=json.loads(get(f'https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true'))
    assert (meta['id'],meta['sha'])==(repo,rev)
    info={f['rfilename']:f for f in meta['siblings']}
    base=f'https://huggingface.co/{repo}/resolve/{rev}/'
    docs={}
    for name in ['params.json','README.md','LICENSE.md',INDEX]:
        blob=get(base+name)
        docs[name]=dict(sha256=io.checked(blob,info[name]),size=len(blob),git=info[name]['blobId'])
        if name=='params.json':
            params=json.loads(blob)
        elif name=='README.md':
            card=blob.decode()
            assert f'| Total parameters | {total}B |' in card
            assert f'| Active parameters | {active}B |' in card
            assert '512 routed experts (top-10) plus a shared expert' in card
        elif name=='LICENSE.md':
            assert blob.decode().splitlines()[0]=='# Mistral 5 Ecosystem Open-Weight License'
        else:
            index=json.loads(blob)
    path=params['hybrid_layer_pattern']
    assert len(path)==params['n_layers'] and f'{len(path)} sublayers' in card
    moe=params['moe']
    e,k,d,w=(moe[field] for field in ['num_experts','num_experts_per_tok','expert_latent_dim','expert_hidden_dim'])
    assert (e,k,moe['num_shared_experts'])==(512,10,1)
    assert params['converted']['PackMxfp4RoutedExperts'] and moe['experts_fake_quant']=='mxfp4'
    assert params['mtp']['n_layers']==1 and params['mtp']['is_moe']
    names=sorted(n for n in info if n.endswith('.safetensors'))
    where=index['weight_map']
    assert len(names)==num and set(names)==set(where.values())
    headers={}
    tensors={}
    for n in names:
        size=info[n]['size']
        url=base+n
        lead=get(url,(0,7,size))
        count=int.from_bytes(lead,'little')
        assert 0<count<12_000_000 and count+8<size
        header=lead+get(url,(8,count+7,size))
        members=io.audit_header(header,size,{a for a,b in where.items() if b==n})
        assert not members.keys() & tensors.keys()
        tensors.update(members)
        headers[n]=dict(size=size,header=len(header),header_sha256=io.digest(header),entries=len(members))
        print(key,n,len(members),flush=True)
    logical=sum(x['size']-x['header'] for x in headers.values())
    assert where.keys()==tensors.keys() and logical==index['metadata']['total_size'],(key,logical,index['metadata'])
    assert all(path[i-1] in 'M*' for i,c in enumerate(path) if c=='E')
    indices=[i-1 for i,c in enumerate(path) if c=='E']
    expected={f'layers.{i}' for i in indices}
    observed={name.split('.experts.')[0] for name in where if '.experts.' in name}
    assert observed==expected|{'mtp_layers.0'},(observed-expected,expected-observed)
    assert not any(name.startswith(f'layers.{n+1}.') for n in indices for name in where)
    assert all(f'layers.{i}.attention.wq.weight' in where for i in indices)
    assert all(f'layers.{i}.ffn.ffn.w1.weight' in where for i,c in enumerate(path) if c=='-')
    assert all(f'layers.{i}.attention.w_beta.weight' in where for i,c in enumerate(path) if c=='M')
    assert all(f'layers.{i}.attention.indexer.wq_b.weight' in where for i,c in enumerate(path) if c=='*')
    route_names=set()
    shared_shapes=set()
    for namespace in sorted(observed):
        for number in range(e):
            for direction,rows,cols in [('w1',w,d),('w2',d,w)]:
                for field,div in [('weight',2),('weight_scale',32)]:
                    name=f'{namespace}.experts.{number}.{direction}.{field}'
                    item=tensors[name]
                    assert item['dtype']=='U8' and item['shape']==[rows,cols//div],(name,item)
                    route_names.add(name)
        if namespace in expected:
            for direction in ('w1','w2'):
                shared=tensors[namespace+'.shared_experts.'+direction+'.weight']
                shared_shapes.add((direction,shared['dtype'],*shared['shape']))
    assert route_names=={name for name in where if '.experts.' in name}
    def group(name):
        if name in route_names:
            if name.startswith('mtp_layers.'):
                return 'mtp_experts'
            return 'scale' if name.endswith('_scale') else 'packed'
        return 'other'
    totals=Counter()
    for name,entry in tensors.items():
        totals[group(name)]+=entry['data_offsets'][1]-entry['data_offsets'][0]
    assert sum(totals.values())==logical
    data=dict(name=key,repo=repo,revision=rev,files=docs,pattern=path,n_layers=len(path),width=params['dim'],
              routed=e,selected=k,shared=moe['num_shared_experts'],latent=d,hidden=w,
              cardB=dict(total=total,active=active),namespaces=indices,sharedShapes=sorted(map(list,shared_shapes)),
              headers=headers,tensors=len(tensors),expertEntries=len(route_names),payloadByGroup=dict(totals),
              payload=logical,headersOnly=True)
    data['arithmetic']=recompute(data)
    return data


def recompute(data):
    ids=[i-1 for i,c in enumerate(data['pattern']) if c=='E']
    assert data['namespaces']==ids and len(ids)==len(set(ids))
    count=len(ids)
    e,k,w,d=data['routed'],data['selected'],data['hidden'],data['latent']
    assert (e,k)==(512,10) and d%32==w%32==0
    per=2*d*w
    all_slots=per*e*count
    active_slots=per*k*count
    group=data['payloadByGroup']
    assert group['packed']==all_slots//2 and group['scale']==all_slots//32
    assert group['mtp_experts']==per*e*17//32
    assert sum(group.values())==data['payload']
    assert data['expertEntries']==(count+1)*e*4
    headers=list(data['headers'].values())
    assert sum(t['size']-t['header'] for t in headers)==data['payload']
    assert sum(t['entries'] for t in headers)==data['tensors']
    return dict(layers=count,parametersPerExpert=per,routedSlots=all_slots,chosenSlots=active_slots,
                scaleBytes=all_slots//32,routedBytes=all_slots*17//32,notChosen=all_slots-active_slots,
                twoTokensDisjoint=active_slots*2,twoTokensSame=active_slots,fullHeaderBytes=sum(t['header'] for t in headers))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser=ArgumentParser()
    parser.add_argument('--fetch',action='store_true')
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    if args.fetch:
        output=dict(program=io.digest(FILE.read_bytes()),helper=io.digest(Path(io.__file__).read_bytes()),
                    models=[inspect(spec) for spec in SPECS])
        raw=(json.dumps(output,ensure_ascii=False,indent=2)+'\n').encode()
        if args.write:
            OUT.write_bytes(raw)
        assert OUT.read_bytes()==raw
    else:
        assert not args.write
        output=json.loads(OUT.read_bytes())
    assert output['program']==io.digest(FILE.read_bytes()) and output['helper']==io.digest(Path(io.__file__).read_bytes())
    for model,spec in zip(output['models'],SPECS,strict=True):
        assert (model['name'],model['repo'],model['revision'],len(model['headers']))==spec[:4]
        assert model['arithmetic']==recompute(model)
        print(model['name'],model['payloadByGroup'],model['arithmetic'])
