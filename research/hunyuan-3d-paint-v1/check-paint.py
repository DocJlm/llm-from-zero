"""Actual small CPU field/UV code; explicit recorders for UNet/attention dispatch.
No pretrained weights, rasterizer, attention library or full Paint inference.
"""
from pathlib import Path
import ast,copy,hashlib,itertools,json,sys,traceback
from types import SimpleNamespace
from typing import List
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
from PIL import Image
D=Path(__file__).resolve().parent;R=D.parents[1];C=R/'.references/hunyuan-3d-paint-v1'
OUT=D/'paint-checks-v1.json';assert not OUT.exists()
torch.set_num_threads(1);torch.manual_seed(2502)
checks=[];bindings=[];obs={}
counts={'field_top_level_forwards':0,'field_forward_sdf_subcalls':0,'field_MLP_internal_calls':0,'autograd_calls':0,
        'attention_block_recorder_calls':0,'UNet_wrapper_recorder_calls':0,'reference_recorder_calls':0,'generation_recorder_calls':0,
        'explicit_grid_sample_calls':0,'UV_splat_calls':0,'texture_merge_calls':0,'vertex_inpaint_calls':0,'recenter_calls':0,
        'optimizer_updates':0,'GPU_calls':0,'pretrained_weights':0,'rasterizer_calls':0}
def check(name,condition):
    checks.append({'name':name,'passed':bool(condition)})
    if not bool(condition):raise AssertionError(name)
def get(path,names,extra=None,old=False):
    p=(R/'.references/hunyuan-3d-code-v1' if old else C)/path
    tree=ast.parse(p.read_text('utf8'));nodes=[]
    for name in names:
        parts=name.split('.');n=next(n for n in tree.body if getattr(n,'name',None)==parts[0])
        if len(parts)>1:n=next(n for n in n.body if getattr(n,'name',None)==parts[1])
        bindings.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'name':name,
                         'lines':[n.lineno,n.end_lineno],'AST_sha256':hashlib.sha256(ast.dump(n,include_attributes=False).encode()).hexdigest()})
        nodes.append(copy.deepcopy(n))
    ns={'torch':torch,'nn':nn,'F':F,'np':np,'numpy':np,'Image':Image,'List':List,'itertools':itertools,'rearrange':rearrange}
    if extra:ns.update(extra)
    m=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+nodes,type_ignores=[])
    exec(compile(ast.fix_missing_locations(m),str(p),'exec'),ns)
    return ns
