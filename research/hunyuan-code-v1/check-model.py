from pathlib import Path
import json,sys,traceback,hashlib,faulthandler
faulthandler.dump_traceback_later(60,repeat=True)
from runtime import R,D,load_model,config
print('loading reviewed model and legacy cache',flush=True)
import torch
torch.set_num_threads(1);torch.manual_seed(145)
Cls,mod,compat=load_model();report={'compatibility':compat,'counts':{'forward_attempts':0,'forward_completed':0,'backward':0,'optimizer_updates':0},'checks':[],'model_source_modified':False,'generation':False,'GPU':False}
def save(): (D/'model-check-v2.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def call(m,**kwargs):
 report['counts']['forward_attempts']+=1
 out=m(**kwargs);report['counts']['forward_completed']+=1;return out
def record(name,**details):report['checks'].append({'name':name,'passed':True,**details});save();print(name,flush=True)
def storage(cache):
 ts=[t for pair in cache.to_legacy_cache() for t in pair];unique={t.untyped_storage().data_ptr():t.untyped_storage().nbytes() for t in ts}
 return {'tensor_bytes':sum(t.numel()*t.element_size() for t in ts),'unique_storage_bytes':sum(unique.values()),'unique_storages':len(unique),'shapes':[list(t.shape) for t in ts],'paired_key_equal':[torch.equal(ts[i],ts[i+2]) for i in [0,4]],'paired_value_equal':[torch.equal(ts[i+1],ts[i+3]) for i in [0,4]]}
try:
 ids=torch.tensor([[3,4,5,6,7,8]]);models={k:mod.HunYuanForCausalLM(config(Cls,k)).eval() for k in ['eager','sdpa']};models['sdpa'].load_state_dict(models['eager'].state_dict());report['parameters']=sum(p.numel() for p in models['eager'].parameters())
 outputs={}
 for kind,m in models.items():
  with torch.no_grad():
   full=call(m,input_ids=ids,use_cache=False).logits;outputs[kind]=full
   cache=mod.DynamicCache();prefill=call(m,input_ids=ids[:,:3],past_key_values=cache,use_cache=True);observed=[storage(cache)];parts=[prefill.logits]
   for step in range(3,6):
    out=call(m,input_ids=ids[:,step:step+1],past_key_values=cache,use_cache=True);parts.append(out.logits);observed.append(storage(cache))
   joined=torch.cat(parts,dim=1);error=(joined-full).abs().max().item();assert error<2e-6
   report.setdefault('cache_observations',{})[kind]=observed;save()
   assert observed[0]['unique_storage_bytes']==6*3*2*8*4 and observed[-1]['unique_storage_bytes']==4*2*6*2*8*4
   # Save and restore actual owned cache tensors, then compare one further token.
   scratch=R/'tmp/hunyuan-code-v1';scratch.mkdir(parents=True,exist_ok=True);p=scratch/(kind+'-cache.pt');assert not p.exists();torch.save(cache.to_legacy_cache(),p)
   restored=mod.DynamicCache.from_legacy_cache(torch.load(p,weights_only=True));a=call(m,input_ids=torch.tensor([[9]]),past_key_values=cache,use_cache=True).logits;b=call(m,input_ids=torch.tensor([[9]]),past_key_values=restored,use_cache=True).logits;assert torch.equal(a,b)
  record(kind+'_full_incremental_restore',max_error=error,storage=observed,restored_exact=True,checkpoint_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
 assert (outputs['eager']-outputs['sdpa']).abs().max().item()<2e-6;record('eager_sdpa_same_weights',max_error=(outputs['eager']-outputs['sdpa']).abs().max().item())
 # Explicit masks/positions: left-padded batch must preserve the valid example.
 for kind,m in models.items():
  batch=torch.tensor([[0,0,3,4,5,6],[7,8,9,10,11,12]]);mask=batch.ne(0);positions=mask.long().cumsum(-1)-1;positions.masked_fill_(~mask,1)
  with torch.no_grad():a=call(m,input_ids=batch,attention_mask=mask,position_ids=positions,use_cache=False).logits[0,2:];b=call(m,input_ids=batch[:1,2:],use_cache=False).logits[0]
  assert (a-b).abs().max().item()<2e-6;record(kind+'_left_padding',max_error=(a-b).abs().max().item())
 # Preserve the original SDPA fallback failure, then isolate a one-argument repair.
 try:
  with torch.no_grad():call(models['sdpa'],input_ids=ids,use_cache=False,output_attentions=True)
  raise AssertionError('Original missing-kv fallback unexpectedly passed')
 except AttributeError as e:
  assert 'k_proj' in str(e);report['original_sdpa_fallback_error']={'class':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()};save()
 original=mod.HunYuanSdpaAttention.forward
 def repaired(self,hidden_states,attention_mask=None,position_ids=None,past_key_value=None,output_attentions=False,use_cache=False,kv_states=None):
  args=dict(hidden_states=hidden_states,attention_mask=attention_mask,position_ids=position_ids,past_key_value=past_key_value,output_attentions=output_attentions,use_cache=use_cache,kv_states=kv_states)
  return mod.HunYuanAttention.forward(self,**args) if output_attentions else original(self,**args)
 mod.HunYuanSdpaAttention.forward=repaired
 with torch.no_grad():fixed=call(models['sdpa'],input_ids=ids,use_cache=False,output_attentions=True);base=call(models['eager'],input_ids=ids,use_cache=False,output_attentions=True)
 assert torch.equal(fixed.logits,base.logits) and len(fixed.attentions)==4;record('explicit_fallback_repair',exact_eager_logits=True,repair='Pass kv_states to ordinary attention only when output_attentions=True; in-memory diagnostic patch')
 mod.HunYuanSdpaAttention.forward=original
 # The model loss is CE only; auxiliary balance values are computed but unused.
 m=models['eager'].train();aux=[];hooks=[layer.mlp.gate.register_forward_hook(lambda _m,_a,out:aux.append(out[0][0])) for layer in m.model.layers]
 labels=ids.clone();labels[:,:3]=-100;out=call(m,input_ids=ids,labels=labels,use_cache=False)
 ce=torch.nn.functional.cross_entropy(out.logits[:,:-1].reshape(-1,64),labels[:,1:].reshape(-1));assert torch.equal(out.loss,ce)
 unused=torch.autograd.grad(out.loss,aux,allow_unused=True,retain_graph=True);assert all(g is None for g in unused)
 out.loss.backward();report['counts']['backward']+=1;router=[layer.mlp.gate.wg.weight.grad.abs().sum().item() for layer in m.model.layers];assert all(x>0 for x in router)
 for hook in hooks:hook.remove()
 record('CE_and_auxiliary_gradient',loss=float(out.loss.detach()),aux_count=len(aux),aux_grad_all_unused=True,router_gradient_l1=router,optimizer_updates=0)
 # Source Top1/TopK gate contracts and padded expert execution.
 logits=torch.zeros((3,4));torch.manual_seed(15);state=torch.get_rng_state().clone();plain=mod.top1gating(logits,False);after_plain=torch.get_rng_state().clone();recycled=mod.top1gating(logits,True);after_recycle=torch.get_rng_state().clone();assert torch.equal(plain[1],recycled[1]) and torch.equal(state,after_plain) and not torch.equal(after_plain,after_recycle)
 assert torch.allclose(plain[1].sum((1,2)),torch.full((3,),.25));multi=mod.topkgating(logits,2);assert torch.allclose(multi[1].sum((1,2)),torch.ones(3))
 mlp=models['eager'].model.layers[0].mlp;shapes=[];hooks=[e.register_forward_pre_hook(lambda _m,args:shapes.append(list(args[0].shape))) for e in mlp.experts]
 with torch.no_grad():mlp(torch.randn(1,3,32))
 for hook in hooks:hook.remove()
 assert shapes==[[1,3,32]]*4
 record('routing_weights_rng_and_work',top1_weight_sum=.25,top2_weight_sum=1.,capacity_rate=float(plain[0][1]),recycle_output_same_with_rng_advanced=True,expert_input_shapes=shapes,effective_selected_tokens=3,padded_expert_rows=12)
 report['passed']=True;save();print(json.dumps({'passed':True,'groups':len(report['checks']),'counts':report['counts'],'parameters':report['parameters']}),flush=True)
except Exception as e:
 report['passed']=False;report['failure']={'class':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()};save();raise
finally:faulthandler.cancel_dump_traceback_later()
