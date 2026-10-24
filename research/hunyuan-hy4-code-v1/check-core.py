"""CPU checks of pinned Apache-2.0 HYV4 function bodies, not native package loading.

Framework decorators/annotations are removed, torch.no_grad is retained.
The eager registry and cache dispatcher are original adapters. Actual dynamic
cache layer bodies are extracted unchanged. No downloaded model weights.
"""
from __future__ import annotations
from pathlib import Path
import ast,copy,json,hashlib,types,math
from abc import ABC
import torch
from torch import nn
import torch.nn.functional as F
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy4-code-v1'
torch.set_num_threads(2);torch.manual_seed(149)
checks=[];sources=[];counts={};grad_calls=0;stack_calls=0;finite_difference_objectives=0
def same(name,a,b,atol=3e-6,rtol=3e-5):
 torch.testing.assert_close(a,b,atol=atol,rtol=rtol);checks.append({'name':name,'max_abs':float((a-b).detach().abs().max()) if a.numel() else 0.})
def record(name,condition):assert condition,name;checks.append({'name':name,'passed':True})
def grad(y,x,**kw):
 global grad_calls;grad_calls+=1;return torch.autograd.grad(y,x,**kw)
class Clean(ast.NodeTransformer):
 def visit_ClassDef(self,node):node.decorator_list=[];return self.generic_visit(node)
 def visit_FunctionDef(self,node):
  node.returns=None;node.decorator_list=[d for d in node.decorator_list if isinstance(d,ast.Name) and d.id in ['staticmethod','classmethod','property'] or isinstance(d,ast.Call) and isinstance(d.func,ast.Attribute) and isinstance(d.func.value,ast.Name) and d.func.value.id=='torch' and d.func.attr=='no_grad']
  for a in [*node.args.posonlyargs,*node.args.args,*node.args.kwonlyargs,node.args.vararg,node.args.kwarg]:
   if a:a.annotation=None
  return self.generic_visit(node)
 def visit_AnnAssign(self,node):
  if node.value is None:return None
  return ast.copy_location(ast.Assign(targets=[node.target],value=node.value),node)
def extract(p,names,env):
 nodes=[]
 for node in ast.parse(p.read_text(encoding='utf8')).body:
  if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in names:
   sources.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'symbol':node.name,'lines':[node.lineno,node.end_lineno]});nodes.append(Clean().visit(copy.deepcopy(node)))
 assert set(names)=={n.name for n in nodes}
 exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(p),'exec'),env)
class EagerOnly:
 def get_interface(self,name,fn):assert name=='eager';return fn
env={'torch':torch,'nn':nn,'F':F,'math':math,'ABC':ABC,'ACT2FN':{'silu':F.silu},'GradientCheckpointingLayer':nn.Module,'ALL_ATTENTION_FUNCTIONS':EagerOnly(),'maybe_autocast':torch.autocast,'ROPE_INIT_FUNCTIONS':{}}
symbols=['HYV4RMSNorm','HYV4UnweightedRMSNorm','HYV4RotaryEmbedding','rotate_half','apply_rotary_pos_emb','HYV4Indexer','repeat_kv','eager_attention_forward','yarn_get_mscale','yarn_apply_mscale','HYV4Attention','HYV4MLP','HYV4TopkRouter','HYV4Experts','HYV4MoE','HYV4HyperConnection','HYV4HyperHead','HYV4DecoderLayer']
extract(C/'transformers/src/transformers/models/hy_v4/modeling_hy_v4.py',symbols,env)
extract(C/'transformers/src/transformers/cache_utils.py',['CacheLayerMixin','DynamicLayer','DynamicIndexedLayer'],env)
extract(C/'transformers/src/transformers/loss/loss_utils.py',['fixed_cross_entropy','ForCausalLMLoss'],env)
def cfg(k=2,layout=('full','shared','full')):
 return types.SimpleNamespace(hidden_size=16,intermediate_size=24,num_attention_heads=3,num_key_value_heads=3,q_lora_rank=8,kv_lora_rank=6,qk_nope_head_dim=4,qk_rope_head_dim=4,qk_head_dim=8,v_head_dim=6,head_dim=4,attention_bias=False,attention_dropout=0.,rms_norm_eps=1e-5,hidden_act='silu',num_local_experts=8,n_routed_experts=8,num_experts_per_tok=2,n_shared_experts=1,moe_intermediate_size=8,routed_scaling_factor=2.827,n_group=1,topk_group=1,norm_topk_prob=True,swiglu_limit=10.,index_topk=k,index_n_heads=2,index_head_dim=8,indexer_types=list(layout),mlp_layer_types=['dense','sparse','sparse'],hc_mult=4,hc_magnitude=2.,hc_eps=1e-6,learnable_sink_init=.25,max_position_embeddings=64,rope_parameters={'rope_type':'default','rope_theta':10000.},_attn_implementation='eager')
