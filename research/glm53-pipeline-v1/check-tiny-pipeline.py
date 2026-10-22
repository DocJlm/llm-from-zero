from runtime import R,C
from pathlib import Path
import copy,json,time,traceback,faulthandler
D=Path(__file__).resolve().parent
faulthandler.dump_traceback_later(90,repeat=True)
print('loading model module',flush=True)
import torch
from transformers.models.glm5_next.configuration_glm5_next import Glm5NextConfig,Glm5NextTextConfig,Glm5NextVisionConfig
from transformers.models.glm5_next.modeling_glm5_next import Glm5NextForConditionalGeneration
from transformers.models.glm5_next.image_processing_glm5_next import Glm5NextImageProcessor
from transformers.models.glm5_next.video_processing_glm5_next import Glm5NextVideoProcessor
from transformers.cache_utils import DynamicCache
print('imports ready',flush=True)
torch.set_num_threads(1);torch.manual_seed(136)
tc=Glm5NextTextConfig(vocab_size=32,hidden_size=32,intermediate_size=48,moe_intermediate_size=16,
 num_hidden_layers=4,num_attention_heads=4,num_key_value_heads=4,n_routed_experts=4,num_experts_per_tok=2,
 n_shared_experts=1,n_group=1,topk_group=1,q_lora_rank=16,kv_lora_rank=8,qk_nope_head_dim=8,
 qk_rope_head_dim=0,v_head_dim=8,index_head_dim=8,index_n_heads=2,index_topk=8,index_kpool=4,
 linear_head_dim=8,linear_num_heads=2,linear_conv_kernel_dim=4,hc_mult=4,hc_sinkhorn_iters=20,
 pad_token_id=0,bos_token_id=1,eos_token_id=2,attn_implementation='eager')
vc=Glm5NextVisionConfig(depth=1,hidden_size=32,num_heads=4,out_hidden_size=32,intermediate_size=48,
 projection_intermediate_size=48,patch_size=2,temporal_patch_size=2,spatial_merge_size=2,image_size=8,
 attn_implementation='eager')
cfg=Glm5NextConfig(text_config=tc,vision_config=vc,image_token_id=20,video_token_id=21,
 image_start_token_id=22,image_end_token_id=23,video_start_token_id=24,video_end_token_id=25,
 attn_implementation='eager')
model=Glm5NextForConditionalGeneration(cfg).eval()
calls={'model_forwards':0,'vision_forwards':0,'text_forwards':0,'backwards':0}
def count(key):
 def f(*_):calls[key]+=1
 return f
