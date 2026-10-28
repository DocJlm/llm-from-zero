"""Bounded diagnostics of pinned adopted definitions, never pretrained inference.

Upstream definitions are extracted from ignored, SHA-verified Apache-2.0 sources.
Decorators/framework scaffolding are removed; explicit substitutes are reported.
No model download, service call, torchvision kernel or training is performed.
"""
from pathlib import Path
from types import SimpleNamespace as NS
from collections import Counter
import ast, copy, functools, hashlib, importlib.metadata, json, math, re
import torch
from torch import nn
from jinja2.sandbox import ImmutableSandboxedEnvironment

R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
T=S/'transformers/src/transformers';H=S/'hf'
torch.set_num_threads(2);torch.manual_seed(314159)
definitions=[];roots=Counter();checks=[]
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def record(name,**extra):checks.append({'name':name,'passed':True,**extra})
class Strip(ast.NodeTransformer):
 def visit_ClassDef(self,node):
  self.generic_visit(node);node.decorator_list=[];return node
 def visit_FunctionDef(self,node):
  self.generic_visit(node);node.decorator_list=[d for d in node.decorator_list if isinstance(d,ast.Name) and d.id in {'staticmethod','classmethod','property'}];return node
env={'torch':torch,'nn':nn,'math':math,'re':re,'wraps':functools.wraps,'ACT2FN':{'silu':nn.functional.silu,'gelu':nn.functional.gelu},
 'GradientCheckpointingLayer':nn.Module,'get_image_size':lambda shape,fmt=None:shape,
 'logger':NS(warning=lambda *a,**k:None,warning_once=lambda *a,**k:None)}
def load(rel,names,owner=None):
 p=T/rel;b=p.read_bytes();tree=ast.parse(b.decode())
 candidates=tree.body if owner is None else next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==owner).body
 nodes=[]
 for name in names:
  node=next(x for x in candidates if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name==name)
  definitions.append({'file':rec(p),'definition':(owner+'.' if owner else '')+name,'lines':[node.lineno,node.end_lineno]})
  nodes.append(Strip().visit(copy.deepcopy(node)))
 module=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),*nodes],type_ignores=[])
 exec(compile(ast.fix_missing_locations(module),str(p),'exec'),env)
 return [env[name] for name in names]

lm='models/ministral3/modeling_ministral3.py'
load(lm,['rotate_half','apply_rotary_pos_emb','repeat_kv','eager_attention_forward','get_llama_4_attn_scale','Ministral3Attention','Ministral3MLP','Ministral3RMSNorm'])
env['ALL_ATTENTION_FUNCTIONS']=NS(get_interface=lambda implementation,default:default)
LM={name:env[name] for name in ['Ministral3Attention','Ministral3MLP','Ministral3RMSNorm']}
lm_eager=env['eager_attention_forward']
load('modeling_rope_utils.py',['nested_rope_parameter_keys','standardize_rope_params','convert_rope_params_to_dict'],owner='RotaryEmbeddingConfigMixin')
class RopeConfig(NS):
 default_theta=10000.;default_rope_type='default';ignore_keys_at_rope_validation=set()
 nested_rope_parameter_keys=env['nested_rope_parameter_keys'];standardize_rope_params=env['standardize_rope_params'];convert_rope_params_to_dict=env['convert_rope_params_to_dict']