def initialize(root):
 with torch.no_grad():
  for m in root.modules():
   name=type(m).__name__
   if isinstance(m,nn.Linear):m.weight.normal_(0,.15);m.bias.zero_() if m.bias is not None else None
   elif isinstance(m,nn.LayerNorm):m.weight.fill_(1);m.bias.zero_()
   elif name=='HYV4RMSNorm':m.weight.fill_(1)
   elif name=='HYV4TopkRouter':m.weight.normal_(0,.15);m.e_score_correction_bias.zero_()
   elif name=='HYV4Experts':m.gate_up_proj.normal_(0,.15);m.down_proj.normal_(0,.15)
   elif name=='HYV4HyperConnection':m.fn.normal_(0,.15);m.scale.fill_(.01);m.base.zero_();m.base[:m.hc_mult].fill_(-math.log(max(m.hc_mult-1,1)))
   elif name=='HYV4HyperHead':m.hc_fn.normal_(0,.15);m.hc_scale.fill_(.01);m.hc_base.fill_(-math.log(max(m.hc_mult-1,1)))
  for m in root.modules():
   name=type(m).__name__
   if name.startswith('HYV4'):
    counts.setdefault(name,{'attempts':0,'completed':0})
    m.register_forward_pre_hook(lambda mod,args,n=name:counts[n].__setitem__('attempts',counts[n]['attempts']+1))
    m.register_forward_hook(lambda mod,args,out,n=name:counts[n].__setitem__('completed',counts[n]['completed']+1))
 return root.eval()
class Cache:
 """Original dispatcher around the three extracted native dynamic layer classes."""
 def __init__(self,n=3):self.layers=[env['DynamicIndexedLayer']() for _ in range(n)]
 def update(self,k,v,i):return self.layers[i].update(k,v)
 def update_indexer(self,k,i):return self.layers[i].update_indexer(k)
 def length(self):return self.layers[0].get_seq_length()
 def clone(self):return copy.deepcopy(self)
 def crop(self,remove):
  for l in self.layers:l.crop(remove)
def mask(batch,queries,total,past=0):
 valid=torch.arange(total)[None,:]<=torch.arange(past,past+queries)[:,None]
 return torch.where(valid,0.,float('-inf'))[None,None].expand(batch,1,-1,-1).clone()
def rms(x,w,eps):
 y=x.float();return (y/(y.square().mean(-1,keepdim=True)+eps).sqrt()).to(x.dtype)*w
def rotate(x,cos,sin):
 h=x.shape[-1]//2;return torch.cat((x[...,:h]*cos[...,:h]-x[...,h:]*sin[...,:h],x[...,h:]*cos[...,h:]+x[...,:h]*sin[...,h:]),-1)
