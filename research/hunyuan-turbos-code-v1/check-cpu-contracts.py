"""Bounded source probes, not a native mamba installation or TurboS reproduction.

AST extraction retains function/method bodies from pinned Apache-2.0 upstream
files in ignored .references; no upstream source is redistributed here.
The Mamba2 class receives an inert Hub mixin, a PyTorch RMS adapter and a
sequential CPU scan substitute. Triton, CUDA, TP and fused paths are not run.
"""
from pathlib import Path
import ast,math,json,hashlib,sys,traceback,copy
from dataclasses import dataclass,field
from typing import Optional
from types import SimpleNamespace
import torch
from torch import nn,Tensor
import torch.nn.functional as F
def rearrange(x,pattern,**a):
 # Bounded shape adapter; all numeric operations remain torch. Unknown
 # patterns fail. This is not a replacement installation of einops.
 if pattern=='b (c l) ... -> b c l ...':return x.reshape(x.shape[0],x.shape[1]//a['l'],a['l'],*x.shape[2:])
 if pattern=='b c l h -> b h c l':return x.permute(0,3,1,2)
 if pattern=='b c l h p -> b (c l) h p':return x.flatten(1,2)
 if pattern=='b l d -> b d l':return x.transpose(1,2)
 if pattern=='d 1 w -> d w':
  assert x.shape[1]==1;return x.squeeze(1)
 if pattern=='(h p) -> h p':return x.reshape(-1,a['p'])
 if pattern=='b l (h p) -> b l h p':return x.reshape(*x.shape[:2],-1,a['p'])
 if pattern=='b l (g n) -> b l g n':return x.reshape(*x.shape[:2],a['g'],-1)
 if pattern=='b l h p -> b l (h p)':return x.flatten(-2)
 if pattern=='b l d -> (b l) d':return x.flatten(0,1)
 if pattern=='(b l) d -> b l d':return x.reshape(-1,a['l'],x.shape[-1])
 if pattern=='b (h p) -> b h p':return x.reshape(x.shape[0],-1,a['p'])
 if pattern=='b h -> b h 1 1':return x[...,None,None]
 if pattern=='h -> h 1':return x[:,None]
 if pattern=='b h p -> b (h p)':return x.flatten(1,2)
 if pattern=='... (g d) -> ... g d':return x.reshape(*x.shape[:-1],-1,a['d'])
 if pattern=='... g d -> ... (g d)':return x.flatten(-2)
 if pattern=='b h d -> b h d 1':return x[...,None]
 if pattern=='b h n -> b h 1 n':return x[:,:,None,:]
 raise NotImplementedError('Unsupported rearrange pattern in bounded probe: '+pattern)

def repeat(x,pattern,**axes):
 # Only two repeat patterns are executed by this probe.
 if pattern=='... d -> ... d e':return x.unsqueeze(-1).expand(*x.shape,axes['e'])
 if pattern=='b g n -> b (g h) n':return x.repeat_interleave(axes['h'],dim=1)
 raise NotImplementedError('Unsupported repeat pattern in bounded probe: '+pattern)

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
C=R/'.references/hunyuan-turbos-code-v1'
OLD=R/'.references/selective-state/repos/mamba/8ffd905c91d207f5c0cc84fc2a2fb748655094f0'
OUT=D/'cpu-contracts-v3.json';assert not OUT.exists()
torch.set_num_threads(1);torch.manual_seed(147)
report={'passed':False,'environment':{'python':sys.version,'torch':torch.__version__,'threads':1,'cuda_used':False},'source_commit':json.loads((D/'acquisition.json').read_bytes())['commit'],'extractions':[],'counts':{},'checks':[],'optimizer_updates':0,'backward_calls':0,'autograd_grad_calls':0}
def call(kind,fn,*args,**kw):
 c=report['counts'].setdefault(kind,{'attempts':0,'completed':0});c['attempts']+=1
 value=fn(*args,**kw);c['completed']+=1;return value
def extract(path,names,ns):
 data=path.read_bytes();tree=ast.parse(data.decode('utf8'));selected=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
 assert {n.name for n in selected}==set(names)
 report['extractions'].append({'path':path.relative_to(R).as_posix(),'sha256':hashlib.sha256(data).hexdigest(),'definitions':[{'name':n.name,'start':n.lineno,'end':n.end_lineno} for n in selected],'body_modified':False})
 exec(compile(ast.Module(body=selected,type_ignores=[]),str(path),'exec'),ns)
 return ns
def close(a,b,atol=3e-5,rtol=3e-5):
 torch.testing.assert_close(a,b,atol=atol,rtol=rtol)
 return float((a-b).abs().max()) if a.numel() else 0.0
def rejection(name,fn):
 try:fn()
 except Exception as e:
  row={'name':name,'type':type(e).__name__,'message':str(e)};report['checks'].append(row);return row
 raise AssertionError('Expected rejection: '+name)
base={'torch':torch,'nn':nn,'F':F,'math':math,'rearrange':rearrange,'repeat':repeat}
minimal=extract(C/'mamba_ssm/modules/ssd_minimal.py',['segsum_unstable','segsum','ssd_minimal_discrete'],dict(base))
normns=extract(C/'mamba_ssm/ops/triton/layernorm_gated.py',['rms_norm_ref'],dict(base))
statens=extract(C/'mamba_ssm/ops/triton/selective_state_update.py',['selective_state_update_ref'],dict(base))
class Hub:pass
class NormAdapter(nn.Module):
 def __init__(self,size,eps,group_size,norm_before_gate,device=None,dtype=None):
  super().__init__();self.weight=nn.Parameter(torch.ones(size,device=device,dtype=dtype));self.eps=eps;self.group_size=group_size;self.norm_before_gate=norm_before_gate
 def forward(self,x,z):return normns['rms_norm_ref'](x,self.weight,None,z,self.eps,self.group_size,self.norm_before_gate)
def recurrence(X,log_a,B,C,state):
 outputs=[];B=B.repeat_interleave(X.shape[2]//B.shape[2],dim=2);C=C.repeat_interleave(X.shape[2]//C.shape[2],dim=2)
 for t in range(X.shape[1]):
  state=log_a[:,t].exp()[...,None,None]*state+X[:,t,...,None]*B[:,t,:,None,:]
  outputs.append((state*C[:,t,:,None,:]).sum(-1))
 return torch.stack(outputs,1),state
def cpu_scan(x,dt,A,B,C,chunk_size,D=None,z=None,dt_bias=None,dt_softplus=False,dt_limit=(0.,float('inf')),seq_idx=None,cu_seqlens=None,return_final_states=False,return_varlen_states=False):
 assert seq_idx is None and cu_seqlens is None and not return_varlen_states
 assert x.shape[1]==dt.shape[1],('conv/dt length mismatch',x.shape,dt.shape)
 dt=dt+(dt_bias if dt_bias is not None else 0)
 if dt_softplus:dt=F.softplus(dt)
 dt=dt.clamp(*dt_limit)
 state=x.new_zeros(x.shape[0],x.shape[2],x.shape[3],B.shape[-1])
 y,state=call('cpu_scan_substitute',recurrence,x*dt[...,None],dt*A,B,C,state)
 if D is not None:y=y+x*(D[:,None] if D.ndim==1 else D)
 if z is not None:y=y*F.silu(z)
 return (y,state) if return_final_states else y
def unavailable(*a,**k):raise RuntimeError('GPU fused/TP path deliberately unavailable in CPU source probe')
def load_class(root):
 ns=dict(base,PyTorchModelHubMixin=Hub,RMSNormGated=NormAdapter,causal_conv1d_fn=None,causal_conv1d_update=None,causal_conv1d_varlen_states=None,selective_state_update=None,mamba_chunk_scan_combined=cpu_scan,mamba_split_conv1d_scan_combined=unavailable,ColumnParallelLinear=unavailable,RowParallelLinear=unavailable,all_reduce=unavailable,reduce_scatter=unavailable)
 return extract(root/'mamba_ssm/modules/mamba2.py',['Mamba2'],ns)['Mamba2']
Mamba2=load_class(C);OldMamba2=load_class(OLD)
inferns=extract(C/'mamba_ssm/utils/generation.py',['InferenceParams'],dict(base,dataclass=dataclass,field=field,Optional=Optional,Tensor=Tensor))
InferenceParams=inferns['InferenceParams']
def model(**kw):
 args=dict(d_model=8,d_state=3,d_conv=4,expand=2,headdim=4,rmsnorm=False,use_mem_eff_path=False,layer_idx=0,device='cpu',dtype=torch.float32);args.update(kw);return Mamba2(**args)
def steps(m,x,cache=None):
 conv,state=m.allocate_inference_cache(x.shape[0],x.shape[1]) if cache is None else cache
 out=[]
 for t in range(x.shape[1]):out.append(call('original_step',m.step,x[:,t:t+1],conv,state)[0])
 return torch.cat(out,1),(conv,state)
def independent_block(m,u):
 # Whole causal convolution + explicit per-head recurrence, separately from
 # original step's roll/update and separately from CPU scan adapter.
 batch,length,_=u.shape;proj=F.linear(u,m.in_proj.weight,m.in_proj.bias)
 mlp=m.d_inner-m.d_ssm
 z0,x0,z,xbc,raw_dt=proj.split([mlp,mlp,m.d_ssm,m.d_ssm+2*m.ngroups*m.d_state,m.nheads],-1)
 pre=xbc.transpose(1,2);xbc=F.silu(F.conv1d(F.pad(pre,(m.d_conv-1,0)),m.conv1d.weight,m.conv1d.bias,groups=pre.shape[1])).transpose(1,2)
 x,b,c=xbc.split([m.d_ssm,m.ngroups*m.d_state,m.ngroups*m.d_state],-1)
 x=x.reshape(batch,length,m.nheads,m.headdim);b=b.reshape(batch,length,m.ngroups,m.d_state);c=c.reshape_as(b)
 delta=F.softplus(raw_dt+m.dt_bias).clamp(*m.dt_limit);state=u.new_zeros(batch,m.nheads,m.headdim,m.d_state);ys=[]
 for t in range(length):
  heads=[];next_state=[]
  for h in range(m.nheads):
   g=h//(m.nheads//m.ngroups);s=state[:,h]*torch.exp(-delta[:,t,h]*m.A_log.float()[h].exp())[:,None,None]+delta[:,t,h,None,None]*x[:,t,h,:,None]*b[:,t,g,None,:]
   y=(s*c[:,t,g,None,:]).sum(-1)+x[:,t,h]*(m.D.reshape(m.nheads,-1)[h])
   heads.append(y);next_state.append(s)
  state=torch.stack(next_state,1);ys.append(torch.stack(heads,1))
 y=torch.stack(ys,1).reshape(batch,length,m.d_ssm)
 if m.rmsnorm:
  if not m.norm_before_gate:y=y*F.silu(z)
  shape=y.shape;v=y.float().reshape(batch,length,m.ngroups,-1);v=v*torch.rsqrt(v.square().mean(-1,keepdim=True)+m.norm.eps);y=v.reshape(shape)*m.norm.weight.float()
  if m.norm_before_gate:y=y*F.silu(z)
  y=y.to(u.dtype)
 else:y=y*F.silu(z)
 if mlp:y=torch.cat([F.silu(z0)*x0,y],-1)
 return F.linear(y,m.out_proj.weight,m.out_proj.bias),state,F.pad(pre,(m.d_conv-length,0))
def main():
 sentinel=torch.arange(24).reshape(2,3,4)
 assert torch.equal(rearrange(sentinel,'b l d -> b d l'),sentinel.transpose(1,2))
 assert torch.equal(repeat(sentinel,'b g n -> b (g h) n',h=2),torch.stack([sentinel[:,g] for g in [0,0,1,1,2,2]],1))
 assert torch.equal(repeat(sentinel,'... d -> ... d e',e=3),torch.stack([sentinel]*3,-1))
 report['shape_adapter']={'rearrange':'19 explicit torch shape patterns; unknown patterns refuse','repeat':'two explicit torch patterns','sentinel_checks':3,'external_einops_installed':False,'functorch_import':'v2 refused under Python3.13 before any model computation'}
 core=[]
 for dtype in [torch.float64,torch.float32]:
  for groups in [1,2,4]:
   for q in [1,2,3,6]:
    for initial in [False,True]:
     x=torch.randn(2,12,4,3,dtype=dtype)*.2;a=-torch.rand(2,12,4,dtype=dtype)*.3
     b=torch.randn(2,12,groups,2,dtype=dtype);c=torch.randn_like(b);s=torch.randn(2,4,3,2,dtype=dtype)*.1 if initial else torch.zeros(2,4,3,2,dtype=dtype)
     xs=[v.clone().requires_grad_() for v in [x,a,b,c,s]]
     ys=[v.clone().requires_grad_() for v in [x,a,b,c,s]]
     xx,aa,bb,cc,ss=xs;bb=bb.repeat_interleave(4//groups,2);cc=cc.repeat_interleave(4//groups,2)
     out,end=call('original_ssd_minimal',minimal['ssd_minimal_discrete'],xx,aa,bb,cc,q,ss[:,None])
     ref,last=call('independent_core_recurrence',recurrence,*ys)
     tol=2e-11 if dtype==torch.float64 else 3e-5
     err=max(close(out,ref,tol,tol),close(end,last,tol,tol))
     loss=out.square().mean()+end.square().mean();ref_loss=ref.square().mean()+last.square().mean()
     grad=torch.autograd.grad(loss,xs);report['autograd_grad_calls']+=1
     ref_grad=torch.autograd.grad(ref_loss,ys);report['autograd_grad_calls']+=1
     gerr=max(close(g,r,tol,tol) for g,r in zip(grad,ref_grad))
     core.append({'dtype':str(dtype),'groups':groups,'block_len':q,'nonzero_initial':initial,'max_output_state_error':err,'max_all_five_input_grad_error':gerr})
 report['core_equivalence']=core
 x=torch.randn(1,6,4,3);a=-torch.rand(1,6,4);b=torch.randn(1,6,2,2);c=torch.randn_like(b)
 rejection('minimal intermediate group count requires explicit expansion',lambda:call('original_ssd_minimal',minimal['ssd_minimal_discrete'],x,a,b,c,3))
 rejection('minimal rejects ragged length',lambda:call('original_ssd_minimal',minimal['ssd_minimal_discrete'],x[:,:5],a[:,:5],b[:,:5,:1],c[:,:5,:1],3))
 rejection('minimal initial state needs chunk axis',lambda:call('original_ssd_minimal',minimal['ssd_minimal_discrete'],x,a,b[:,:,:1],c[:,:,:1],3,torch.zeros(1,4,3,2)))
 # Finite log-decay is required by this cumsum/subtraction algorithm; zero
 # reset represented by -inf can create inf-inf in state summaries.
 a[:,2]=-torch.inf
 reset_y,reset_s=call('original_ssd_minimal',minimal['ssd_minimal_discrete'],x,a,b[:,:,:1],c[:,:,:1],3)
 ref,ss=call('independent_core_recurrence',recurrence,x,a,b[:,:,:1],c[:,:,:1],torch.zeros(1,4,3,2))
 assert not torch.isfinite(reset_y).all() and torch.isfinite(ref).all() and torch.isfinite(ss).all()
 report['checks'].append({'name':'exact reset via -inf log is unsafe in minimal prefix subtraction','nonfinite_output_elements':int((~torch.isfinite(reset_y)).sum()),'nonfinite_final_elements':int((~torch.isfinite(reset_s)).sum())})
 # Native class uses same source, but forward scan/norm are explicitly replaced.
 blocks=[]
 for kw in [{},{'rmsnorm':True},{'rmsnorm':True,'norm_before_gate':True},{'d_ssm':8},{'ngroups':2,'rmsnorm':True},{'D_has_hdim':True}]:
  m=model(**kw);u=(torch.randn(2,7,8)*.4).requires_grad_()
  y=call('adapted_original_forward',m,u);yy,state,conv=call('independent_block',independent_block,m,u)
  err=close(y,yy);params=list(m.parameters());g=torch.autograd.grad(y.square().mean(),[u]+params);report['autograd_grad_calls']+=1
  gg=torch.autograd.grad(yy.square().mean(),[u]+params);report['autograd_grad_calls']+=1
  gerr=max(close(a,b) for a,b in zip(g,gg));row={'config':kw,'parameters':sum(p.numel() for p in params),'forward_error':err,'all_parameter_and_input_gradient_error':gerr}
  if m.ngroups==1 and not m.D_has_hdim:
   with torch.no_grad():stepped,(cv,st)=steps(m,u)
   row['step_error']=close(y,stepped);row['state_error']=close(state,st);row['conv_error']=close(conv,cv)
  blocks.append(row)
 report['block_equivalence']=blocks
 with torch.no_grad():
  m=model(rmsnorm=True);u=torch.randn(2,9,8)*.3
  full,cache=steps(m,u)
  for split in [1,2,4,8]:
   ip=InferenceParams(9,2)
   prefix=call('adapted_original_forward',m,u[:,:split],inference_params=ip)
   saved=tuple(t.clone() for t in ip.key_value_memory_dict[0]);ip.seqlen_offset=split
   tail=[]
   for t in range(split,9):tail.append(call('adapted_original_forward',m,u[:,t:t+1],inference_params=ip))
   err=close(full,torch.cat([prefix]+tail,1));final=ip.key_value_memory_dict[0]
   assert all(a.data_ptr()!=b.data_ptr() for a,b in zip(saved,final))
   report['checks'].append({'name':'prefill then token decode','split':split,'max_output_error':err,'max_final_cache_error':max(close(a,b) for a,b in zip(cache,final))})
  _,snap=steps(m,u[:,:4]);frozen=[t.clone() for t in snap]
  a_cache=tuple(t.clone() for t in snap);b_cache=tuple(t.clone() for t in snap)
  branch_a,a_end=steps(m,u[:,4:6],a_cache);branch_b,b_end=steps(m,-u[:,4:6],b_cache)
  independent_b,_=steps(m,torch.cat([u[:,:4],-u[:,4:6]],1))
  close(branch_b,independent_b[:,4:]);assert all(torch.equal(t,s) for t,s in zip(snap,frozen))
  assert all(a.data_ptr()!=b.data_ptr() for a,b in zip(a_end,b_end))
  report['checks'].append({'name':'fork by explicit cloned two-part cache','passed':True,'branches_distinct':not torch.equal(branch_a,branch_b)})
  for opts,label in [({'ngroups':2},'grouped fallback'),({'D_has_hdim':True},'per-channel D fallback')]:
   mm=model(**opts);cv,st=mm.allocate_inference_cache(2,1);oldcv=cv.clone()
   rejection(label,lambda:call('original_step',mm.step,u[:,:1],cv,st))
   report['checks'][-1]['conv_already_mutated']=not torch.equal(oldcv,cv)
  mm=model(dt_limit=(.05,.05));mm.dt_bias.fill_(2)
  clipped=call('adapted_original_forward',mm,u);unclipped,_=steps(mm,u)
  gap=float((clipped-unclipped).abs().max());assert gap>1e-5
  report['checks'].append({'name':'step does not apply dt_limit','max_gap_to_clipped_forward_substitute':gap})
  mm=model(d_conv=1)
  rejection('full class conv width1 produces empty fallback slice',lambda:call('adapted_original_forward',mm,u))
  one,_=steps(mm,u);one_ref,_,_=call('independent_block',independent_block,mm,u);close(one,one_ref)
  mm=OldMamba2(d_model=8,d_state=3,headdim=4,use_mem_eff_path=False,rmsnorm=False)
  rejection('historical dconv typo before CPU scan',lambda:call('adapted_historical_forward',mm,u))
  mm=model(dtype=torch.bfloat16)
  default=mm.allocate_inference_cache(2,9);explicit=mm.allocate_inference_cache(2,9,dtype=torch.float32)
  assert all(t.dtype==torch.bfloat16 for t in default) and all(t.dtype==torch.float32 for t in explicit)
  ip=InferenceParams(9,2);cv,st=mm._get_states_from_cache(ip,2);cv.fill_(1);st.fill_(2);ip.seqlen_offset=4;ip.reset(9,1)
  retained=mm._get_states_from_cache(ip,1);assert retained[0] is cv and retained[1] is st and st.shape[0]==2
  assert cv.eq(1).all() and st.eq(2).all()
  report['checks'].append({'name':'cache dtype and reset metadata','default':[str(t.dtype) for t in default],'explicit':[str(t.dtype) for t in explicit],'reset_offset':ip.seqlen_offset,'retained_batch':st.shape[0],'requested_batch':1,'reset_leaves_tensors':True,'note':'Normal full prefill overwrites both tensors; direct manual cache reuse requires caller validation.'})
  # Direct upstream reference update covers grouped tensors independently of
  # Mamba2.step fallback, which rejected groups above.
  for group in [1,2,4]:
   x=torch.randn(2,4,3);dt=F.softplus(torch.randn_like(x));A=-torch.rand(4,3,2);b=torch.randn(2,group,2);c=torch.randn_like(b);state=torch.randn(2,4,3,2);start=state.clone()
   y=call('original_selective_state_update_ref',statens['selective_state_update_ref'],state,x,dt,A,b,c)
   bb=b.repeat_interleave(4//group,1);cc=c.repeat_interleave(4//group,1);expected=start*torch.exp(dt[...,None]*A)+dt[...,None]*bb[:,:,None,:]*x[...,None]
   close(state,expected);close(y,(expected*cc[:,:,None,:]).sum(-1))
   report['checks'].append({'name':'direct grouped state update reference','groups':group,'passed':True})
 report['passed']=True
try:main()
except Exception:
 report['failure']=traceback.format_exc();raise
finally:
 OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({k:report[k] for k in ['passed','counts','autograd_grad_calls','backward_calls','optimizer_updates']},indent=2),flush=True)
