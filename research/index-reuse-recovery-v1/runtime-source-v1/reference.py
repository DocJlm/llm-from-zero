"""Independent small tensor/loop references; no model helper imports."""
import math
import torch
import torch.nn.functional as F
def rms(x,w,eps):return x/(x.square().mean(-1,keepdim=True)+eps).sqrt()*w
def rotate(x,positions,theta):
 half=x.shape[-1]//2;angles=positions[...,None]/(theta**(torch.arange(half,device=x.device,dtype=x.dtype)*2/x.shape[-1]))
 while angles.ndim<x.ndim:angles=angles.unsqueeze(-2)
 a,b=x[...,:half],x[...,half:];return torch.cat([a*angles.cos()-b*angles.sin(),b*angles.cos()+a*angles.sin()],-1)
def selection(scores,allowed,k):
 b,t,s=scores.shape;rows=[];width=min(k,s)
 for bi in range(b):
  rr=[]
  for ti in range(t):
   ids=[j for j in range(s) if allowed[bi,ti,j]];ids.sort(key=lambda j:(-float(scores[bi,ti,j].detach()),j));ids=ids[:width];rr.append(ids+[-1]*(width-len(ids)))
  rows.append(rr)
 return torch.tensor(rows,device=scores.device,dtype=torch.long)
def hyper(m,x):
 flat=x.flatten(-2);norm=(flat.square().sum(-1)/flat.shape[-1]+m.c.eps).rsqrt();g=torch.stack([(flat*m.fn[i]).sum(-1)*norm for i in range(m.fn.shape[0])],-1);n=m.c.streams;pre=(g[...,:n]*m.scale[0]+m.base[:n]).sigmoid()+m.c.hc_eps;y=sum(pre[...,i,None]*x[...,i,:] for i in range(n))
 if m.head:return y
 post=2*(g[...,n:]*m.scale[1]+m.base[n:]).sigmoid()+m.c.hc_eps;return y,post
def indexer(m,x,qr,pos):
 c=m.c;b,t,_=x.shape;q=(qr@m.query.weight.T).reshape(b,t,c.index_heads,c.index_dim);q=torch.cat([q[...,:-c.rope_dim],rotate(q[...,-c.rope_dim:],pos,c.theta)],-1);z=x@m.key.weight.T;center=z-z.mean(-1,keepdim=True);k=center/(center.square().mean(-1,keepdim=True)+c.eps).sqrt()*m.norm.weight+m.norm.bias;k=torch.cat([k[...,:-c.rope_dim],rotate(k[...,-c.rope_dim:],pos,c.theta)],-1);w=x@m.weight.weight.T;scores=[]
 for bi in range(b):
  queries=[]
  for ti in range(t):queries.append(torch.stack([sum(w[bi,ti,h]*torch.relu((q[bi,ti,h]*k[bi,j]).sum()) for h in range(c.index_heads))/(c.index_heads*c.index_dim)**.5 for j in range(t)]))
  scores.append(torch.stack(queries))
 return torch.stack(scores),k
def attention(m,x,pos,allowed,selected):
 c=m.c;b,t,_=x.shape;qlo=rms(x@m.q_a.weight.T,m.q_norm.weight,c.eps);q=(qlo@m.q_b.weight.T).reshape(b,t,c.heads,c.nope_dim+c.rope_dim);q=torch.cat([q[...,:c.nope_dim],rotate(q[...,c.nope_dim:],pos,c.theta)],-1);allkv=x@m.kv_a.weight.T;latent=rms(allkv[...,:c.kv_rank],m.kv_norm.weight,c.eps);kr=rotate(allkv[...,c.kv_rank:],pos,c.theta);expanded=(latent@m.kv_b.weight.T).reshape(b,t,c.heads,c.nope_dim+c.value_dim);key=torch.cat([expanded[...,:c.nope_dim],kr[:,:,None].expand(-1,-1,c.heads,-1)],-1);value=expanded[...,c.nope_dim:];gate=(x@m.gate.weight.T).reshape(b,t,c.heads,c.value_dim).sigmoid();batches=[]
 for bi in range(b):
  queries=[]
  for ti in range(t):
   heads=[];js=[j for j in selected[bi,ti].tolist() if j>=0]
   for hi in range(c.heads):
    logits=torch.stack([(q[bi,ti,hi]*key[bi,j,hi]).sum()/(c.nope_dim+c.rope_dim)**.5 for j in js]+[m.sink[hi]]);p=logits.softmax(0);y=sum((p[n]*value[bi,j,hi] for n,j in enumerate(js)),torch.zeros(c.value_dim,dtype=x.dtype,device=x.device));heads.append(y*gate[bi,ti,hi])
   queries.append(torch.cat(heads)@m.out.weight.T)
  batches.append(torch.stack(queries))
 return torch.stack(batches)