def ref_hc(m,x,head=False):
 flat=x.flatten(2).float();inv=(flat.square().sum(-1,keepdim=True)/flat.shape[-1]+m.input_norm.eps).rsqrt()
 if head:
  weights=torch.stack([(flat*m.hc_fn[i]).sum(-1)*inv.squeeze(-1) for i in range(m.hc_mult)],-1)
  pre=(weights*m.hc_scale+m.hc_base).sigmoid()+m.eps;return sum(pre[...,i,None]*x[:,:,i] for i in range(m.hc_mult)).to(x.dtype)
 logits=torch.stack([(flat*m.fn[i]).sum(-1)*inv.squeeze(-1) for i in range(2*m.hc_mult)],-1)
 pre=(logits[...,:m.hc_mult]*m.scale[0]+m.base[:m.hc_mult]).sigmoid()+m.hc_eps
 post=m.hc_post_magnitude*(logits[...,m.hc_mult:]*m.scale[1]+m.base[m.hc_mult:]).sigmoid()+m.hc_eps
 return post,sum(pre[...,i,None]*x[:,:,i] for i in range(m.hc_mult)).to(x.dtype)
def ref_attention(m,x,pos,attnmask,chosen):
 b,t,_=x.shape;c=m.config
 qlow=rms(F.linear(x,m.q_a_proj.weight),m.q_a_layernorm.weight,m.q_a_layernorm.variance_epsilon)
 q=F.linear(qlow,m.q_b_proj.weight).view(b,t,c.num_attention_heads,c.qk_head_dim)
 latent=F.linear(x,m.kv_a_proj_with_mqa.weight);kv=rms(latent[...,:c.kv_lora_rank],m.kv_a_layernorm.weight,m.kv_a_layernorm.variance_epsilon)
 expanded=F.linear(kv,m.kv_b_proj.weight).view(b,t,c.num_attention_heads,c.qk_nope_head_dim+c.v_head_dim)
 freq=pos.float()[...,None]/(c.rope_parameters['rope_theta']**(torch.arange(0,c.qk_rope_head_dim,2).float()/c.qk_rope_head_dim));cos=torch.cat([freq.cos(),freq.cos()],-1);sin=torch.cat([freq.sin(),freq.sin()],-1)
 q=torch.cat([q[...,:c.qk_nope_head_dim],rotate(q[...,c.qk_nope_head_dim:],cos[:,:,None],sin[:,:,None])],-1)
 krot=rotate(latent[...,c.kv_lora_rank:],cos,sin)
 heads=[];weights=[]
 for h in range(c.num_attention_heads):
  k=torch.cat([expanded[:,:,h,:c.qk_nope_head_dim],krot],-1);v=expanded[:,:,h,c.qk_nope_head_dim:]
  score=(q[:,:,h]@k.transpose(-1,-2))*m.scaling+attnmask[:,0];selected=torch.zeros(b,t,t,dtype=torch.bool)
  for bi in range(b):
   for ti in range(t):
    for j in chosen[bi,ti].tolist():selected[bi,ti,j]=True
  score=score.masked_fill(~selected,torch.finfo(x.dtype).min);z=torch.cat([score,torch.full((b,t,1),float(m.sinks[h].detach()))],-1).double()
  prob=z.softmax(-1)[...,:t].to(x.dtype);weights.append(prob);heads.append(prob@v)
 out=torch.stack(heads,2);gate=F.linear(x,m.gate_proj.weight).view_as(out).sigmoid()
 return F.linear((out*gate).reshape(b,t,-1),m.o_proj.weight),torch.stack(weights,1)
