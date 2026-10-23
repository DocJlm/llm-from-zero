import argparse,copy,json,traceback
import torch
import torch.nn.functional as F
from common import new_dir,write_json,require
import state_core as core
from state_block import StateBlock
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);torch.set_num_threads(1);torch.manual_seed(147)
 r={'passed':False,'core_calls':0,'block_calls':0,'autograd_grad_calls':0,'optimizer_updates':0,'core_cases':[],'block_cases':[],'checks':[]}
 def cc(fn,*args,**kw):r['core_calls']+=1;return fn(*args,**kw)
 def bc(m,*args,**kw):r['block_calls']+=1;return m(*args,**kw)
 def grad(loss,inputs):r['autograd_grad_calls']+=1;return torch.autograd.grad(loss,inputs)
 def same(x,y,tol):torch.testing.assert_close(x,y,atol=tol,rtol=tol);return float((x-y).detach().abs().max()) if x.numel() else 0.
 try:
  for dtype in [torch.float64,torch.float32]:
   tol=2e-10 if dtype==torch.float64 else 3e-5
   for length in [1,7,12]:
    for q in [1,2,5]:
     for masked in [False,True]:
      x=torch.randn(2,length,2,3,dtype=dtype)*.2;a=torch.rand(2,length,2,dtype=dtype)*.9;b=torch.randn(2,length,2,2,dtype=dtype);c=torch.randn_like(b);initial=torch.randn(2,2,3,2,dtype=dtype)*.1
      valid=torch.ones(2,length,dtype=torch.bool);reset=torch.zeros_like(valid)
      if masked:
       valid[0,::3]=False;reset[1,::4]=True
       if length>2:a[:,2]=0
      v1=[v.clone().requires_grad_() for v in [x,a,b,c,initial]];v2=[v.clone().requires_grad_() for v in [x,a,b,c,initial]]
      y,s=cc(core.recurrent,*v1,valid,reset);yy,ss=cc(core.chunked,*v2,valid,reset,q);err=max(same(y,yy,tol),same(s,ss,tol));g=grad(y.square().sum()+s.square().sum(),v1);gg=grad(yy.square().sum()+ss.square().sum(),v2);gerr=max(same(a,b,tol) for a,b in zip(g,gg))
      r['core_cases'].append({'dtype':str(dtype),'length':length,'chunk':q,'masked_reset_zero_decay':masked,'output_state_error':err,'all_input_gradient_error':gerr})
  # Empty/all-padding are identities, including nonzero initial state.
  for length in [0,5]:
   x=torch.zeros(1,length,1,2,dtype=torch.float64);a=torch.ones(1,length,1,dtype=torch.float64);b=torch.ones(1,length,1,3,dtype=torch.float64);s=torch.arange(6,dtype=torch.float64).reshape(1,1,2,3);mask=torch.zeros(1,length,dtype=torch.bool)
   y,ss=cc(core.chunked,x,a,b,b,s,mask,mask,2);require(y.eq(0).all() and torch.equal(s,ss) and s.data_ptr()!=ss.data_ptr(),'Empty/padding identity')
  r['checks'].append({'name':'empty_and_all_padding_nonzero_state_identity','cases':2})
  for groups,width,limited in [(1,4,False),(2,1,False),(2,4,True)]:
   m=StateBlock(hidden=8,heads=2,head_dim=4,state_dim=3,groups=groups,conv_width=width,dt_limit=(.01,.03) if limited else None).double()
   require(sum(p.numel() for p in m.parameters())==m.parameter_count(),'Block parameter count');u=torch.randn(2,7,8,dtype=torch.float64,requires_grad=True)*.2;mask=torch.tensor([[0,1,1,0,1,1,1],[1,1,1,1,1,0,1]],dtype=torch.bool);reset=torch.zeros_like(mask);reset[0,4]=True;reset[1,2]=True
   y,s=bc(m,u,mask,reset);yy,ss=bc(m,u,mask,reset,algorithm='chunked',chunk_size=3);tol=2e-9;err=max(same(y,yy,tol),same(s['conv'],ss['conv'],tol),same(s['ssm'],ss['ssm'],tol));params=[u]+list(m.parameters());g=grad(y.square().sum()+s['ssm'].square().sum()+s['conv'].square().sum(),params);gg=grad(yy.square().sum()+ss['ssm'].square().sum()+ss['conv'].square().sum(),params);gerr=max(same(a,b,tol) for a,b in zip(g,gg))
   with torch.no_grad():
    full,sfull=bc(m,u,mask,reset);parts=[];state=None
    for start,end in [(0,2),(2,3),(3,7)]:z,state=bc(m,u[:,start:end],mask[:,start:end],reset[:,start:end],state=state,algorithm='chunked',chunk_size=2);parts.append(z)
    continuation=max(same(full,torch.cat(parts,1),tol),same(sfull['conv'],state['conv'],tol),same(sfull['ssm'],state['ssm'],tol))
    # Independently start after the packed sample boundary: no old-history effect.
    for member,start in [(0,4),(1,2)]:
     z,_=bc(m,u[member:member+1,start:],mask[member:member+1,start:]);same(z,full[member:member+1,start:],tol)
    snapshot={k:v.clone() for k,v in state.items()};saved={k:v.clone() for k,v in snapshot.items()};a1,sa=bc(m,u[:,:1],state=snapshot);b1,sb=bc(m,-u[:,:1],state=snapshot)
    require(all(torch.equal(snapshot[k],saved[k]) for k in saved) and all(sa[k].data_ptr()!=sb[k].data_ptr() for k in sa),'Immutable independent forks')
    invalid=dict(snapshot,ssm=snapshot['ssm'].to(torch.float32))
    try:bc(m,u[:,:1],state=invalid)
    except ValueError:pass
    else:raise AssertionError('Wrong state dtype accepted')
    require(all(torch.equal(snapshot[k],saved[k]) for k in saved),'Rejected call mutated cache')
   r['block_cases'].append({'groups':groups,'conv_width':width,'dt_limit':m.dt_limit,'parameters':m.parameter_count(),'output_state_error':err,'all_parameter_input_gradient_error':gerr,'split_continuation_error':continuation})
  # CPU mixed precision uses BF16 convolution history and FP32 SSM separately.
  m=StateBlock(hidden=8,heads=2,head_dim=4,state_dim=3);u=torch.randn(1,4,8)
  with torch.no_grad(),torch.autocast('cpu',dtype=torch.bfloat16):
   y,state=bc(m,u);z,after=bc(m,u[:,:1],state=state)
  require(state['conv'].dtype==torch.bfloat16 and state['ssm'].dtype==torch.float32 and torch.isfinite(y).all() and torch.isfinite(z).all(),'Independent cache dtype policy')
  require(sum(p.numel() for p in m.parameters())==m.parameter_count(),'Count');groups=m.optimizer_groups(.01);require(len({id(p) for group in groups for p in group['params']})==len(list(m.parameters())),'Optimizer group coverage')
  r['checks'].append({'name':'CPU_autocast_cache_dtype','conv':str(state['conv'].dtype),'ssm':str(state['ssm'].dtype),'scope':'arithmetic only, not hardware speed'})
  r['passed']=True;write_json(out/'results.json',r);print({k:v for k,v in r.items() if k not in ['core_cases','block_cases']})
 except Exception:r['error']=traceback.format_exc();write_json(out/'results.json',r);raise
if __name__=='__main__':main()
