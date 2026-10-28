"""Bounded pinned-source diagnostics. No pretrained model, weight, training or GPU.

Apache-2.0 upstream definitions are extracted from ignored snapshots. Decorators
and framework dispatch are replaced explicitly; this is not a backend benchmark.
"""
from pathlib import Path
from types import SimpleNamespace as NS
from collections import Counter
import ast,copy,hashlib,importlib.metadata,json,math
import torch
from torch import nn
from jinja2.sandbox import ImmutableSandboxedEnvironment
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references'/D.name
T=S/'transformers/src/transformers';OLD=R/'.references/ministral3-adopted-v1/transformers/src/transformers'
torch.set_num_threads(2);torch.manual_seed(271828)
checks=[];definitions=[];calls=Counter();rendered=[]
def rec(p):
 b=p.read_bytes();return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def record(name,**kw):checks.append(dict(name=name,passed=True,**kw))
class Strip(ast.NodeTransformer):
 def visit_ClassDef(self,n):self.generic_visit(n);n.decorator_list=[];return n
 def visit_FunctionDef(self,n):
  self.generic_visit(n);n.decorator_list=[x for x in n.decorator_list if isinstance(x,ast.Name) and x.id in ['staticmethod','classmethod','property']];return n
def env():return {'torch':torch,'nn':nn,'F':nn.functional,'math':math,'ACT2FN':{'silu':nn.functional.silu,'gelu':nn.functional.gelu},'ALL_ATTENTION_FUNCTIONS':NS(get_interface=lambda implementation,default:default)}
def load(p,names,e):
 tree=ast.parse(p.read_text('utf8'));nodes=[]
 for name in names:
  n=next(x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name==name)
  definitions.append({**rec(p),'definition':name,'lines':[n.lineno,n.end_lineno]});nodes.append(Strip().visit(copy.deepcopy(n)))
 mod=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),*nodes],type_ignores=[])
 exec(compile(ast.fix_missing_locations(mod),str(p),'exec'),e)
def call(name,fn,*a,**kw):
 calls[name]+=1
 with torch.no_grad():return fn(*a,**kw)
def cfg(n):
 # Explicit geometry adapter for meta counts, not a claim about the full loader.
 d=dict(hidden_size=n['dim'],num_hidden_layers=n['n_layers'],num_attention_heads=n['n_heads'],num_key_value_heads=n['n_kv_heads'],head_dim=n['head_dim'],intermediate_size=n['hidden_dim'],hidden_act='silu',attention_bias=False,attention_dropout=0.0,_attn_implementation='eager',rope_parameters={'rope_type':'default'},rms_norm_eps=n['norm_eps'])
 if n.get('kv_lora_rank') is not None:
  for k in ['q_lora_rank','kv_lora_rank','qk_nope_head_dim','qk_rope_head_dim','v_head_dim']:d[k]=n[k]
 if n.get('moe'):
  m=n['moe'];d.update(num_local_experts=m['num_experts'],num_experts_per_tok=m['num_experts_per_tok'],moe_intermediate_size=m['expert_hidden_dim'],n_shared_experts=m['num_shared_experts'],n_group=m['num_expert_groups'],topk_group=m['num_expert_groups_per_tok'],norm_topk_prob=True,routed_scaling_factor=m['routed_scale'])
 return NS(**d)