c=cfg();x=torch.randn(2,5,c.hidden_size);pos=torch.arange(5)[None];am=mask(2,5,5);rot=initialize(env['HYV4RotaryEmbedding'](c));pe=rot(x,pos)
freq=pos[...,None]/(10000.**(torch.arange(0,4,2).float()/4));same('RoPE cos independent',pe[0],torch.cat([freq.cos(),freq.cos()],-1));same('RoPE sin independent',pe[1],torch.cat([freq.sin(),freq.sin()],-1))
hc=initialize(env['HYV4HyperConnection'](c));hh=initialize(env['HYV4HyperHead'](c));streams=torch.randn(2,5,4,16,requires_grad=True)
post,out=hc(streams);rp,ro=ref_hc(hc,streams);same('iHC pre weighted sum independent',out,ro);same('iHC post gates independent',post,rp);same('iHC head independent',hh(streams),ref_hc(hh,streams,True))
g1=grad(out.square().sum()+post.square().sum(),streams,retain_graph=True)[0];g2=grad(ro.square().sum()+rp.square().sum(),streams)[0];same('iHC input gradient independent',g1,g2)
with torch.no_grad():
 hc.fn.zero_();hc.scale.zero_()
post,out=hc(streams);same('iHC zero-mix pre factor 1/N plus epsilon',out,streams.sum(2)*(.25+c.hc_eps));same('iHC zero-mix post 1 plus epsilon',post,torch.full_like(post,1+c.hc_eps))
with torch.no_grad():hc.base[:4].fill_(4)
post,out=hc(streams);same('iHC gates not sum-normalized',out,streams.sum(2)*(torch.sigmoid(torch.tensor(4.))+c.hc_eps));record('iHC pre sum can exceed one',4*(torch.sigmoid(torch.tensor(4.))+c.hc_eps)>3.9)
same('zero sublayer preserves identity residual',post.unsqueeze(-1)*torch.zeros_like(streams)+streams,streams)
hc=initialize(env['HYV4HyperConnection'](c));v=torch.randn(1,2,4,16,requires_grad=True);p,y=hc(v);objective=y.square().sum()+p.square().sum();g=grad(objective,v)[0]
for idx in [(0,0,0,0),(0,0,2,7),(0,1,3,15),(0,1,1,3)]:
 eps=.002;vp=v.detach().clone();vm=v.detach().clone();vp[idx]+=eps;vm[idx]-=eps
 with torch.no_grad():pp,yp=hc(vp);pm,ym=hc(vm);fd=((yp.square().sum()+pp.square().sum())-(ym.square().sum()+pm.square().sum()))/(2*eps)
 finite_difference_objectives+=2;same('iHC coordinate finite difference '+str(idx),g[idx],fd,atol=.004,rtol=.02)
for k in [2,8]:
 m=initialize(env['HYV4Attention'](cfg(k),0));out,weights,ids=m(x,pe,am,position_ids=pos);expected,wref=ref_attention(m,x,pos,am,ids)
 same('MLA sparse output reference k'+str(k),out,expected);same('MLA sink weights reference k'+str(k),weights,wref);record('selected indices int32 k'+str(k),ids.dtype==torch.int32);record('sink leaves mass below one k'+str(k),bool((weights.sum(-1)<1).all()));record('float mask causal k'+str(k),bool((weights.triu(1)==0).all()))
 cache=Cache();parts=[]
 for start,end in [(0,2),(2,3),(3,5)]:
  local=x[:,start:end];lp=torch.arange(start,end)[None];parts.append(m(local,rot(local,lp),mask(2,end-start,end,start),past_key_values=cache,position_ids=lp)[0])
 same('chunked compressed cache output k'+str(k),torch.cat(parts,1),out)
 record('main cache stays latent k'+str(k),cache.layers[0].keys.shape==(2,1,5,6) and cache.layers[0].values.shape==(2,1,5,4));record('indexer cache single head k'+str(k),cache.layers[0].indexer_keys.shape==(2,5,8))
 record('indexer projection no_grad k'+str(k),m.indexer(x,m.q_a_layernorm(m.q_a_proj(x)),pe,am[:,0],pos).requires_grad is False)
 # No-grad suppresses the indexer's projection gradients, not the main attention.
 z=x.detach().clone().requires_grad_(True);yy=m(z,pe,am,position_ids=pos)[0];params=[z,m.q_a_proj.weight,m.indexer.wq_b.weight,m.indexer.weights_proj.weight];gs=grad(yy.square().sum(),params,allow_unused=True);record('main gradients present indexer absent k'+str(k),gs[0] is not None and gs[1] is not None and gs[2] is None and gs[3] is None)
 if k==8:
  record('topk can contain future placeholders',any(int(j)>ti for ti,row in enumerate(ids[0]) for j in row));record('future placeholders still zero attention',bool((weights.triu(1)==0).all()))
 m_bool=initialize(env['HYV4Attention'](cfg(k),0));boolmask=torch.isfinite(am);wb=m_bool(x,pe,boolmask,position_ids=pos)[1];record('manual bool mask eager path leaks future k'+str(k),bool((wb.triu(1)>0).any()))
