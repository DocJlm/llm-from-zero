"""Original finite direct-product SSD; zero decay, padding and ragged chunks.

X is already scaled by delta. a is discrete decay, never a log. Input states
are immutable; returned memory tensors retain the PyTorch computation graph.
"""
import torch
from common import require,integer
def validate(X,a,B,C,initial,valid,reset):
 require(isinstance(X,torch.Tensor) and X.ndim==4,'X shape');b,t,h,p=X.shape
 require(b>0 and h>0 and p>0 and B.ndim==C.ndim==4 and B.shape==C.shape and B.shape[:3]==(b,t,h) and B.shape[-1]>0,'BC shape')
 require(a.shape==(b,t,h) and initial.shape==(b,h,p,B.shape[-1]),'Decay/state shape')
 require(X.dtype in [torch.float32,torch.float64] and all(z.dtype==X.dtype and z.device==X.device and bool(torch.isfinite(z).all()) for z in [X,a,B,C,initial]),'Finite aligned tensors')
 require(bool(((a>=0)&(a<=1)).all()),'Decay range')
 require(valid.dtype==reset.dtype==torch.bool and valid.shape==reset.shape==(b,t) and valid.device==reset.device==X.device,'Mask/reset shape')
 require(not bool((reset&~valid).any()),'Reset cannot occur at padding')
 return b,t,h,p
def effective(X,a,valid,reset):
 return X*valid[...,None,None],torch.where(valid[...,None],torch.where(reset[...,None],torch.zeros_like(a),a),torch.ones_like(a))
def recurrent(X,a,B,C,initial,valid,reset):
 b,t,h,p=validate(X,a,B,C,initial,valid,reset);x,decay=effective(X,a,valid,reset);state=initial.clone();out=[]
 for i in range(t):
  state=decay[:,i,:,None,None]*state+x[:,i,...,None]*B[:,i,:,None,:]
  out.append((state*C[:,i,:,None,:]).sum(-1)*valid[:,i,None,None])
 return (torch.stack(out,1) if out else X[:,:0].clone()),state
def segment_products(a):
 # L[i,j] = product a[j+1:i+1]. Empty product is one. No division/log.
 b,t,h=a.shape;rows=[]
 for i in range(t):
  products=[]
  for j in range(t):
   if j>i:prod=a.new_zeros(b,h)
   elif j==i:prod=a.new_ones(b,h)
   else:prod=a[:,j+1:i+1].prod(1)
   products.append(prod)
  rows.append(torch.stack(products,1))
 return torch.stack(rows,1).permute(0,3,1,2)
def chunked(X,a,B,C,initial,valid,reset,chunk_size):
 b,t,h,p=validate(X,a,B,C,initial,valid,reset);require(integer(chunk_size,1,1024),'Chunk size');x,decay=effective(X,a,valid,reset);state=initial.clone();out=[]
 for start in range(0,t,chunk_size):
  end=min(start+chunk_size,t);xx=x[:,start:end];aa=decay[:,start:end];bb=B[:,start:end];cc=C[:,start:end];products=segment_products(aa)
  scores=torch.einsum('bihn,bjhn->bhij',cc,bb)*products
  local=torch.einsum('bhij,bjhp->bihp',scores,xx)
  incoming=torch.einsum('bihn,bhpn->bihp',cc,state)*aa.cumprod(1)[...,None]
  out.append((local+incoming)*valid[:,start:end,None,None])
  # Independent chunk contribution, then true sequential boundary passing.
  write=torch.einsum('bjhn,bhj,bjhp->bhpn',bb,products[:,:,-1,:],xx)
  state=state*aa.prod(1)[...,None,None]+write
 return (torch.cat(out,1) if out else X[:,:0].clone()),state
