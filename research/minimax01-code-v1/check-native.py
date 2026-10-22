"""Run a tiny, randomly initialized 7-linear/1-softmax hybrid on the fixed native implementation."""
from runtime import R,D,C
import copy,hashlib,json,traceback
import torch
from transformers import MiniMaxConfig,MiniMaxForCausalLM
from transformers.models.minimax.modeling_minimax import MiniMaxCache,MiniMaxRotaryEmbedding
torch.set_num_threads(1);torch.manual_seed(13601)
out=D/'native-check.json';progress=D/'native-progress.jsonl'
assert not out.exists() and not progress.exists()
def event(x):
 with progress.open('a',encoding='utf8') as f:f.write(json.dumps(x,ensure_ascii=False)+'\n')
 print(json.dumps(x,ensure_ascii=False),flush=True)
source=C/'source/src/transformers/models/minimax/modeling_minimax.py'
real=MiniMaxConfig.from_dict(json.loads((R/'.references/minimax01-code-v1/hf-native-config.json').read_bytes()))
rot=MiniMaxRotaryEmbedding(real)
real_config={'model_type':real.model_type,'head_dim':real.head_dim,'rotary_dim_extra':getattr(real,'rotary_dim',None),'actual_cos_width':int(rot.inv_freq.numel()*2),'rope_parameters':real.rope_parameters,'linear_layers':real.layer_types.count('linear_attention'),'full_layers':real.layer_types.count('full_attention')}
cfg=MiniMaxConfig(vocab_size=32,hidden_size=12,head_dim=8,num_attention_heads=2,num_key_value_heads=1,
 intermediate_size=16,num_local_experts=3,num_experts_per_tok=2,num_hidden_layers=8,
 layer_types=['linear_attention']*7+['full_attention'],block_size=256,max_position_embeddings=1024,
 rope_parameters={'rope_type':'default','rope_theta':10000.0},attention_dropout=0.0,router_jitter_noise=0.0,
 pad_token_id=0,bos_token_id=1,eos_token_id=2,attn_implementation='eager')
model=MiniMaxForCausalLM(cfg).eval();counts={'model_entered':0,'model_completed':0,'backwards':0,'optimizer_steps':0}
def before(*_):counts['model_entered']+=1
def after(*_):counts['model_completed']+=1
model.register_forward_pre_hook(before);model.register_forward_hook(after)
event({'stage':'ready','parameters':sum(p.numel() for p in model.parameters()),'real_config':real_config})
def attempt(name,fn):
 try:
  result=fn();row={'name':name,'outcome':'returned','result':result}
 except Exception as e:
  row={'name':name,'outcome':'exception','type':type(e).__name__,'error':str(e)}
  (D/(name+'-traceback.txt')).write_text(traceback.format_exc(),encoding='utf8')
 event(row);return row
def delta(a,b):return float((a-b).abs().max())
def explicit_mask(n,split,b):
 q=torch.arange(split,n)[:,None];k=torch.arange(n)[None,:]
 return {'full_attention':torch.where(k<=q,0.,torch.finfo(torch.float32).min)[None,None].expand(b,1,-1,-1),'linear_attention':None}
