from pathlib import Path
from types import SimpleNamespace
from typing import Optional,Union,Tuple,List
from contextlib import nullcontext
import ast,json,hashlib,re,math
import torch
import torch.nn as nn
import torch.nn.functional as F
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-code-v1'
torch.set_num_threads(1);torch.manual_seed(932)
sources=[]
for name in ['acquisition-v1.json','acquisition-followups.json']:sources+=json.loads((D/name).read_bytes())['sources']
locks={r['path']:r['sha256'] for r in sources};executed=[]
def nodes(name,owner=None):
    p=C/name;b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==locks[p.relative_to(R).as_posix()]
    tree=ast.parse(b.decode('utf8'))
    return p,tree.body if owner is None else next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==owner).body
def load(name,names,env,owner=None):
    p,body=nodes(name,owner);selected=[x for x in body if isinstance(x,(ast.ClassDef,ast.FunctionDef)) and x.name in names]
    assert len(selected)==len(names)
    for x in selected:
        assert not getattr(x,'decorator_list',[])
        executed.append({'path':p.relative_to(R).as_posix(),'sha256':locks[p.relative_to(R).as_posix()],'definition':(owner+'.' if owner else '')+x.name,'lines':[x.lineno,x.end_lineno]})
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(p),'exec'),env)
env={'torch':torch,'nn':nn,'F':F,'Optional':Optional,'Union':Union,'Tuple':Tuple,'List':List,'re':re}
pipeline='image21/hyimage/diffusion/pipelines/hunyuanimage_pipeline.py'
refiner='image21/hyimage/diffusion/pipelines/hunyuanimage_refiner_pipeline.py'
load(pipeline,['_prepare_latents','get_timesteps_sigmas','step','_encode_glyph','_get_byt5_text_tokens'],env,'HunyuanImagePipeline')
load(refiner,['_condition_aug'],env,'HunYuanImageRefinerPipeline')
load('image21/hyimage/models/hunyuan/modules/hunyuanimage_dit.py',['reorder_txt_token','unpatchify','unpatchify_2d'],env,'HYImageDiffusionTransformer')
load('image21/hyimage/common/format_prompt.py',['format_prompt'],env,'MultilingualPromptFormat')
load('image21/hyimage/models/text_encoder/byT5/__init__.py',['ByT5Mapper'],env)
load('dit/hydit/modules/poolers.py',['AttentionPool'],env)
checks=[];details={};calls={'ByT5Mapper_forward':0,'AttentionPool_forward':0,'autograd_calls':0,'optimizer_steps':0,'transparent_glyph_driver':0,'transparent_VAE_decode':0,'full_pipeline_DiT_VAE_forward':0,'GPU':0}
def check(name,value):assert value,name;checks.append(name)
def close(name,a,b,tol=2e-6):
    delta=float((a-b).detach().abs().max());check(name,torch.allclose(a,b,atol=tol,rtol=tol));return delta
# Geometry is checked before any learned projection.
base=SimpleNamespace(dit=SimpleNamespace(patch_size=[1,1]),execution_device='cpu',torch_dtype=torch.float32)
ref=SimpleNamespace(dit=SimpleNamespace(patch_size=[1,1,1]),execution_device='cpu',torch_dtype=torch.float32)
z=env['_prepare_latents'](base,192,128,torch.Generator().manual_seed(1))
zr=env['_prepare_latents'](ref,192,128,torch.Generator().manual_seed(1),vae_downsampling_factor=16)
check('base_64ch_4x6',list(z.shape)==[1,64,4,6])
check('refiner_reorganized_64ch_1x8x12',list(zr.shape)==[1,64,1,8,12])
for label,width,generator in [('nondivisible',193,torch.Generator()),('none_generator',192,None)]:
    try:env['_prepare_latents'](base,width,128,generator)
    except (AssertionError,AttributeError) as e:
        check('prepare_reject_'+label,True);details['prepare_'+label]=type(e).__name__
    else:raise AssertionError(label)
