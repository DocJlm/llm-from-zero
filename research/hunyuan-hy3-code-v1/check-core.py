"""Bounded CPU execution of pinned Apache-2.0 upstream function bodies.

Upstream is Tencent/HuggingFace HYV3, Transformers v5.6.0, and vLLM.
Sources and licenses stay in the ignored snapshot; hashes/ranges are recorded.
Decorators that dispatch optional kernels and framework type annotations are
removed; arithmetic/function bodies are unchanged. This is NOT native package
loading or a checkpoint run. Original reference/executor/cache code below.
"""
from __future__ import annotations
from pathlib import Path
import ast,copy,json,hashlib,types,contextlib
import torch
from torch import nn
import torch.nn.functional as F
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-code-v1'
torch.set_num_threads(2);torch.manual_seed(148)
checks=[];sources=[];autograd_calls=0;stack_calls=0
def same(name,a,b,atol=3e-6,rtol=3e-5):
 torch.testing.assert_close(a,b,atol=atol,rtol=rtol)
 checks.append({'name':name,'max_abs':float((a-b).detach().abs().max()) if a.numel() else 0.0})
def record(name,condition):
 assert condition,name
 checks.append({'name':name,'passed':True})
class Clean(ast.NodeTransformer):
 def visit_ClassDef(self,node):
  node.decorator_list=[];return self.generic_visit(node)
 def visit_FunctionDef(self,node):
  node.returns=None
  node.decorator_list=[d for d in node.decorator_list if isinstance(d,ast.Name) and d.id=='staticmethod' or isinstance(d,ast.Call) and isinstance(d.func,ast.Attribute) and isinstance(d.func.value,ast.Name) and d.func.value.id=='torch' and d.func.attr=='no_grad']
  for a in [*node.args.posonlyargs,*node.args.args,*node.args.kwonlyargs,node.args.vararg,node.args.kwarg]:
   if a:a.annotation=None
  return self.generic_visit(node)
 def visit_AnnAssign(self,node):
  if node.value is None:return None
  return ast.copy_location(ast.Assign(targets=[node.target],value=node.value),node)
def extract(file,names,env):
 text=file.read_text(encoding='utf8');tree=ast.parse(text);nodes=[]
 for node in tree.body:
  if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in names:
   sources.append({'path':file.relative_to(R).as_posix(),'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'symbol':node.name,'lines':[node.lineno,node.end_lineno]})
   nodes.append(Clean().visit(copy.deepcopy(node)))
 assert {n.name for n in nodes}==set(names)
 tree=ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[]));exec(compile(tree,str(file),'exec'),env)
 return env
class EagerOnly:
 def get_interface(self,name,fn):
  assert name=='eager';return fn
