"""Enumerate configured GPT-Neo shapes; never import a model or load weights."""
from pathlib import Path
from collections import defaultdict
import hashlib, json, math

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/tinystories-intake-v1/metadata-arithmetic-v1'
OUT.mkdir(exist_ok=False)
(OUT/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
manifest=json.loads((ROOT/'research/manifests/tinystories-model-metadata-v1.json').read_text())
rows=[];groups=defaultdict(list)
for record in manifest['models']:
    source=next(f for f in record['files'] if f['name']=='config.json')
    raw=(ROOT/source['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==source['sha256']
    c=json.loads(raw);d=c['hidden_size'];n=c['num_layers'];v=c['vocab_size'];p=c['max_position_embeddings']
    assert c['intermediate_size'] is None and c['num_heads']==16 and d%16==0
    assert c.get('tie_word_embeddings',True) is True and c.get('torchscript',False) is False
    layers=[kind for kinds,repeats in c['attention_types'] for _ in range(repeats) for kind in kinds]
    assert layers==c['attention_layers'] and len(layers)==n
    tensors=[('wte',(v,d)),('wpe',(p,d)),('ln_f.weight',(d,)),('ln_f.bias',(d,))]
    for layer in range(n):
        for norm in ['ln_1','ln_2']:
            tensors.extend([(f'h.{layer}.{norm}.weight',(d,)),(f'h.{layer}.{norm}.bias',(d,))])
        for proj in ['q_proj','k_proj','v_proj']:
            tensors.append((f'h.{layer}.attn.{proj}.weight',(d,d)))
        tensors.extend([(f'h.{layer}.attn.out.weight',(d,d)),(f'h.{layer}.attn.out.bias',(d,)),
            (f'h.{layer}.mlp.fc.weight',(4*d,d)),(f'h.{layer}.mlp.fc.bias',(4*d,)),
            (f'h.{layer}.mlp.proj.weight',(d,4*d)),(f'h.{layer}.mlp.proj.bias',(d,))])
    total=sum(math.prod(s) for _,s in tensors)
    assert total==v*d+p*d+n*(12*d*d+10*d)+2*d
    api_raw=(ROOT/record['api']['path']).read_bytes()
    assert hashlib.sha256(api_raw).hexdigest()==record['api']['sha256']
    api=json.loads(api_raw)
    assert api['sha']==record['revision']
    weight=next(f for f in api['siblings'] if f['rfilename']=='pytorch_model.bin')
    assert weight['size']==weight['lfs']['size']
    groups[weight['lfs']['sha256']].append(record['repository'])
    rows.append(dict(repository=record['repository'],revision=record['revision'],config_sha256=source['sha256'],
        hidden_size=d,layers=n,heads=16,head_dim=d//16,vocabulary=v,position_slots=p,local_window=c['window_size'],
        attention_layers=layers,assumptions='fixed4.28.0/1 construction, default tied embeddings, no external config overrides',
        unique_parameter_tensors=len(tensors),configured_parameter_count=total,
        tensor_shapes=[dict(name=name,shape=list(shape),numel=math.prod(shape)) for name,shape in tensors],
        fp32_parameter_elements_bytes=4*total,
        configured_boolean_attention_masks_bytes=n*p*p,
        declared_weight_file=dict(bytes=weight['size'],sha256=weight['lfs']['sha256'],locally_verified=False),
        weight_file_downloaded=False,actual_model_forward=False))
assert len(rows)==14
first=next(r for r in rows if r['repository']=='roneneldan/TinyStories-1M')
assert first['configured_parameter_count']==3745984
result=dict(passed=True,rows=rows,declared_duplicate_weight_groups=[dict(sha256=key,repositories=names) for key,names in groups.items() if len(names)>1],
    unique_declared_weight_hashes=len(groups),hypothetical_top10k_context512_64wide_8layers=10000*64+512*64+8*(12*64**2+10*64)+2*64,
    scope='shape/accounting arithmetic and publisher metadata only; no weights, model construction, forward, tokenizer, optimizer, runtime memory or exact original training reproduction',
    new_model_calls=0,new_training_updates=0)
(OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(models=len(rows),unique_declared_weights=len(groups),counts=[(r['repository'],r['configured_parameter_count']) for r in rows],hypothetical=result['hypothetical_top10k_context512_64wide_8layers'])))
