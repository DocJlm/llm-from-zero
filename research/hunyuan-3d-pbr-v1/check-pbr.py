"""Bounded CPU contracts: real source processors with tiny Torch projections;
explicit reshape/render adapters; no Diffusers UNet, rasterizer or Blender run.
"""
from pathlib import Path
import ast,copy,hashlib,json,sys,traceback,io,os
from types import SimpleNamespace
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
from PIL import Image
D=Path(__file__).resolve().parent;R=D.parents[1];C=R/'.references/hunyuan-3d-pbr-v1';P='Hunyuan3D-2.1/hy3dpaint/'
OUT=D/'pbr-checks-v1.json';assert not OUT.exists()
torch.set_num_threads(1);torch.manual_seed(2103)
checks=[];bindings=[];observations={}
counts={'reference_processor_forwards':0,'pose_processor_forwards':0,'image_projection_forwards':0,'autograd_calls':0,
 'voxel_single_calls':0,'voxel_pyramid_calls':0,'view_selection_recorder_calls':0,'material_getter_calls':0,
 'PNG_channel_pack_calls':0,'optimizer_updates':0,'GPU_calls':0,'weights_downloaded':0,'Blender_calls':0}
def check(name,condition):
    checks.append({'name':name,'passed':bool(condition)})
    if not bool(condition):raise AssertionError(name)
