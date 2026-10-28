"""Pinned-source CPU probes, with substitutions recorded. No backend installation.

These inspect configuration plumbing, scalar/shape logic and selected native
functions. They are not vLLM server, custom kernel or pretrained-model tests.
"""
from pathlib import Path
from types import SimpleNamespace as NS
from dataclasses import dataclass
import ast,copy,hashlib,json,math
import numpy as np
from PIL import Image
import torch
from torch import nn
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references'/D.name
OLD=R/'.references/mistral-general-adopted-v1';V=S/'vllm/vllm';C=S/'mistral-common/src/mistral_common/tokens/tokenizers'
torch.set_num_threads(2);torch.manual_seed(20261029)
defs=[];checks=[];module_roots=0
def rec(p):
 b=p.read_bytes();return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def record(name,**kw):checks.append(dict(name=name,passed=True,**kw))
class Strip(ast.NodeTransformer):
 def visit_ClassDef(self,n):
  self.generic_visit(n);n.decorator_list=[x for x in n.decorator_list if isinstance(x,ast.Name) and x.id=='dataclass'];return n
 def visit_FunctionDef(self,n):
  self.generic_visit(n);n.decorator_list=[x for x in n.decorator_list if isinstance(x,ast.Name) and x.id in ['staticmethod','classmethod','property']];return n
def load(p,names,e,owner=None):
 tree=ast.parse(p.read_text('utf8'));body=tree.body if owner is None else next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==owner).body
 nodes=[]
 for name in names:
  n=next(n for n in body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name==name)
  defs.append({**rec(p),'definition':(owner+'.' if owner else '')+name,'lines':[n.lineno,n.end_lineno]});nodes.append(Strip().visit(copy.deepcopy(n)))
 mod=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),*nodes],type_ignores=[])
 exec(compile(ast.fix_missing_locations(mod),str(p),'exec'),e)
log=NS(info=lambda *a,**kw:None,debug=lambda *a,**kw:None,warning=lambda *a,**kw:None)
class Config(NS):
 @classmethod
 def from_dict(cls,d):return cls(**d)
e={'torch':torch,'nn':nn,'math':math,'np':np,'dataclass':dataclass,'PreTrainedConfig':Config,'logger':log}
adapter=OLD/'vllm/vllm/transformers_utils/configs/mistral.py'
names=[n.name for n in ast.parse(adapter.read_text('utf8')).body if isinstance(n,ast.FunctionDef)]
load(adapter,names,e)
models=['Mistral-Small-4-119B-2603','Mistral-Medium-3.5-128B','Mistral-Large-3-675B-Instruct-2512','Mistral-Small-4-119B-2603-eagle','Mistral-Medium-3.5-128B-EAGLE','Mistral-Large-3-675B-Instruct-2512-Eagle']
native={name:json.loads((OLD/'hf'/name/'params.json').read_text('utf8')) for name in models}
adapted={name:e['adapt_config_dict'](copy.deepcopy(n),{}) for name,n in native.items()}
matrix=[]
for name,config in adapted.items():
 text=getattr(config,'text_config',config)
 matrix.append(dict(model=name,wrapper=config.architectures,text=text.architectures,layers=text.num_hidden_layers,rope=text.rope_parameters,first_k_dense=getattr(text,'first_k_dense_replace',None),scoring=getattr(text,'scoring_func',None)))
assert adapted[models[0]].text_config.architectures==['MistralLarge3ForCausalLM']
assert adapted[models[1]].text_config.architectures==['MistralForCausalLM']
small_draft=adapted[models[3]];assert small_draft.first_k_dense_replace==small_draft.num_hidden_layers==2
assert small_draft.n_routed_experts==1 and small_draft.topk_method is None
shift=36;assert all(i+shift<small_draft.first_k_dense_replace+shift for i in range(2))
assert all(i+shift>=small_draft.first_k_dense_replace for i in range(2))
record('six_native_configuration_paths',models=matrix,dense_draft_offset_negative_control=True,config_factory_is_namespace_stub=True)