# Explicitly limited rearrange adapter, independently checked against labeled tensors.
adapter_calls=[]
def rearrange(x,pattern,**kw):
    adapter_calls.append(pattern)
    if pattern=='b c f h w -> b f c h w':return x.permute(0,2,1,3,4)
    if pattern=='b f c h w -> b c f h w':return x.permute(0,2,1,3,4)
    b,f,c,h,w=x.shape;n=kw['n']
    if pattern=='b (f n) c h w -> b f (n c) h w':
        assert f%n==0
        return x.reshape(b,f//n,n,c,h,w).reshape(b,f//n,n*c,h,w)
    if pattern=='b f (n c) h w -> b (f n) c h w':
        assert c%n==0
        return x.reshape(b,f,n,c//n,h,w).reshape(b,f*n,c//n,h,w)
    raise AssertionError(pattern)
p,body=nodes(refiner,'HunYuanImageRefinerPipeline')
call=next(x for x in body if isinstance(x,ast.FunctionDef) and x.name=='__call__')
begin=next(i for i,x in enumerate(call.body) if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='cond_latents' for t in x.targets) and isinstance(x.value,ast.Call) and isinstance(x.value.func,ast.Attribute) and x.value.func.attr=='cat')
packing=call.body[begin:begin+4]
executed.append({'path':p.relative_to(R).as_posix(),'sha256':locks[p.relative_to(R).as_posix()],'definition':'__call__ condition reorganization statements only','lines':[packing[0].lineno,packing[-1].end_lineno]})
raw=torch.arange(32*2*3,dtype=torch.float32).reshape(1,32,1,2,3)
scope={'torch':torch,'rearrange':rearrange,'cond_latents':raw.clone()}
exec(compile(ast.Module(body=packing,type_ignores=[]),str(p),'exec'),scope)
packed=scope['cond_latents'];check('condition_reorg_exact_channel_duplicate',torch.equal(packed,torch.cat([raw,raw],dim=1)))
aug=env['_condition_aug'](None,packed,noise=torch.ones_like(packed),strength=.25)
close('condition_augmentation_25percent',aug,.75*packed+.25)
class CpuAutocastAdapter:
    def __getattr__(self,name):return getattr(torch,name)
    def autocast(self,**kwargs):return nullcontext()
class TraceVAE:
    config=SimpleNamespace(scaling_factor=2.)
    def decode(self,x,return_dict):
        self.received=x.clone();calls['transparent_VAE_decode']+=1
        return (x[:,:3],)
decode_env={**env,'torch':CpuAutocastAdapter(),'rearrange':rearrange}
load(pipeline,['_decode_latents'],decode_env,'HunyuanImagePipeline')
fakevae=TraceVAE();f=SimpleNamespace(vae=fakevae)
generated=torch.arange(64*2*3,dtype=torch.float32).reshape(1,64,1,2,3)
display=decode_env['_decode_latents'](f,generated,reorg_tokens=True)
check('decode_reorg_drops_first_half_channels',torch.equal(fakevae.received,generated[:,32:]/2))
check('decode_reorg_final_static_image_shape',list(display.shape)==[1,3,2,3])
details['refiner_shape']={'raw_VAE':[1,32,1,128,128],'packed_condition':[1,64,1,128,128],'generated_latent':[1,64,1,128,128],'DiT_input_concatenated_channels':128,'output_channels':64,'decode_retained_channels':32,'base_2048_image_tokens_before_text':4096,'refiner_2048_image_tokens_before_text':16384,'adapters':{'einops':'Four explicit tensor-rearrange patterns, not the installed library','CUDA_autocast':'nullcontext only in this isolated decode-method driver','VAE':'Shape tracing identity fixture, not a learned VAE'},'adapter_call_patterns':adapter_calls}
# Stable glyph/text permutation, including noncontiguous valid masks.
glyph=torch.tensor([[[10.],[11.],[12.]],[[30.],[31.],[32.]]])
text=torch.tensor([[[20.],[21.],[22.],[23.]],[[40.],[41.],[42.],[43.]]])
gm=torch.tensor([[1,0,1],[0,1,0]]);tm=torch.tensor([[0,1,1,0],[1,0,0,1]])
reordered,mask=env['reorder_txt_token'](None,glyph,text,gm,tm)
check('reordered_glyph_then_text_valid_then_invalid',reordered[:,:,0].tolist()==[[10.,12.,21.,22.,11.,20.,23.],[31.,40.,43.,30.,32.,41.,42.]])
check('reordered_mask_prefix',mask.tolist()==[[1,1,1,1,0,0,0],[1,1,1,0,0,0,0]])
# Exact patch layout oracle built with explicit nested loops.
for dims,patch in [((2,3),(2,1)),((1,2,3),(1,2,1))]:
    b,c=1,2;elements=math.prod(dims)*math.prod(patch)*c
    tokens=torch.arange(elements,dtype=torch.float32).reshape(b,math.prod(dims),c*math.prod(patch))
    fixture=SimpleNamespace(unpatchify_channels=c,patch_size=list(patch))
    if len(dims)==2:
        h,w=dims;ph,pw=patch;y=env['unpatchify_2d'](fixture,tokens,h,w);expected=torch.empty_like(y)
        for i in range(h):
            for j in range(w):
                for channel in range(c):
                    for pi in range(ph):
                        for pj in range(pw):expected[0,channel,i*ph+pi,j*pw+pj]=tokens[0,i*w+j,(channel*ph+pi)*pw+pj]
    else:
        t,h,w=dims;pt,ph,pw=patch;y=env['unpatchify'](fixture,tokens,t,h,w);expected=torch.empty_like(y)
        for ti in range(t):
            for i in range(h):
                for j in range(w):
                    for channel in range(c):
                        for fi in range(pt):
                            for pi in range(ph):
                                for pj in range(pw):expected[0,channel,ti*pt+fi,i*ph+pi,j*pw+pj]=tokens[0,(ti*h+i)*w+j,((channel*pt+fi)*ph+pi)*pw+pj]
    check('unpatchify_'+str(len(dims))+'D_labeled_layout',torch.equal(y,expected))
# Glyph driver uses real format/extraction code, but no real tokenizer/model.
captured=[]
class ToyGlyphTokenizer:
    def __call__(self,prompt,**kwargs):
        captured.append(prompt)
        return SimpleNamespace(input_ids=torch.tensor([[1,2,0]]),attention_mask=torch.tensor([[1,1,0]]))
class ToyGlyphModel:
    def __call__(self,ids,attention_mask):return (torch.zeros(1,3,1472),)
format_self=SimpleNamespace(font_dict={},color_dict={})
glyph_self=SimpleNamespace(use_byt5=True,execution_device='cpu',ocr_mask=[],byt5_kwargs={'byt5_max_length':3,'byt5_tokenizer':ToyGlyphTokenizer(),'byt5_model':ToyGlyphModel()})
glyph_self.prompt_format=SimpleNamespace(format_prompt=lambda texts,styles:env['format_prompt'](format_self,texts,styles))
glyph_self._get_byt5_text_tokens=lambda *args:env['_get_byt5_text_tokens'](glyph_self,*args)
def glyph_call(s):
    calls['transparent_glyph_driver']+=1
    return env['_encode_glyph'](glyph_self,s)
glyph_call('先“甲”，再"B"，最后‘丙’')
check('quote_group_order_not_original_order',captured[-1]=='Text "B". Text "丙". Text "甲". ')
glyph_call("'ASCII single quote'")
check('ASCII_single_quote_is_not_glyph_pattern',glyph_self.ocr_mask==[False])
glyph_call('标题“甲”');glyph_call('')
check('empty_negative_keeps_positive_ocr_mask',glyph_self.ocr_mask==[True])
glyph_call('标题“甲”');glyph_call('avoid blur')
check('nonempty_unquoted_negative_overwrites_positive_ocr_mask',glyph_self.ocr_mask==[False])
details['glyph']={'formatted_mixed_quote_prompt':captured[0],'positive_then_empty_negative_mask':True,'positive_then_unquoted_nonempty_negative_mask':False,'scope':'Control-flow and formatting evidence only; no pretrained tokenization or image quality inference.'}
# Time schedule and constant-field integration, not learned MeanFlow quality.
schedules=[]
for steps,shift in [(4,1),(4,4),(8,4),(50,5)]:
    t,s=env['get_timesteps_sigmas'](base,steps,shift)
    check(f'sigma_{steps}_{shift}_monotonic_endpoints',len(s)==steps+1 and s[0]==1 and s[-1]==0 and bool(torch.all(s[:-1]>s[1:])))
    close(f'times_{steps}_{shift}_1000',t,s[:-1]*1000)
    target=torch.tensor([-.2,.8]);noise=torch.tensor([.7,-.3]);latent=noise.clone()
    for i in range(steps):latent=env['step'](None,latent,noise-target,s,i)
    close(f'constant_field_{steps}_{shift}_endpoint',latent,target)
    schedules.append({'steps':steps,'shift':shift,'sigmas':s.tolist(),'constant_field_final':latent.tolist()})
details['schedules']=schedules
# A small genuine ByT5Mapper: permutation equivariance and directional derivative.
mapper=env['ByT5Mapper'](8,12,12,16,use_residual=False).double()
x=torch.randn(1,3,8,dtype=torch.float64,requires_grad=True);v=torch.randn_like(x);perm=[2,0,1]
y=mapper(x);calls['ByT5Mapper_forward']+=1
yp=mapper(x[:,perm]);calls['ByT5Mapper_forward']+=1
close('mapper_token_permutation_equivariance',yp,y[:,perm],tol=1e-10)
check('mapper_expected_output_width',list(y.shape)==[1,3,16])
grad=torch.autograd.grad(y.square().sum(),x)[0];calls['autograd_calls']+=1
eps=1e-5
with torch.no_grad():
    plus=mapper(x+eps*v).square().sum();minus=mapper(x-eps*v).square().sum();calls['ByT5Mapper_forward']+=2
close('mapper_directional_derivative',(grad*v).sum(),(plus-minus)/(2*eps),tol=2e-7)
# Genuine DiT pooling has no mask input; padding replacement in another branch does not mask it.
pool=env['AttentionPool'](3,8,2,4).eval();x=torch.randn(1,3,8)
y=pool(x);calls['AttentionPool_forward']+=1
changed=x.clone();changed[:,2]+=torch.arange(8)
yc=pool(changed);calls['AttentionPool_forward']+=1
check('raw_T5_pooling_reads_last_position',not torch.allclose(y,yc))
details['components']={'ByT5Mapper':'Actual small upstream class with random local parameters, not ByT5 encoder','AttentionPool':'Actual upstream class; all positions participate in pooled context','pool_change_max_abs':float((y-yc).detach().abs().max())}
result={'passed':True,'checks':checks,'check_count':len(checks),'executed_source':executed,'details':details,'calls':calls,'CPU_only':True,'weights':0,'new_dependencies':0,'full_pipeline_compatibility_claim':False,'training_or_image_quality_claim':False}
with (D/'image21-contracts-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'checks':len(checks),'calls':calls},ensure_ascii=False))
