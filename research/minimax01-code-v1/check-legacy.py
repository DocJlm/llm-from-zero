"""Bounded AST calls of the unchanged historical release; no full model or GPU kernel."""
from runtime import R,D
import ast,copy,hashlib,json,math,types,warnings
from typing import Optional,Tuple,Union
import torch
from torch import nn
from torch.nn import functional as F
from einops import rearrange
torch.set_num_threads(1)
P=R/'.references/minimax01-primary-v1/hf-text/modeling_minimax_text_01.py'
raw=P.read_bytes();tree=ast.parse(raw.decode())
names={'get_activation_fn','MiniMaxText01LightningAttention','MiniMaxText01RMSNorm','MiniMaxText01RotaryEmbedding','rotate_half','apply_rotary_pos_emb','repeat_kv','MiniMaxText01Attention','MiniMaxText01FlashAttention2','MiniMaxText01MLP','MiniMaxText01BlockSparseTop2MLP','MiniMaxText01SparseMoeBlock','MiniMaxText01DecoderLayer'}
nodes=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
assert len(nodes)==len(names)
ns=dict(torch=torch,nn=nn,F=F,math=math,warnings=warnings,Optional=Optional,Tuple=Tuple,Union=Union,rearrange=rearrange,
 MiniMaxText01Config=types.SimpleNamespace,Cache=object,debug=False,do_eval=False,BLOCK=256,
 ACT2FN={'silu':F.silu},logger=types.SimpleNamespace(warning_once=lambda *a:None,info=lambda *a:None),
 is_flash_attn_greater_or_equal_2_10=lambda:True,_flash_supports_window_size=True)
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(P),'exec'),ns)
lm=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='MiniMaxText01ForCausalLM')
methods=[copy.deepcopy(n) for n in lm.body if isinstance(n,ast.FunctionDef) and n.name in {'_reorder_cache','prepare_inputs_for_generation'}]
for n in methods:n.decorator_list=[]
exec(compile(ast.Module(body=methods,type_ignores=[]),str(P),'exec'),ns)
cfg=types.SimpleNamespace(hidden_size=12,num_attention_heads=2,head_dim=8,num_key_value_heads=1,
 max_position_embeddings=16,rope_theta=10000,rotary_dim=4,attention_dropout=0,hidden_act='silu',
 intermediate_size=10,num_local_experts=3,num_experts_per_tok=2,router_jitter_noise=0,rms_norm_eps=1e-5,
 attention_type=1,postnorm=True,shared_intermediate_size=0)
calls={};rows=[]
def count(name):
 def f(*args):calls[name]=calls.get(name,0)+1
 return f
def direct(module,x,slope,mask=None):
 # Independent dense causal sum. Projections and output normalization use the tested weights.
 b,n,_=x.shape;h=module.num_heads;d=module.head_dim
 q,k,v=F.silu(F.linear(x,module.qkv_proj.weight)).reshape(b,n,h,3*d).chunk(3,-1)
 q,k,v=[z.transpose(1,2) for z in [q,k,v]]
 if mask is not None:v=v*mask[:,None,:,None]
 gap=torch.arange(n)[:,None]-torch.arange(n)[None,:]
 decay=torch.exp(-slope.unsqueeze(0)*gap.clamp_min(0))* (gap>=0)
 out=((q@k.transpose(-1,-2))*decay)@v
 state=torch.einsum('bhnd,bhne->bhde',k*torch.exp(-slope*(n-1-torch.arange(n))[None,:,None]),v)
 out=out.transpose(1,2).reshape(b,n,h*d)
 out=out*torch.rsqrt(out.float().square().mean(-1,keepdim=True)+module.norm.variance_epsilon)*module.norm.weight
 return F.linear(out*torch.sigmoid(F.linear(x,module.output_gate.weight)),module.out_proj.weight),state
for seed in [136,137]:
 torch.manual_seed(seed);m=ns['MiniMaxText01LightningAttention'](cfg,0).eval();m.register_forward_pre_hook(count('lightning'))
 slope=torch.tensor([0.2,0.01]).reshape(2,1,1)
 for n in [1,255,256,257,513]:
  x=torch.randn(2,n,12)*0.3
  for padding in [0,3] if n>3 else [0]:
   mask=torch.ones(2,n);mask[0,:padding]=0
   with torch.no_grad():
    y,_,state=m(x,attn_mask=mask,slope_rate=slope);ref,rs=direct(m,x,slope,mask)
    torch.testing.assert_close(y,ref,atol=2e-5,rtol=2e-5);torch.testing.assert_close(state,rs,atol=2e-5,rtol=2e-5)
    split=min(128,n-1) if n>1 else 0
    if split:
     first,_,cache=m(x[:,:split],attn_mask=mask[:,:split],slope_rate=slope)
     last,_,cache=m(x[:,split:],attn_mask=mask[:,split:],past_key_value=cache,slope_rate=slope)
     torch.testing.assert_close(torch.cat([first,last],1),ref,atol=2e-5,rtol=2e-5)
     torch.testing.assert_close(cache,rs,atol=2e-5,rtol=2e-5)
   rows.append({'seed':seed,'length':n,'left_padding_first_row':padding,'resume_split':split,'max_output_abs_error':float((y-ref).abs().max()),'max_state_abs_error':float((state-rs).abs().max())})
