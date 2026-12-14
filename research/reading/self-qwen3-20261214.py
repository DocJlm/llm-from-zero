"""Recompute Qwen3 LoRA counts from indexed paths, configuration and saved notebook output."""
import ast
from collections import Counter
from fractions import Fraction
import json
from math import prod
from pathlib import Path
import re

from systems_image_batch import ImageBatch
from systems_media_evidence import ROOT, read, digest, blob

HERE=ROOT/'.references'/Path(__file__).stem
PRIOR='1d793903e6747daa28ebab77f62a456191ea3376a9cef6bc5299e02cdb324393'
VERSIONS=[
    ('Qwen3-8B','b968826d9c46dd6066d109eabc6255188de91218','qwen3','5fec83d47888e44a0f3e0ffb2b067ce08e4712d3'),
    ('Qwen3-30B-A3B','ad44e777bcd18fa416d9da3bd8f70d33ebb85d39','qwen3_moe','61e4a88049f656793795ad6a06a9fd5d4c512e84'),
]


def frozen(version):
    name,rev,kind,oid=version
    folder=HERE/name
    meta=read(folder/'head.json')
    assert meta['id']=='Qwen/'+name and meta['sha']==rev and meta['cardData']['license']=='apache-2.0'
    entries={r['rfilename']:r for r in meta['siblings']}
    files={}
    for n in ('config.json','model.safetensors.index.json','LICENSE'):
        b=(folder/n).read_bytes()
        record=entries[n]
        assert len(b)==record['size'] and blob(b)==record['blobId']
        files[n]=dict(bytes=len(b),sha256=digest(b),blob=blob(b),
                      url=f'https://huggingface.co/Qwen/{name}/resolve/{rev}/{n}')
    file='modeling_'+kind+'.py'
    raw=(HERE/file).read_bytes()
    assert blob(raw)==oid
    text=raw.decode()
    assert all(s in text for s in ['config.num_attention_heads * self.head_dim',
                                    'config.num_key_value_heads * self.head_dim','self.down_proj = nn.Linear('])
    if kind=='qwen3_moe':
        assert 'nn.Linear(config.hidden_size, config.num_experts, bias=False)' in text
        assert 'intermediate_size=config.moe_intermediate_size' in text
        assert 'torch.topk(routing_weights, self.top_k, dim=-1)' in text
    files[file]=dict(blob=oid,sha256=digest(raw),url='https://github.com/huggingface/transformers/blob/'
                     f'v4.51.3/src/transformers/models/{kind}/{file}')
    cfg=read(folder/'config.json')
    assert cfg['model_type']==kind
    return files,cfg,read(folder/'model.safetensors.index.json')


def call_args(cell,name,keys):
    tree=ast.parse(''.join(cell['source']))
    call,=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id==name]
    values={k.arg:ast.literal_eval(k.value) for k in call.keywords if k.arg in keys}
    assert set(values)==set(keys)
    return values


def notebook(raw,offset):
    cells=json.loads(raw)['cells']
    lora=call_args(cells[16+offset],'LoraConfig',['r','target_modules','lora_alpha'])
    train=call_args(cells[20+offset],'TrainingArguments',['num_train_epochs','per_device_train_batch_size',
                                                         'gradient_accumulation_steps','logging_steps'])
    def outputs(i):
        return cells[i+offset]['outputs']
    def plain(i):
        return ''.join(''.join(o.get('text',o.get('data',{}).get('text/plain',[]))) for o in outputs(i))
    assert 'num_rows: 3729' in plain(8)
    m=re.search(r'trainable params: ([\d,]+) \|\| all params: ([\d,]+)',plain(18))
    trained,total=(int(t.replace(',','')) for t in m.groups())
    step=int(re.search(r'TrainOutput\(global_step=(\d+)',plain(23))[1])
    runtime=float(re.search(r"'train_runtime': ([\d.]+)",plain(23))[1])
    tables=[''.join(o.get('data',{}).get('text/html',[])) for o in outputs(23)]
    table,=[s for s in tables if 'Training Loss' in s]
    stripped=' '.join(re.sub(r'<[^>]+>',' ',table).split())
    losses=[(int(i),float(v)) for i,v in re.findall(r'\b(\d+) (\d\.\d{6})\b',stripped)]
    assert [i for i,_ in losses]==list(range(train['logging_steps'],step+1,train['logging_steps']))
    assert (step,len(losses),losses[0][1],losses[-1][1])==(
        (234,23,3.7716,2.8003) if offset else (699,69,4.2872,2.1721))
    return dict(lora=lora,training=train,printed_trainable=trained,printed_total=total,reported_steps=step,
                author_seconds=runtime,loss_rows=len(losses),first=losses[0],last=losses[-1],
                loss_digest=digest(json.dumps(losses).encode()),saved_progress=stripped.split(' Step Training')[0])


