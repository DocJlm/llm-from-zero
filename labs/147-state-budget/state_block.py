"""Original Mamba2-inspired block. No upstream runtime or copied kernels.

State tensors are functional values. reset means an independent packed sample,
not a change of ledger ID inside one question. Default state arithmetic is FP32;
float64 is supported for numerical reference. Low-precision states are a later
controlled experiment, not silently inferred from low-precision weights.
"""
import math
import torch
from torch import nn
import torch.nn.functional as F
from common import require,integer
import state_core
class StateBlock(nn.Module):
 def __init__(self,hidden=64,heads=4,head_dim=16,state_dim=16,groups=1,conv_width=4,eps=1e-5,dt_limit=None):
  super().__init__();require(all(integer(v,1,1024) for v in [hidden,heads,head_dim,state_dim,groups,conv_width]),'State geometry');require(heads%groups==0 and math.isfinite(eps) and eps>0,'Groups/eps')
  require(dt_limit is None or (isinstance(dt_limit,(list,tuple)) and len(dt_limit)==2 and all(type(v) in [int,float] and math.isfinite(v) for v in dt_limit) and 0<=dt_limit[0]<=dt_limit[1]),'Delta limits')
  self.hidden=hidden;self.heads=heads;self.head_dim=head_dim;self.state_dim=state_dim;self.groups=groups;self.conv_width=conv_width;self.eps=eps;self.dt_limit=dt_limit;self.inner=heads*head_dim;self.channels=self.inner+2*groups*state_dim
  self.input=nn.Linear(hidden,2*self.inner+2*groups*state_dim+heads,bias=False);self.conv_weight=nn.Parameter(torch.empty(self.channels,conv_width));self.conv_bias=nn.Parameter(torch.zeros(self.channels));self.output=nn.Linear(self.inner,hidden,bias=False)
  self.A_log=nn.Parameter(torch.empty(heads).uniform_(0,math.log(16)));dt=torch.exp(torch.empty(heads).uniform_(math.log(.001),math.log(.1)));self.dt_bias=nn.Parameter(dt+torch.log(-torch.expm1(-dt)));self.D=nn.Parameter(torch.ones(heads));self.norm_weight=nn.Parameter(torch.ones(self.inner))
  nn.init.normal_(self.input.weight,std=.02);nn.init.normal_(self.output.weight,std=.02);nn.init.uniform_(self.conv_weight,-.1,.1)
 def initial(self,batch,device,dtype):
  work=torch.float64 if dtype==torch.float64 else torch.float32
  return {'conv':torch.zeros(batch,self.channels,self.conv_width,device=device,dtype=dtype),'ssm':torch.zeros(batch,self.heads,self.head_dim,self.state_dim,device=device,dtype=work)}
 def forward(self,u,valid=None,reset=None,state=None,algorithm='recurrent',chunk_size=16):
  require(isinstance(u,torch.Tensor) and u.ndim==3 and u.shape[0]>0 and u.shape[2]==self.hidden and u.dtype in [torch.float32,torch.float64,torch.bfloat16,torch.float16] and bool(torch.isfinite(u).all()),'State input')
  b,t,_=u.shape;valid=torch.ones(b,t,dtype=torch.bool,device=u.device) if valid is None else valid;reset=torch.zeros_like(valid) if reset is None else reset
  require(valid.dtype==reset.dtype==torch.bool and valid.shape==reset.shape==(b,t) and valid.device==reset.device==u.device and not bool((reset&~valid).any()),'Valid/reset metadata');require(algorithm in ['recurrent','chunked'],'State algorithm');require(integer(chunk_size,1,1024),'Chunk size')
  projected=self.input(u);z,raw,delta=projected.split([self.inner,self.channels,self.heads],-1);activation_dtype=projected.dtype;work=torch.float64 if u.dtype==torch.float64 else torch.float32
  if state is None:state=self.initial(b,u.device,activation_dtype)
  require(isinstance(state,dict) and set(state)=={'conv','ssm'},'State fields')
  for name,shape,dtype in [('conv',(b,self.channels,self.conv_width),activation_dtype),('ssm',(b,self.heads,self.head_dim,self.state_dim),work)]:
   v=state[name];require(isinstance(v,torch.Tensor) and tuple(v.shape)==shape and v.dtype==dtype and v.device==u.device and bool(torch.isfinite(v).all()),'State tensor '+name)
  # All validation above completes before computing any new cache values.
  conv=state['conv'].clone();convolved=[]
  for i in range(t):
   old=torch.where(reset[:,i,None,None],torch.zeros_like(conv),conv)
   shifted=torch.cat([old[:,:,1:],raw[:,i,:,None]],-1)
   conv=torch.where(valid[:,i,None,None],shifted,conv)
   value=F.silu((conv*self.conv_weight.to(activation_dtype)).sum(-1)+self.conv_bias.to(activation_dtype));convolved.append(value*valid[:,i,None])
  values=torch.stack(convolved,1) if convolved else raw[:,:0]
  x,B,C=values.split([self.inner,self.groups*self.state_dim,self.groups*self.state_dim],-1)
  x=x.reshape(b,t,self.heads,self.head_dim).to(work);B=B.reshape(b,t,self.groups,self.state_dim).repeat_interleave(self.heads//self.groups,2).to(work);C=C.reshape(b,t,self.groups,self.state_dim).repeat_interleave(self.heads//self.groups,2).to(work)
  delta=F.softplus(delta.to(work)+self.dt_bias.to(work))
  if self.dt_limit is not None:delta=delta.clamp(*self.dt_limit)
  decay=torch.exp(-delta*self.A_log.to(work).exp());args=(x*delta[...,None],decay,B,C,state['ssm'],valid,reset)
  y,last=state_core.recurrent(*args) if algorithm=='recurrent' else state_core.chunked(*args,chunk_size)
  y=(y+x*self.D.to(work)[None,None,:,None]).reshape(b,t,self.inner)*F.silu(z.to(work))
  y=y*torch.rsqrt(y.square().mean(-1,keepdim=True)+self.eps)*self.norm_weight.to(work)
  out=self.output(y.to(activation_dtype))*valid[...,None]
  return out,{'conv':conv,'ssm':last}
 def parameter_count(self):
  return self.hidden*(2*self.inner+2*self.groups*self.state_dim+self.heads)+self.channels*(self.conv_width+1)+self.inner*self.hidden+3*self.heads+self.inner
 def optimizer_groups(self,weight_decay):
  # Time scale and decay parameters retain their specialized initialization.
  no_decay={'A_log','dt_bias','D','norm_weight','conv_bias'}
  return [{'params':[p for n,p in self.named_parameters() if n not in no_decay],'weight_decay':weight_decay},{'params':[p for n,p in self.named_parameters() if n in no_decay],'weight_decay':0.}]