# Prefix cached then a masked token. The historical cached branch ignores the mask.
with torch.no_grad():
 x=torch.randn(2,5,12);mask=torch.ones(2,5);mask[:,3]=0
 _,_,c=m(x[:,:3],slope_rate=slope)
 suffix,_,_=m(x[:,3:],attn_mask=mask[:,3:],past_key_value=c,slope_rate=slope)
 ref,_=direct(m,x,slope,mask)
 cached_mask_error=float((suffix[:,-1]-ref[:,-1]).abs().max());assert cached_mask_error>1e-5
 m.train();assert m(x,slope_rate=slope) is None
 m.eval();ns['do_eval']=True;assert m(x,slope_rate=slope) is None;ns['do_eval']=False
 # Shape ratio 12 : 16 stands in for published 6144 : 8192; not full released size.
 eager=ns['MiniMaxText01Attention'](cfg,0).eval();eager.register_forward_pre_hook(count('eager'))
 try:eager(x,position_ids=torch.arange(5)[None])
 except RuntimeError as e:eager_error=str(e)
 else:raise AssertionError('Expected incompatible reshape')
 # Actual Decoder->Flash forward keyword path, with a deliberately non-numerical backend spy.
 decoder=ns['MiniMaxText01DecoderLayer'](cfg,0).eval();seen=[]
 def spy(self,q,k,v,attention_mask,*a,**kw):
  seen.append(None if attention_mask is None else attention_mask.tolist());return torch.zeros_like(q)
 decoder.self_attn._flash_attention_forward=types.MethodType(spy,decoder.self_attn)
 decoder.register_forward_pre_hook(count('decoder_with_spy_backend'))
 decoder(x,attention_mask=mask,position_ids=torch.arange(5)[None],use_cache=True)
 assert seen==[None]
 # Direct call with the correct parameter reaches the spy with the real mask.
 decoder.self_attn(x,attention_mask=mask,position_ids=torch.arange(5)[None],use_cache=True)
 assert seen[-1]==mask.tolist()
 # MoE independently combines every selected expert per individual token.
 moe=ns['MiniMaxText01SparseMoeBlock'](cfg).eval();moe.register_forward_pre_hook(count('moe'))
 mx=torch.randn(2,3,12);my,logits=moe(mx);manual=[]
 for row in mx.reshape(-1,12):
  scores=[float(row@w) for w in moe.gate.weight];chosen=sorted(range(3),key=lambda j:scores[j],reverse=True)[:2]
  ws=[math.exp(scores[j]-max(scores)) for j in chosen];out=torch.zeros(12)
  for j,w in zip(chosen,ws):
   expert=moe.experts[j];a=F.linear(row,expert.w1.weight)
   out+=F.linear((a*torch.sigmoid(a))*F.linear(row,expert.w3.weight),expert.w2.weight)*(w/sum(ws))
  manual.append(out)
 manual=torch.stack(manual).reshape_as(my);torch.testing.assert_close(my,manual,atol=1e-6,rtol=1e-5)
 # Reordering interprets the linear-state tensor as a tuple of batch slices.
 state=torch.arange(3*2*8*8).reshape(3,2,8,8).float();beam=torch.tensor([2,0])
 try:ns['_reorder_cache']((state,),beam)
 except (IndexError,RuntimeError) as e:beam_error=str(e)
 else:raise AssertionError('Expected wrong-axis rejection')
 prepared=ns['prepare_inputs_for_generation'](None,torch.tensor([[1,2,3,4]]),past_key_values=(state,),attention_mask=torch.ones(1,4),position_ids=torch.tensor([[7,8,9,10]]),use_cache=True)
 assert prepared['input_ids'].tolist()==[[4]] and 'position_ids' not in prepared
report={'source':P.relative_to(R).as_posix(),'source_sha256':hashlib.sha256(raw).hexdigest(),
 'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest() if False else hashlib.sha256((D/'check-legacy.py').read_bytes()).hexdigest(),
 'torch':torch.__version__,'scope':'Unmodified AST class/function bodies, SimpleNamespace config, supplied Torch/einops dependencies; full model/module/GPU backend not run. Flash backend replaced by zero-output argument spy for keyword routing only; version helper supplied True.',
 'selected_nodes':[{'name':n.name,'start':n.lineno,'end':n.end_lineno} for n in nodes+methods],
 'numeric_cases':rows,'calls':calls,'cached_mask_ignored_max_abs_error':cached_mask_error,'training_and_do_eval_return_none':True,
 'eager_projected_width_mismatch_error':eager_error,'decoder_flash_spy_masks':seen,
 'moe_reference_tokens':6,'moe_max_abs_error':float((my-manual).abs().max()),'linear_cache_reorder_error':beam_error,
 'generation_keeps_only_last_token':True,'generation_discards_explicit_position_ids':True,
 'complete_model_forwards':0,'backwards':0,'optimizer_steps':0,'GPU_calls':0}
out=D/'legacy-check.json';assert not out.exists();out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:report[k] for k in ['calls','cached_mask_ignored_max_abs_error','moe_max_abs_error','eager_projected_width_mismatch_error','linear_cache_reorder_error']}))