model.register_forward_pre_hook(count('model_forwards'));model.model.visual.register_forward_pre_hook(count('vision_forwards'))
model.model.language_model.register_forward_pre_hook(count('text_forwards'))
rows=[];start=time.perf_counter()
def record(name,fn):
 before=calls.copy()
 try:
  data=fn();row={'name':name,'passed':True,**data}
 except Exception as e:
  row={'name':name,'passed':False,'error':type(e).__name__,'message':str(e)}
  (D/(name+'-traceback.txt')).write_text(traceback.format_exc(),encoding='utf-8')
 row['calls']={k:calls[k]-before[k] for k in calls};rows.append(row)
 with (D/'tiny-progress.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
 print(json.dumps(row,ensure_ascii=False),flush=True)
def cache_summary(cache):
 out=[]
 for layer in cache.layers:
  row={'class':type(layer).__name__}
  for key in ['keys','values','indexer_keys']:
   value=getattr(layer,key,None)
   if isinstance(value,torch.Tensor):row[key]={'shape':list(value.shape),'dtype':str(value.dtype)}
  for key in ['conv_states','recurrent_states']:
   if hasattr(layer,key):row[key]={str(k):list(v.shape) if v is not None else None for k,v in getattr(layer,key).items()}
  out.append(row)
 return out
ids=torch.tensor([[1,3,4,5,6,7,8,9]])
def text_cache():
 with torch.no_grad():
  full=model(ids,use_cache=False).logits
  a=model(ids[:,:3],use_cache=True);cached=a.past_key_values
  outs=[a.logits]
  b=model(ids[:,3:6],past_key_values=cached,use_cache=True);outs.append(b.logits)
  for i in [6,7]:outs.append(model(ids[:,i:i+1],past_key_values=cached,use_cache=True).logits)
  combined=torch.cat(outs,1);torch.testing.assert_close(combined,full,rtol=2e-4,atol=2e-5)
  return {'max_abs_error':float((combined-full).abs().max()),'seq_len':cached.get_seq_length(),'cache':cache_summary(cached)}
record('text-chunk-cache',text_cache)
def left_pad():
 with torch.no_grad():
  pad=torch.cat([torch.zeros((1,3),dtype=torch.long),ids],1);mask=pad.ne(0)
  out=model(pad,attention_mask=mask,use_cache=False).logits[:,3:]
  plain=model(ids,use_cache=False).logits
  torch.testing.assert_close(out,plain,rtol=3e-4,atol=3e-5)
  return {'valid_token_max_abs_error':float((out-plain).abs().max())}
record('text-left-padding',left_pad)
ip=Glm5NextImageProcessor(patch_size=2,temporal_patch_size=2,merge_size=2,min_image_tokens=4,max_image_tokens=16)
vp=Glm5NextVideoProcessor(patch_size=2,temporal_patch_size=2,merge_size=2,min_image_tokens=4,max_image_tokens=32)
img=torch.arange(3*8*8,dtype=torch.int64).remainder(256).to(torch.uint8).reshape(3,8,8)
image=ip(images=[img],return_tensors='pt');image_ids=torch.tensor([[1,22,20,20,20,20,23,3]])
video=torch.stack([img,255-img,img.flip(-1)],dim=0)
video_data=vp(videos=[video],do_sample_frames=False,return_tensors='pt')
video_ids=torch.tensor([[1,24,22,20,20,20,20,23,22,20,20,20,20,23,25,3]])
def multimodal(kind):
 data,tokens=(image,image_ids) if kind=='image' else (video_data,video_ids)
 with torch.no_grad():
  outputs=model(tokens,**data,use_cache=True)
  assert torch.isfinite(outputs.logits).all()
  if kind=='image':features=model.get_image_features(**data,return_dict=True)
  else:features=model.get_video_features(**data,return_dict=True)
  cached=model(tokens,mm_encoder_outputs={kind:features},use_cache=False)
  torch.testing.assert_close(outputs.logits,cached.logits,rtol=2e-4,atol=2e-5)
  return {'processed_shapes':{k:list(v.shape) for k,v in data.items()},'grid':data['image_grid_thw' if kind=='image' else 'video_grid_thw'].tolist(),
    'logits_shape':list(outputs.logits.shape),'feature_tokens':[len(x) for x in features.pooler_output],
    'precomputed_feature_max_abs_error':float((outputs.logits-cached.logits).abs().max())}
record('image-pipeline',lambda:multimodal('image'))
record('video-pipeline',lambda:multimodal('video'))
def mismatch():
 try:
  with torch.no_grad():model(torch.tensor([[1,20,3]]),**image,use_cache=False)
 except ValueError as e:
  assert 'Image features and image tokens do not match' in str(e)
  return {'rejected':True,'message':str(e)}
 raise AssertionError('image mismatch accepted')
record('reject-image-count',mismatch)
def backward():
 model.train();model.zero_grad(set_to_none=True)
 out=model(image_ids,**image,labels=image_ids,use_cache=False);out.loss.backward();calls['backwards']+=1
 grads={k:float(p.grad.norm()) for k,p in model.named_parameters() if p.grad is not None}
 assert grads and all(torch.isfinite(p.grad).all() for p in model.parameters() if p.grad is not None)
 assert any('visual' in k and v>0 for k,v in grads.items())
 assert any('language_model' in k and v>0 for k,v in grads.items())
 model.eval()
 return {'loss':float(out.loss.detach()),'gradient_tensors':len(grads),'positive_vision_gradients':sum(v>0 for k,v in grads.items() if 'visual' in k)}
record('image-backward',backward)
def generation():
 with torch.no_grad():out=model.generate(ids,max_new_tokens=2,do_sample=False,pad_token_id=0,eos_token_id=None)
 assert out.shape==(1,10)
 return {'ids':out.tolist(),'generated_tokens':2}
record('text-greedy-generation',generation)
report={'seed':136,'random_small_weights':True,'released_weights_loaded':False,
 'trainable_parameter_count':sum(p.numel() for p in model.parameters()),'dtype':'float32','device':'cpu',
 'text_config':tc.to_dict(),'vision_config':vc.to_dict(),'rows':rows,'calls':calls,
 'optimizer_steps':0,'GPU_calls':0,'elapsed_seconds':time.perf_counter()-start,
 'upstream_files_modified':False,'passed':all(x['passed'] for x in rows)}
out=D/'tiny-pipeline.json';assert not out.exists();out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
faulthandler.cancel_dump_traceback_later()
print(json.dumps({'finished':True,'passed':report['passed'],'calls':calls}),flush=True)
