"""Standard-library math references. No tensor/model imports."""
import math
from common import require,integer
def topk(logits,k):
 require(isinstance(logits,list) and logits and all(type(v) in [float,int] and math.isfinite(v) for v in logits) and integer(k,1,len(logits)),'Router arguments');order=sorted(range(len(logits)),key=lambda i:(-logits[i],i))[:k];base=max(logits);all_weights=[math.exp(x-base) for x in logits];denom=sum(all_weights[i] for i in order);return order,[all_weights[i]/denom for i in order]
def parameter_parts(c):
 h=c['hidden'];l=c['layers'];d=c['head_dim'];e=c['experts'] if c['architecture']=='moe' else 0
 return {'embedding_tied':c['vocab']*h,'attention':l*h*d*(2*c['q_heads']+2*c['kv_heads']),'shared_or_dense_FFN':l*3*h*c['ffn'],'routed_experts':l*e*3*h*c['ffn'],'routers':l*h*e,'normalizations':l*(2*h+2*d)+h}
def resources(c,batch=1,tokens=256):
 require(integer(batch,1,4096) and integer(tokens,1,1048576),'Resource bounds');parts=parameter_parts(c);p=sum(parts.values());e=c['experts'];parallel=[]
 for cards in [2,4,8]:parallel.append({'cards':cards,'DDP_global_batch':32,'DDP_sequences_per_rank':32//cards,'DDP_FP32_parameter_state_per_rank_bytes':16*p,'expert_parallel_parameters_per_rank':p-parts['routed_experts']+parts['routed_experts']//cards if c['architecture']=='moe' and e%cards==0 else None})
 return {'parameters':p,'parts':parts,'FP32_training_parameter_bytes':16*p,'FP32_inference_weights_bytes':4*p,'BF16_weights_shape_only_bytes':2*p,'KV_FP32_bytes':2*batch*tokens*c['layers']*c['kv_heads']*c['head_dim']*4,'KV_BF16_shape_only_bytes':2*batch*tokens*c['layers']*c['kv_heads']*c['head_dim']*2,'one_attention_score_tensor_FP32_bytes':batch*c['q_heads']*tokens*tokens*4,'batch':batch,'tokens':tokens,'implemented_model_context':c['context'],'parallel_design':parallel,'scope':'Shape estimates, not allocated memory/peak RSS/latency or GPU runs; CLI cached generation is one request at a time. Mixed precision training retains FP32 parameters and Adam states.'}
