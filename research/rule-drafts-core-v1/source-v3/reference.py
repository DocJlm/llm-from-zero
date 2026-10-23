"""Independent slow scalar/head/expert loops for FP64/FP32 comparisons.
Reads model parameters, never calls its RMS/rope/attention/MLP/MoE/forward.
"""
import math
import torch
import torch.nn.functional as F
def norm(x,module):return x/torch.sqrt(x.square().mean(-1,keepdim=True)+module.eps)*module.weight
def ffn(x,module):return (F.silu(x@module.gate.weight.T)*(x@module.up.weight.T))@module.down.weight.T
def rotary(vector,pos,theta):
 half=vector.numel()//2;result=[]
 for i in range(half):
  angle=float(pos)*theta**(-2*i/vector.numel());a,b=vector[i],vector[i+half];result.append(a*math.cos(angle)-b*math.sin(angle))
 for i in range(half):
  angle=float(pos)*theta**(-2*i/vector.numel());a,b=vector[i],vector[i+half];result.append(b*math.cos(angle)+a*math.sin(angle))
 return torch.stack(result)
def attention(x,module,valid,docs,pos):
 c=module.cfg;B,T,H=x.shape;out=[]
 for b in range(B):
  q=[];k=[];v=[]
  for t in range(T):
   qv=(x[b,t]@module.q.weight.T).reshape(c.q_heads,c.head_dim);kv=(x[b,t]@module.k.weight.T).reshape(c.kv_heads,c.head_dim);vv=(x[b,t]@module.v.weight.T).reshape(c.kv_heads,c.head_dim)
   q.append(torch.stack([rotary(norm(z,module.qnorm),pos[b,t],c.theta) for z in qv]));k.append(torch.stack([rotary(norm(z,module.knorm),pos[b,t],c.theta) for z in kv]));v.append(vv)
  row=[]
  for t in range(T):
   if not valid[b,t]:row.append(x[b,t]*0);continue
   indices=[s for s in range(t+1) if valid[b,s] and docs[b,s]==docs[b,t]];heads=[]
   for h in range(c.q_heads):
    kh=h//(c.q_heads//c.kv_heads);scores=torch.stack([(q[t][h]*k[s][kh]).sum()/math.sqrt(c.head_dim) for s in indices]);weights=torch.exp(scores-scores.max());weights=weights/weights.sum();heads.append(sum(weights[j]*v[s][kh] for j,s in enumerate(indices)))
   row.append(torch.cat(heads)@module.out.weight.T)
  out.append(torch.stack(row))
 return torch.stack(out)
def moe(x,module):
 shape=x.shape;rows=[]
 for token in x.reshape(-1,shape[-1]):
  score=torch.sigmoid(token@module.router.weight.T);choice=sorted(range(module.cfg.experts),key=lambda i:(-float((score[i]+module.expert_bias[i]).detach()),i))[:module.cfg.top_k];den=sum(score[i] for i in choice)+1e-20
  value=ffn(token,module.shared)
  for i in choice:value=value+ffn(token,module.experts[i])*score[i]/den*module.cfg.route_scale
  rows.append(value)
 return torch.stack(rows).reshape(shape)
def block(x,module,valid,docs,pos):
 x=(x+attention(norm(x,module.pre),module.attn,valid,docs,pos))*valid[:,:,None];z=norm(x,module.post);f=moe(z,module.ff) if hasattr(module.ff,'experts') else ffn(z,module.ff);return (x+f)*valid[:,:,None]
def positions(valid,docs,offset):
 rows=[]
 for b in range(valid.shape[0]):
  row=[]
  for t in range(valid.shape[1]):row.append(offset+sum(bool(valid[b,s]) and int(docs[b,s])==int(docs[b,t]) for s in range(t)) if valid[b,t] else 0)
  rows.append(row)
 return torch.tensor(rows,dtype=torch.long,device=valid.device)
def full(model,ids,valid,docs,eos):
 x=model.embedding.weight[ids]*valid[:,:,None];pos=positions(valid,docs,0)
 for layer in model.blocks:x=block(x,layer,valid,docs,pos)
 h=norm(x,model.final)*valid[:,:,None];main=h@model.head.weight.T
 mv=valid[:,:-1]&valid[:,1:]&(docs[:,:-1]==docs[:,1:])&(ids[:,1:]!=eos);md=torch.where(mv,docs[:,1:],torch.full_like(docs[:,1:],-1));mp=torch.where(mv,pos[:,1:],torch.zeros_like(pos[:,1:]));e=model.embedding.weight[ids[:,1:]];x=torch.cat([norm(e,model.enorm),norm(h[:,:-1],model.hnorm)],-1)@model.eh.weight.T;x=x*mv[:,:,None];x=block(x,model.mtp,mv,md,mp);mh=norm(x,model.mtp_final)*mv[:,:,None]
 return main,mh@model.head.weight.T