def reconcile(cfg,index,nb):
    # Use output-by-input order. Every indexed path must have a shape, including frozen parameters.
    h,d,v,n=(cfg[k] for k in ('hidden_size','head_dim','vocab_size','num_hidden_layers'))
    q=cfg['num_attention_heads']*d
    kv=cfg['num_key_value_heads']*d
    e=cfg.get('num_experts',1)
    k=cfg.get('num_experts_per_tok',1)
    if e>1:
        assert cfg['decoder_sparse_step']==1 and not cfg['mlp_only_layers'] and (e,k)==(128,8)
    assert not cfg['attention_bias'] and not cfg['tie_word_embeddings'] and cfg['torch_dtype']=='bfloat16'
    width=cfg['moe_intermediate_size'] if e>1 else cfg['intermediate_size']
    shapes={'model.embed_tokens.weight':(v,h),'lm_head.weight':(v,h),'model.norm.weight':(h,)}
    for layer in range(n):
        root=f'model.layers.{layer}.'
        for key in ['input_layernorm','post_attention_layernorm']:
            shapes[root+key+'.weight']=(h,)
        for key,out in [('q',q),('k',kv),('v',kv)]:
            shapes[root+'self_attn.'+key+'_proj.weight']=(out,h)
        shapes[root+'self_attn.o_proj.weight']=(h,q)
        for key in ('q','k'):
            shapes[root+'self_attn.'+key+'_norm.weight']=(d,)
        if e>1:
            shapes[root+'mlp.gate.weight']=(e,h)
        for i in range(e):
            prefix=root+'mlp.'+(f'experts.{i}.' if e>1 else '')
            for key in ('up','gate','down'):
                shapes[prefix+key+'_proj.weight']=(h,width) if key=='down' else (width,h)
    assert set(shapes)==set(index['weight_map'])
    base=sum(prod(s) for s in shapes.values())
    assert 2*base==index['metadata']['total_size']
    tally=Counter()
    hits=Counter()
    rank=nb['lora']['r']
    for name in index['weight_map']:
        part=name.split('.')[-2]
        if part in nb['lora']['target_modules']:
            out,inp=shapes[name]
            hits[part]+=1
            tally[part]+=rank*(inp+out)
    attn=rank*n*(2*(h+q)+2*(h+kv))
    ffn=rank*n*3*(h+width)
    trained=sum(tally.values())
    assert len(hits)==7 and sum(hits.values())==n*(4+3*e)
    assert sum(tally[key+'_proj'] for key in ('q','k','v','o'))==attn
    assert attn+ffn*e==trained==nb['printed_trainable']
    assert base+trained==nb['printed_total']
    return dict(hidden=h,query_width=q,kv_width=kv,ffn_width=width,layers=n,experts=e,top_k=k,
                base=base,indexed=len(shapes),targets=sum(hits.values()),hits=dict(sorted(hits.items())),
                lora_by_projection=dict(sorted(tally.items())),attention=attn,mlp_all=ffn*e,installed=trained,
                per_token_selected_parameters=attn+ffn*k)


def main():
    batch=ImageBatch(__file__,'self-qwen35-20261214',PRIOR,[*range(765,789),790,*range(792,797)])
    models=[]
    for number,version in enumerate(VERSIONS,5):
        nb=notebook(batch.document(fr'models/Qwen3/0{number}-[^/]+\.ipynb'),(number-5)*3)
        files,cfg,index=frozen(version)
        models.append(dict(model=version[0],files=files,notebook=nb,counts=reconcile(cfg,index,nb)))
    dense,moe=models
    assert dense['notebook']['lora']==moe['notebook']['lora']
    assert Fraction(moe['counts']['installed'],dense['counts']['installed'])==Fraction(58,3)
    assert '8192' in batch.document(r'models/Qwen3/02-.*\.md')
    assert 'Qwen3-7B-Instruct' in batch.document(r'models/Qwen3/03-.*\.md').splitlines()[0]
    eval_text=batch.document(r'models/Qwen3/04-.*\.md')
    assert '40 道 IQ' in eval_text and '80 道 EQ' in eval_text
    a,b=Fraction('0.65'),Fraction('0.6375')
    assert a*40==26 and b*80==51 and (a+b)/2==Fraction(103,160)
    assert round(29312/8192,2)==3.58
    batch.finish(dict(models=models,transcriptions=dict(
        row_768=dict(pool=29312,request=8192,ratio=29312/8192),
        row_784=dict(items=[40,80],scores=[float(a),float(b)],conditional_correct=[26,51],
                     micro='77/120',macro=str((a+b)/2)))),30)
    print([m['counts'] for m in models])


if __name__=='__main__':
    main()
