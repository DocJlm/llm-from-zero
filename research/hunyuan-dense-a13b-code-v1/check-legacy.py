from pathlib import Path
import json,sys,types,importlib,traceback,hashlib
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-code-v1';torch.set_num_threads(1);torch.manual_seed(147)
r={'counts':{'root_forward_attempts':0,'root_forward_completed':0,'direct_gate_calls':0,'direct_MoE_calls':0,'backward':0,'optimizer_updates':0},'checks':[],'GPU':False,'pretrained_weights':False,'upstream_files_modified':False}
def save():(D/'legacy-check-v1.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def record(name,**kw):r['checks'].append({'name':name,'passed':True,**kw});save();print(name,flush=True)
def call(m,**kw):r['counts']['root_forward_attempts']+=1;o=m(**kw);r['counts']['root_forward_completed']+=1;return o
def pkg(name,path):
 m=types.ModuleType(name);m.__path__=[str(path)];sys.modules[name]=m;return importlib.import_module(name+'.configuration_hunyuan'),importlib.import_module(name+'.modeling_hunyuan')
try:
 ac,am=pkg('a13b146',C/'tencent/Hunyuan-A13B-Instruct');aw=importlib.import_module('a13b146.hunyuan')
 hc,hm=pkg('early146',C/'tencent/Hunyuan-7B-Pretrain-0124')
 # Exact original capacity function, with a pure Python routing reference and no learned model.
 cases=[]
 for n in [1,2,3,4,5,8,16]:
  logits=torch.tensor([[4.,3.,2.,1.]]*n);aux,w,mask,counts=am.topkgating(logits,2);r['counts']['direct_gate_calls']+=1;capacity=max(2,2*n//4);accepted=2*min(n,capacity);assert mask.sum().item()==accepted and w.shape==(n,4,capacity)
  cases.append({'tokens':n,'capacity':capacity,'selected_assignments':2*n,'accepted_assignments':accepted,'kept_weight_sums':w.sum((1,2)).tolist(),'capacity_rate':float(aux[1])})
 assert cases[2]['kept_weight_sums'][2]==0 and cases[5]['kept_weight_sums'][2]>0
 record('legacy_capacity_prefix_counterexample',cases=cases,n3_third_token_all_routed_paths_dropped=True,n8_same_third_token_retained=True,scope='Same first three gate logits; group size changes effective computation, despite causal attention')
 kw=dict(vocab_size=64,hidden_size=32,intermediate_size=48,num_hidden_layers=2,num_attention_heads=4,num_key_value_heads=2,max_position_embeddings=32,attention_dropout=0.,pad_token_id=0,bos_token_id=1,eos_token_id=2,use_cla=False,use_qk_norm=True,attn_implementation='eager')
 c=ac.HunYuanConfig(**kw,num_experts=4,moe_topk=[2,1],num_shared_expert=[1,2],use_mixed_mlp_moe=True)
 model=aw.HunYuanMoEV1ForCausalLM(c).eval();r['parameters_A13B_small']=sum(p.numel() for p in model.parameters());assert [x.mlp.shared_mlp.intermediate_size for x in model.model.layers]==[48,48]
 direct=model.model.layers[0].mlp;other=am.HunYuanMoE(ac.HunYuanConfig(**kw,num_experts=4,moe_topk=[2,1],num_shared_expert=[1,2],use_mixed_mlp_moe=True,moe_drop_tokens=True),0);other.load_state_dict(direct.state_dict());x=torch.randn(1,7,32)
 with torch.no_grad():a=direct(x);b=other(x);r['counts']['direct_MoE_calls']+=2
 assert torch.equal(a,b);record('legacy_flags_and_layer_lists',drop_flag_true_false_same=True,selected_k_each_layer=[x.mlp.gate.moe_topk[0] for x in model.model.layers],shared_width_each_layer=[x.mlp.shared_mlp.intermediate_size for x in model.model.layers],scope='Published adapter uses first list element; no claim actual uniform64/8 config differs by layer')
 ids=torch.tensor([[3,4,5,6,7,8]])
 with torch.no_grad():out=call(model,input_ids=ids,use_cache=False)
 assert out.logits.shape==(1,6,64)
 # Missing logger is an original source branch error, before any cache compatibility patch.
 model.train();model.model.gradient_checkpointing=True
 try:call(model,input_ids=ids,use_cache=True);raise AssertionError('Expected missing logger')
 except NameError as e:assert 'logger' in str(e);record('remote_gradient_checkpoint_logger_error',error=str(e))
 model.model.gradient_checkpointing=False;model.eval()
 try:
  with torch.no_grad():call(model,input_ids=ids,use_cache=True)
  raise AssertionError('Expected old cache API error')
 except AttributeError as e:assert 'get_usable_length' in str(e);record('original_remote_cache_API_error',error=str(e),transformers='4.57.3')
 # Reuse the previously read and frozen v4.41.2 Cache/DynamicCache fragment only.
 cp=R/'.references/hunyuan-code-v1/transformers-v4.41.2/cache_utils.py';text=cp.read_text(encoding='utf8');part=text[:text.index('class SinkCache(')];cachemod=types.ModuleType('transformers.hunyuan146legacycache');cachemod.__package__='transformers';sys.modules[cachemod.__name__]=cachemod;exec(compile(part,str(cp)+'#Cache+DynamicCache','exec'),cachemod.__dict__)
 for mod in [am,aw,hm]:mod.Cache=cachemod.Cache;mod.DynamicCache=cachemod.DynamicCache
 r['cache_adapter']={'source':cp.relative_to(R).as_posix(),'sha256':hashlib.sha256(cp.read_bytes()).hexdigest(),'scope':'Previously reviewed lines1–188 rebound in diagnostic namespaces; no full original environment reproduction'}
 with torch.no_grad():
  full=call(model,input_ids=ids,use_cache=False).logits;cache=cachemod.DynamicCache();parts=[call(model,input_ids=ids[:,:3],past_key_values=cache,use_cache=True).logits]
  for i in range(3,6):parts.append(call(model,input_ids=ids[:,i:i+1],past_key_values=cache,use_cache=True).logits)
  diff=(torch.cat(parts,1)-full).abs().max().item()
 assert diff>1e-5;record('remote_capacity_full_incremental_difference',max_error=diff,interpretation='Capacity changes with tokens in each call, not ordinary rounding; this path is not the no-drop native implementation')
 # Historical Dense has fused QKV and packed up/gate weights; no MoE branch is active.
 hconfig=hc.HunYuanConfig(**kw,attention_head_dim=8,num_experts=1,moe_topk=1,use_mixed_mlp_moe=False,use_mla=False)
 historical=hm.HunYuanForCausalLM(hconfig).eval();r['parameters_0124_small']=sum(p.numel() for p in historical.parameters())
 assert hasattr(historical.model.layers[0].self_attn,'qkv_proj') and hasattr(historical.model.layers[0].mlp,'gate_and_up_proj')
 with torch.no_grad():
  full=call(historical,input_ids=ids,use_cache=False).logits;cache=cachemod.DynamicCache();parts=[call(historical,input_ids=ids[:,:3],past_key_values=cache,use_cache=True).logits]
  for i in range(3,6):parts.append(call(historical,input_ids=ids[:,i:i+1],past_key_values=cache,use_cache=True).logits)
  delta=(torch.cat(parts,1)-full).abs().max().item();assert delta<3e-6
 record('historical_Dense_fused_projection_cache',max_error=delta,fused_QKV=True,packed_up_gate=True,MLA_executed=False)
 r['passed']=True;save();print(json.dumps({'passed':True,'groups':len(r['checks']),'counts':r['counts']}),flush=True)
except Exception as e:r.update(passed=False,error=str(e),traceback=traceback.format_exc());save();raise
