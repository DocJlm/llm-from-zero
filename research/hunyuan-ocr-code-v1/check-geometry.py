"""Run selected, reviewed upstream CPU methods; independent pixel/shape references.

Only selected AST nodes execute. Full HF classes, backends, downloads and model
weights do not load. Apache-2.0 upstream methods remain in ignored snapshots.
"""
from pathlib import Path
import ast,copy,hashlib,itertools,json,math,types
import numpy as np
import torch
from torch import nn
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-ocr-code-v1';T=C/'transformers/src/transformers/models/hunyuan_vl'
torch.set_num_threads(1);torch.manual_seed(150)
selected=[];checks=[];neural={'patch_embed_calls':0,'patch_merger_calls':0,'autograd_calls':0,'optimizer_updates':0}
def check(name,ok,**info):
    assert bool(ok),(name,info);checks.append({'name':name,**info})
def load(path,names,env):
    tree=ast.parse(path.read_text(encoding='utf8'));nodes=[]
    for node in tree.body:
        if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in names:
            x=copy.deepcopy(node)
            for n in ast.walk(x):
                if isinstance(n,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)):
                    # Keep staticmethod, drop doc/kernel/runtime wrappers only.
                    n.decorator_list=[d for d in n.decorator_list if isinstance(d,ast.Name) and d.id=='staticmethod']
            if isinstance(x,ast.ClassDef) and names[node.name] is not None:
                methods=names[node.name]
                x.bases=[ast.Name(id='CaptureBackend',ctx=ast.Load())]
                x.body=[n for n in x.body if isinstance(n,ast.FunctionDef) and n.name in methods or isinstance(n,ast.Assign) and all(isinstance(t,ast.Name) and t.id in {'size','patch_size','merge_size','spatial_patch_size'} for t in n.targets)]
            nodes.append(x);selected.append({'path':path.relative_to(R).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'node':node.name,'line_start':node.lineno,'line_end':node.end_lineno,'methods':names[node.name]})
    assert len(nodes)==len(names)
    mod=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+nodes,type_ignores=[])
    exec(compile(ast.fix_missing_locations(mod),str(path),'exec'),env)
class CaptureBackend:
    def __init__(self,**kwargs):self.__dict__.update(kwargs)
def guard(cond,message):
    if not cond:raise ValueError(message)
base={'torch':torch,'nn':nn,'np':np,'math':math,'itertools':itertools,'CaptureBackend':CaptureBackend,'ACT2FN':{'gelu':nn.functional.gelu,'silu':nn.functional.silu},'torch_compilable_check':guard}
pil=dict(base);fast=dict(base);model=dict(base);data=dict(base)
load(T/'image_processing_pil_hunyuan_vl.py',{'smart_resize':None,'HunYuanVLImageProcessorPil':['__init__','patchify','get_number_of_image_patches']},pil)
load(T/'image_processing_hunyuan_vl.py',{'smart_resize':None,'HunYuanVLImageProcessor':['__init__','patchify','get_number_of_image_patches']},fast)
load(T/'processing_hunyuan_vl.py',{'HunYuanVLProcessor':['replace_image_token','_has_wrappers']},model)
load(T/'modeling_hunyuan_vl.py',{'HunYuanVLRMSNorm':None,'HunYuanVLVisionPatchEmbed':None,'HunYuanVLVisionPatchMerger':None,'HunYuanVLModel':['get_vision_position_ids','get_rope_index'],'HunYuanVLRotaryEmbedding':['compute_default_rope_parameters','compute_ntk_alpha_rope_parameters','recomposition_frequencies']},model)
load(C/'ocr/train/data_processor.py',{'PackedVLDataCollator':['__init__','_create_packed_causal_mask','__call__'],'VLDataCollator':['__init__','__call__']},data)
cfg=json.loads((R/'.references/hunyuan-vision-ocr-primary-v1/hf/preprocessor_config.json').read_bytes())
p=pil['HunYuanVLImageProcessorPil'](**copy.deepcopy(cfg));q=fast['HunYuanVLImageProcessor'](**copy.deepcopy(cfg))
check('legacy_max_pixels_overrides_stale_size',p.size==q.size=={'shortest_edge':262144,'longest_edge':16777216},actual=p.size)
resize=[]
for h,w,expected in [(4096,4096,(4096,4096)),(2048,2048,(2048,2048)),(512,512,(512,512)),(256,256,(512,512)),(4096,8192,(2880,5792))]:
    out=pil['smart_resize'](h,w,32,262144,16777216);fast_out=fast['smart_resize'](h,w,32,262144,16777216)
    check('resize_'+str((h,w)),out==fast_out==expected,actual=out)
    resize.append({'input':[h,w],'resized':out,'pixels':out[0]*out[1]})
