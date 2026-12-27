"""Match two Qwen3 configurations to the published BF16 directories without fetching tensors."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
from datetime import datetime, timezone
from importlib import import_module
import json
import math
from pathlib import Path
import requests
from part17_reader_zip import ROOT,read,digest,write

SELF=Path(__file__).resolve()
HEADERS=import_module('mimo-headers-20261227')
GET=import_module('cifar-card-20261227')
PINS={"Qwen/Qwen3-8B":"b968826d9c46dd6066d109eabc6255188de91218","Qwen/Qwen3-30B-A3B":"ad44e777bcd18fa416d9da3bd8f70d33ebb85d39"}
INDEX='model.safetensors.index.json'


def expected(cfg):
    assert cfg['torch_dtype']=='bfloat16' and not cfg['tie_word_embeddings'] and not cfg['attention_bias']
    dim=cfg['hidden_size']
    vocab=cfg['vocab_size']
    h=cfg['head_dim']
    q=h*cfg['num_attention_heads']
    kv=h*cfg['num_key_value_heads']
    entries={'model.embed_tokens.weight':[vocab,dim],'lm_head.weight':[vocab,dim],
             'model.norm.weight':[dim]}
    for i in range(cfg['num_hidden_layers']):
        layer=f'model.layers.{i}.'
        local={'input_layernorm':[dim],'post_attention_layernorm':[dim],
               'self_attn.q_norm':[h],'self_attn.k_norm':[h],
               'self_attn.q_proj':[q,dim],'self_attn.k_proj':[kv,dim],
               'self_attn.v_proj':[kv,dim],'self_attn.o_proj':[dim,q]}
        if 'num_experts' in cfg:
            assert cfg['decoder_sparse_step']==1 and cfg['mlp_only_layers']==[]
            local['mlp.gate']=[cfg['num_experts'],dim]
            width=cfg['moe_intermediate_size']
            branches=[f'mlp.experts.{n}.' for n in range(cfg['num_experts'])]
        else:
            width=cfg['intermediate_size']
            branches=['mlp.']
        for path in branches:
            local.update({path+'gate_proj':[width,dim],path+'up_proj':[width,dim],
                          path+'down_proj':[dim,width]})
        entries.update({layer+name+'.weight':shape for name,shape in local.items()})
    return entries


def header(job):
    url,name,meta,shapes=job
    pre,total=HEADERS.bounded(url,0,8)
    n=int.from_bytes(pre,'little')
    assert 0<n<=1024**2 and n%8==0
    text,again=HEADERS.bounded(url,8,n+8)
    assert total==again==meta['size']==meta['lfs']['size']
    records=json.loads(text,object_pairs_hook=HEADERS.unique)
    assert records.pop('__metadata__',{}).get('format')=='pt'
    assert shapes.keys()==records.keys()
    pos=0
    for key,value in sorted(records.items(),key=lambda r:r[1]['data_offsets'][0]):
        assert value['dtype']=='BF16' and value['shape']==shapes[key],key
        old=pos
        pos+=2*math.prod(shapes[key])
        assert value['data_offsets']==[old,pos]
    assert 8+n+pos==total
    print(name,n+8,len(records),pos,flush=True)
    return dict(name=name,fields=len(records),bytes=total,prefix=8,json=n,payload=pos,
                header_sha256=sha256(pre+text).hexdigest(),declared_sha256=meta['lfs']['sha256'])


def inspect(repo,rev):
    with requests.Session() as c:
        lookup=f'https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true'
        info=json.loads(GET.bounded(c,lookup,3000000))
        assert info['sha']==rev and info['id']==repo and info['cardData']['license']=='apache-2.0'
        files={r['rfilename']:r for r in info['siblings']}
        path=f'https://huggingface.co/{repo}/resolve/{rev}/'
        saved={}
        for key in ['config.json',INDEX,'README.md']:
            entry=files[key]
            assert entry['size']<=2000000
            body=GET.bounded(c,path+key,entry['size'])
            assert len(body)==entry['size']
            assert sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()==entry['blobId']
            saved[key]=dict(bytes=len(body),blob=entry['blobId'],sha256=sha256(body).hexdigest())
            if key==INDEX:idx=json.loads(body,object_pairs_hook=HEADERS.unique)
            if key=='config.json':cfg=json.loads(body)
            if key=='README.md':
                assert (b'30.5B in total and 3.3B activated' if 'A3B' in repo else b'8.2B') in body
    shapes=expected(cfg)
    parts=idx['weight_map']
    assert parts.keys()==shapes.keys()
    names={k for k in files if k.endswith('.safetensors')}
    assert names==set(parts.values())
    jobs=[(path+name,name,files[name],{k:shapes[k] for k,v in parts.items() if v==name})
          for name in sorted(names)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(header,jobs))
    stored=sum(math.prod(v) for v in shapes.values())
    assert stored==info['safetensors']['total']==info['safetensors']['parameters']['BF16']
    payload=sum(x['payload'] for x in rows)
    assert payload==stored*2==idx['metadata']['total_size']
    overhead=sum(x['prefix']+x['json'] for x in rows)
    length=sum(x['bytes'] for x in rows)
    assert length==payload+overhead
    plus_index=length+saved[INDEX]['bytes']
    assert plus_index==info['safetensors']['totalFileSize']
    lesson=ROOT/'docs/zh-cn/models/qwen3.md'
    assert f'{stored:,} | {payload/2**30:.3f} GiB' in lesson.read_text('utf8')
    routed=sum(math.prod(v) for k,v in shapes.items() if '.mlp.experts.' in k)
    if routed:
        assert cfg['num_experts_per_tok']==8 and cfg['num_experts']==128
        assert routed==3*cfg['hidden_size']*cfg['moe_intermediate_size']*128*cfg['num_hidden_layers']
    return dict(repository=repo,commit=rev,api=lookup,license=info['cardData']['license'],
                metadata=saved,parameters=stored,payload=payload,header=overhead,shards=rows,fields=len(shapes),
                all_shards=length,with_index=plus_index,expertElements=routed)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    record=dict(program=digest(SELF),loader=digest(GET.SELF),ranges=digest(HEADERS.SELF),
                chapter=digest(ROOT/'docs/zh-cn/models/qwen3.md'),networksRun=False,tensorPayloadRead=False,
                items=[inspect(repo,rev) for repo,rev in PINS.items()])
    result=SELF.with_suffix('.json')
    if not result.exists():
        write(result,dict(retrieved=datetime.now(timezone.utc).isoformat(timespec='seconds'),**record))
    before=read(result)
    before.pop('retrieved')
    assert before==record
    for row in record['items']:
        print(row['repository'],row['payload'],row['header'],row['with_index'],flush=True)
