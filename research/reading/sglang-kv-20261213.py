"""CPU storage counts and random-model step checks for the two pinned KV exercises."""
import hashlib
import json
import os
from pathlib import Path
import sys

os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import torch
import transformers as tf
from transformers import DynamicCache, Qwen2Config, Qwen2ForCausalLM, Qwen3Config, Qwen3ForCausalLM

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT/'.references/sglang-routes-20261213/models'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stats(cache, layers, heads, n, width, dtype):
    assert cache.get_seq_length()==n and len(cache.layers)==layers
    arrays=[a for layer in cache.layers for a in (layer.keys,layer.values)]
    assert all(a.shape==(1,heads,n,width) and a.device.type=='cpu' and a.dtype==dtype for a in arrays)
    return dict(positions=n,elements=sum(a.numel() for a in arrays),
                tensor_bytes=sum(a.numel()*a.element_size() for a in arrays))


@torch.inference_mode()
def compare(name,revision,settings,model,prompt,generated,head):
    manifest=json.loads((DATA/(name+'.json')).read_bytes())
    assert manifest['model']=='Qwen/'+name and manifest['revision']==revision
    for item in manifest['files'].values():
        assert sha(ROOT/item['path'])==item['sha256']
    config=settings.from_json_file(str(DATA/(name+'-config.json')))
    hidden=config.hidden_size
    layers=config.num_hidden_layers
    kv=config.num_key_value_heads
    q=config.num_attention_heads
    with torch.device('meta'):
        module=model(config)
    widths={(layer.self_attn.k_proj.out_features,layer.self_attn.v_proj.out_features,
             layer.self_attn.q_proj.out_features) for layer in module.model.layers}
    assert len(widths)==1 and all(t.is_meta for t in module.parameters())
    kw,vw,qw=widths.pop()
    assert kw==vw==kv*128 and qw==q*128
    width=kw//kv
    del module
    # Standalone BF16 key/value tensors, with no weights and no forward for these dimensions.
    dtype=torch.bfloat16
    cache=DynamicCache(config=config)
    full=[]
    unit=2*layers*kv*width*2
    for block in (prompt,generated-1,1):
        for j in range(layers):
            shape=(1,kv,block,width)
            cache.update(torch.zeros(shape,dtype=dtype),torch.ones(shape,dtype=dtype),j)
        length=sum(r['added'] for r in full)+block
        measurement=stats(cache,layers,kv,length,width,dtype)
        assert measurement['tensor_bytes']==unit*length
        full.append(dict(added=block,**measurement))
    del cache
    # Reduced models with actual forward passes. EOS is disabled to pin the output length.
    torch.manual_seed(1207)
    dims={} if head is None else {'head_dim':head}
    small=settings(vocab_size=41,hidden_size=32,num_attention_heads=4,num_key_value_heads=2,
                   num_hidden_layers=2,intermediate_size=64,max_position_embeddings=512,
                   pad_token_id=0,bos_token_id=1,eos_token_id=None,use_cache=True,**dims)
    small._attn_implementation='eager'
    net=model(small).cpu().eval()
    inputs=(torch.arange(prompt).unsqueeze(0)%40)+1
    seen=[]
    def before(mod,args,kw):
        seen.append(kw['input_ids'].shape[-1])
    hook=net.register_forward_pre_hook(before,with_kwargs=True)
    try:
        out=net.generate(input_ids=inputs,attention_mask=torch.ones_like(inputs),max_new_tokens=generated,
                         do_sample=False,use_cache=True,return_dict_in_generate=True)
    finally:
        hook.remove()
    assert seen==[prompt]+[1]*(generated-1)
    assert out.sequences.shape==(1,prompt+generated)
    before_last=stats(out.past_key_values,2,2,prompt+generated-1,head or 8,torch.float32)
    final=net(input_ids=out.sequences[:,-1:],past_key_values=out.past_key_values,use_cache=True)
    after_last=stats(final.past_key_values,2,2,prompt+generated,head or 8,torch.float32)
    ref=net(input_ids=out.sequences,use_cache=False)
    error=(ref.logits[:,-1]-final.logits[:,-1]).abs().max().item()
    assert error<2e-5
    src=Path(tf.__file__).parent/'models'/config.model_type/('modeling_'+config.model_type+'.py')
    return dict(sources=manifest,module=src.name,source_sha256=sha(src),hidden=hidden,layers=layers,
                q_heads=q,kv_heads=kv,head_width=width,q_projection=qw,k_projection=kw,v_projection=vw,
                bytes_per_position=unit,standalone_bfloat16=full,
                random_cpu=dict(hidden=32,layers=2,q_heads=4,kv_heads=2,head_width=head or 8,
                  prompt=prompt,generated=generated,generation_forwards=len(seen),single_position_calls=seen.count(1),
                  returned=before_last,after_extra_call=after_last,max_logit_error=error))


def unequal_lengths(unit):
    # Two independent requests with equal prompt lengths, processed extensions 1 and 3.
    prompt = 200
    lengths = [1, 3]
    counts = [prompt+n for n in lengths]
    def measure(batch,size):
        t = torch.zeros((2,28,batch,2,size,128),dtype=torch.bfloat16)
        return t.numel()*t.element_size()
    separate = sum(measure(1,n) for n in counts)
    padded = measure(len(counts),max(counts))
    replace_only = len(counts)*(prompt+sum(lengths))*unit
    assert (separate,padded,replace_only)==(404*unit,406*unit,408*unit)
    return dict(prompt=prompt,added=lengths,unpadded_bytes=separate,padded_bytes=padded,
                substitution_bytes=replace_only,excess=replace_only-separate)


if __name__=='__main__':
    assert __debug__ and tf.__version__=='4.57.3'
    torch.set_num_threads(1)
    rows=[compare('Qwen2.5-1.5B','8faed761d45a263340a0528343f099c05c9a4323',Qwen2Config,Qwen2ForCausalLM,200,100,None),
          compare('Qwen3-4B-Thinking-2507','768f209d9ea81521153ed38c47d515654e938aea',Qwen3Config,Qwen3ForCausalLM,100,200,16)]
    report=dict(python=sys.version.split()[0],torch=torch.__version__,transformers=tf.__version__,seed=1207,
                pretrained_weights=False,gpu=False,full_model_forward=False,script=sha(Path(__file__)),rows=rows,
                two_requests=unequal_lengths(rows[0]['bytes_per_position']))
    (HERE.parent/'manifests/sglang-kv-20261213.json').write_text(json.dumps(report,indent=2)+'\n','utf8',newline='\n')
    for row in rows:
        print(row['standalone_bfloat16'],row['random_cpu'])