rows=[]
with torch.no_grad():
 for n,split in [(9,4),(255,128),(256,255),(257,256)]:
  ids=torch.randint(3,32,(2,n));full=model(ids,use_cache=False).logits
  # Prefix-only logits must agree, independently of anything later in the sequence.
  prefix=model(ids[:,:split],use_cache=True)
  torch.testing.assert_close(prefix.logits,full[:,:split],atol=3e-5,rtol=3e-5)
  cache=prefix.past_key_values
  info={'length':n,'split':split,'default_cache_length':int(cache.get_seq_length()),'softmax_cache_length':int(cache.get_seq_length(7)),
   'linear_state_shape':list(cache.linear_cache[0].shape),'softmax_key_shape':list(cache.layers[7].keys.shape),
   'prefix_causal_max_error':delta(prefix.logits,full[:,:split])}
  def automatic():
   y=model(ids[:,split:],past_key_values=copy.deepcopy(cache),use_cache=True).logits
   return {'suffix_max_abs_error':delta(y,full[:,split:]),'allclose':bool(torch.allclose(y,full[:,split:],atol=3e-5,rtol=3e-5))}
  info['automatic']=attempt('automatic-'+str(n),automatic)
  def explicit():
   y=model(ids[:,split:],past_key_values=copy.deepcopy(cache),position_ids=torch.arange(split,n)[None],attention_mask=explicit_mask(n,split,2),use_cache=True).logits
   torch.testing.assert_close(y,full[:,split:],atol=3e-5,rtol=3e-5)
   return {'suffix_max_abs_error':delta(y,full[:,split:]),'allclose':True}
  info['explicit']=attempt('explicit-'+str(n),explicit)
  rows.append(info)
 # Test independent padding behavior without a cache, with content-relative position IDs.
 ids=torch.tensor([[0,0,3,4,5],[6,7,8,9,10]]);mask=ids.ne(0).long();pos=(mask.cumsum(-1)-1).clamp_min(0)
 batched=model(ids,attention_mask=mask,position_ids=pos,use_cache=False).logits
 singles=[model(ids[i:i+1,-(3 if i==0 else 5):],use_cache=False).logits for i in range(2)]
 pad_errors=[delta(batched[i,-singles[i].shape[1]:],singles[i][0]) for i in range(2)]
 assert max(pad_errors)<3e-5
 # Real prefill cache; no fake cache implementation.
 ids=torch.tensor([[3,4,5],[6,7,8],[9,10,11]])
 cache=model(ids,use_cache=True).past_key_values;indices=torch.tensor([2,0,1]);initial=cache.linear_cache[0].clone();initial_k=cache.layers[7].keys.clone()
 reordered=copy.deepcopy(cache);reordered.reorder_cache(indices)
 reordering={'linear_matches_expected':bool(torch.equal(reordered.linear_cache[0],initial.index_select(0,indices))),
  'linear_unchanged':bool(torch.equal(reordered.linear_cache[0],initial)),
  'softmax_matches_expected':bool(torch.equal(reordered.layers[7].keys,initial_k.index_select(0,indices)))}
 def repeat_batch():
  cc=copy.deepcopy(cache);cc.batch_repeat_interleave(2);return {'linear_batch':cc.linear_cache[0].shape[0],'softmax_batch':cc.layers[7].keys.shape[0]}
 def select_batch():
  cc=copy.deepcopy(cache);cc.batch_select_indices(indices);return {'linear_matches_expected':bool(torch.equal(cc.linear_cache[0],initial[indices]))}
 cache_ops=[attempt('cache-repeat',repeat_batch),attempt('cache-select',select_batch),attempt('cache-crop',lambda:copy.deepcopy(cache).crop(1))]
 reset=copy.deepcopy(cache);reset.reset();reset_result={'linear_state_still_present':bool(torch.equal(reset.linear_cache[0],initial)),'softmax_length_after_reset':int(reset.get_seq_length(7))}
 # Exercise actual generation. Returned tokens are random-model indices, not meaningful answers.
 generations=[]
 for cached,beams in [(False,1),(True,1),(True,2)]:
  def gen(cached=cached,beams=beams):
   y=model.generate(ids[:1],max_new_tokens=3,do_sample=False,use_cache=cached,num_beams=beams,eos_token_id=None)
   return {'ids':y.tolist(),'shape':list(y.shape)}
  generations.append(attempt(f'generate-cache{int(cached)}-beams{beams}',gen))
# Native training forward/backward support only; no optimizer and no quality claim.
model.train();model.zero_grad(set_to_none=True)
train_ids=torch.randint(3,32,(2,9));labels=train_ids.clone();labels[0,0]=-100
training=model(train_ids,labels=labels,use_cache=False,output_router_logits=True)
assert torch.isfinite(training.loss) and torch.isfinite(training.aux_loss)
training.loss.backward();counts['backwards']+=1
grads=[p.grad for p in model.parameters() if p.grad is not None]
assert grads and all(torch.isfinite(g).all() for g in grads)
training_result={'loss':float(training.loss.detach()),'aux_loss':float(training.aux_loss.detach()),'finite_gradient_tensors':len(grads),'nonzero_gradient_tensors':sum(bool(g.abs().max()>0) for g in grads),'router_layers':len(training.router_logits)}
report={'source':source.relative_to(R).as_posix(),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
 'transformers_revision':'360d22e2d1183af882ad437bfc74ce3337065f5d','script_sha256':hashlib.sha256((D/'check-native.py').read_bytes()).hexdigest(),
 'torch':torch.__version__,'full_model_instances':1,'parameters':sum(p.numel() for p in model.parameters()),'tiny_config':cfg.to_dict(),'real_config_loaded':real_config,
 'cases':rows,'left_padding_no_cache_errors':pad_errors,'reordering':reordering,'cache_operations':cache_ops,'reset':reset_result,
 'generations':generations,'training_backward':training_result,'counts':counts,'GPU_calls':0,'optimizer_steps':0,'production_weights':False,
 'scope':'Actual native full tiny model, eager CPU fp32, 7 linear + 1 softmax and 3/top2 experts. Explicit masks/positions are a separate caller-controlled diagnostic, no upstream patches. No tokenizer, FlashAttention/GPU, production weights or semantic benchmark.'}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');event({'stage':'done','counts':counts,'training':training_result,'reordering':reordering})