# Execute the exact native MLA branch statements, recording get_rope construction.
rope_env={'torch':torch,'math':math,'_ROPE_DICT':{}}
class Spy:
 def __init__(self,*args,**kwargs):self.args=args;self.kwargs=kwargs;self.kind=type(self).__name__
for name in ['RotaryEmbedding','YaRNScalingRotaryEmbedding','DeepseekScalingRotaryEmbedding','DeepseekV4ScalingRotaryEmbedding']:
 rope_env[name]=type(name,(Spy,),{})
load(V/'model_executor/layers/rotary_embedding/__init__.py',['get_rope'],rope_env)
p=OLD/'vllm/vllm/model_executor/models/deepseek_v2.py';tree=ast.parse(p.read_text('utf8'))
owner=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='DeepseekV2MLAAttention');init=next(n for n in owner.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
selected=[]
for n in init.body:
 if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Attribute) and n.targets[0].attr in ['scaling','rotary_emb']:selected.append(n)
 elif isinstance(n,ast.If) and 'config.rope_parameters' in ast.unparse(n.test):selected.append(n)
assert len(selected)==4
defs.append({**rec(p),'definition':'DeepseekV2MLAAttention.__init__ selected RoPE statements','ranges':[[n.lineno,n.end_lineno] for n in selected],'kind':'AST_fragment_not_full_constructor'})
load(p,['yarn_get_mscale'],rope_env)
probe=ast.parse('def probe(self, config, qk_rope_head_dim, max_position_embeddings):\n pass').body[0];probe.body=copy.deepcopy(selected)
exec(compile(ast.fix_missing_locations(ast.Module(body=[probe],type_ignores=[])),str(p),'exec'),rope_env)

class NoCacheBase(nn.Module):
 def enabled(self):return False
 def __init__(self,head_size,rotary_dim,max_position_embeddings,base,is_neox_style,dtype,**kwargs):
  super().__init__();self.head_size=head_size;self.rotary_dim=rotary_dim;self.max_position_embeddings=max_position_embeddings;self.base=base;self.is_neox_style=is_neox_style;self.dtype=dtype
actual={'torch':torch,'nn':nn,'math':math,'RotaryEmbeddingBase':NoCacheBase,'RotaryEmbedding':NoCacheBase,'current_platform':NS(is_cuda=lambda:False),'has_flashinfer':lambda:False}
load(V/'model_executor/layers/rotary_embedding/common.py',['rotate_gptj','rotate_neox','yarn_get_mscale','yarn_find_correction_dim','yarn_find_correction_range','yarn_linear_ramp_mask'],actual)
load(V/'model_executor/layers/rotary_embedding/deepseek_scaling_rope.py',['DeepseekScalingRotaryEmbedding'],actual)
load(V/'model_executor/layers/rotary_embedding/yarn_scaling_rope.py',['YaRNScalingRotaryEmbedding'],actual)
hf={'torch':torch,'math':math}
load(R/'.references/ministral3-adopted-v1/transformers/src/transformers/modeling_rope_utils.py',['_compute_yarn_parameters'],hf)
load(OLD/'transformers/src/transformers/models/mistral4/modeling_mistral4.py',['yarn_get_mscale','yarn_apply_mscale','apply_rotary_pos_emb_interleave','get_llama_4_attn_scale'],hf)
class CanonicalRope(NS):
 def standardize_rope_params(self):pass