def rearrange(x,pattern,**kw):
    """Only literal reshape patterns used by inspected paths; no einops claim."""
    p=pattern.replace(' ','')
    if p=='(bn)lc->b(nl)c':
        n=kw['n'];return x.reshape(x.shape[0]//n,n*x.shape[1],x.shape[2])
    if p=='bnlc->(bn)lc':return x.reshape(x.shape[0]*x.shape[1],x.shape[2],x.shape[3])
    if p=='b(nl)c->(bn)lc':
        n=kw['n'];return x.reshape(x.shape[0]*n,x.shape[1]//n,x.shape[2])
    if p=='bn->(bn)':return x.reshape(-1)
    if p=='bnchw->(bn)chw':return x.reshape(x.shape[0]*x.shape[1],*x.shape[2:])
    raise AssertionError('Unimplemented recorder reshape '+pattern)

def run():
    h1='Hunyuan3D-1/svrm/ldm/modules/rendering_neus/'
    h2='Hunyuan3D-2/hy3dgen/texgen/'
    ns=get(h1+'utils/renderer.py',['generate_planes','project_onto_planes','sample_from_planes'])
    axes=ns['generate_planes']();coord=torch.tensor([[[.2,.3,.4]]])
    projected=ns['project_onto_planes'](axes,coord)
    check('planes project XY XZ ZY in order',torch.allclose(projected[:,0],torch.tensor([[.2,.3],[.2,.4],[.4,.3]])))
    plane=torch.ones(1,3,1,4,4)
    points=torch.tensor([[[0.,0.,0.],[.6,.6,.6],[1.2,1.2,1.2]]])
    values=ns['sample_from_planes'](axes,plane,points,box_warp=1.2);counts['explicit_grid_sample_calls']+=1
    check('interior constant plane samples one',torch.allclose(values[:,:,0],torch.ones(1,3,1)))
    check('align_corners False zero padding attenuates exact boundary',torch.allclose(values[:,:,1],torch.full((1,3,1),.25)))
    check('outside planes returns zero',torch.equal(values[:,:,2],torch.zeros(1,3,1)))
    rejected=False
    try:ns['sample_from_planes'](axes,plane,coord,padding_mode='border',box_warp=1.2)
    except AssertionError:rejected=True
    check('source rejects alternate padding',rejected)

    decoder_cls=get(h1+'synthesizer.py',['OSGDecoder'],{'sample_from_planes':ns['sample_from_planes']},old=True)['OSGDecoder']
    model=decoder_cls(n_features=2,hidden_dim=5,num_layers=2)
    features=(torch.arange(96.).reshape(1,3,2,4,4)/96).requires_grad_()
    locations=torch.tensor([[[.01,.04,-.06],[.1,-.08,.02]]],requires_grad=True)
    options={'box_warp':1.2,'sampler_bbox_min':-.6,'sampler_bbox_max':.6}
    hook=model.net.register_forward_hook(lambda *args:counts.__setitem__('field_MLP_internal_calls',counts['field_MLP_internal_calls']+1))
    sdf_hook=[]
    # The real forward calls forward_sdf exactly three times, observed through a wrapper preserving the call.
    real_sdf=model.forward_sdf
    def traced_sdf(*args,**kwargs):
        counts['field_forward_sdf_subcalls']+=1
        return real_sdf(*args,**kwargs)
    model.forward_sdf=traced_sdf
    first=model(torch.zeros_like(locations),locations,axes,features,options);counts['field_top_level_forwards']+=1
    second=model(torch.ones_like(locations),locations,axes,features,options);counts['field_top_level_forwards']+=1
    check('field output shapes',first['sdf'].shape==(1,2,1) and first['rgb'].shape==(1,2,3) and first['normal'].shape==(1,2,3))
    check('field ignores ray directions in adopted decoder',all(torch.equal(first[k],second[k]) for k in first))
    check('field finite differences query three offsets per forward',counts['field_forward_sdf_subcalls']==6 and counts['field_MLP_internal_calls']==8)
    check('field RGB bounded with source sigmoid margin',bool(((first['rgb']>=-.001)&(first['rgb']<=1.001)).all()))
    (first['sdf'].sum()+first['rgb'].sum()).backward();counts['autograd_calls']+=1
    check('field gradients reach plane features and coordinates',bool(torch.isfinite(features.grad).all()) and bool((features.grad!=0).any()) and bool(torch.isfinite(locations.grad).all()) and bool((locations.grad!=0).any()))
    hook.remove();obs['field_parameters']=sum(p.numel() for p in model.parameters())

    config=get(h2+'pipelines.py',['Hunyuan3DTexGenConfig'])['Hunyuan3DTexGenConfig']('unused','unused','hunyuan3d-paint-v2-0')
    check('default view arrays contain six ordered cameras',config.candidate_camera_azims==[0,90,180,270,0,180] and config.candidate_camera_elevs==[0,0,0,0,90,-90])
    check('bake defaults fixed resolution and exponent',config.bake_exp==4 and config.render_size==2048 and config.texture_size==2048 and config.merge_method=='fast')
    check('default per-view prior weights',config.candidate_view_weights==[1,.1,.5,.1,.05,.05])
    recenter=get(h2+'pipelines.py',['Hunyuan3DPaintPipeline.recenter_image'])['recenter_image']
    rgba=np.zeros((4,6,4),dtype=np.uint8);rgba[1:3,2:5]=[10,20,30,255]
    cropped=recenter(None,Image.fromarray(rgba),border_ratio=0);counts['recenter_calls']+=1
    check('Paint recenter includes last foreground row and column',cropped.size==(3,3) and int((np.array(cropped)[...,3]>0).sum())==6)
    empty=False
    try:recenter(None,Image.new('RGBA',(2,2)),border_ratio=0)
    except ValueError:empty=True
    counts['recenter_calls']+=1
    check('Paint recenter rejects fully transparent input',empty)

    # Only attention data routing, using transparent constant-output recorders.
    class AttnRecorder:
        def __init__(self,value):self.value=value;self.seen=[]
        def __call__(self,x,encoder_hidden_states=None,**kw):
            self.seen.append((x.clone(),None if encoder_hidden_states is None else encoder_hidden_states.clone()))
            return torch.full_like(x,self.value)
    a,r,m=AttnRecorder(2),AttnRecorder(3),AttnRecorder(5)
    block=SimpleNamespace(is_turbo=False,norm_type='layer_norm',norm1=lambda x:x*2,norm3=lambda x:x,
        pos_embed=None,attn1=a,attn2=None,only_cross_attention=False,attn_refview=r,attn_multiview=m,
        use_ra=True,use_ma=True,layer_name='fixture',_chunk_size=None,ff=lambda x:torch.zeros_like(x))
    forward=get(h2+'hunyuanpaint/unet/modules.py',['Basic2p5DTransformerBlock.forward'])['forward']
    bank={};ref=torch.arange(12.).reshape(2,3,2)
    forward(block,ref,cross_attention_kwargs={'mode':'w','num_in_batch':1,'condition_embed_dict':bank});counts['attention_block_recorder_calls']+=1
    check('Paint reference records normalized features',torch.equal(bank['fixture'],ref*2))
    x=torch.arange(24.).reshape(4,3,2)
    out=forward(block,x,cross_attention_kwargs={'mode':'r','num_in_batch':2,'condition_embed_dict':bank,'ref_scale':torch.tensor([0.,1.])});counts['attention_block_recorder_calls']+=1
    check('three attention branches use same normalized input',torch.equal(a.seen[-1][0],x*2) and torch.equal(r.seen[-1][0],x*2) and torch.equal(m.seen[-1][0],(x*2).reshape(2,6,2)))
    check('per-object reference scale repeated over its views',torch.equal(out[:2],x[:2]+7) and torch.equal(out[2:],x[2:]+10))
    check('Paint reference read keeps bank for reuse',torch.equal(bank['fixture'],ref*2))

    class UNetRecorder:
        def __init__(self,reference=False):self.reference=reference;self.seen=[];self.learned_text_clip_ref=torch.zeros(1,2,2)
        def __call__(self,sample,time,*args,**kw):
            self.seen.append({'sample':sample.clone(),'time':time,'kwargs':kw})
            if self.reference:
                counts['reference_recorder_calls']+=1
                kw['cross_attention_kwargs']['condition_embed_dict']['saved']='fixture'
            else:counts['generation_recorder_calls']+=1
            return (sample[:,:4].clone(),)
    gen,refnet=UNetRecorder(),UNetRecorder(True)
    wrapper=SimpleNamespace(use_camera_embedding=True,max_num_ref_image=5,use_ra=True,use_dual_stream=True,is_turbo=False,unet=gen,unet_dual=refnet)
    uf=get(h2+'hunyuanpaint/unet/modules.py',['UNet2p5DConditionModel.forward'])['forward']
    sample=torch.zeros(1,2,4,2,2)
    kw={'camera_info_gen':torch.tensor([[21,12]]),'camera_info_ref':torch.tensor([[0]]),'normal_imgs':torch.ones_like(sample),
        'position_imgs':torch.ones_like(sample)*2,'ref_latents':torch.ones(1,1,4,2,2)*3}
    for t in [900,500]:uf(wrapper,sample,t,torch.ones(1,2,2),**kw);counts['UNet_wrapper_recorder_calls']+=1
    check('main UNet receives 4+4+4 latent channels',gen.seen[-1]['sample'].shape==(2,12,2,2) and torch.equal(gen.seen[-1]['sample'][:,4:8],torch.ones(2,4,2,2)))
    check('reference UNet receives clean latent and t0',all(c['time']==0 and torch.equal(c['sample'],kw['ref_latents'].reshape(1,4,2,2)) for c in refnet.seen))
    check('generated camera indices offset by5',torch.equal(gen.seen[-1]['kwargs']['class_labels'],torch.tensor([26,17])))
    check('kwargs local cache does not propagate to caller',len(refnet.seen)==2 and 'condition_embed_dict' not in kw)
    uf(wrapper,sample,100,torch.ones(1,2,2),**kw,condition_embed_dict={'saved':'explicit'});counts['UNet_wrapper_recorder_calls']+=1
    check('explicit reference dictionary bypasses reference UNet',len(refnet.seen)==2 and gen.seen[-1]['kwargs']['cross_attention_kwargs']['condition_embed_dict']=={'saved':'explicit'})

    solver=get(h2+'hunyuanpaint/pipeline.py',['DDIMSolver'])['DDIMSolver'](np.linspace(.99,.01,1000),ddim_timesteps=30)
    # torch.range's observed default index expression, evaluated on CPU instead of hardcoded cuda.
    with __import__('warnings').catch_warnings():
        __import__('warnings').simplefilter('ignore')
        indices=torch.range(29,0,-3).long()
    selected=solver.ddim_timesteps[indices]
    check('turbo uses ten indices from29 to2',indices.tolist()==[29,26,23,20,17,14,11,8,5,2])
    check('turbo schedule actual training timesteps',selected.tolist()==[989,890,791,692,593,494,395,296,197,98])
    obs['turbo_schedule']={'indices':indices.tolist(),'timesteps':selected.tolist(),'device_adapter':'CPU for CUDA literal; no scheduler/model execution'}

    uv=get(h2+'differentiable_renderer/mesh_render.py',['stride_from_shape','scatter_add_nd_with_count','linear_grid_put_2d','MeshRender.fast_bake_texture'])
    coords=torch.tensor([[0.,0.],[1.,1.],[.5,.5]])
    vals=torch.tensor([[2.],[4.],[8.]])
    accum,weight=uv['linear_grid_put_2d'](3,3,coords,vals,return_count=True);counts['UV_splat_calls']+=1
    check('UV grid endpoints map to end texels',accum[0,0,0]==2 and accum[2,2,0]==4 and accum[1,1,0]==8)
    check('UV splat conserves count and weighted values',torch.allclose(weight.sum(),torch.tensor(3.)) and torch.allclose(accum.sum(),vals.sum()))
    dup=uv['linear_grid_put_2d'](2,2,torch.tensor([[.5,.5],[.5,.5]]),torch.tensor([[2.],[6.]]));counts['UV_splat_calls']+=1
    check('duplicate UV observations average per texel',torch.equal(dup,torch.full((2,2,1),4.)))
    render=SimpleNamespace(texture_size=(1,2),device='cpu')
    red=torch.tensor([[[1.,0.,0.],[1.,0.,0.]]]);blue=1-red
    mask=torch.ones(1,2,1)
    merged,trust=uv['fast_bake_texture'](render,[red,blue],[mask,mask]);counts['texture_merge_calls']+=1
    reverse,_=uv['fast_bake_texture'](render,[blue,red],[mask,mask]);counts['texture_merge_calls']+=1
    check('fully covered later view is skipped',torch.equal(merged,red) and torch.equal(reverse,blue))
    mixed,_=uv['fast_bake_texture'](render,[red,blue],[torch.tensor([[[1.],[0.]]]),mask*3]);counts['texture_merge_calls']+=1
    check('newly covering view contributes to all its covered pixels',torch.allclose(mixed[0,0],torch.tensor([.25,.75,.75])) and torch.equal(mixed[0,1],blue[0,1]))
    check('merged trust is boolean coverage',trust.dtype==torch.bool and bool(trust.all()))

    fill=get(h2+'differentiable_renderer/mesh_processor.py',['meshVerticeInpaint_smooth','meshVerticeInpaint'])['meshVerticeInpaint']
    texture=np.zeros((2,2,3),np.float32);texture[0,0]=[1,.25,.5]
    known=np.zeros((2,2),np.uint8);known[0,0]=255
    vertices=np.array([[0,0,0],[1,0,0],[0,1,0]],np.float32)
    texcoords=np.array([[0,1],[1,1],[0,0]],np.float32);faces=np.array([[0,1,2]],np.int64)
    filled,filled_mask=fill(texture,known,vertices,texcoords,faces,faces);counts['vertex_inpaint_calls']+=1
    check('connected unpainted vertices inherit observed color',np.allclose(filled[0,1],texture[0,0]) and np.allclose(filled[1,0],texture[0,0]))
    check('vertex fill leaves unrelated pixel for image inpaint',filled_mask.tolist()==[[255,255],[255,0]])
    check('vertex fill does not mutate source texture mask',np.array_equal(known,np.array([[255,0],[0,0]],np.uint8)))
    color_fn=get(h2+'utils/dehighlight_utils.py',['Light_Shadow_Remover.recorrect_rgb'])['recorrect_rgb']
    constant=torch.full((2,2,3),.5);color=color_fn(None,constant,constant,torch.ones(2,2,1))
    check('constant-color recorrection exposes zero-variance NaN',bool(torch.isnan(color[:,:,:3]).all()))
    obs['recorrection']='Expected upstream edge-case behavior; not a valid output or repaired implementation'

error=None
try:run()
except Exception:error=traceback.format_exc();print(error)
result={'status':'passed' if error is None else 'failed','checks':checks,'counts':counts,'bindings':bindings,'observations':obs,'error':error,
 'environment':{'python':sys.version,'torch':torch.__version__,'numpy':np.__version__,'device':'cpu'},
 'adaptations':['AST extraction only; no source top-level imports or weights loaded','OSGDecoder is actual tiny source model; method wrapper counts forward_sdf without changing values',
 'Basic2p5D and UNet forward bodies use constant-output/argument recorders, not attention or UNet models','five literal einops reshape patterns implemented with Torch reshape; no general einops compatibility claim',
 'Turbo range expression evaluated on CPU; no LCM execution','UV/vertex NumPy/Torch functions execute directly; no rasterizer, cv2, trimesh or xatlas execution'],
 'not_claimed':['complete Paint inference','trained neural geometry or texture quality','2.1 PBR implementation','rendering','neural upscaling','training run']}
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({'status':result['status'],'checks':len(checks),'counts':counts}))
sys.exit(0 if error is None else 1)
