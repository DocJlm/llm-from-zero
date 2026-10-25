"""Bounded CPU execution of selected, read upstream functions. No pretrained model."""
from pathlib import Path
import ast,collections,hashlib,json,math,types
import numpy as np
import torch
from torch import nn,Tensor
import torch.nn.functional as F
from PIL import Image
from typing import Dict,Tuple,Literal,Union
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
C=R/'.references/hunyuan-world-geometry-v1/HY-World-2.0/hyworld2'
O=D/'fixtures';O.mkdir(exist_ok=False);rows=[];counts=collections.Counter();extractions=[]
torch.set_num_threads(1);torch.manual_seed(17)
def extract(path,names,namespace):
    raw=path.read_bytes();tree=ast.parse(raw.decode('utf8'));selected=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
    assert {n.name for n in selected}==set(names)
    # No upstream module imports or package initializers; exact selected AST bodies only.
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(path),'exec'),namespace)
    for n in selected:
        extractions.append({'path':path.relative_to(R).as_posix(),'sha256':hashlib.sha256(raw).hexdigest(),'name':n.name,'lines':[n.lineno,n.end_lineno]})
        if isinstance(n,ast.FunctionDef):
            fn=namespace[n.name]
            def wrapped(*args,_fn=fn,_key=n.name,**kwargs):counts[_key]+=1;return _fn(*args,**kwargs)
            namespace[n.name]=wrapped
    return namespace
