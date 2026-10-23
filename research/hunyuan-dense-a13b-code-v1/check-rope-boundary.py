from pathlib import Path
import json,torch,traceback
from transformers import HunYuanDenseV1Config,HunYuanDenseV1ForCausalLM,HunYuanMoEV1Config,HunYuanMoEV1ForCausalLM
D=Path(__file__).resolve().parent;torch.set_num_threads(1);torch.manual_seed(148);r={'root_forward_attempts':0,'root_forward_completed':0,'backward':0,'optimizer_updates':0,'cases':[]}
def call(m,**kw):r['root_forward_attempts']+=1;x=m(**kw);r['root_forward_completed']+=1;return x
def save():(D/'rope-boundary-v1.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf8')
try:
 for name,C,M in [('dense',HunYuanDenseV1Config,HunYuanDenseV1ForCausalLM),('moe',HunYuanMoEV1Config,HunYuanMoEV1ForCausalLM)]:
  cfg=C(vocab_size=64,hidden_size=24,intermediate_size=48,num_hidden_layers=2,num_attention_heads=4,num_key_value_heads=2,head_dim=8,max_position_embeddings=4,num_experts=4,moe_topk=2,rope_scaling={'type':'dynamic','alpha':1000.,'factor':1.},attn_implementation='eager',attention_dropout=0.,pad_token_id=0)
  fullmodel=M(cfg).eval();stepmodel=M(cfg).eval();stepmodel.load_state_dict(fullmodel.state_dict());ids=torch.tensor([[3,4,5,6,7]])
  with torch.no_grad():
   full=call(fullmodel,input_ids=ids,use_cache=False).logits
   first=call(stepmodel,input_ids=ids[:,:3],use_cache=True);cache=first.past_key_values;parts=[first.logits]
   for i in [3,4]:parts.append(call(stepmodel,input_ids=ids[:,i:i+1],past_key_values=cache,use_cache=True).logits)
   joined=torch.cat(parts,1);delta=(joined-full).abs().max().item();assert delta>1e-5
  r['cases'].append({'family':name,'initial_position_field':4,'actual_tokens':5,'alpha':1000.,'factor':1.,'full_incremental_max_error':delta,'source_modified':False,'scope':'Small original implementation with identical parameters; no real256K allocation/performance test'});save()
 r['passed']=True;save();print(json.dumps(r))
except Exception as e:r.update(passed=False,error=str(e),traceback=traceback.format_exc());save();raise