shared=initialize(env['HYV4Attention'](c,1));cache=Cache()
try:shared(x[:,:1],rot(x[:,:1],torch.zeros(1,1,dtype=torch.long)),mask(2,1,1),past_key_values=cache)
except ValueError as e:record('shared missing indices rejects', 'previous full' in str(e));record('shared rejection occurs after cache append',cache.layers[1].get_seq_length()==1)
else:raise AssertionError('missing shared indices accepted')
# Native dynamic layer crop/reset/reorder apply to both compressed and indexer states.
layer=env['DynamicIndexedLayer']();kk=torch.randn(2,1,5,6);vv=torch.randn(2,1,5,4);ii=torch.randn(2,5,8);layer.update(kk,vv);layer.update_indexer(ii);layer.indexer_position_ids=torch.arange(5)[None,None].expand(1,2,5).clone()
layer.reorder_cache(torch.tensor([1,0,1]));same('cache reorder main',layer.keys,kk[[1,0,1]]);same('cache reorder indexer',layer.indexer_keys,ii[[1,0,1]]);layer.crop(-2);same('negative crop main',layer.keys,kk[[1,0,1],:,:3]);same('negative crop indexer',layer.indexer_keys,ii[[1,0,1],:3]);record('negative crop positions',layer.indexer_position_ids.shape==(1,3,3))
try:layer.crop(1)
except ValueError:record('positive crop rejected without changing length',layer.get_seq_length()==3)
else:raise AssertionError('positive crop accepted')
layer.reset();record('reset drops all dynamic tensors',layer.keys is None and layer.values is None and layer.indexer_keys is None and layer.indexer_position_ids is None and layer.get_seq_length()==0)
# Routed clamp differs from the docstring claim for non-positive limit.
expert=initialize(env['HYV4Experts'](c));values=torch.tensor([[-20.,0.,20.,-20.,20.,20.]])
same('routed SwiGLU asymmetric clamp',expert._apply_gate(values),F.silu(torch.tensor([[-20.,0.,10.]]))*torch.tensor([[-10.,10.,10.]]))
expert.swiglu_limit=0.;same('zero limit zeros routed expert gate, not disabled',expert._apply_gate(values),torch.zeros(1,3))
# Dense sink/softmax and loss have separate denominators.
logits=torch.randn(2,4,7,requires_grad=True);labels=torch.tensor([[-100,2,4,1],[-100,-100,5,6]]);loss=env['ForCausalLMLoss'](logits,labels,7);shift=torch.cat([labels[:,1:],torch.full((2,1),-100)],1);valid=shift!=-100;manual=(logits.logsumexp(-1)-logits.gather(-1,shift.clamp_min(0).unsqueeze(-1)).squeeze(-1))[valid].mean();same('causal label shift and valid-token mean',loss,manual)
same('explicit causal loss denominator',env['ForCausalLMLoss'](logits,labels,7,num_items_in_batch=10),manual*valid.sum()/10);record('all ignored mean loss is NaN',bool(torch.isnan(env['ForCausalLMLoss'](logits,torch.full_like(labels,-100),7))))
# Three source decoder blocks plus original driver; no model wrapper or LM head loaded.
layers=nn.ModuleList([initialize(env['HYV4DecoderLayer'](c,i)) for i in range(3)]);head=initialize(env['HYV4HyperHead'](c));final_norm=initialize(env['HYV4RMSNorm'](16,c.rms_norm_eps))
def stack(inp,start=0,cache=None):
 global stack_calls;stack_calls+=1
 p=torch.arange(start,start+inp.shape[1])[None];positions=rot(inp,p);state=inp[:,:,None].expand(-1,-1,4,-1).contiguous();indices=None
 for layer in layers:state,indices=layer(state,mask(inp.shape[0],inp.shape[1],start+inp.shape[1],start),position_ids=p,past_key_values=cache,position_embeddings=positions,prev_topk_indices=indices)
 return final_norm(head(state))