load('modeling_rope_utils.py',['_compute_yarn_parameters'])
mm='models/mistral3/modeling_mistral3.py'
load(mm,['Mistral3RMSNorm','Mistral3PatchMerger','Mistral3MultiModalProjector'])
MM={name:env[name] for name in ['Mistral3PatchMerger','Mistral3MultiModalProjector']}
placeholder=load(mm,['get_placeholder_mask'],owner='Mistral3Model')[0]
env['torch_compilable_check']=lambda condition,message: None if bool(condition) else (_ for _ in ()).throw(ValueError(message))
vis='models/pixtral/modeling_pixtral.py'
load(vis,['PixtralVisionRotaryEmbedding','PixtralMLP','PixtralRMSNorm','PixtralAttentionLayer','generate_block_attention_mask'])
# The vision Attention name is needed by its layer; its eager implementation has no GQA expansion.
load(vis,['eager_attention_forward','PixtralAttention'])
vision_eager=env['eager_attention_forward']
# Preserve separate global environments for the two Attention implementations.
vision_namespace=env.copy()
exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),
 Strip().visit(copy.deepcopy(next(x for x in ast.parse((T/vis).read_text('utf8')).body if isinstance(x,ast.ClassDef) and x.name=='PixtralAttention')))],type_ignores=[])),str(T/vis),'exec'),vision_namespace)
VisionAttention=vision_namespace['PixtralAttention']
env['eager_attention_forward']=lm_eager
get_resize=load('models/pixtral/image_processing_pixtral.py',['_num_image_tokens','get_resize_output_image_size'])[1]
pad=load('models/pixtral/image_processing_pixtral.py',['_pad_for_batching'],owner='PixtralImageProcessor')[0]
replace=load('models/pixtral/processing_pixtral.py',['replace_image_token'],owner='PixtralProcessor')[0]
tie=load('modeling_utils.py',['get_expanded_tied_weights_keys'],owner='PreTrainedModel')[0]
def call(label,module,*args,**kwargs):
 roots[label]+=1
 with torch.no_grad():return module(*args,**kwargs)

configs={p.parent.name:json.loads(p.read_bytes()) for p in H.glob('*/config.json')}
native={p.parent.name:json.loads(p.read_bytes()) for p in H.glob('*/params.json')}
assert len(configs)==9
for name,c in configs.items():
 t=c['text_config'];n=native[name]
 assert t['head_dim']==n['head_dim']==128 and t['num_attention_heads']==32 and t['num_key_value_heads']==8
 assert t['max_position_embeddings']==n['max_position_embeddings']==262144 and t['vocab_size']==131072
 assert t['rope_parameters']['factor']==16 and n['yarn']['apply_scale'] is False
 assert (t.get('tie_word_embeddings',False))==n['tied_embeddings']
 assert ('quantization_config' in c)==('-Instruct-' in name)
 if '-Instruct-' in name:
  assert c['quantization_config']['activation_scheme']=='static'
  assert set(c['quantization_config']['modules_to_not_convert'])=={'model.vision_tower','model.multi_modal_projector','lm_head'}
record('nine_variants_explicit_fields',variants=9,all_configured_context=262144,reasoning_paper_128K_conflict_open=True)

inventory={}
for size in ['3B','8B','14B']:
 c=configs[f'Ministral-3-{size}-Base-2512'];t=NS(**c['text_config']);t._attn_implementation='eager'
 d=t.hidden_size;hd=t.head_dim;q=t.num_attention_heads;k=t.num_key_value_heads;f=t.intermediate_size;L=t.num_hidden_layers;V=t.vocab_size
 with torch.device('meta'):
  attention=LM['Ministral3Attention'](t,0);mlp=LM['Ministral3MLP'](t);norm=LM['Ministral3RMSNorm'](d)
  mmc=NS(vision_config=NS(**c['vision_config']),text_config=t,spatial_merge_size=2,vision_feature_layer=-1,multimodal_projector_bias=False,projector_hidden_act='gelu')
  projector=MM['Mistral3MultiModalProjector'](mmc)
  vc=mmc.vision_config;va=VisionAttention(vc);vm=env['PixtralMLP'](vc);vn=env['PixtralRMSNorm'](vc.hidden_size)
  conv=nn.Conv2d(3,1024,14,stride=14,bias=False)
 count=lambda m:sum(p.numel() for p in m.parameters())
 attn_expected=2*d*q*hd+2*d*k*hd
 assert count(attention)==attn_expected and count(mlp)==3*d*f and count(norm)==d
 language=L*(attn_expected+3*d*f+2*d)+d+V*d*(1 if native[f'Ministral-3-{size}-Base-2512']['tied_embeddings'] else 2)
 vision=24*(count(va)+count(vm)+2*count(vn))+count(conv)+count(vn)
 proj=1024+4*1024**2+1024*d+d*d
 assert count(projector)==proj
 inventory[size]={'language':language,'vision':vision,'projector':proj,'total':language+vision+proj,
  'attention_inner_width':q*hd,'residual_width':d,'BF16_weight_bytes':2*(language+vision+proj),'KV_B1_BF16_256K_GiB':2*L*k*hd*262144*2/(1024**3)}
