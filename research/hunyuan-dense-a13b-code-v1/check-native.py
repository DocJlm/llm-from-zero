from pathlib import Path
import json,hashlib,traceback,copy,faulthandler
faulthandler.dump_traceback_later(60,repeat=True)
import torch
from transformers import HunYuanDenseV1Config,HunYuanDenseV1ForCausalLM,HunYuanMoEV1Config,HunYuanMoEV1ForCausalLM,DynamicCache
from transformers.models.hunyuan_v1_dense import modeling_hunyuan_v1_dense as dense
from transformers.models.hunyuan_v1_moe import modeling_hunyuan_v1_moe as moe
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;torch.set_num_threads(1);torch.manual_seed(146)
report={'counts':{'root_forward_attempts':0,'root_forward_completed':0,'backward':0,'optimizer_updates':0,'direct_MoE_calls':0,'direct_RoPE_calls':0},'checks':[],'GPU':False,'pretrained_weights':False,'generation':False,'upstream_source_modified':False};scratch=R/'tmp/hunyuan-dense-a13b-code-v1';scratch.mkdir(parents=True,exist_ok=True)
def save():(D/'native-check-v2.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def record(name,**kw):report['checks'].append({'name':name,'passed':True,**kw});save();print(name,flush=True)
def call(m,**kw):
 report['counts']['root_forward_attempts']+=1;out=m(**kw);report['counts']['root_forward_completed']+=1;return out
def cfg(cls,**kw):
 args=dict(vocab_size=64,hidden_size=24,intermediate_size=48,num_hidden_layers=2,num_attention_heads=4,num_key_value_heads=2,head_dim=8,max_position_embeddings=32,attention_dropout=0.,pad_token_id=0,bos_token_id=1,eos_token_id=2,tie_word_embeddings=False,num_experts=4,moe_topk=2);args.update(kw);return cls(**args)
def storage(cache):
 ts=[x for pair in cache.to_legacy_cache() for x in pair];return {'shapes':[list(x.shape) for x in ts],'logical_bytes':sum(x.numel()*x.element_size() for x in ts),'unique_storage_bytes':sum({x.untyped_storage().data_ptr():x.untyped_storage().nbytes() for x in ts}.values()),'unique_storages':len({x.untyped_storage().data_ptr() for x in ts})}
try:
 ids=torch.tensor([[3,4,5,6,7,8]]);all_models={}
 for name,Cls,Model,mod in [('dense',HunYuanDenseV1Config,HunYuanDenseV1ForCausalLM,dense),('moe',HunYuanMoEV1Config,HunYuanMoEV1ForCausalLM,moe)]:
  try:Model(cfg(Cls,head_dim=None));raise AssertionError('Expected explicit None head_dim rejection')
  except TypeError as e:record(name+'_head_dim_None_original_error',error=str(e),source_configuration_default_is_None=True)
  models={kind:Model(cfg(Cls,attn_implementation=kind)).eval() for kind in ['eager','sdpa']};models['sdpa'].load_state_dict(models['eager'].state_dict());all_models[name]=models
  count=sum(p.numel() for p in models['eager'].parameters());assert count==({'dense':14744,'moe':42584}[name]);report.setdefault('parameters',{})[name]=count;out_full={}
  for kind,m in models.items():
   assert m.model.layers[0].self_attn.q_proj.weight.shape==(32,24)
   with torch.no_grad():
    full=call(m,input_ids=ids,use_cache=False).logits;out_full[kind]=full;prefill=call(m,input_ids=ids[:,:3],use_cache=True);cache=prefill.past_key_values;parts=[prefill.logits]
    for i in range(3,6):parts.append(call(m,input_ids=ids[:,i:i+1],past_key_values=cache,use_cache=True).logits)
    err=(torch.cat(parts,1)-full).abs().max().item();assert err<3e-6
    st=storage(cache);assert st['logical_bytes']==st['unique_storage_bytes']==2*1*6*2*2*8*4 and st['unique_storages']==4
    target=scratch/(name+'-'+kind+'-cache-v2.pt');assert not target.exists();torch.save(cache.to_legacy_cache(),target)
    restored=DynamicCache.from_legacy_cache(torch.load(target,weights_only=True));a=call(m,input_ids=torch.tensor([[9]]),past_key_values=cache,use_cache=True).logits;b=call(m,input_ids=torch.tensor([[9]]),past_key_values=restored,use_cache=True).logits;assert torch.equal(a,b)
    batch=torch.tensor([[0,0,3,4,5,6],[7,8,9,10,11,12]]);mask=batch.ne(0);pos=mask.long().cumsum(-1)-1;pos.masked_fill_(~mask,1)
    padded=call(m,input_ids=batch,attention_mask=mask,position_ids=pos,use_cache=False).logits[0,2:];single=call(m,input_ids=batch[:1,2:],use_cache=False).logits[0];paderr=(padded-single).abs().max().item();assert paderr<3e-6
    altered=ids.clone();altered[:,-1]=10;other=call(m,input_ids=altered,use_cache=False).logits;causalerr=(other[:,:-1]-full[:,:-1]).abs().max().item();report.setdefault('causality_errors',{})[name+'_'+kind]=causalerr;save();assert causalerr<3e-6
   record(name+'_'+kind+'_cache_padding_causality',max_full_incremental_error=err,pad_error=paderr,causal_prefix_max_error=causalerr,storage=st,restored_exact=True,cache_artifact_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),explicit_q_width=32,hidden_width=24)
  delta=(out_full['eager']-out_full['sdpa']).abs().max().item();assert delta<3e-6;record(name+'_backend_agreement',max_error=delta)
  m=models['eager'].train();labels=ids.clone();labels[:,:3]=-100;out=call(m,input_ids=ids,labels=labels,use_cache=False);ce=torch.nn.functional.cross_entropy(out.logits[:,:-1].reshape(-1,64),labels[:,1:].reshape(-1));assert torch.equal(ce,out.loss);out.loss.backward();report['counts']['backward']+=1
  gradients=[x.mlp.gate.wg.weight.grad.abs().sum().item() for x in m.model.layers] if name=='moe' else [];assert all(x>0 for x in gradients)
  with torch.no_grad():zero=call(m,input_ids=ids,labels=torch.full_like(ids,-100),use_cache=False)
  assert torch.isnan(zero.loss);record(name+'_loss_contract',cross_entropy_exact=True,aux_loss_field_present=hasattr(out,'aux_loss'),router_grad_L1=gradients,all_ignored_targets_loss='NaN',empty_target_requires_external_guard=True)
  # Original fixed-alpha initialization and inherited dynamic update are distinct formulas.
  rope=mod.HunYuanDenseV1RotaryEmbedding(cfg(Cls,max_position_embeddings=4,rope_scaling={'type':'dynamic','alpha':1000.,'factor':1.})) if name=='dense' else mod.HunYuanMoEV1RotaryEmbedding(cfg(Cls,max_position_embeddings=4,rope_scaling={'type':'dynamic','alpha':1000.,'factor':1.}))
  before=rope.inv_freq.clone();x=torch.zeros(1,5,24);rope(x,torch.arange(5)[None]);report['counts']['direct_RoPE_calls']+=1;after=rope.inv_freq.clone();assert not torch.equal(before,after)
  # Compute both bases independently, preserving the original alpha in the first.
  steps=torch.arange(0,8,2,dtype=torch.float32)/8;alpha_ref=1/((10000*1000**(8/6))**steps);dynamic_ref=1/((10000*(5/4)**(8/6))**steps);assert torch.allclose(before,alpha_ref) and torch.allclose(after,dynamic_ref)
  rope(x,torch.arange(3)[None]);report['counts']['direct_RoPE_calls']+=1;assert torch.equal(rope.inv_freq,before)
  record(name+'_alpha_dynamic_boundary',initial_inv_freq=before.tolist(),grown_inv_freq=after.tolist(),reset_restores_alpha=True,scope='Direct small RoPE component; original checkpoint length not allocated')
 # Actual sparse dispatch counts include attention-padding positions in the MLP.
 block=all_models['moe']['eager'].model.layers[0].mlp;shape_rows=[];shared=[];hooks=[e.register_forward_pre_hook(lambda _m,a:shape_rows.append(a[0].shape[0])) for e in block.experts]+[block.shared_mlp.register_forward_pre_hook(lambda _m,a:shared.append(list(a[0].shape)))]
 with torch.no_grad():block(torch.randn(2,6,24));report['counts']['direct_MoE_calls']+=1
 for h in hooks:h.remove()
 assert sum(shape_rows)==24 and shared==[[2,6,24]];record('native_sparse_work',routed_rows=shape_rows,routed_total=24,shared_shape=shared,no_capacity_drop=True,attention_padding_mask_is_not_MLP_mask=True)
 top1=moe.HunYuanMoEV1Moe(cfg(HunYuanMoEV1Config,moe_topk=1),layer_idx=0);y=top1(torch.randn(1,5,24));report['counts']['direct_MoE_calls']+=1;y.square().sum().backward();report['counts']['backward']+=1;grad=top1.gate.wg.weight.grad.abs().max().item();assert grad<1e-10;record('native_top1_normalization',maximum_router_grad=grad,scope='Selected probability divided by itself; no auxiliary objective in native block')
 # RMS normalization with learned nonuniform weights does not commute with rotation.
 norm=dense.HunYuanDenseV1RMSNorm(8);norm.weight.data.copy_(torch.arange(1.,9.));q=torch.arange(1.,9.).reshape(1,1,1,8);cos=torch.full((1,1,8),.8);sin=torch.full((1,1,8),.6);rot=dense.apply_rotary_pos_emb(q,q,cos,sin)[0];a=norm(rot);b=dense.apply_rotary_pos_emb(norm(q),norm(q),cos,sin)[0];err=(a-b).abs().max().item();assert err>.1;record('QK_norm_order',max_difference=err,native_order='RoPE then learned per-head RMS',not_interchangeable=True)
 report['passed']=True;save();print(json.dumps({'passed':True,'groups':len(report['checks']),'counts':report['counts'],'parameters':report['parameters']}),flush=True)
except Exception as e:report.update(passed=False,error_type=type(e).__name__,error=str(e),traceback=traceback.format_exc());save();raise
finally:faulthandler.cancel_dump_traceback_later()