gqa=env();mla=env();vision=env();project=env()
load(T/'models/mistral/modeling_mistral.py',['MistralRMSNorm','MistralMLP','repeat_kv','eager_attention_forward','rotate_half','apply_rotary_pos_emb','MistralAttention'],gqa)
load(T/'models/mistral4/modeling_mistral4.py',['Mistral4RMSNorm','Mistral4MLP','Mistral4TopkRouter','Mistral4Experts','Mistral4MoE','repeat_kv','eager_attention_forward','yarn_get_mscale','yarn_apply_mscale','rotate_half','apply_rotary_pos_emb','apply_rotary_pos_emb_interleave','get_llama_4_attn_scale','Mistral4Attention'],mla)
load(OLD/'models/pixtral/modeling_pixtral.py',['PixtralRMSNorm','PixtralMLP','PixtralAttention'],vision)
load(OLD/'models/mistral3/modeling_mistral3.py',['Mistral3RMSNorm','Mistral3PatchMerger','Mistral3MultiModalProjector'],project)
count=lambda m:sum(p.numel() for p in m.parameters())
inventory=[]
for p in sorted((S/'hf').glob('*/params.json')):
 n=json.loads(p.read_text('utf8'));c=cfg(n);h=n['dim'];L=n['n_layers'];V=n['vocab_size'];f=n['hidden_dim'];m=n.get('moe');is_mla=n.get('kv_lora_rank') is not None
 # Eagle input fusion/target IO are outside these standard-block counts.
 if 'eagle' in p.parent.name.lower():continue
 with torch.device('meta'):
  a=mla['Mistral4Attention'](c,0) if is_mla else gqa['MistralAttention'](c,0)
  ff=gqa['MistralMLP'](c)
  if m:
   moe=mla['Mistral4MoE'](c)
   assert count(moe)==3*h*m['expert_hidden_dim']*(m['num_experts']+m['num_shared_experts'])+h*m['num_experts']
 if is_mla:
  qr=n['q_lora_rank'];kr=n['kv_lora_rank'];rd=n['qk_rope_head_dim'];nd=n['qk_nope_head_dim'];vd=n['v_head_dim'];nh=n['n_heads']
  expected=h*qr+qr+qr*nh*(nd+rd)+h*(kr+rd)+kr+kr*nh*(nd+vd)+nh*vd*h
  cache_per_layer=kr+rd;expanded_per_layer=nh*(nd+rd+vd)
 else:
  expected=2*h*n['head_dim']*(n['n_heads']+n['n_kv_heads']);cache_per_layer=2*n['n_kv_heads']*n['head_dim'];expanded_per_layer=2*n['n_heads']*n['head_dim']
 assert count(a)==expected and count(ff)==3*h*f
 dense_layers=m['first_k_dense_replace'] if m else L
 body=L*(count(a)+2*h)+dense_layers*count(ff)+h
 active=body
 if m:
  body+=(L-dense_layers)*count(moe)
  active+=(L-dense_layers)*(3*h*m['expert_hidden_dim']*(m['num_experts_per_tok']+m['num_shared_experts'])+h*m['num_experts'])
 tied=n.get('tied_embeddings',False);io=V*h*(1 if tied else 2);vtotal=ptotal=0
 if n.get('vision_encoder'):
  v=n['vision_encoder'];vh=v['hidden_size'];vf=v['intermediate_size'];vl=v['num_hidden_layers'];patch=v['patch_size']
  vc=NS(**v,head_dim=vh//v['num_attention_heads'],hidden_act='silu',attention_dropout=0.0)
  with torch.device('meta'):
   va=vision['PixtralAttention'](vc);vm=vision['PixtralMLP'](vc);vn=vision['PixtralRMSNorm'](vh)
   pc=NS(vision_config=vc,text_config=c,spatial_merge_size=v['spatial_merge_size'],multimodal_projector_bias=v['adapter_bias'],projector_hidden_act='gelu',vision_feature_layer=-1)
   pm=project['Mistral3MultiModalProjector'](pc)
  assert count(va)==4*vh*vh and count(vm)==3*vh*vf
  vtotal=vl*(count(va)+count(vm)+2*count(vn))+3*vh*patch*patch+vh
  ptotal=vh+4*vh*vh+vh*h+h*h
  assert count(pm)==ptotal
 inventory.append(dict(model=p.parent.name,source=rec(p),attention_parameters_per_layer=count(a),language_body_parameters=body,input_output_banks_parameters=io,language_total=body+io,vision_encoder=vtotal,projector=ptotal,total=body+io+vtotal+ptotal,active_body_per_token=active,active_with_both_IO_banks=active+io,active_with_output_bank_and_one_input_row=active+V*h+h,KV_elements_per_token_all_layers=L*cache_per_layer,expanded_KV_elements_per_token_all_layers=L*expanded_per_layer,KV_BF16_B1_256K_GiB=L*cache_per_layer*262144*2/2**30,configured_max_position=n['max_position_embeddings'],native_tied_field_explicit='tied_embeddings' in n,quantization_not_in_parameter_count=True))
record('native_geometry_counts_checked_against_meta_blocks',rows=len(inventory),eagle_excluded=True,full_models_constructed=0)
(D/'parameter-accounting.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n','utf8')

# Deterministic grouped routing: sums of top two probabilities, not max score.
c=NS(hidden_size=4,num_local_experts=4,num_experts_per_tok=2,n_group=2,topk_group=1,norm_topk_prob=True,routed_scaling_factor=1.0,moe_intermediate_size=3,n_shared_experts=1,intermediate_size=6,hidden_act='silu')
router=mla['Mistral4TopkRouter'](c)
with torch.no_grad():router.weight.copy_(torch.diag(torch.log(torch.tensor([.4,.01,.3,.29]))))
x=torch.ones(1,4);logits,w,idx=call('group_router',router,x)
assert set(idx[0].tolist())=={2,3} and torch.allclose(w.sum(-1),torch.ones(1))
assert 0==logits.argmax(-1).item() and not hasattr(router,'e_score_correction_bias')
record('router_group_sum_and_selected_renormalization',selected=idx.tolist(),weights=w.tolist(),max_only_would_select_wrong_group=True)
block=mla['Mistral4MoE'](c)
with torch.no_grad():
 for p in block.parameters():p.uniform_(-.2,.2)
 block.gate.weight.copy_(router.weight)
y=call('shared_moe',block,x);_,w,idx=call('moe_reference_router',block.gate,x)
expected=torch.zeros_like(x)
for k,e in enumerate(idx[0]):
 gate,up=nn.functional.linear(x,block.experts.gate_up_proj[e]).chunk(2,-1)
 expected+=nn.functional.linear(nn.functional.silu(gate)*up,block.experts.down_proj[e])*w[0,k]
shared=call('shared_expert_reference',block.shared_experts,x)
assert torch.allclose(y,expected+shared,atol=1e-8)
assert not torch.allclose(y,expected)
record('routed_experts_plus_unweighted_shared_branch',tiny_hidden=4,experts=4,top_k=2)

# MLA full prefill equals incremental decode with a deliberately tiny cache adapter.
t=NS(hidden_size=8,num_attention_heads=2,num_key_value_heads=2,q_lora_rank=4,kv_lora_rank=3,qk_rope_head_dim=4,qk_nope_head_dim=2,v_head_dim=3,attention_bias=False,attention_dropout=0.0,_attn_implementation='eager',rope_interleave=True,rope_parameters={'rope_type':'default','llama_4_scaling_beta':.1,'original_max_position_embeddings':2})
a=mla['Mistral4Attention'](t,0).eval();z=torch.randn(1,4,8)
pos=torch.arange(4)[None];ang=pos[...,None]*torch.tensor([1.,.1]);cos=torch.cat([ang.cos(),ang.cos()],-1);sin=torch.cat([ang.sin(),ang.sin()],-1)
mask=torch.zeros(4,4).masked_fill(torch.triu(torch.ones(4,4,dtype=torch.bool),1),float('-inf'))[None,None]
whole=call('mla_prefill',a,z,(cos,sin),mask,pos)[0]
class CacheAdapter:
 def __init__(self):self.k=None;self.v=None;self.observed=[]
 def update(self,k,v,layer):
  self.k=k if self.k is None else torch.cat([self.k,k],-2);self.v=v if self.v is None else torch.cat([self.v,v],-2)
  self.observed.append([list(self.k.shape),list(self.v.shape)]);return self.k,self.v
cache=CacheAdapter();steps=[]
for i in range(4):steps.append(call('mla_decode',a,z[:,i:i+1],(cos[:,i:i+1],sin[:,i:i+1]),None,pos[:,i:i+1],cache)[0])
err=(whole-torch.cat(steps,1)).abs().max().item();assert err<2e-6
assert cache.k.shape==(1,1,4,3) and cache.v.shape==(1,1,4,4)
expanded=a.expand_kv(cache.k,cache.v);assert expanded[0].shape==(1,2,4,6) and expanded[1].shape==(1,2,4,3)
record('latent_cache_prefill_decode_equivalence',max_abs_error=err,observed_cache_shapes=cache.observed,cache_is_adapter_not_DynamicCache=True)
q=torch.tensor([[[[1.,2.,3.,4.]]]]);c0=torch.ones(1,1,4);s0=torch.zeros_like(c0)
rot,_=mla['apply_rotary_pos_emb_interleave'](q,q,c0,s0)
assert torch.equal(rot,torch.tensor([[[[1.,3.,2.,4.]]]]))
standard,_=mla['apply_rotary_pos_emb'](q,q,c0,s0);assert not torch.equal(rot,standard)
record('interleaved_input_to_half_layout',zero_angle_output=rot.tolist(),wrong_layout_negative_control=True)

rope=env();load(OLD/'modeling_rope_utils.py',['_compute_yarn_parameters'],rope)
class ReadyRope(NS):
 def standardize_rope_params(self):pass # Already canonical fields; compatibility parser not tested.
medium=json.loads((S/'hf/Mistral-Medium-3.5-128B/config.json').read_text('utf8'))['text_config']
new=ReadyRope(**copy.deepcopy(medium));old=copy.deepcopy(new);old.rope_parameters['mscale_all_dim']=1.0
freq1,amp1=rope['_compute_yarn_parameters'](new);freq0,amp0=rope['_compute_yarn_parameters'](old)
assert torch.equal(freq1,freq0) and amp0==1. and math.isclose(amp1,1+.1*math.log(64))
small=json.loads((S/'hf/Mistral-Small-4-119B-2603/config.json').read_text('utf8'))['text_config'];small['rope_parameters']['partial_rotary_factor']=.5
sf,sa=rope['_compute_yarn_parameters'](ReadyRope(**small));assert sf.numel()==32 and sa==1.
scale=mla['yarn_apply_mscale'](small['rope_parameters'],128**-.5)
assert math.isclose(scale/(128**-.5),(1+.1*math.log(128))**2)
record('medium_config_fix_changes_rope_amplitude_not_frequencies',old_amplitude=amp0,new_amplitude=amp1,qk_product_ratio=amp1**2,small4_rotation_dims=sf.numel()*2,small4_separate_score_scale=scale,normalizer_stub=True)

def raiser(s):raise ValueError(s)
jenv=ImmutableSandboxedEnvironment();jenv.filters['tojson']=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'))
jenv.globals.update(raise_exception=raiser,strftime_now=lambda fmt:'2026-10-29')
def render(label,p,messages,**kw):
 text=jenv.from_string(p.read_text('utf8')).render(messages=messages,bos_token='<s>',eos_token='</s>',**kw)
 rendered.append(dict(case=label,source=rec(p),text=text));return text
sp=S/'hf/Mistral-Small-4-119B-2603/chat_template.jinja';mp=S/'hf/Mistral-Medium-3.5-128B/chat_template.jinja';lp=S/'hf/Mistral-Large-3-675B-Instruct-2512/chat_template.jinja'
base=[dict(role='user',content='算2+3')]
for p in [sp,mp]:
 high=render(p.parent.name+'-high',p,base,reasoning_effort='high');low=render(p.parent.name+'-none',p,base)
 assert '"reasoning_effort": "high"' in high and '"reasoning_effort": "none"' in low
 assert '{today}' in high and '{yesterday}' in high
 failures=[]
 for value in ['medium','low','invalid']:
  try:render('invalid-'+value,p,base,reasoning_effort=value)
  except ValueError as e:failures.append(str(e))
 assert len(failures)==3
record('reasoning_settings_and_literal_date_placeholders',accepted_modes=['none','high'],rejections=6)
lhi=render('large3-high-ignored',lp,base,reasoning_effort='high');lno=render('large3-default',lp,base)
assert lhi==lno and '[MODEL_SETTINGS]' not in lhi
image_msg=[dict(role='system',content='说明'),dict(role='user',content=[dict(type='text',text='图是什么'),dict(type='image_url',image_url={'url':'https://example.invalid/unused.png'})])]
shown=render('small4-image-order',sp,image_msg);assert '[INST][IMG]图是什么[/INST]' in shown
thinking=[*base,dict(role='assistant',content='结果',reasoning='演示推理文本')]
shown=render('small4-thinking',sp,thinking);assert '[THINK]演示推理文本[/THINK]结果</s>' in shown
try:render('duplicate-thinking',sp,[*base,dict(role='assistant',content=[dict(type='thinking',thinking='A')],reasoning='B')])
except ValueError:pass
else:raise AssertionError('Expected mutually exclusive reasoning representation')
record('large3_setting_ignored_and_modern_chunk_contracts',image_url_never_fetched=True)
oldp=S/'scoped-derivatives/embedded-template-e16746b40344d6c5.jinja'
full=[dict(role='system',content='KEEP_SYSTEM'),*base,dict(role='assistant',content='5')]
fulltext=render('2409-history-system-loss',oldp,full);pending=render('2409-last-user-system',oldp,full[:-1])
assert 'KEEP_SYSTEM' not in fulltext and 'KEEP_SYSTEM' in pending
callmsg=dict(role='assistant',content='',tool_calls=[dict(id='!!!!!!!!!',function=dict(name='f',arguments={}))])
idtext=render('2409-nine-nonalnum-accepted',oldp,[*base,callmsg]);assert '!!!!!!!!!' in idtext
for name in ['embedded-template-3c4ad5fa60dd8c7c.jinja','embedded-template-3934d199bfe5b6fa.jinja']:
 p=S/'scoped-derivatives'/name
 try:render('historical-tool-rejection',p,[*base,dict(role='tool',content='5')])
 except ValueError:pass
 else:raise AssertionError('Historical embedded template should reject tool role')
record('historical_template_boundaries',system_history_loss_reproduced=True,length_only_ID_check_reproduced=True,tool_role_rejections=2)

record('selected_model_card_arithmetic',infinite_generation_ratio=2.11/1.29,reduction_percent=(2.11-1.29)/2.11*100,strict_halving_false=1.29>2.11/2)
assert 1.29>2.11/2
result=dict(passed=True,groups=len(checks),checks=checks,definitions=definitions,root_calls=dict(calls),root_forward_count=sum(calls.values()),successful_template_renders=len(rendered),torch=torch.__version__,python=__import__('sys').version,full_model_forwards=0,weight_downloads=0,training_steps=0,GPU_calls=0,framework_installs=0,substitutions=['AST decorators stripped','eager dispatch only','SimpleNamespace config geometry','tiny concatenating cache adapter','canonical RoPE config no-op standardizer','deterministic Jinja date and JSON filter'],not_tested=['vLLM kernels/serving/Eagle fusion','full HF loading/generation/tokenizer encoding','native Medium image break/end semantics','quantized kernels','pretrained accuracy'])
(D/'cpu-checks-v1.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
(D/'template-renders-v1.json').write_text(json.dumps(rendered,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({k:result[k] for k in ['passed','groups','root_forward_count','successful_template_renders','full_model_forwards','training_steps','GPU_calls']}))
for x in inventory:
 if any(t in x['model'] for t in ['Small-4-119B-2603','Medium-3.5-128B','Large-3-675B-Instruct-2512']) and not any(t in x['model'] for t in ['NVFP4','BF16']):print(json.dumps({k:x[k] for k in ['model','total','active_body_per_token','active_with_both_IO_banks','KV_BF16_B1_256K_GiB']}))
