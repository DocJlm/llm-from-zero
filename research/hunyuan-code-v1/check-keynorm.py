import json,torch,traceback
from runtime import R,D,load_model,config
torch.set_num_threads(1);torch.manual_seed(146);Cls,mod,compat=load_model();m=mod.HunYuanForCausalLM(config(Cls)).eval();ids=torch.tensor([[3,4,5,6]])
with torch.no_grad():
 before=mod.DynamicCache();a=m(input_ids=ids,past_key_values=before,use_cache=True)
 assert torch.equal(before.key_cache[0],before.key_cache[1])
 # Controlled parameter perturbation, not a training result.
 m.model.layers[1].self_attn.key_layernorm.weight.mul_(1.25)
 after=mod.DynamicCache();b=m(input_ids=ids,past_key_values=after,use_cache=True)
 assert not torch.equal(after.key_cache[0],after.key_cache[1]) and torch.equal(after.value_cache[0],after.value_cache[1])
 assert not torch.equal(a.logits,b.logits)
r={'passed':True,'scope':'Ordinary source attention plusoldcache/currentbase compatibility; manuallyperturbed one key-norm scale','parameters':sum(p.numel() for p in m.parameters()),'forward_attempts':2,'forward_completed':2,'backward':0,'optimizer_updates':0,'scale':1.25,'initial_pair_keys_equal':True,'perturbed_pair_keys_equal':False,'perturbed_pair_values_equal':True,'max_key_difference':(after.key_cache[0]-after.key_cache[1]).abs().max().item(),'max_logits_difference':(a.logits-b.logits).abs().max().item(),'conclusion':'Raw K/V projection source sharing doesnotguarantee identical post-keynorm cachedK when per-layer norm scales differ; exactcompactcache requires an explicit transformation/tiednorm contract,notnaivealiasing','GPU':False}
(D/'keynorm-check.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf8');print(r)