def record(name,**values):rows.append({'name':name,**values})
def close(a,b,atol=1e-6):torch.testing.assert_close(torch.as_tensor(a),torch.as_tensor(b),atol=atol,rtol=1e-6,check_dtype=False)
env={'torch':torch,'np':np,'Tuple':Tuple}
geo=extract(C/'worldrecon/hyworldmirror/models/utils/geometry.py',['depth_to_camera_coords','depth_to_world_coords_points','closed_form_inverse_se3'],env)
extract(C/'worldgen/src/pointcloud.py',['points_padding','depth2pcd'],env)
K=torch.tensor([[[2.,0,1],[0,4,1],[0,0,1]]]);depth=torch.tensor([[[2.,2.,2.],[2.,2.,2.]]])
cam,mask=geo['depth_to_camera_coords'](depth,K)
close(cam[0,0,0],[-1.,-.5,2.]);close(cam[0,1,1],[0,0,2.]);assert mask.all()
assert float(cam[0,0,0].norm())>float(depth[0,0,0])
record('Z_depth_not_ray_length',corner=cam[0,0,0].tolist(),distance=float(cam[0,0,0].norm()),Z=2)
T=torch.eye(4)[None];T[0,:3,:3]=torch.tensor([[0.,0,1],[0,1,0],[-1,0,0]]);T[0,:3,3]=torch.tensor([3.,2.,1.])
world,cam2,valid=geo['depth_to_world_coords_points'](depth,T,K)
close(world[0,0,0],[5,1.5,2]);close(cam,cam2)
Ti=geo['closed_form_inverse_se3'](T);close(Ti@T,torch.eye(4)[None]);close(Ti,torch.linalg.inv(T))
record('camera_world_inverse_roundtrip',world_corner=world[0,0,0].tolist(),c2w=T.tolist(),w2c=Ti.tolist())
yy,xx=torch.meshgrid(torch.arange(2),torch.arange(3),indexing='ij');pixels=torch.stack([xx,yy,torch.ones_like(xx)],-1).reshape(-1,3).float()
pcd,colors=geo['depth2pcd'](Ti[0],K[0],pixels,depth[0],torch.arange(18).reshape(6,3),torch.ones((2,3),dtype=torch.bool))
close(pcd,world.reshape(-1,3));assert colors.shape==(6,3)
record('worldgen_and_worldrecon_backprojection_agree',points=6)
bad=torch.tensor([[[0.,-1.,float('inf')]]]);_,validbad=geo['depth_to_camera_coords'](bad,K)
assert validbad.tolist()==[[[False,False,True]]]
record('positive_depth_predicate_does_not_check_finite',source_mask=validbad.tolist(),contract_requires_finite=True)
scaled=T.clone();scaled[0,0,0]=2
badinv=geo['closed_form_inverse_se3'](scaled);assert not torch.allclose(badinv@scaled,torch.eye(4)[None])
record('SE3_inverse_requires_orthonormal_R',nonrigid_input_rejected_by_our_contract=True,helper_does_not_validate_rotation=True)
# Exact coordinate conversion algebra used by point_rendering. PyTorch3D is not installed.
Tconverted=T.clone();Tconverted[:,:,0]*=-1;Tconverted[:,:,1]*=-1;Wconverted=torch.linalg.inv(Tconverted)
row_points=world.reshape(-1,3)@Tconverted[0,:3,:3]+Wconverted[0,:3,3]
expected=cam.reshape(-1,3)*torch.tensor([-1.,-1.,1.]);close(row_points,expected)
record('pytorch3d_row_transform_algebra',xyz_signs=[-1,-1,1],points=6,rasterizer_executed=False)
zbuf=torch.tensor([[[[-1.,-1.],[2.,3.]]]]);missing=(zbuf[...,0:1]==-1).float()
assert missing.flatten().tolist()==[1,0]
record('point_renderer_mask_means_hole',depth_samples=zbuf.tolist(),hole_mask=missing.tolist(),not_valid_mask=True)
pri=extract(C/'worldrecon/hyworldmirror/models/utils/priors.py',['normalize_poses','normalize_depth'],{'torch':torch})
poses=torch.eye(4)[None,None,:,:].repeat(1,3,1,1)[:,:,:3];poses[0,:,0,3]=torch.tensor([-2.,0.,2.])
n1,stats=pri['normalize_poses'](poses.clone(),return_stats=True)
close(n1[0,:,0,3],[.1,.5,.9]);close(stats['scale_factors'],[5.])
shift=poses.clone();shift[:,:,:3,3]=shift[:,:,:3,3]*3+torch.tensor([8.,5.,2.])
n2=pri['normalize_poses'](shift);close(n1,n2)
record('pose_conditioning_normalization_loses_global_similarity',normalized_positions=n1[0,:,:3,3].tolist())
d=torch.tensor([[[[1.,2.],[3.,4.]],[[10.,20.],[30.,40.]]]])
nd=pri['normalize_depth'](d);close(nd[:,0],nd[:,1],atol=1e-6)
record('depth_prior_normalized_per_view',input=d.tolist(),normalized=nd.tolist(),not_raw_metric_output=True)
constant=pri['normalize_depth'](torch.ones((1,1,2,2))*3);zero=pri['normalize_depth'](torch.zeros((1,1,2,2)))
assert not constant.any() and not zero.any()
record('constant_and_zero_depth_prior_both_map_zero',distinct_validity_not_in_this_normalizer=True)
grid=extract(C/'worldrecon/hyworldmirror/models/utils/grid.py',['create_uv_grid','position_grid_to_embed'],{'torch':torch})
uv=grid['create_uv_grid'](4,2);assert uv.shape==(2,4,2);close(uv[0,1,0]-uv[0,0,0],uv[1,0,1]-uv[0,0,1])
record('UV_grid_actual_shape_and_aspect',shape=list(uv.shape),not_same_as_separate_RoPE=True)
embedding=grid['position_grid_to_embed'](uv,8);assert embedding.shape==(2,4,8)
record('sinusoidal_grid_embedding',shape=list(embedding.shape))
infenv={'torch':torch,'np':np,'Image':Image,'Path':Path,'json':json}
extract(C/'worldrecon/hyworldmirror/utils/inference_utils.py',['_calculate_resize_dims','compute_adaptive_target_size','compute_preprocessing_transform','load_prior_camera','_read_depth_file','load_prior_depth'],infenv)
image1=O/'image_a.png';image2=O/'image_b.png';Image.new('RGB',(518,378),(30,60,90)).save(image1);Image.new('RGB',(1036,756),(30,60,90)).save(image2)
effective=infenv['compute_adaptive_target_size']([image1],259);dims=infenv['_calculate_resize_dims'](518,378,effective,'crop');assert effective==252 and dims==(252,182)
record('current_preprocessing_possible_low_resolution',nominal_long_edge=259,effective=effective,width_height=list(dims),not_proof_of_paper_benchmark_config=True)
xf1=infenv['compute_preprocessing_transform']([image1],252);xf2=infenv['compute_preprocessing_transform']([image2],252)
assert xf1['scale_x']==2*xf2['scale_x'] and xf1['scale_y']==2*xf2['scale_y']
cams={'extrinsics':[{'camera_id':i,'matrix':torch.eye(4).tolist()} for i in range(2)],
      'intrinsics':[{'camera_id':i,'matrix':[[100*(i+1),0,259*(i+1)],[0,100*(i+1),189*(i+1)],[0,0,1]]} for i in range(2)]}