assert inventory['3B']['attention_inner_width']!=inventory['3B']['residual_width'] and inventory['14B']['attention_inner_width']!=inventory['14B']['residual_width']
record('native_parameter_inventory_verified_with_meta_blocks',models=inventory,full_model_constructed=False,vision_report_410M_is_approximation=True)

freqs={}
for size in ['3B','8B','14B']:
 c=RopeConfig(**copy.deepcopy(configs[f'Ministral-3-{size}-Base-2512']['text_config']))
 actual,amp=env['_compute_yarn_parameters'](c)
 theta=c.rope_parameters['rope_theta'];dim=128;orig=16384;factor=16
 lower=max(math.floor(dim*math.log(orig/(32*2*math.pi))/(2*math.log(theta))),0)
 upper=min(math.ceil(dim*math.log(orig/(2*math.pi))/(2*math.log(theta))),dim-1)
 expected=[]
 for i in range(64):
  ramp=min(1,max(0,(i-lower)/(upper-lower)))
  expected.append(theta**(-2*i/dim)*((1-ramp)+ramp/factor))
 torch.testing.assert_close(actual,torch.tensor(expected),rtol=2e-6,atol=1e-8)
 assert amp==1.0 and torch.all(actual>0)
 freqs[size]={'lower':lower,'upper':upper,'attention_amplitude':amp,'frequency_count':len(actual)}
record('YaRN_frequency_reference',models=freqs,coordinates=192,sequence_length_unused=True)