with torch.no_grad():
 full=stack(x);cache=Cache();a=stack(x[:,:2],0,cache);saved=cache.clone();b=stack(x[:,2:3],2,cache);d=stack(x[:,3:],3,cache);same('three-block F S F chunk output',torch.cat([a,b,d],1),full,atol=7e-6,rtol=6e-5)
 restored=saved.clone();recovered=stack(x[:,2:],2,restored);same('three-block saved cache replay',recovered,full[:,2:],atol=7e-6,rtol=6e-5)
 for i in range(3):
  same('three-block compressed cache replay '+str(i),cache.layers[i].keys,restored.layers[i].keys,atol=7e-6,rtol=6e-5)
  record('only F owns indexer cache '+str(i),cache.layers[i].is_indexer_initialized==(i in [0,2]))
  if i in [0,2]:same('three-block indexer cache replay '+str(i),cache.layers[i].indexer_keys,restored.layers[i].indexer_keys,atol=7e-6,rtol=6e-5)
 isolated=stack(x[:1]);same('batch isolation',full[:1],isolated,atol=7e-6,rtol=6e-5)
 changed=x.clone();changed[:,3:]*=17;causal=stack(changed);same('future perturbation preserves prefix',causal[:,:3],full[:,:3],atol=7e-6,rtol=6e-5)
z=x.detach().clone().requires_grad_(True);y=stack(z);params=[z,layers[0].attn_hc.fn,layers[1].mlp.experts.gate_up_proj,layers[2].self_attn.gate_proj.weight];gs=grad(y.square().sum(),params);record('three-block selected gradients finite',all(g is not None and bool(torch.isfinite(g).all()) for g in gs))
result={'passed':True,'scope':'Unmodified arithmetic/function bodies from fixed generated HYV4 source and native dynamic layer bodies; original eager registry, config, initialization and stack/cache dispatch; not native HF package or weights/service','torch':torch.__version__,'checks':checks,'check_count':len(checks),'source_symbols':sources,'actual_module_calls':counts,'original_three_block_driver_calls':stack_calls,'autograd_calls':grad_calls,'finite_difference_objective_calls':finite_difference_objectives,'optimizer_updates':0,'GPU_calls':0,'initialization':'Controlled random .15 for test matrices; HC base/scale pattern follows read source. Not loading checkpoint or all native PreTrainedModel initialization.','characterized_limitations':['manual bool attention mask passed to eager path does not block future positions; normal framework float mask path not claimed affected','shared layer missing indices errors after cache append; invalid caller must discard/rollback state','topk may contain masked placeholder positions; attention re-masks them','indexer no_grad and no KL objective in this implementation','nonpositive expert clamp does not match disable claim','all-ignore token loss NaN requires dataset validation'],'not_executed':['native transformers5.x import or full model','static cache or offloading','GPU kernel or FP8 model','MTP','generation service','training optimizer steps']}
with (D/'cpu-core-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:result[k] for k in ['passed','check_count','autograd_calls','finite_difference_objective_calls','original_three_block_driver_calls','optimizer_updates']})
