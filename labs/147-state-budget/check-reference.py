import argparse,copy,random
import torch
import torch.nn.functional as F
from common import require,new_dir,write_json
from reference import scalar_scan,objective
import state_core
from state_block import StateBlock
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);args=p.parse_args();out=new_dir(args.out);torch.set_num_threads(1);torch.manual_seed(147);rng=random.Random(147);rows=[];fd_calls=0;grad_calls=0;block_calls=0
 for masked in [False,True]:
  x=[[rng.uniform(-.3,.3) for _ in range(2)] for _ in range(5)];a=[.7,.4,0.,.5,.6];b=[[rng.uniform(-.4,.4) for _ in range(2)] for _ in range(5)];c=[[rng.uniform(-.4,.4) for _ in range(2)] for _ in range(5)];initial=[[.2,-.1],[.3,.1]];valid=[True,not masked,True,True,True];reset=[False,False,False,masked,False];inputs=[x,a,b,c,initial]
  tensors=[torch.tensor(x,dtype=torch.float64).reshape(1,5,1,2).requires_grad_(),torch.tensor(a,dtype=torch.float64).reshape(1,5,1).requires_grad_(),torch.tensor(b,dtype=torch.float64).reshape(1,5,1,2).requires_grad_(),torch.tensor(c,dtype=torch.float64).reshape(1,5,1,2).requires_grad_(),torch.tensor(initial,dtype=torch.float64).reshape(1,1,2,2).requires_grad_()]
  y,s=state_core.chunked(*tensors,torch.tensor([valid]),torch.tensor([reset]),3);ref,rs=scalar_scan(*inputs,valid,reset);torch.testing.assert_close(y.reshape(5,2),torch.tensor(ref,dtype=torch.float64),atol=1e-12,rtol=1e-12);torch.testing.assert_close(s.reshape(2,2),torch.tensor(rs,dtype=torch.float64),atol=1e-12,rtol=1e-12)
  g=torch.autograd.grad(y.square().sum()+s.square().sum(),tensors);grad_calls+=1;errors=[]
  for j,values in enumerate(inputs):
   for i in range(len(values)):
    for k in range(1 if j==1 else len(values[i])):
     plus=copy.deepcopy(inputs);minus=copy.deepcopy(inputs);eps=1e-6
     if j==1:plus[j][i]+=eps;minus[j][i]-=eps;expected=float(g[j].reshape(-1)[i])
     else:plus[j][i][k]+=eps;minus[j][i][k]-=eps;expected=float(g[j].reshape(len(values),-1)[i,k])
     derivative=(objective(*plus,valid,reset)-objective(*minus,valid,reset))/(2*eps);fd_calls+=2;errors.append(abs(derivative-expected))
  require(max(errors)<1e-8,'All-coordinate finite difference');rows.append({'masked_reset':masked,'coordinates':len(errors),'max_gradient_error':max(errors)})
 # Distinct whole-convolution reference: module's rolling buffer is not reused.
 for width in [1,4]:
  m=StateBlock(hidden=8,heads=2,head_dim=4,state_dim=3,groups=2,conv_width=width).double();u=torch.randn(1,6,8,dtype=torch.float64,requires_grad=True)*.2;y,s=m(u);block_calls+=1
  z,raw,dt=F.linear(u,m.input.weight).split([m.inner,m.channels,m.heads],-1);conv=F.silu(F.conv1d(F.pad(raw.transpose(1,2),(width-1,0)),m.conv_weight[:,None],m.conv_bias,groups=m.channels)).transpose(1,2);x,b,c=conv.split([m.inner,m.groups*m.state_dim,m.groups*m.state_dim],-1);x=x.reshape(1,6,2,4);b=b.reshape(1,6,2,3);c=c.reshape_as(b);delta=F.softplus(dt+m.dt_bias);state=u.new_zeros(1,2,4,3);yy=[]
  for t in range(6):
   state=state*torch.exp(-delta[:,t]*m.A_log.exp())[...,None,None]+delta[:,t,:,None,None]*x[:,t,...,None]*b[:,t,:,None,:];yy.append((state*c[:,t,:,None,:]).sum(-1)+m.D[None,:,None]*x[:,t])
  yy=torch.stack(yy,1).reshape(1,6,8)*F.silu(z);yy=yy/(yy.square().mean(-1,keepdim=True)+m.eps).sqrt()*m.norm_weight;yy=F.linear(yy,m.output.weight);torch.testing.assert_close(y,yy,atol=1e-10,rtol=1e-10);torch.testing.assert_close(s['ssm'],state,atol=1e-10,rtol=1e-10)
  expected_conv=F.pad(raw.transpose(1,2),(width-6,0));torch.testing.assert_close(s['conv'],expected_conv,atol=1e-12,rtol=1e-12)
  parameters=[u]+list(m.parameters());g1=torch.autograd.grad(y.square().sum()+s['ssm'].square().sum()+s['conv'].square().sum(),parameters);g2=torch.autograd.grad(yy.square().sum()+state.square().sum()+expected_conv.square().sum(),parameters);grad_calls+=2;error=0.
  for a,b in zip(g1,g2):torch.testing.assert_close(a,b,atol=1e-9,rtol=1e-9);error=max(error,float((a-b).detach().abs().max()))
  rows.append({'independent_conv_width':width,'all_parameter_input_gradient_error':error})
 # Same final summary can hide different earlier history; an exact counterexample,
 # not an empirical assertion about a trained model's retrieval ability.
 h1,s1=scalar_scan([[1.],[2.]],[1.,1.],[[1.],[1.]],[[1.],[1.]],[[0.]],[True,True],[False,False]);h2,s2=scalar_scan([[0.],[3.]],[1.,1.],[[1.],[1.]],[[1.],[1.]],[[0.]],[True,True],[False,False]);require(s1==s2==[[3.]] and h1[0]!=h2[0],'Same state different history')
 result={'passed':True,'cases':rows,'finite_difference_objective_calls':fd_calls,'autograd_grad_calls':grad_calls,'direct_state_block_calls':block_calls,'torch_core_calls':2,'optimizer_updates':0,'zero_decay_finite_difference_uses_polynomial_extension':True,'same_state_different_history':{'first_history':h1,'second_history':h2,'common_final':s1}};write_json(out/'results.json',result);print(result)
if __name__=='__main__':main()