pos=torch.tensor([[0,16383,16384,32767,32768,131071,131072,262143]])
scale=env['get_llama_4_attn_scale'](pos,.1,16384)
expected=torch.tensor([1+.1*math.log1p(int(p)//16384) for p in pos[0]],dtype=scale.dtype)
torch.testing.assert_close(scale.flatten(),expected)
assert scale.shape==(1,1,8,1) and scale.flatten()[0]==scale.flatten()[1]
record('position_temperature_step_boundaries',positions=pos.tolist()[0],query_multiplier=scale.flatten().tolist(),applies_to='Q only after RoPE')

class AppendCache:
 def __init__(self):self.k=None;self.v=None
 def update(self,k,v,index):
  self.k=k if self.k is None else torch.cat([self.k,k],dim=-2)
  self.v=v if self.v is None else torch.cat([self.v,v],dim=-2)
  return self.k,self.v
attention_errors=[]
for width in [12,20]:
 c=NS(hidden_size=width,num_attention_heads=4,num_key_value_heads=2,head_dim=4,attention_dropout=0.,_attn_implementation='eager',
  rope_parameters={'llama_4_scaling_beta':.1,'original_max_position_embeddings':16384},sliding_window=None)
 module=LM['Ministral3Attention'](c,0).eval();x=torch.randn(2,5,width);positions=torch.arange(16382,16387).unsqueeze(0)
 angles=positions[...,None].float()*torch.tensor([1.,.01]);angles=torch.cat([angles,angles],dim=-1);cs=(angles.cos(),angles.sin())
 mask=torch.where(torch.arange(5)[None,:]<=torch.arange(5)[:,None],0.,float('-inf'))[None,None]
 full=call('text_attention',module,x,cs,mask,positions)[0]
 cache=AppendCache();chunks=[]
 for a,b in [(0,3),(3,4),(4,5)]:
  y=call('text_attention',module,x[:,a:b],(cs[0][:,a:b],cs[1][:,a:b]),mask[:,:,a:b,:b],positions[:,a:b],past_key_values=cache)[0];chunks.append(y)
 inc=torch.cat(chunks,dim=1);torch.testing.assert_close(full,inc,atol=2e-6,rtol=2e-5)
 assert cache.k.shape==(2,2,5,4) and full.shape==(2,5,width)
 attention_errors.append(float((full-inc).abs().max()))
record('small_GQA_full_vs_chunked',residual_widths=[12,20],root_forwards=8,max_errors=attention_errors,cache_substitute='AppendCache, not DynamicCache',mask_supplied_explicitly=True)

vc=RopeConfig(hidden_size=8,num_attention_heads=2,head_dim=4,rope_parameters={'rope_type':'default','rope_theta':10000.})
vc.default_rope_type='axial';vc.standardize_rope_params();assert vc.rope_parameters['rope_type']=='axial'
rope=env['PixtralVisionRotaryEmbedding'](vc)
positions=torch.tensor([[0,0],[0,1],[1,0],[1,1],[0,0],[0,1]])
cos,sin=call('vision_axial_rope',rope,torch.zeros(1,6,8),positions)
manual_angles=torch.stack([positions[:,0].float(),positions[:,1].float()*.01],dim=-1).repeat(1,2)
torch.testing.assert_close(cos,manual_angles.cos());torch.testing.assert_close(sin,manual_angles.sin())
assert torch.equal(cos[0],cos[4])
record('vision_axial_RoPE_and_legacy_normalization',positions=6,legacy_default_becomes='axial')

vc=NS(hidden_size=8,num_attention_heads=2,attention_dropout=0.,_attn_implementation='eager')
vision=VisionAttention(vc).eval();x=torch.randn(1,6,8);mask=env['generate_block_attention_mask']([4,2],x)
y=call('vision_attention',vision,x,attention_mask=mask,position_embeddings=(cos,sin))[0]
changed=x.clone();changed[:,4:]+=100
z=call('vision_attention',vision,changed,attention_mask=mask,position_embeddings=(cos,sin))[0]
torch.testing.assert_close(y[:,:4],z[:,:4]);assert not torch.allclose(y[:,4:],z[:,4:])
assert torch.all(mask[0,0,:4,4:]<0) and mask[0,0,0,3]==0
record('packed_images_do_not_cross_attend',image_patch_counts=[4,2],root_forwards=2,within_image_bidirectional=True)

mc=NS(vision_config=NS(hidden_size=3,patch_size=2),text_config=NS(hidden_size=5,rms_norm_eps=1e-5),
 spatial_merge_size=2,vision_feature_layer=-1,multimodal_projector_bias=False,projector_hidden_act='gelu')
merger=MM['Mistral3PatchMerger'](mc);features=torch.arange(24*3,dtype=torch.float).reshape(24,3)/100
actual=call('patch_merger',merger,features,[(8,12)])
grid=features.reshape(4,6,3);patches=[]
for h in range(0,4,2):
 for w in range(0,6,2):patches.append(torch.stack([grid[h+dh,w+dw,ch] for ch in range(3) for dh in range(2) for dw in range(2)]))
manual=torch.stack(patches)@merger.merging_layer.weight.T
torch.testing.assert_close(actual,manual)
projector=MM['Mistral3MultiModalProjector'](mc).eval()
combined=call('multimodal_projector',projector,torch.cat([features,features[:8]]),[(8,12),(4,8)])
separate=torch.cat([call('multimodal_projector',projector,features,[(8,12)]),call('multimodal_projector',projector,features[:8],[(4,8)])])
torch.testing.assert_close(combined,separate)
record('patch_merge_channel_order_and_projector',merged_patches=6,projector_images=[6,2],root_forwards=4)

shapes=[(1,1),(27,29),(28,28),(224,448),(1540,1540),(2000,1000),(1,2000),(2000,1)]
processed=[];obj=NS(patch_size=14,spatial_merge_size=2,image_token='[IMG]',image_break_token='[IMG_BREAK]',image_end_token='[IMG_END]')
for shape in shapes:
 out=get_resize(shape,(1540,1540),(28,28));assert all(n%28==0 for n in out)
 if min(out)==0:
  processed.append({'input':shape,'resized':out,'status':'zero_dimension_edge_requires_input_guard'});continue
 text=replace(obj,{'image_sizes':[out]},0)
 h,w=[n//28 for n in out]
 assert text.count('[IMG]')==h*w and text.count('[IMG_BREAK]')==h-1 and text.count('[IMG_END]')==1
 processed.append({'input':shape,'resized':out,'image_vectors':h*w,'language_tokens':h*(w+1)})
record('image_geometry_and_row_separators',cases=processed,resize_kernel_executed=False)

a=torch.ones(3,2,4);b=torch.full((3,4,2),2.)
padded=pad(None,[a,b],[(2,4),(4,2)])
assert padded.shape==(2,3,4,4) and torch.equal(padded[0,:,:2],a) and torch.count_nonzero(padded[0,:,2:])==0
ids=torch.tensor([[5,10,12,10,13]]);emb=torch.zeros(1,5,3);img=torch.arange(6.).reshape(2,3)
mask=placeholder(NS(config=NS(image_token_id=10)),ids,emb,img)
out=emb.masked_scatter(mask,img);assert torch.equal(out[0,1],img[0]) and torch.equal(out[0,3],img[1]) and out[0,2].sum()==0
try:placeholder(NS(config=NS(image_token_id=10)),ids,emb,torch.zeros(3,3));raise AssertionError('missing rejection')
except ValueError:pass
record('padding_and_placeholder_count',wrong_feature_count_rejected=True,separator_embedding_preserved=True)

mapping={'lm_head.weight':'model.language_model.embed_tokens.weight'}
actual_ties={}
for name,c in configs.items():
 # Explicitly model the read class default, not the full config constructor or loader.
 wrapper_flag=c.get('tie_word_embeddings',True)
 actual=tie(NS(config=NS(tie_word_embeddings=wrapper_flag),_tied_weights_keys=mapping),False)
 assert bool(actual)==wrapper_flag
 actual_ties[name]={'read_outer_default_or_field':wrapper_flag,'native_tied_embeddings':native[name]['tied_embeddings']}
assert sum(x['read_outer_default_or_field']!=x['native_tied_embeddings'] for x in actual_ties.values())==4
record('outer_tie_flag_resolution_boundary',variants=actual_ties,full_config_and_checkpoint_loader_executed=False,
 note='8B/14B Base/Reasoning missing outer field; loading code may decline tying if both checkpoint values differ. No tensor-value claim.')

def fail(message):raise ValueError(message)
jinja=ImmutableSandboxedEnvironment();jinja.globals['raise_exception']=fail
jinja.filters['tojson']=lambda obj:json.dumps(obj,ensure_ascii=False,separators=(',',':'))
templates={}
for p in H.glob('*/chat_template.jinja'):
 templates[p.parent.name]=jinja.from_string(p.read_text('utf8'))
def render(kind,messages,tools=None):
 roots['template_render']+=1
 return templates['Ministral-3-3B-'+kind+'-2512'].render(messages=messages,tools=tools,bos_token='<s>',eos_token='</s>')
base=[{'role':'system','content':'研究测试占位'}, {'role':'user','content':'A'}]
assert render('Instruct',base).endswith('[INST]A[/INST]')
assert '[INST]A\n\nB[/INST]' in render('Instruct',base+[{'role':'user','content':'B'}])
assert '[IMG]问图' in render('Instruct',[base[0],{'role':'user','content':[{'type':'text','text':'问图'},{'type':'image_url','image_url':{'url':'https://example.invalid/image'}}]}])
assert '{today}' in render('Instruct',[{'role':'user','content':'date'}])
toolmsg=base+[{'role':'assistant','content':None,'tool_calls':[{'id':'test00001','function':{'name':'calc','arguments':{'a':1}}}]},{'role':'tool','tool_call_id':'test00001','content':'1'}]
encoded=render('Instruct',toolmsg,[{'type':'function','function':{'name':'calc'}}]);assert 'test00001' not in encoded and '[ARGS]{"a":1}' in encoded
assert encoded.count('[AVAILABLE_TOOLS]')==1
thinking=base+[{'role':'assistant','content':'answer','reasoning_content':'fictional scratch'}]
assert '[THINK]fictional scratch[/THINK]answer' in render('Reasoning',thinking)
assert '[THINK]open' in render('Reasoning',base+[{'role':'assistant','content':[{'type':'thinking','thinking':'open','closed':False}]}])
negative=[('Instruct',[]),('Instruct',[{'role':'tool','content':'x'}]),('Instruct',base+[{'role':'assistant','content':''}]),
 ('Instruct',[base[0],{'role':'user','content':[{'type':'audio','audio':'x'}]}]),
 ('Reasoning',base+[{'role':'assistant','content':[{'type':'thinking','thinking':'a'}],'reasoning':'b'}])]
rejects=[]
for kind,msg in negative:
 try:render(kind,msg);rejects.append(False)
 except Exception as e:rejects.append(type(e).__name__)
assert all(rejects)
record('pinned_chat_templates',templates=6,positive_cases=7,negative_cases=5,negative_results=rejects,tokenizer_or_model_run=False)

cards={p.parent.name:p.read_text('utf8') for p in H.glob('*/README.md')}
assert 'vllm serve mistralai/Ministral-3-8B-Instruct-2512' in cards['Ministral-3-8B-Base-2512']
assert 'return str(eval(expression))' in cards['Ministral-3-3B-Instruct-2512']
calls=['rewrite','calculator'];results=['42'];bad=list(zip(calls,results));assert bad==[('rewrite','42')]
context=262144;input_tokens=100;requested_output=262144;assert input_tokens+requested_output>context
record('card_example_counterexamples',wrong_result_pair=bad,input_tokens=input_tokens,requested_output=requested_output,
 fits_configured_context=False,eval_executed=False,network_example_executed=False)

assert len(checks)==13
result={'passed':True,'groups':len(checks),'checks':checks,'root_calls':dict(roots),'loaded_definitions':definitions,
 'environment':{'python':__import__('sys').version,'torch':torch.__version__,'jinja2':importlib.metadata.version('jinja2'),'device':'CPU'},
 'substitutions':['Framework and hub decorators removed; nn.Module replaces GradientCheckpointingLayer when defining vision layer',
 'SimpleNamespace supplies explicit config fields; full Transformers config/model loading not executed',
 'AppendCache replaces DynamicCache; actual eager attention with an explicit causal mask is used',
 'get_image_size receives a dimension tuple; no image resize kernel executed',
 'torch_compilable_check uses immediate ValueError; no graph compiler or tokenizer runtime',
 'Jinja sandbox uses explicit tojson/raise_exception helpers; model protocol output only'],
 'full_model_forwards':0,'pretrained_weights':0,'training_steps':0,'GPU_calls':0,'new_dependencies':0,
 'source_file':rec(Path(__file__)),'scope':'Bounded extracted definitions, small random blocks, metadata arithmetic and template diagnostics; no benchmark reproduction.'}
with (D/'cpu-checks-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
print(json.dumps({'passed':True,'groups':len(checks),'root_calls':dict(roots),'loaded_definitions':len(definitions),'inventory':inventory}))