rope_rows=[]
for name in models[:2]:
 n=native[name];text=copy.deepcopy(adapted[name].text_config)
 if n.get('qk_nope_head_dim'):
  target=NS(qk_head_dim=n['qk_nope_head_dim']+n['qk_rope_head_dim'])
  rope_env['probe'](target,text,n['qk_rope_head_dim'],n['max_position_embeddings']);ctor=target.rotary_emb;native_score=target.scaling
 else:
  ctor=rope_env['get_rope'](n['head_dim'],n['max_position_embeddings'],True,text.rope_parameters);native_score=n['head_dim']**-.5
 real=actual[ctor.kind](*ctor.args,**ctor.kwargs);nf=real._compute_inv_freq(real.scaling_factor)
 h=json.loads((OLD/'hf'/name/'config.json').read_text('utf8'))['text_config'];h=copy.deepcopy(h)
 if n.get('qk_nope_head_dim'):h['rope_parameters']['partial_rotary_factor']=n['qk_rope_head_dim']/h['head_dim']
 hf_freq,hf_amp=hf['_compute_yarn_parameters'](CanonicalRope(**h))
 assert torch.allclose(nf,hf_freq,rtol=1e-6,atol=1e-9)
 hf_score=hf['yarn_apply_mscale'](h['rope_parameters'],h['head_dim']**-.5) if n.get('qk_nope_head_dim') else h['head_dim']**-.5
 rope_rows.append(dict(model=name,native_dispatch=ctor.kind,native_rope_type_after_branch=text.rope_parameters['rope_type'],native_cos_sin_amplitude=real.mscale,HF_cos_sin_amplitude=hf_amp,native_score_scale=native_score,HF_score_scale=hf_score,HF_to_native_score_ratio=hf_score/native_score,max_inv_freq_error=(nf-hf_freq).abs().max().item()))
assert math.isclose(rope_rows[0]['HF_to_native_score_ratio'],(1+.1*math.log(128))**2)
assert math.isclose(rope_rows[1]['native_cos_sin_amplitude'],rope_rows[1]['HF_cos_sin_amplitude'])
record('HF_native_RoPE_literal_paths',rows=rope_rows,full_pretrained_equivalence_not_claimed=True,cache_base_substituted_to_avoid_large_allocation=True)

# Same RoPE rotation may use different output ordering; compare after permutation.
q=torch.randn(3,2,4);k=torch.randn(3,1,4);pos=torch.arange(3);freq=torch.tensor([1.,.1]);a=pos[:,None]*freq
cache=torch.cat([a.cos(),a.sin()],-1)
vq,vk=actual['DeepseekScalingRotaryEmbedding'].forward_static(pos,q,k,4,4,cache,False)
hq,hk=hf['apply_rotary_pos_emb_interleave'](q.transpose(0,1)[None],k.transpose(0,1)[None],torch.cat([a.cos(),a.cos()],-1)[None],torch.cat([a.sin(),a.sin()],-1)[None])
perm=[0,2,1,3]
assert torch.allclose(vq[...,perm],hq[0].transpose(0,1)) and torch.allclose(vk[...,perm],hk[0].transpose(0,1))
assert not torch.allclose(vq,hq[0].transpose(0,1))
load(OLD/'vllm/vllm/model_executor/models/deepseek_v2.py',['_get_llama_4_scaling'],actual)
positions=torch.tensor([0,8191,8192,16384,262143])
native_temp=actual['_get_llama_4_scaling'](8192,.1,positions).flatten();hf_temp=hf['get_llama_4_attn_scale'](positions[None],.1,8192).flatten();assert torch.equal(native_temp,hf_temp)
record('rotary_layout_and_query_temperature',output_permutation=perm,positions=positions.tolist(),query_factors=native_temp.tolist())

