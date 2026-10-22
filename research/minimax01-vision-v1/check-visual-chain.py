"""Real processor + selected unchanged visual classes, CPU attention reference adapter, capture-only language endpoint."""
from runtime import R,D,C,load
import ast,copy,hashlib,json,math,traceback,types
from typing import Optional,Tuple,Union,List
import torch,numpy as np
from torch import nn
from torch.nn import functional as F
from PIL import Image
from transformers import GPT2TokenizerFast
from transformers.activations import ACT2FN
from transformers.modeling_outputs import BaseModelOutput,BaseModelOutputWithPooling,MoeCausalLMOutputWithPast
from transformers.image_processing_utils import select_best_resolution
torch.set_num_threads(1);torch.manual_seed(13603)
out=D/'visual-chain.json';assert not out.exists()
clip_path=C/'modeling_clip.py';tree=ast.parse(clip_path.read_text(encoding='utf8'))
names={'CLIPVisionEmbeddings','VisionFlashAttention2','CLIPMLP','CLIPEncoderLayer','CLIPEncoder','CLIPVisionTransformer'}
nodes=[copy.deepcopy(n) for n in tree.body if isinstance(n,ast.ClassDef) and n.name in names]
for node in nodes:
 node.decorator_list=[]
 for n in node.body:
  if isinstance(n,ast.FunctionDef):n.decorator_list=[]
ns=dict(torch=torch,nn=nn,F=F,Optional=Optional,Tuple=Tuple,Union=Union,List=List,ACT2FN=ACT2FN,CLIPVisionConfig=types.SimpleNamespace,BaseModelOutput=BaseModelOutput,BaseModelOutputWithPooling=BaseModelOutputWithPooling,flash_attn_varlen_func=None)
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(clip_path),'exec'),ns)
vc=types.SimpleNamespace(hidden_size=8,intermediate_size=12,num_hidden_layers=1,num_attention_heads=2,num_channels=3,image_size=336,patch_size=14,hidden_act='gelu',layer_norm_eps=1e-5,position_embedding_type='learned_absolute',output_attentions=False,output_hidden_states=True,use_return_dict=True)
vision=ns['CLIPVisionTransformer'](vc).eval();counts={'vision_entries':0,'vision_completed':0,'reference_attention_segments':0,'VL_method_entries':0,'language_capture_calls':0}
def enter(*_):counts['vision_entries']+=1
def complete(*_):counts['vision_completed']+=1
vision.register_forward_pre_hook(enter);vision.register_forward_hook(complete)
with torch.no_grad():
 try:vision([torch.zeros(3,336,336)],output_hidden_states=True)
 except TypeError as e:
  missing_backend={'type':type(e).__name__,'error':str(e)};(D/'missing-flash-backend-traceback.txt').write_text(traceback.format_exc(),encoding='utf8')
 else:raise AssertionError('Expected missing backend')
def reference_varlen(q,k,v,cuq,cuk,maxq,maxk):
 chunks=[]
 for i in range(len(cuq)-1):
  a,b=int(cuq[i]),int(cuq[i+1]);c,d=int(cuk[i]),int(cuk[i+1])
  chunks.append(F.scaled_dot_product_attention(q[a:b].transpose(0,1),k[c:d].transpose(0,1),v[c:d].transpose(0,1),is_causal=False).transpose(0,1));counts['reference_attention_segments']+=1
 return torch.cat(chunks,0)
ns['flash_attn_varlen_func']=reference_varlen
with torch.no_grad():
 images=[torch.randn(3,336,336),torch.randn(3,336,336)]
 together=vision(images,output_hidden_states=True).hidden_states[-1]
 separate=[vision([x],output_hidden_states=True).hidden_states[-1] for x in images]
 torch.testing.assert_close(together,torch.cat(separate,1),atol=2e-6,rtol=2e-6)
 isolation_error=float((together-torch.cat(separate,1)).abs().max())
vlp=C/'modeling_minimax_vl_01.py';tree=ast.parse(vlp.read_text(encoding='utf8'));cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='MiniMaxVL01ForConditionalGeneration')
funcs=[copy.deepcopy(n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'get_anyres_image_grid_shape','image_size_to_num_patches','unpad_image'}]
funcs += [copy.deepcopy(n) for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in {'forward','pack_image_features','_merge_input_ids_with_image_features','prepare_inputs_for_generation'}]
for n in funcs:n.decorator_list=[]
projector=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='MiniMaxVL01MultiModalProjector')
vn=dict(torch=torch,np=np,nn=nn,ACT2FN=ACT2FN,Optional=Optional,Tuple=Tuple,Union=Union,List=List,MiniMaxVL01Config=types.SimpleNamespace,MiniMaxVL01CausalLMOutputWithPast=MoeCausalLMOutputWithPast,select_best_resolution=select_best_resolution)
exec(compile(ast.Module(body=[projector]+funcs,type_ignores=[]),str(vlp),'exec'),vn)
rawcfg=json.loads((C/'config.json').read_bytes());cfg=types.SimpleNamespace(vision_config=vc,text_config=types.SimpleNamespace(hidden_size=12),projector_hidden_act='gelu',image_token_index=200025,image_seq_length=576,image_grid_pinpoints=rawcfg['image_grid_pinpoints'],ignore_index=-100,output_attentions=False,output_hidden_states=False,use_return_dict=True,vision_feature_layer=-1,vision_feature_select_strategy='default')
mm=vn['MiniMaxVL01MultiModalProjector'](cfg).eval()
class CaptureLanguage(nn.Module):
 def __init__(self):
  super().__init__();self.embedding=nn.Embedding(200026,12);self.last=None
 def get_input_embeddings(self):return self.embedding
 def forward(self,**kwargs):
  counts['language_capture_calls']+=1;self.last=kwargs
  return MoeCausalLMOutputWithPast(logits=kwargs['inputs_embeds'][...,:4])
