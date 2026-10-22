from runtime import R,C
from pathlib import Path
import json,traceback,faulthandler
faulthandler.dump_traceback_later(90,repeat=True)
import torch
from transformers.models.glm5_next.configuration_glm5_next import Glm5NextConfig
from transformers.models.glm5_next.modeling_glm5_next import Glm5NextForConditionalGeneration
D=Path(__file__).resolve().parent;p=json.loads((D/'tiny-pipeline.json').read_bytes())
torch.set_num_threads(1);torch.manual_seed(138)
cfg=Glm5NextConfig(text_config=p['text_config'],vision_config=p['vision_config'],attn_implementation='eager')
model=Glm5NextForConditionalGeneration(cfg).eval();count=[0]
def hook(*_):count[0]+=1
model.register_forward_pre_hook(hook);rows=[]
for length,parts,padding in [(65,[1,63,1],0),(66,[63,1,2],3),(129,[63,2,63,1],0)]:
 before=count[0]
 ids=(torch.arange(length).remainder(15)+3)[None,:].repeat(2,1);ids[1]=(ids[1]+3).remainder(15)+3
 mask=torch.ones_like(ids)
 if padding:ids[0,:padding]=0;mask[0,:padding]=0
 try:
  with torch.no_grad():
   full=model(ids,attention_mask=mask,use_cache=False).logits;cache=None;outs=[];offset=0
   for n in parts:
    out=model(ids[:,offset:offset+n],attention_mask=mask[:,:offset+n],past_key_values=cache,use_cache=True)
    outs.append(out.logits);cache=out.past_key_values;offset+=n
   joined=torch.cat(outs,1);valid=mask.bool()
   torch.testing.assert_close(joined[valid],full[valid],rtol=5e-4,atol=4e-5)
   # Reordering must affect both linear and indexed state batch dimensions.
   before_states=[x.recurrent_states[0].clone() for x in cache.layers if hasattr(x,'recurrent_states')]
   before_keys=cache.layers[-1].keys.clone();cache.reorder_cache(torch.tensor([1,0]))
   for prev,layer in zip(before_states,[x for x in cache.layers if hasattr(x,'recurrent_states')]):
    assert torch.equal(layer.recurrent_states[0],prev[[1,0]])
   assert torch.equal(cache.layers[-1].keys,before_keys[[1,0]])
   row={'length':length,'parts':parts,'left_padding_first_row':padding,'passed':True,
    'valid_logits_max_abs_error':float((joined[valid]-full[valid]).abs().max()),
    'linear_conv_shape':list(cache.layers[0].conv_states[0].shape),
    'linear_recurrent_shape':list(cache.layers[0].recurrent_states[0].shape),
    'main_latent_shape':list(cache.layers[-1].keys.shape),'indexer_shape':list(cache.layers[-1].indexer_keys.shape),
    'sequence_length':cache.get_seq_length(),'reordered_batch_checked':True}
 except Exception as e:
  row={'length':length,'parts':parts,'passed':False,'error':type(e).__name__,'message':str(e)}
  (D/f'cache-{length}-traceback.txt').write_text(traceback.format_exc(),encoding='utf-8')
 row['model_forwards']=count[0]-before;rows.append(row);print(json.dumps(row),flush=True)
out=D/'cache-boundaries.json';assert not out.exists()
out.write_text(json.dumps({'rows':rows,'model_forwards':count[0],'seed':138,'parameter_count':sum(p.numel() for p in model.parameters()),
 'backward_calls':0,'GPU_calls':0,'weights_loaded':False},indent=2)+'\n',encoding='utf-8')
faulthandler.cancel_dump_traceback_later()