cf=O/'cameras.json';cf.write_text(json.dumps(cams),encoding='utf8')
ep,kp=infenv['load_prior_camera'](cf,[image1,image2],xf1)
near_correct=cams['intrinsics'][1]['matrix'][0][0]*xf2['scale_x'];assert math.isclose(float(kp[0,1,0,0]),2*near_correct,rel_tol=1e-6)
record('first_image_transform_is_not_per_image_transform',second_fx_with_first_transform=float(kp[0,1,0,0]),correct_second_fx=near_correct,scope='static pipeline currently shares first-image transform; equal original sizes avoid this case')
# K transform agrees with projected-coordinate scaling and crop under its stated convention.
xf=dict(xf1,scale_x=.5,scale_y=.25,crop_x=3,crop_y=2)
_,kt=infenv['load_prior_camera'](cf,[image1,image2],xf)
pixel=torch.tensor([300.,210.,1.]);p=torch.linalg.solve(torch.tensor(cams['intrinsics'][0]['matrix']).float(),pixel)
projected=kt[0,0]@p;projected=projected/projected[-1];close(projected[:2],[147,50.5])
record('K_resize_and_crop_projection',pixel_in=pixel.tolist(),pixel_out=projected.tolist(),half_pixel_convention_separate=True)
duplicate={'intrinsics':[cams['intrinsics'][0],cams['intrinsics'][0]]};dup=O/'duplicate-cameras.json';dup.write_text(json.dumps(duplicate),encoding='utf8')
_,dupk=infenv['load_prior_camera'](dup,[image1,image2]);assert dupk is not None and not dupk[0,1].any()
record('matched_count_not_unique_camera_coverage',missing_row_accepted_by_helper=True,our_protocol_requires_unique_complete_ids=True)
dd=O/'depths';dd.mkdir();np.save(dd/'image_a.npy',np.array([[1,2],[3,4]],dtype=np.float32))
readback=infenv['_read_depth_file'](dd/'image_a.npy');assert np.array_equal(readback,[[1,2],[3,4]])
assert infenv['load_prior_depth'](dd,[image1,image2],2,2) is None
record('missing_one_depth_disables_depth_prior',npy_readback=readback.tolist(),cv2_not_called=True)
saveenv={'torch':torch,'np':np,'Image':Image,'Path':Path}
extract(C/'worldrecon/hyworldmirror/utils/save_utils.py',['save_depth_png','save_depth_npy'],saveenv)
saveenv['save_depth_png'](O/'depth-display.png',torch.tensor([[1.,2.],[3.,4.]]));saveenv['save_depth_npy'](O/'depth-raw.npy',torch.tensor([[1.,2.],[3.,4.]]))
pixels=np.asarray(Image.open(O/'depth-display.png'));rawdepth=np.load(O/'depth-raw.npy')
assert pixels.tolist()==[[0,85],[170,255]] and rawdepth.tolist()==[[1,2],[3,4]]
record('depth_display_not_metric_roundtrip',display_pixels=pixels.tolist(),raw_npy=rawdepth.tolist())
oldrope=R/'.references/hunyuan-world-primary-v1/HY-World-2.0/hyworld2/worldrecon/hyworldmirror/models/layers/norm_rope.py'
ropeenv={'torch':torch,'np':np,'nn':nn,'Tensor':Tensor,'math':math,'Dict':Dict,'Tuple':Tuple,'Literal':Literal,'Union':Union}
extract(oldrope,['PositionGetter','_rotate_half','NormalizedRotaryPositionEmbedding2D'],ropeenv)
rope=ropeenv['NormalizedRotaryPositionEmbedding2D'](head_dim=4).eval();getter=ropeenv['PositionGetter']();rope_calls=0
def ref_rot(tokens,pos,H,W):
    coords=2*(pos.float()+.5)/torch.tensor([H,W])-1
    phase=2*math.pi*coords;phase=torch.cat([phase,phase],-1)[:,None]
    a,b=tokens.chunk(2,-1);return tokens*phase.cos()+torch.cat([-b,a],-1)*phase.sin()