lm=CaptureLanguage().eval();obj=types.SimpleNamespace(config=cfg,vision_tower=vision,multi_modal_projector=mm,image_newline=torch.arange(12).float()/10,language_model=lm,training=False,padding_side='left',pad_token_id=200000)
obj.get_input_embeddings=lm.get_input_embeddings
for name in ['pack_image_features','_merge_input_ids_with_image_features']:setattr(obj,name,types.MethodType(vn[name],obj))
im=load('image_processor');pr=load('processing_minimax_vl_01');ip=im.ImageProcessor(**json.loads((C/'preprocessor_config.json').read_bytes()))
tok=GPT2TokenizerFast.from_pretrained(R/'.references/minimax01-vision-v1/tokenizer',local_files_only=True);tok.pad_token='<pad>';tok.padding_side='left'
proc=pr.MiniMaxVL01Processor(image_processor=ip,tokenizer=tok)
pixels=[Image.new('RGB',(336,336),(255,32,64)),Image.new('RGB',(672,336),(16,128,224))]
batch=proc(images=pixels,text=['<image>一','<image>二'],padding=True,return_tensors='pt')
def call(**kw):counts['VL_method_entries']+=1;return vn['forward'](obj,**kw)
with torch.no_grad():
 vision_features=vision(batch['pixel_values'],output_hidden_states=True).hidden_states[-1]
 selected=torch.cat(torch.chunk(vision_features,len(batch['pixel_values']),dim=1),dim=0)[:,1:]
 projected=mm(selected);packed,lens=obj.pack_image_features(torch.split(projected,[2,3],dim=0),batch['image_sizes'],obj.image_newline)
 result=call(**dict(batch),use_cache=False)
 captured=lm.last['inputs_embeds'];marker=batch['input_ids'].eq(200025)
 torch.testing.assert_close(captured[marker],packed,atol=2e-6,rtol=2e-6)
 # One-marker legacy merge must preserve each sample's valid sequence, too.
 ids=tok(['<image>一','<image>二'],padding=True,return_tensors='pt');legacy_args=dict(ids,pixel_values=batch['pixel_values'],image_sizes=batch['image_sizes'])
 call(**legacy_args,use_cache=False);legacy_capture=lm.last
 legacy_error=0.
 for i in range(2):
  actual=legacy_capture['inputs_embeds'][i][legacy_capture['attention_mask'][i].bool()]
  expected=captured[i][batch['attention_mask'][i].bool()]
  torch.testing.assert_close(actual,expected,atol=2e-6,rtol=2e-6);legacy_error=max(legacy_error,float((actual-expected).abs().max()))
 # Extra image with no matching marker: expanded masked_scatter consumes only needed values.
 one=proc(images=[pixels[0]],text='<image>一',return_tensors='pt')
 extra=dict(one,pixel_values=batch['pixel_values'],image_sizes=batch['image_sizes'])
 call(**extra,use_cache=False);extra_capture=lm.last['inputs_embeds']
 extra_silently_unused=bool(torch.allclose(extra_capture[one['input_ids'].eq(200025)],packed[:1176],atol=2e-6,rtol=2e-6))
 assert extra_silently_unused
 # Explicit full feature strategy retains CLS and fails the fixed 24x24 packing contract.
 try:call(**dict(batch),use_cache=False,vision_feature_select_strategy='full')
 except ValueError as e:
  full_error={'type':type(e).__name__,'error':str(e)};(D/'full-feature-strategy-traceback.txt').write_text(traceback.format_exc(),encoding='utf8')
 else:raise AssertionError('Expected CLS shape rejection')
# Cache-generation preparation assumes len(cache), including for None.
try:vn['prepare_inputs_for_generation'](obj,torch.tensor([[1,2]]),past_key_values=None)
except TypeError as e:prepare_error={'type':type(e).__name__,'error':str(e)}
else:raise AssertionError('Expected None cache len error')
report={'script_sha256':hashlib.sha256((D/'check-visual-chain.py').read_bytes()).hexdigest(),
 'scope':'6 AST visual nn.Module classes with doc decorators removed; actual random one-layer vision336/14 hidden8; CPU per-segment SDPA reference replaces absent FlashAttention function. Actual VL forward method/projector/pack/merge with capture-only language endpoint. NOT original Flash backend or full VL language model.',
 'vision_parameters':sum(p.numel() for p in vision.parameters()),'projector_parameters':sum(p.numel() for p in mm.parameters()),'capture_embedding_parameters':sum(p.numel() for p in lm.parameters()),
 'counts':counts,'missing_backend':missing_backend,'tile_isolation_error':isolation_error,'packed_lengths':lens.tolist(),'expanded_vs_legacy_valid_embedding_error':legacy_error,
 'extra_image_silently_unused_in_expanded_route':extra_silently_unused,'full_feature_strategy_error':full_error,'prepare_none_cache_error':prepare_error,
 'new_tokenizer_loads':1,'paired_processor_calls':2,'direct_tokenizer_batch_calls':1,'full_model_forwards':0,'backwards':0,'optimizer_updates':0,'GPU_calls':0,'production_weights':False}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False))