# Native image IDs come from the pinned tokenizer file, not model params.
img_env={'np':np,'Image':Image,'dataclass':dataclass}
load(C/'image.py',['ImageEncoding','SpecialImageIDs','ImageConfig','ImageEncoder'],img_env)
token_data=json.loads((S/'hf/Mistral-Medium-3.5-128B/tekken.json').read_text('utf8'))
reverse={x['token_str']:x['rank'] for x in token_data['special_tokens']}
load(C/'tekken.py',['get_special_token'],img_env,owner='Tekkenizer')
tokenizer=NS(_special_tokens_reverse_vocab=reverse);tokenizer.get_special_token=lambda s:img_env['get_special_token'](tokenizer,s)
img_env['SpecialTokens']=NS(img=NS(value='[IMG]'),img_break=NS(value='[IMG_BREAK]'),img_end=NS(value='[IMG_END]'))
load(C/'mistral.py',['load_image_encoder'],img_env)
encoder=img_env['load_image_encoder'](img_env['ImageConfig'](**token_data['image']),tokenizer)
assert vars(encoder.special_ids)=={'img':10,'img_break':12,'img_end':13}
assert native[models[1]]['vision_encoder']['image_break_token_id']==-1
img_env['image_from_chunk']=lambda x:x
img_env['transform_image']=lambda im,size:np.zeros((3,size[1],size[0]),np.float32)
encoding=encoder(Image.new('RGB',(55,29)));assert encoding.tokens==[10,10,12,10,10,13]
assert encoding.image.shape==(3,56,56)
maxgrid=encoder._image_to_num_tokens(NS(size=(1540,1540)));assert maxgrid==(55,55)
hfgrid={'math':math,'Mistral3Config':Config}
load(OLD/'vllm/vllm/model_executor/models/mistral3.py',['get_patch_grid_size'],hfgrid,owner='Mistral3HFEncoderInfo')
fake=NS(get_image_size=lambda:1540,hf_config=Config(spatial_merge_size=2),vision_config=NS(patch_size=14))
boundary=NS(size=(1550,29));ng=encoder._image_to_num_tokens(boundary);hg=hfgrid['get_patch_grid_size'](fake,image_width=1550,image_height=29)
assert ng==(55,2) and hg==(55,1)
record('native_image_ID_and_grid_contract',IDs=vars(encoder.special_ids),small_tokens=encoding.tokens,max_image_feature_tokens=55*55,max_image_sequence_tokens=55*56,resize_boundary={'image':[1550,29],'native_round_grid':ng,'vLLM_HF_floor_grid':hg},pixel_transform_stub=True,complete_tokenizer_encoding=False)

# Actual patch merge on two in-memory feature grids, independently enumerated.
merge_env={'torch':torch,'nn':nn}
load(OLD/'vllm/vllm/model_executor/models/mistral3.py',['Mistral3PatchMerger'],merge_env)
merger=merge_env['Mistral3PatchMerger'](3,2,14)
with torch.no_grad():merger.merging_layer.weight.copy_(torch.arange(36,dtype=torch.float).view(3,12)/36)
features=torch.arange(72,dtype=torch.float).reshape(24,3)/72
with torch.no_grad():merged=merger(features,[(56,56),(28,56)])
module_roots+=1;patches=[];offset=0
for height,width in [(4,4),(2,4)]:
 grid=features[offset:offset+height*width].reshape(height,width,3);offset+=height*width
 for y in range(0,height,2):
  for x in range(0,width,2):patches.append(torch.stack([grid[y+dy,x+dx,ch] for ch in range(3) for dy in range(2) for dx in range(2)]))
expected=torch.stack(patches)@merger.merging_layer.weight.T
assert merged.shape==(6,3) and torch.allclose(merged,expected)
record('patch_merge_spatial_order',images=2,premerge_features=24,postmerge_features=6,max_abs_error=(merged-expected).abs().max().item())

# Check exact q/k weight permutation without loading any pretrained weights.
remap={'torch':torch}
p=OLD/'vllm/vllm/model_executor/models/mistral.py';tree=ast.parse(p.read_text('utf8'));cl=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='MistralForCausalLM')
mapping=ast.literal_eval(next(x for x in cl.body if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id=='mistral_mapping').value)
load(p,['maybe_remap_mistral'],remap,owner='MistralForCausalLM')
self=NS(config=NS(head_dim=4,num_attention_heads=2,num_key_value_heads=1,hidden_size=8),mistral_mapping=mapping)
weight=torch.arange(64).reshape(8,8);name,out=remap['maybe_remap_mistral'](self,'layers.0.attention.wq.weight',weight)
assert name=='model.layers.0.self_attn.q_proj.weight' and torch.equal(out,weight[[0,2,1,3,4,6,5,7]])
_,scale=remap['maybe_remap_mistral'](self,'layers.0.attention.wq.qscale_weight',torch.tensor([2.]));assert scale.item()==2.
record('native_QK_weight_layout_mapping',mapped_name=name,row_order=[0,2,1,3,4,6,5,7],scalar_quant_scale_preserved=True)