try:pil['smart_resize'](10,2010,32,262144,16777216)
except ValueError:check('aspect_over_200_rejected',True)
else:raise AssertionError('aspect rejection')
check('aspect_exact_200_accepted',all(x%32==0 for x in pil['smart_resize'](10,2000,32,262144,16777216)))
proc=model['HunYuanVLProcessor']();proc.image_processor=p;proc.cat_extra_token=True;proc.image_token='<I>'
for side,grid_tokens,merged_tokens in [(2048,16384,4162),(4096,65536,16514)]:
    gh,gw=p.get_number_of_image_patches(side,side)
    span=proc.replace_image_token({'image_grid_thw':[[1,gh,gw]]},0)
    check('image_span_'+str(side),(gh*gw,len(span)//3)==(grid_tokens,merged_tokens),patches=grid_tokens,merged_with_row_boundaries=merged_tokens,external_chat_wrappers=2)
# Distinct coordinate values make both channel order and patch order observable.
patch_results=[]
for h,w,patch,merge,temporal in [(8,12,2,2,1),(12,8,2,2,2),(8,8,2,1,1),(16,24,4,2,1)]:
    array=np.arange(3*h*w,dtype=np.float32).reshape(3,h,w)
    result,gh,gw=p.patchify(array,patch,merge,temporal)
    reference=np.array([[array[ch,y*patch+dy,x*patch+dx] for ch in range(3) for _ in range(temporal) for dy in range(patch) for dx in range(patch)] for y in range(h//patch) for x in range(w//patch)],dtype=np.float32)
    torch_result,th,tw=q.patchify(torch.from_numpy(array).unsqueeze(0),patch,merge,temporal)
    check('patch_row_major_'+str((h,w,patch,merge,temporal)),np.array_equal(result,reference) and np.array_equal(torch_result[0].numpy(),reference) and (gh,gw)==(th,tw))
    patch_results.append({'image':[3,h,w],'patch':patch,'merge':merge,'temporal_repeat':temporal,'patches':list(result.shape)})
# Two tiny learned components, not a complete OCR model. All parameters deterministic.
vcfg=types.SimpleNamespace(hidden_size=4,text_hidden_size=6,num_channels=3,patch_size=2,max_image_size=8,spatial_merge_size=2,hidden_act='gelu',rms_norm_eps=1e-5,interpolate_mode='bilinear')
embed=model['HunYuanVLVisionPatchEmbed'](vcfg);merger=model['HunYuanVLVisionPatchMerger'](vcfg)
with torch.no_grad():
    for module in [embed,merger]:
        for par in module.parameters():par.copy_(torch.linspace(-.2,.3,par.numel()).reshape(par.shape))
def rms(x,weight,eps):
    # Explicit mean over entries, not upstream RMS implementation.
    denom=sum(x[...,i].float()**2 for i in range(x.shape[-1]))/x.shape[-1]
    return x.float()/torch.sqrt(denom[...,None]+eps)*weight
for h,w in [(4,4),(4,6)]:
    pixels=torch.arange(h*w*3*4,dtype=torch.float32).reshape(h*w,12)/100
    actual=embed(pixels,[[1,h,w]]);neural['patch_embed_calls']+=1
    ref_linear=pixels@embed.patch_embedding.weight.reshape(4,-1).T+embed.patch_embedding.bias
    pos=nn.functional.interpolate(embed.position_embedding.weight[1:].reshape(1,4,4,4).permute(0,3,1,2),size=(h,w),mode='bilinear',align_corners=False).permute(0,2,3,1).reshape(1,h*w,4)
    check('patch_embed_pixels_'+str((h,w)),torch.allclose(actual,ref_linear.unsqueeze(0)+pos,atol=1e-5),input_pixel_patches=h*w)
    inputs=(torch.arange(h*w*4,dtype=torch.float32).reshape(1,h*w,4)/30+.1).requires_grad_()
    y=merger(inputs,(h,w));neural['patch_merger_calls']+=1
    norm=rms(inputs,merger.before_rms.weight,vcfg.rms_norm_eps).reshape(1,h,w,4)
    spatial=[]
    for yy in range(h//2):
        row=[]
        for xx in range(w//2):
            patchvec=torch.stack([norm[0,yy*2+dy,xx*2+dx,ch] for ch in range(4) for dy in range(2) for dx in range(2)])
            v=merger.proj_conv.weight.reshape(8,-1)@patchvec+merger.proj_conv.bias
            v=nn.functional.gelu(v)
            row.append(merger.proj_out.weight.reshape(16,8)@v+merger.proj_out.bias)
        spatial.extend(row+[merger.image_newline])
    projected=torch.stack(spatial)@merger.mlp.weight.T+merger.mlp.bias
    before_norm=torch.cat([merger.image_begin[None],projected,merger.image_end[None]])
    expected=rms(before_norm,merger.after_rms.weight,vcfg.rms_norm_eps)[None]
    check('merger_explicit_cells_'+str((h,w)),torch.allclose(y,expected,atol=1e-5) and y.shape==(1,(h//2)*(w//2+1)+2,6),shape=list(y.shape))
    weights=torch.arange(y.numel(),dtype=torch.float32).reshape_as(y)/y.numel()
    grads=torch.autograd.grad((y*weights).sum(),[inputs,merger.proj_conv.weight,merger.image_newline],retain_graph=True);neural['autograd_calls']+=1
    refs=torch.autograd.grad((expected*weights).sum(),[inputs,merger.proj_conv.weight,merger.image_newline]);neural['autograd_calls']+=1
    check('merger_grad_explicit_'+str((h,w)),all(torch.allclose(a,b,atol=5e-4,rtol=2e-4) for a,b in zip(grads,refs)),max_abs=[float((a-b).abs().max()) for a,b in zip(grads,refs)])
# Actual native position helpers, bound to only the needed config.
shim=model['HunYuanVLModel']();shim.config=types.SimpleNamespace(text_config=types.SimpleNamespace(rope_parameters={'mrope_section':[16]*4}),vision_config=types.SimpleNamespace(spatial_merge_size=2))
ids=torch.tensor([[101]+[120120]*8+[102]]);types_=torch.tensor([[0]+[1]*8+[0]]);grid=torch.tensor([[1,4,4]])
positions,delta=shim.get_rope_index(ids,types_,grid)
expected=torch.arange(10).expand(4,1,10).clone();expected[1,0,2:8]=torch.tensor([0,1,2,0,1,2]);expected[2,0,2:8]=torch.tensor([0,0,0,1,1,1]);expected[3,0,2:8]=0
check('four_axes_grid_and_wrappers',torch.equal(positions,expected) and delta.tolist()==[[0]])
padded=torch.cat([torch.zeros(1,3,dtype=torch.long),ids],-1);tt=torch.cat([torch.zeros(1,3,dtype=torch.long),types_],-1);mask=torch.tensor([[0]*3+[1]*10])
pospad,_=shim.get_rope_index(padded,tt,grid,mask);check('left_padding_ignores_padding_positions',torch.equal(pospad[:,:,3:],positions) and not pospad[:,:,:3].any())
batched,_=shim.get_rope_index(ids.repeat(2,1),types_.repeat(2,1),grid.repeat(2,1))
check('observed_batch_global_image_index',torch.equal(batched[:,0],positions[:,0]) and (batched[3,1,2:8]==1).all() and not torch.equal(batched[:,1],positions[:,0]),single_image_axis=positions[3,0,2:8].tolist(),second_batch_axis=batched[3,1,2:8].tolist(),scope='Source behavior, not a claim of measured OCR quality impact')
for label,im,ty,gr in [('missing_grid_entry',ids.repeat(2,1),types_.repeat(2,1),grid),('unused_grid_entry',ids,types_,grid.repeat(2,1)),('wrong_span',ids[:,:-1],types_[:,:-1].clone(),torch.tensor([[1,4,8]]))]:
    try:shim.get_rope_index(im,ty,gr)
    except ValueError:check(label+'_rejected',True)
    else:raise AssertionError(label)
# Existing collator behavior is demonstrated, not silently fixed in upstream snapshots.
processor=types.SimpleNamespace(tokenizer=types.SimpleNamespace(pad_token_id=0))
packed=data['PackedVLDataCollator'](processor,packed_max_length=20)
def feature(n,offset):return {'input_ids':torch.arange(offset,offset+n),'labels':torch.arange(offset,offset+n),'attention_mask':torch.ones(n,dtype=torch.long),'position_ids':torch.arange(n).expand(4,n).clone(),'pixel_values':torch.ones(16,12)*offset,'image_grid_thw':torch.tensor([[1,4,4]])}
a,b=feature(5,10),feature(6,20);out=packed([a,b]);m=out['attention_mask'][0,0]
for i in range(11):
    for j in range(11):assert (m[i,j]==0)==(j<=i and (i<5)==(j<5))
check('packed_causal_block_isolation',True,positions=121,mask_dtype=str(m.dtype),masked_value=float(m.min()))
dropped=packed([[a],[b]]);check('nested_batch_only_first_pack',dropped['input_ids'].tolist()==[a['input_ids'].tolist()],returned_tokens=dropped['input_ids'].numel(),not_a_claim_of_supported_batch_size_gt1=True)
short=data['PackedVLDataCollator'](processor,packed_max_length=4)([a]);check('first_item_truncated_visuals_retained',short['input_ids'].shape[-1]==4 and short['pixel_values'].shape[0]==16,token_count=4,unchanged_visual_patches=16)
check('parameters_not_trained',neural['optimizer_updates']==0)
result={'passed':True,'checks':checks,'checks_count':len(checks),'selected_source_nodes':selected,'execution_scope':'Reviewed AST method/class selection; capture-only backend and config carriers, actual torch/numpy pixel math and tiny random-free learned components; no full framework model','adapters':['Decorators removed except staticmethod; annotations postponed','Processor backend constructors capture kwargs only; no PIL resize or tokenizer exercised','Model position helpers bind config-only carrier; full generation/caching not exercised','torch_compilable_check replaced by raising boolean guard in eager CPU'],'resize_cases':resize,'patch_cases':patch_results,'accounting':neural,'full_model_runs':0,'model_weight_downloads':0,'GPU_runs':0,'quality_or_speed_measurements':False,'notable_observations':['Legacy max_pixels wins at this pinned constructor','Row separators and internal boundaries increase model placeholders beyond merged grid count','Native image_index increments across batch rows in this version','Nested packed batches discard later packs; oversized first item retains full visuals after text truncation']}
with (D/'geometry-contracts-v1.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'checks':len(checks),'accounting':neural})
