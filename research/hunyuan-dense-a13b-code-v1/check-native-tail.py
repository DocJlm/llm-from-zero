from pathlib import Path
import json,traceback
import torch
from transformers import HunYuanMoEV1Config
from transformers.models.hunyuan_v1_moe import modeling_hunyuan_v1_moe as moe
from transformers.models.hunyuan_v1_dense import modeling_hunyuan_v1_dense as dense
D=Path(__file__).resolve().parent;torch.set_num_threads(1);torch.manual_seed(146)
r={'counts':{'root_forward_attempts':0,'direct_MoE_calls':0,'backward':0,'optimizer_updates':0},'checks':[],'upstream_modified':False}
def save():(D/'native-tail-v1.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf8')
try:
 c=HunYuanMoEV1Config(vocab_size=64,hidden_size=24,intermediate_size=48,num_hidden_layers=2,num_attention_heads=4,num_key_value_heads=2,head_dim=8,num_experts=4,moe_topk=1)
 block=moe.HunYuanMoEV1Moe(c,0);x=torch.randn(1,5,24);gate=block.gate.wg
 with torch.no_grad():
  probs=gate(x.reshape(-1,24)).softmax(-1);top,indices=probs.topk(1,-1);weights=top/top.sum(-1,keepdim=True);assert torch.equal(weights,torch.ones_like(weights))
 y=block(x);r['counts']['direct_MoE_calls']+=1;y.square().sum().backward();r['counts']['backward']+=1;grad=gate.weight.grad.abs().max().item();loss=y.square().sum().item()
 original=gate.weight.detach().clone();out=[]
 for delta in [-1e-4,1e-4]:
  with torch.no_grad():
   gate.weight.copy_(original);gate.weight[0,0]+=delta;assert torch.equal(gate(x.reshape(-1,24)).topk(1,-1).indices,indices);out.append(block(x));r['counts']['direct_MoE_calls']+=1
 assert torch.equal(out[0],out[1])
 r['checks'].append({'name':'native_top1_normalization_finite_difference','passed':True,'selected_weights_exactly_one':True,'maximum_native_autograd_residual':grad,'loss':loss,'perturbation':1e-4,'selected_experts_unchanged':True,'two_perturbed_outputs_equal':True,'finite_difference_zero':True,'interpretation':'Piecewise constant selected normalized weight; FP32 backward may leave numerical residual. Previous absolute1e-10 assumption was too strict, not evidence of an added balancing objective.'});save()
 norm=dense.HunYuanDenseV1RMSNorm(8);norm.weight.data.copy_(torch.arange(1.,9.));q=torch.arange(1.,9.).reshape(1,1,1,8);cos=torch.full((1,1,8),.8);sin=torch.full((1,1,8),.6);rot=dense.apply_rotary_pos_emb(q,q,cos,sin)[0];a=norm(rot);b=dense.apply_rotary_pos_emb(norm(q),norm(q),cos,sin)[0];err=(a-b).abs().max().item();assert err>.1
 r['checks'].append({'name':'QK_norm_order','passed':True,'max_difference':err,'native_order':'RoPE then learned per-head RMS','not_interchangeable':True});r['passed']=True;save();print(json.dumps(r))
except Exception as e:r.update(passed=False,error=str(e),traceback=traceback.format_exc());save();raise