env={'torch':torch,'nn':nn,'F':F,'ACT2FN':{'silu':F.silu},'GradientCheckpointingLayer':nn.Module,'ALL_ATTENTION_FUNCTIONS':EagerOnly(),'maybe_autocast':torch.autocast,'ROPE_INIT_FUNCTIONS':{}}
symbols=['HYV3RMSNorm','HYV3RotaryEmbedding','HYV3MLP','rotate_half','apply_rotary_pos_emb','repeat_kv','eager_attention_forward','HYV3Attention','HYV3TopKRouter','HYV3Experts','HYV3MoE','HYV3DecoderLayer']
extract(C/'transformers/src/transformers/models/hy_v3/modeling_hy_v3.py',symbols,env)
def config(h=32,head=12):
 return types.SimpleNamespace(hidden_size=h,intermediate_size=h*3,num_attention_heads=4,num_key_value_heads=2,head_dim=head,attention_bias=False,mlp_bias=False,attention_dropout=0.,rms_norm_eps=1e-5,hidden_act='silu',num_experts=8,num_local_experts=8,num_experts_per_tok=2,num_shared_experts=1,moe_intermediate_size=h//2,router_scaling_factor=2.826,enable_moe_fp32_combine=False,mlp_layer_types=['dense','sparse','sparse'],max_position_embeddings=64,rope_parameters={'rope_type':'default','rope_theta':11158840.},_attn_implementation='eager')
def initialize(module):
 with torch.no_grad():
  for n,p in module.named_parameters():
   if p.ndim==1:p.fill_(1)
   else:p.normal_(0,.08)
 return module
def norm(x,w,eps):
 y=x.float();return (y/(y.square().mean(-1,keepdim=True)+eps).sqrt()).to(x.dtype)*w
def rotate(x,c,s):
 half=x.shape[-1]//2;left,right=x[...,:half],x[...,half:]
 return torch.cat([left*c[...,:half]-right*s[...,:half],right*c[...,half:]+left*s[...,half:]],dim=-1)
def ref_attention(m,x,pos,mask):
 cfg=m.config;b,t,h=x.shape;d=cfg.head_dim
 q=norm(F.linear(x,m.q_proj.weight).reshape(b,t,4,d),m.q_norm.weight,cfg.rms_norm_eps).transpose(1,2)
 k=norm(F.linear(x,m.k_proj.weight).reshape(b,t,2,d),m.k_norm.weight,cfg.rms_norm_eps).transpose(1,2)
 v=F.linear(x,m.v_proj.weight).reshape(b,t,2,d).transpose(1,2)
 angles=pos.float()[...,None]/(cfg.rope_parameters['rope_theta']**(torch.arange(0,d,2).float()/d))
 cs=torch.cat([angles.cos(),angles.cos()],-1)[:,None];sn=torch.cat([angles.sin(),angles.sin()],-1)[:,None]
 q=rotate(q,cs,sn);k=rotate(k,cs,sn)
 heads=[]
 for i in range(4):
  score=(q[:,i]@k[:,i//2].transpose(-1,-2))/(d**.5)
  if mask is not None:score=score+mask[:,0]
  prob=torch.softmax(score.float(),dim=-1).to(x.dtype)
  heads.append(prob@v[:,i//2])
 return F.linear(torch.stack(heads,dim=2).reshape(b,t,4*d),m.o_proj.weight)
def ref_moe(m,x):
 flat=x.reshape(-1,x.shape[-1]);cfg=m.shared_experts.config
 probs=torch.sigmoid(flat.float()@m.gate.weight.float().T);choice=(probs+m.e_score_correction_bias).argsort(descending=True)[:,:2]
 outs=[]
 for t,values in enumerate(choice):
  weights=probs[t,values];weights=weights/(weights.sum()+1e-20)*cfg.router_scaling_factor
  pieces=[]
  for rank,e in enumerate(values):
   g,u=(flat[t]@m.experts.gate_up_proj[e].T).chunk(2)
   pieces.append((F.silu(g)*u)@m.experts.down_proj[e].T*weights[rank])
  shared=F.linear(F.silu(F.linear(flat[t],m.shared_experts.gate_proj.weight))*F.linear(flat[t],m.shared_experts.up_proj.weight),m.shared_experts.down_proj.weight)
  outs.append(sum(pieces)+shared)
 return torch.stack(outs).reshape_as(x)
class Cache:
 """Original append-only CPU cache, explicit clone/crop; not HF DynamicCache."""
 def __init__(self):self.kv={}
 def update(self,k,v,i):
  if i in self.kv:k=torch.cat([self.kv[i][0],k],-2);v=torch.cat([self.kv[i][1],v],-2)
  self.kv[i]=(k.clone(),v.clone());return k,v
 def clone(self):
  out=Cache();out.kv={i:(k.clone(),v.clone()) for i,(k,v) in self.kv.items()};return out
 def crop(self,n):
  assert n>=0;self.kv={i:(k[...,:n,:].clone(),v[...,:n,:].clone()) for i,(k,v) in self.kv.items()}
def mask(t,past=0):
 return torch.where(torch.arange(past+t)[None,:]<=torch.arange(past,past+t)[:,None],0.,float('-inf'))[None,None]
def gradients(a,b,inputs,label):
 global autograd_calls
 ga=torch.autograd.grad(a.square().sum(),inputs,retain_graph=True);gb=torch.autograd.grad(b.square().sum(),inputs);autograd_calls+=2
 for i,(x,y) in enumerate(zip(ga,gb)):same(f'{label}/gradient/{i}',x,y,atol=2e-5,rtol=2e-4)
for seed,b,h,d in [(148,1,32,12),(149,2,48,16),(150,2,64,24)]:
 torch.manual_seed(seed);cfg=config(h,d);x=torch.randn(b,7,h,requires_grad=True)
 rope=env['HYV3RotaryEmbedding'](cfg);pos=torch.arange(7)[None];rot=rope(x,pos)
 att=initialize(env['HYV3Attention'](cfg,0)).eval()
 y,_=att(x,rot,mask(7));ref=ref_attention(att,x,pos,mask(7));same(f'{seed}/attention',y,ref)
 gradients(y,ref,[x,*att.parameters()],f'{seed}/attention')
 moe=initialize(env['HYV3MoE'](cfg)).eval();moe.e_score_correction_bias.copy_(torch.linspace(-.3,.3,8))
 y=moe(x);ref=ref_moe(moe,x);same(f'{seed}/moe',y,ref,atol=2e-6)
 gradients(y,ref,[x,*moe.parameters()],f'{seed}/moe')
 record(f'{seed}/bias_buffer',not moe.e_score_correction_bias.requires_grad and 'e_score_correction_bias' not in dict(moe.named_parameters()))
 # Hold membership fixed by adding the same large constant to selected biases.
 router=moe.gate;probe=x.detach()[0,:1];z,w,idx=router(probe,moe.e_score_correction_bias)
 changed=moe.e_score_correction_bias.clone();changed[idx[0]]+=10
 _,w2,idx2=router(probe,changed)
 pair1={int(i):float(v) for i,v in zip(idx[0],w.detach()[0])};pair2={int(i):float(v) for i,v in zip(idx2[0],w2.detach()[0])}
 record(f'{seed}/bias_only_selects',pair1==pair2)
 same(f'{seed}/route_sum',w.sum(-1),torch.full((1,),2.826))
 # Original three-layer executor assembled from extracted blocks.
 layers=nn.ModuleList([initialize(env['HYV3DecoderLayer'](cfg,i)).eval() for i in range(3)])
 def run(inp,cache=None,start=0):
  global stack_calls
  stack_calls+=1;rot=rope(inp,torch.arange(start,start+inp.shape[1])[None]);out=inp
  for layer in layers:out=layer(out,attention_mask=mask(inp.shape[1],start),position_embeddings=rot,past_key_values=cache)
  return out
 with torch.no_grad():
  full=run(x);cache=Cache();steps=torch.cat([run(x[:,i:i+1],cache,i) for i in range(7)],1);same(f'{seed}/cached_tokens',steps,full)
  chunk=Cache();pref=run(x[:,:3],chunk);snapshot=chunk.clone();tail=run(x[:,3:],chunk,3);same(f'{seed}/chunk',torch.cat([pref,tail],1),full)
  altered=x.detach().clone();altered[:,4:]+=1;changed_out=run(altered);same(f'{seed}/causal_prefix',changed_out[:,:4],full[:,:4])
  if b==2:same(f'{seed}/batch_isolation',run(x[:1]),full[:1])
  branch=snapshot.clone();branch_result=run(altered[:,3:],branch,3);same(f'{seed}/branch',branch_result,changed_out[:,3:])
  record(f'{seed}/branch_no_alias',all(a.data_ptr()!=b_.data_ptr() for i in snapshot.kv for a,b_ in zip(snapshot.kv[i],branch.kv[i])))
  chunk.crop(3);rolled=run(altered[:,3:],chunk,3);same(f'{seed}/rollback',rolled,branch_result)
  record(f'{seed}/cache_shape',all(k.shape==(b,2,7,d) and v.shape==k.shape for k,v in chunk.kv.values()))
# Isolate actual vLLM methods for predictor layer cycling and checkpoint names.
vfile=C/'vllm/vllm/model_executor/models/hy_v3_mtp.py';vtree=ast.parse(vfile.read_text(encoding='utf8'))
venv={'torch':torch,'nn':nn}
for cls_name,methods in [('HYV3MultiTokenPredictor',['forward']),('HYV3MTP',['_rewrite_spec_layer_name','_split_qkv_weight'])]:
 cls=next(n for n in vtree.body if isinstance(n,ast.ClassDef) and n.name==cls_name)
 for method in methods:
  node=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==method)
  sources.append({'path':vfile.relative_to(R).as_posix(),'sha256':hashlib.sha256(vfile.read_bytes()).hexdigest(),'symbol':cls_name+'.'+method,'lines':[node.lineno,node.end_lineno]})
  exec(compile(ast.fix_missing_locations(ast.Module(body=[Clean().visit(copy.deepcopy(node))],type_ignores=[])),str(vfile),'exec'),venv)
visits=[]
class Recorder:
 def __call__(self,*args):visits.append(args[-1]);return args[2]+args[3]
fake=types.SimpleNamespace(num_mtp_layers=1,mtp_start_layer_idx=80,layers={'80':Recorder()},embed_tokens=lambda ids:ids.float()[:,None].repeat(1,4))
hidden=torch.zeros(1,4)
for step in range(3):hidden=venv['forward'](fake,torch.tensor([step+1]),torch.tensor([step]),hidden,spec_step_idx=step)
record('mtp/cycle_single_layer',visits==[0,0,0]);same('mtp/recursive_hidden_contract',hidden,torch.full((1,4),6.))
fakecfg=types.SimpleNamespace(config=types.SimpleNamespace(num_attention_heads=4,num_key_value_heads=2,hidden_size=8,head_dim=6))
raw=torch.arange(2*4*6*8).reshape(2*4*6,8);split=venv['_split_qkv_weight'](fakecfg,raw);cube=raw.reshape(2,4,6,8)
expected=torch.cat([cube[:,:2].reshape(-1,8),cube[:,2:3].reshape(-1,8),cube[:,3:4].reshape(-1,8)])
same('mtp/qkv_relayout',split,expected,atol=0,rtol=0)
for tail,expected in [('eh_proj.weight','model.layers.80.eh_proj.weight'),('final_layernorm.weight','model.layers.80.final_layernorm.weight'),('self_attn.q_proj.weight','model.layers.80.mtp_block.self_attn.q_proj.weight'),('shared_head.weight','__skip__'),('embed_tokens.weight','__skip__')]:
 record('mtp/rewrite/'+tail,venv['_rewrite_spec_layer_name'](None,80,'model.layers.80.'+tail)==expected)
out={'passed':True,'checks':checks,'checks_count':len(checks),'source_symbols':sources,'autograd_calls':autograd_calls,'three_layer_executor_calls':stack_calls,'optimizer_updates':0,'upstream_checkpoints_loaded':0,'native_transformers_or_vllm_package_run':False,'torch':torch.__version__,'limitations':['Only default RoPE and eager attention; no optimized kernels/distributed runtime','Kernel/decorator dispatch removed, GradientCheckpointingLayer replaced by nn.Module; no checkpointing tested','Original append-only CPU cache/mask/three-layer executor; not HF DynamicCache or serving engine','MTP dispatcher/weight-name/QKV methods isolated; Recorder is a call spy, not an MTP neural network','No MTP neural forward, training loss, full generation or sampling acceptance test in this script']}
with (D/'cpu-core-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:out[k] for k in ['passed','checks_count','autograd_calls','three_layer_executor_calls','optimizer_updates']})
