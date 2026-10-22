"""Resolve tiny-random logits hiding the automatic-position error; no upstream patches."""
from runtime import R,D
import copy,hashlib,json
import torch
from transformers import MiniMaxConfig,MiniMaxForCausalLM
torch.set_num_threads(1);torch.manual_seed(13602)
out=D/'cache-stress.json';assert not out.exists()
base=json.loads((D/'native-check.json').read_bytes());cfg=MiniMaxConfig.from_dict(base['tiny_config'])
model=MiniMaxForCausalLM(cfg).eval();calls={'entered':0,'completed':0};positions=[]
def enter(*_):calls['entered']+=1
def done(*_):calls['completed']+=1
def rope_hook(_,args):positions.append(args[1].tolist())
model.register_forward_pre_hook(enter);model.register_forward_hook(done);model.model.rotary_emb.register_forward_pre_hook(rope_hook)
with torch.no_grad():
 # Deliberately amplify synthetic q/k scores; these are not trained or released weights.
 for layer in model.model.layers:
  if hasattr(layer.self_attn,'q_proj'):
   layer.self_attn.q_proj.weight.mul_(40);layer.self_attn.k_proj.weight.mul_(40)
 ids=torch.tensor([[3,4,5,6,7,8,9,10,11],[12,13,14,15,16,17,18,19,20]])
 full=model(ids,use_cache=False).logits[:,-1:]
 cache=model(ids[:,:-1],use_cache=True).past_key_values
 auto=model(ids[:,-1:],past_key_values=copy.deepcopy(cache),use_cache=True).logits
 explicit=model(ids[:,-1:],past_key_values=copy.deepcopy(cache),position_ids=torch.tensor([[8]]),
  attention_mask={'full_attention':torch.zeros(2,1,1,9),'linear_attention':None},use_cache=True).logits
 auto_delta=float((auto-full).abs().max());explicit_delta=float((explicit-full).abs().max())
 assert positions[2]==[[0]] and positions[3]==[[8]]
 assert auto_delta>1e-4 and explicit_delta<3e-5
 # Replay a reordered batch against freshly recomputed prefixes, at correct positions.
 indices=torch.tensor([1,0]);reordered=copy.deepcopy(cache);reordered.reorder_cache(indices)
 broken=model(ids[indices,-1:],past_key_values=reordered,position_ids=torch.tensor([[8]]),
  attention_mask={'full_attention':torch.zeros(2,1,1,9),'linear_attention':None},use_cache=True).logits
 reorder_delta=float((broken-full[indices]).abs().max());assert reorder_delta>1e-4
report={'script_sha256':hashlib.sha256((D/'check-cache-stress.py').read_bytes()).hexdigest(),
 'scope':'Second actual 22492-parameter random 8-layer hybrid; q/k weights in softmax layer scaled by40 only to expose interface errors. No optimizer, no upstream source changes.',
 'full_model_instances':1,'parameters':sum(p.numel() for p in model.parameters()),'calls':calls,
 'default_position_ids':positions[2],'explicit_position_ids':positions[3],
 'automatic_suffix_max_abs_error':auto_delta,'explicit_suffix_max_abs_error':explicit_delta,
 'reordered_cache_suffix_max_abs_error':reorder_delta,'backwards':0,'GPU_calls':0}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False))