for H,W in [(2,3),(4,6)]:
    plain=getter(1,H,W,torch.device('cpu'));shifted=torch.cat([torch.zeros((1,7,2),dtype=torch.long),plain+1],dim=1)
    t=torch.ones((1,2,H*W,4));ts=torch.ones((1,2,7+H*W,4))
    with torch.no_grad():
        rp=rope(t,plain);rs=rope(ts,shifted);rope_calls+=2
    close(rp,ref_rot(t,plain,H,W));close(rs,ref_rot(ts,shifted,H+1,W+1))
    difference=float((rp-rs[:,:,7:]).abs().max());assert difference>.1
    record('RoPE_caller_offset_'+str(H)+'x'+str(W),inferred_HW=[H+1,W+1],patch_first_coords=[3/(H+1)-1,3/(W+1)-1],max_rotation_delta=difference,special_tokens=7)
class RopeRecorder(nn.Module):
    def __init__(self):super().__init__();self.inner=rope;self.pos=[]
    def forward(self,tokens,pos):self.pos.append(pos.clone());return self.inner(tokens,pos)
attnenv={'torch':torch,'Tensor':Tensor,'nn':nn,'F':F}
extract(C/'worldrecon/hyworldmirror/models/layers/attention.py',['Attention'],attnenv)
recorder=RopeRecorder();attn=attnenv['Attention'](dim=8,num_heads=2,rope=recorder).eval()
pos=torch.cat([torch.zeros((1,7,2),dtype=torch.long),getter(1,2,3,torch.device('cpu'))+1],1)
with torch.no_grad():aout=attn(torch.arange(104,dtype=torch.float32).reshape(1,13,8)/100,pos)
assert aout.shape==(1,13,8) and torch.isfinite(aout).all() and len(recorder.pos)==2
assert torch.equal(recorder.pos[0],pos) and torch.equal(recorder.pos[1],pos);rope_calls+=2
record('Attention_passes_same_offset_positions_to_Q_K',top_level_forwards=1,trainable_parameters=sum(p.numel() for p in attn.parameters()),weights_random=True,output_shape=list(aout.shape),CPU_FP32_SDPA=True)
result={'passed':True,'groups':len(rows),'examples':rows,'function_calls':dict(counts),'source_extractions':extractions,
 'actual_random_attention_forwards':1,'actual_RoPE_forwards':rope_calls,'new_autograd_calls':0,'new_optimizer_updates':0,'pretrained_model_runs':0,
 'not_executed':['PyTorch3D rasterizer','OpenCV depth resize/PNG loader','full image pipeline','multiGPU collectives','pretrained WorldMirror/WorldStereo'],
 'fixtures':[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(O.rglob('*')) if p.is_file()]}
with (D/'component-results.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'groups':len(rows),'attention_forwards':1,'RoPE_forwards':rope_calls,'optimizer_updates':0}))