# Execute only the exact two shared-IO methods with small modules and PP stub.
share={'torch':torch,'nn':nn,'logger':log,'get_pp_group':lambda:NS(world_size=1)}
load(V/'v1/spec_decode/llm_base_proposer.py',['_maybe_share_embeddings','_maybe_share_lm_head'],share,owner='SpecDecodeBaseProposer')
target=NS(model=nn.Module(),lm_head=nn.Linear(4,8,bias=False));target.model.embed_tokens=nn.Embedding(8,4)
draft=NS(model=nn.Module(),lm_head=nn.Linear(4,8,bias=False));draft.model.embed_tokens=nn.Embedding(8,4)
proposer=NS(model=draft,vllm_config=NS(speculative_config=None),use_local_argmax_reduction=False)
share['_maybe_share_embeddings'](proposer,target);share['_maybe_share_lm_head'](proposer,target)
assert draft.model.embed_tokens is target.model.embed_tokens and draft.lm_head is target.lm_head
other=NS(model=nn.Module(),has_own_embed_tokens=False);other.model.embed_tokens=nn.Embedding(8,3)
share['_maybe_share_embeddings'](NS(model=other),target);assert other.model.embed_tokens is not target.model.embed_tokens
record('draft_IO_aliasing_and_width_guard',actual_tensor_identity_shared=True,mismatched_width_not_shared=True,weights_are_small_random_fixtures=True)

draft_counts=[]
for name in models[3:]:
 n=native[name];H=n['dim'];L=n['n_layers'];m=n.get('moe')
 if n.get('kv_lora_rank'):
  qr=n['q_lora_rank'];kr=n['kv_lora_rank'];rd=n['qk_rope_head_dim'];nd=n['qk_nope_head_dim'];vd=n['v_head_dim'];heads=n['n_heads']
  attention=H*qr+qr+qr*heads*(nd+rd)+H*(kr+rd)+kr+kr*heads*(nd+vd)+heads*vd*H;cache=kr+rd
 else:attention=2*H*n['head_dim']*(n['n_heads']+n['n_kv_heads']);cache=2*n['n_kv_heads']*n['head_dim']
 ffn=3*H*m['expert_hidden_dim']*(m['num_experts']+m['num_shared_experts'])+H*m['num_experts'] if m else 3*H*n['hidden_dim']
 extra=L*(attention+ffn+2*H)+2*H*H+H
 draft_counts.append(dict(model=name,layers=L,additional_parameters_excluding_shared_IO=extra,fusion_2H_to_H=2*H*H,KV_elements_per_token_all_draft_layers=L*cache,configured_max_position=n['max_position_embeddings'],runtime_limit_must_be_recorded_separately=True,parameter_geometry_estimate_not_loaded_weight_count=True))
record('three_draft_geometry_accounts',rows=draft_counts)
out={'passed':True,'groups':len(checks),'checks':checks,'definitions':defs,'small_neural_module_root_forwards':module_roots,'complete_backend_runs':0,'complete_tokenizer_encodes':0,'pretrained_weights_loaded':0,'full_model_forwards':0,'training_steps':0,'GPU_calls':0,'dependency_installs':0,'substitutions':['AST decorators removed','PreTrainedConfig namespace factory','get_rope constructor spies','NoCacheBase avoids large lookup cache allocation','image_from_chunk direct in-memory PIL','image resize/normalization replaced by zero array for token-layout probe','PP world_size1 and minimal proposer fixtures','HF already-canonical RoPE standardization no-op']}
(D/'cpu-checks-v1.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print(json.dumps({k:out[k] for k in ['passed','groups','small_neural_module_root_forwards','full_model_forwards','training_steps','GPU_calls']}));print(json.dumps(rope_rows));print(json.dumps(draft_counts))