def rearrange(x,pattern,**k):
    p=pattern.replace(' ','')
    if p=='bn_pbrslc->(bn_pbrs)lc':return x.reshape(x.shape[0]*x.shape[1],*x.shape[2:])
    if p=='bnc->(bn)c':return x.reshape(-1,x.shape[-1])
    if p=='(bnt)nc->b(ntn)c':return x.reshape(x.shape[0]//k['nt'],k['nt']*x.shape[1],x.shape[2])
    if p=='bnc(num_hgrid_h)(num_wgrid_w)->bnnum_hnum_wcgrid_hgrid_w':
        b,n,c,h,w=x.shape;nh,nw=k['num_h'],k['num_w']
        return x.reshape(b,n,c,nh,h//nh,nw,w//nw).permute(0,1,3,5,2,4,6)
    if p=='bnchw->b(nhw)c':return x.permute(0,1,3,4,2).reshape(x.shape[0],-1,x.shape[2])
    raise AssertionError('Unimplemented literal reshape '+pattern)
def get(path,names,extra=None):
    file=C/path;tree=ast.parse(file.read_text('utf8'));nodes=[]
    for name in names:
        parts=name.split('.');n=next(n for n in tree.body if getattr(n,'name',None)==parts[0])
        if len(parts)>1:n=next(n for n in n.body if getattr(n,'name',None)==parts[1])
        bindings.append({'path':file.relative_to(R).as_posix(),'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'name':name,'lines':[n.lineno,n.end_lineno],
                         'AST_sha256':hashlib.sha256(ast.dump(n,include_attributes=False).encode()).hexdigest()})
        nodes.append(copy.deepcopy(n))
    ns={'torch':torch,'nn':nn,'F':F,'np':np,'Image':Image,'os':os,'StringIO':io.StringIO,'rearrange':rearrange}
    if extra:ns.update(extra)
    module=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+nodes,type_ignores=[])
    exec(compile(ast.fix_missing_locations(module),str(file),'exec'),ns)
    return ns
class ProjectionCarrier(nn.Module):
    """Original small attention metadata/linear layers; not Diffusers Attention."""
    def __init__(self,width,heads):
        super().__init__();self.heads=heads;self.norm_cross=False;self.residual_connection=False;self.rescale_output_factor=1.
        self.to_q=nn.Linear(width,width,bias=False);self.to_k=nn.Linear(width,width,bias=False);self.to_v=nn.Linear(width,width,bias=False)
        self.to_out=nn.ModuleList([nn.Linear(width,width,bias=False),nn.Identity()])
def split_heads(x,heads):return x.reshape(x.shape[0],x.shape[1],heads,-1).transpose(1,2)
def run():
    ns=get(P+'hunyuanpaintpbr/unet/attn_processor.py',['AttnUtils','BaseAttnProcessor','RotaryEmbedding','AttnCore','PoseRoPEAttnProcessor2_0','RefAttnProcessor2_0'])
    Rope=ns['RotaryEmbedding'];pos=torch.tensor([[[0,1,2],[3,2,1],[1,1,1]]])
    cs=Rope.get_3d_rotary_pos_embed(pos,16,8)
    check('RoPE dimension divides6 6 4 at head16',cs[0].shape==(1,3,16))
    z=Rope.get_3d_rotary_pos_embed(torch.zeros_like(pos),16,8)
    check('origin RoPE is identity phase',torch.equal(z[0],torch.ones_like(z[0])) and torch.equal(z[1],torch.zeros_like(z[1])))
    q=torch.randn(1,2,3,16);k=torch.randn_like(q)
    qr=Rope.apply_rotary_emb(q,cs);kr=Rope.apply_rotary_emb(k,cs)
    check('RoPE preserves per-token norm',torch.allclose(q.square().sum(-1),qr.square().sum(-1),atol=2e-5))
    check('same-position rotation preserves qk dot',torch.allclose((q*k).sum(-1),(qr*kr).sum(-1),atol=2e-5))
    check('different-position cross-token dot changes',not torch.allclose((q[:,:,0]*k[:,:,1]).sum(-1),(qr[:,:,0]*kr[:,:,1]).sum(-1)))
    bad=False
    try:Rope.get_3d_rotary_pos_embed(pos,8,8)
    except AssertionError:bad=True
    check('head8 rejected because three-axis split not even',bad)

    pose=ns['PoseRoPEAttnProcessor2_0']();a=ProjectionCarrier(32,2)
    x=torch.randn(2,3,32,requires_grad=True);indices={'voxel_indices':pos.clone(),'voxel_resolution':8}
    output=pose(a,x,position_indices=indices,n_pbrs=2);counts['pose_processor_forwards']+=1
    cos,sin=Rope.get_3d_rotary_pos_embed(pos.repeat_interleave(2,dim=0),16,8)
    q0=split_heads(a.to_q(x),2);k0=split_heads(a.to_k(x),2);v0=split_heads(a.to_v(x),2)
    expected=F.scaled_dot_product_attention(Rope.apply_rotary_emb(q0,(cos,sin)),Rope.apply_rotary_emb(k0,(cos,sin)),v0).transpose(1,2).reshape(2,3,32)
    expected=a.to_out[0](expected)
    check('source Pose processor matches QK-only manual rotation',torch.allclose(output,expected,atol=1e-6))
    check('pose cache keyed by head dimension',16 in indices and indices[16][0].shape==(2,3,16))
    again=pose(a,x,position_indices=indices,n_pbrs=2);counts['pose_processor_forwards']+=1
    check('fixed-input cached pose output matches',torch.equal(output,again))
    baseline=pose(a,x);counts['pose_processor_forwards']+=1
    check('position rotation changes actual attention output',not torch.allclose(output,baseline,atol=1e-7))
    output.square().sum().backward();counts['autograd_calls']+=1
    check('actual pose projection gradient finite nonzero',bool(torch.isfinite(x.grad).all()) and bool((x.grad!=0).any()))

    differences=[]
    for heads in [1,2]:
        a=ProjectionCarrier(4,heads);proc=ns['RefAttnProcessor2_0'](query_dim=4,heads=heads,dim_head=4//heads,bias=False,out_bias=False)
        a.processor=proc
        with torch.no_grad():
            for layer in [a.to_q,a.to_k,a.to_v,a.to_out[0],proc.to_out_mr[0]]:layer.weight.copy_(torch.eye(4))
            proc.to_v_mr.weight.copy_(torch.diag(torch.tensor([11.,13.,17.,19.])))
        hx=torch.tensor([[[.1,.2,.3,.4],[.4,.2,.5,-.1]]]);context=torch.tensor([[[1.,2.,3.,4.],[4.,1.,2.,3.]]])
        out=proc(a,hx,context);counts['reference_processor_forwards']+=1
        qh,kh=split_heads(hx,heads),split_heads(context,heads)
        separate=[]
        for vv in [a.to_v(context),proc.to_v_mr(context)]:
            separate.append(F.scaled_dot_product_attention(qh,kh,split_heads(vv,heads)).transpose(1,2).reshape(1,2,4))
        manual=torch.stack(separate,1);error=float((out-manual).abs().max().detach());differences.append({'heads':heads,'max_difference_from_separate_material_attention':error})
        if heads==1:check('one-head reference equals separate material V calculations',torch.allclose(out,manual,atol=1e-5))
        else:check('multihead concatenation differs from independent per-material V layout',error>1)
        packed=torch.cat([a.to_v(context),proc.to_v_mr(context)],-1)
        packed_out=F.scaled_dot_product_attention(qh,kh,split_heads(packed,heads))
        literal=torch.stack([s.transpose(1,2).reshape(1,2,4) for s in packed_out.split(4//heads,-1)],1)
        check(f'reference source follows literal concatenated-V packing heads{heads}',torch.allclose(out,literal,atol=1e-5))
    observations['reference_V_layout']=differences

    helpers=get(P+'hunyuanpaintpbr/unet/modules.py',['compute_discrete_voxel_indice','calc_multires_voxel_idxs','ImageProjModel'])
    position=torch.ones(1,1,3,8,8,dtype=torch.float16);position[:,:,:,0,0]=.5;fresh=position.clone()
    pyramid=helpers['calc_multires_voxel_idxs'](position,grid_resolutions=[4,2],voxel_resolutions=[32,16]);counts['voxel_pyramid_calls']+=1
    alone=helpers['compute_discrete_voxel_indice'](fresh.clone(),grid_resolution=2,voxel_resolution=16);counts['voxel_single_calls']+=1
    check('half position map background mutated to zero',bool((position[:,:,:,1:,1:]==0).all()))
    check('coarse pyramid differs from fresh-input quantization',not torch.equal(pyramid[4]['voxel_indices'][0,0],alone[0,0,:,0,0]))
    observations['voxel_pyramid']={'coarse_after_fine':pyramid[4]['voxel_indices'][0,0].tolist(),'coarse_from_fresh':alone[0,0,:,0,0].tolist()}
    proj=helpers['ImageProjModel'](cross_attention_dim=4,clip_embeddings_dim=6,clip_extra_context_tokens=4)
    features=torch.randn(2,3,6,requires_grad=True);pout=proj(features);counts['image_projection_forwards']+=1
    check('DINO projector expands each input token by four',pout.shape==(2,12,4))
    pout.square().sum().backward();counts['autograd_calls']+=1
    check('projector gradient finite',bool(torch.isfinite(features.grad).all()))

    View=get(P+'utils/pipeline_utils.py',['ViewProcessor'])['ViewProcessor']
    class RendererRecorder:
        def __init__(self):self.default_resolution=(2048,2048);self.scales=[]
        def set_default_render_resolution(self,x):self.default_resolution=x
        def set_boundary_unreliable_scale(self,x):self.scales.append(x)
        def get_face_areas(self,from_one_index):return np.array([0.,97.,1.,2.])
        def render_alpha(self,elev,azim,return_type):
            return np.array([0,1 if azim<6 else 2 if azim==6 else 3]).reshape(1,1,2,1)
    rr=RendererRecorder();vp=View(SimpleNamespace(),rr)
    elevs,azims,weights=vp.bake_view_selection([0]*8,list(range(8)),[1.]*8,8);counts['view_selection_recorder_calls']+=1
    check('view selection uses areas and strict one-percent gain',azims==[0,1,2,3,4,5,7])
    check('view selection restores render resolution',rr.default_resolution==(2048,2048))
    _,few,_=vp.bake_view_selection([0]*8,list(range(8)),[1.]*8,4);counts['view_selection_recorder_calls']+=1
    check('limit below6 still returns6 fixed views',len(few)==6)

    freeze=get(P+'hunyuanpaintpbr/pipeline.py',['HunyuanPaintPipeline.set_learned_parameters'])['set_learned_parameters']
    params={n:nn.Parameter(torch.ones(1)) for n in ['unet.attn1.to_q.weight','unet.attn1.processor.to_v_mr.weight','unet_dual.conv.weight','unet.attn_multiview.to_q.weight','unet.image_proj_model_dino.weight']}
    freeze(SimpleNamespace(unet=SimpleNamespace(named_parameters=lambda:params.items())))
    check('freeze original attention and dual reference',not params['unet.attn1.to_q.weight'].requires_grad and not params['unet_dual.conv.weight'].requires_grad)
    check('new material DINO multiview parameters trainable',all(params[n].requires_grad for n in params if n not in ['unet.attn1.to_q.weight','unet_dual.conv.weight']))
    vm=get(P+'hunyuanpaintpbr/unet/model.py',['extract_into_tensor','HunyuanPaint.get_v','HunyuanPaint.predict_start_from_z_and_v'])
    cfg=SimpleNamespace(sqrt_alphas_cumprod=torch.tensor([.6]),sqrt_one_minus_alphas_cumprod=torch.tensor([.8]))
    clean=torch.tensor([[1.,2.]]);noise=torch.tensor([[3.,4.]]);t=torch.tensor([0])
    vv=vm['get_v'](cfg,clean,noise,t);xt=.6*clean+.8*noise
    check('diffusion v-target reconstructs clean latent',torch.allclose(vm['predict_start_from_z_and_v'](cfg,xt,t,vv),clean,atol=1e-6))
    check('diffusion v-target differs from linear Flow target',not torch.allclose(vv,clean-noise))

    file=C/P/'hunyuanpaintpbr/pipeline.py';tree=ast.parse(file.read_text('utf8'))
    statements=[n for n in ast.walk(tree) if isinstance(n,(ast.Assign,ast.AugAssign)) and n.lineno in [685,688]]
    assert len(statements)==2;statements.sort(key=lambda n:n.lineno)
    fn=ast.parse('def cfg(noise_pred_uncond,noise_pred_ref,noise_pred_full,self,view_scale_tensor):\n return noise_pred\n').body[0]
    fn.body=copy.deepcopy(statements)+fn.body;ns_cfg={};exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),str(file),'exec'),ns_cfg)
    bindings.append({'path':file.relative_to(R).as_posix(),'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'name':'CFG two source assignments','lines':[685,688]})
    u,r,f=torch.tensor([1.]),torch.tensor([2.]),torch.tensor([4.]);sc=SimpleNamespace(guidance_scale=3.)
    first=ns_cfg['cfg'](u,r,f,sc,torch.tensor([1.]))
    second=ns_cfg['cfg'](u,r+99,f,sc,torch.tensor([1.]))
    check('two equal CFG increments cancel intermediate reference prediction',torch.allclose(first,second) and torch.allclose(first,u+3*(f-u)))

    getter=get(P+'DifferentiableRenderer/MeshRender.py',['MeshRender.get_texture_mr'])['get_texture_mr']
    mr=torch.tensor([[[.2,.4,.9]]]);metal,rough=getter(SimpleNamespace(tex_mr=mr));counts['material_getter_calls']+=1
    check('internal MR reads R metal G rough ignores B',np.allclose(metal,.2) and np.allclose(rough,.4))
    folder=D/'fixtures';folder.mkdir(exist_ok=False)
    Image.fromarray(np.full((2,2),51,np.uint8)).save(folder/'metal.png')
    Image.fromarray(np.full((2,2),102,np.uint8)).save(folder/'rough.png')
    pack=get(P+'convert_utils.py',['combine_metallic_roughness'])['combine_metallic_roughness']
    pack(str(folder/'metal.png'),str(folder/'rough.png'),str(folder/'packed.png'));counts['PNG_channel_pack_calls']+=1
    pixels=np.asarray(Image.open(folder/'packed.png'))
    check('standalone helper packs G rough B metal R white',np.array_equal(pixels,np.tile(np.array([255,102,51],np.uint8),(2,2,1))))
    obj=get(P+'DifferentiableRenderer/mesh_utils.py',['_create_obj_content'])['_create_obj_content']
    content=obj(np.array([[0,0,0],[1,0,0],[0,1,0]]),np.array([[0,0],[1,0],[0,1]]),np.array([[0,1,2]]),np.array([[2,1,0]]),'fixture')
    (folder/'fixture.obj').write_text(content,'utf8')
    check('OBJ uses distinct one-based vertex and UV indices','f 1/3 2/2 3/1' in content)
    observations['fixture_files']=[{'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(folder.iterdir())]

error=None
try:run()
except Exception:error=traceback.format_exc();print(error)
result={'status':'passed' if error is None else 'failed','checks':checks,'counts':counts,'bindings':bindings,'observations':observations,'error':error,
 'environment':{'python':sys.version,'torch':torch.__version__,'numpy':np.__version__,'device':'cpu'},
 'adaptations':['Source processors use original tiny Torch ProjectionCarrier rather than Diffusers Attention; Q/K/V/out and SDPA execute, no UNet','Only five explicitly listed einops reshape patterns are adapted with Torch','View selection uses a face-id/area recorder, no rasterization','Four local fixtures are original numeric test data, not generated model media','Standalone PNG packing utility is tested separately; production pipeline uses Blender and has NOT been executed'],
 'not_claimed':['pretrained PBR generation','Blender export success','material quality','complete training','full dependency compatibility']}
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({'status':result['status'],'checks':len(checks),'counts':counts,'observations':{k:v for k,v in observations.items() if k!='fixture_files'}}))
sys.exit(0 if error is None else 1)
