"""Bounded CPU diagnostics of inspected function bodies, not a DA3 model reproduction.

Only explicitly selected AST definitions are compiled. Package imports, CLI entrypoints,
checkpoint loading and data loaders are never executed. Original bytes stay ignored.
The plain dict output adapter replaces addict.Dict only for tiny head shape diagnostics.
"""
from pathlib import Path
import ast, hashlib, json, math, sys, warnings
from typing import List, Tuple, Sequence, Union, Optional
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
C = R / '.references' / D.name / 'da3/src/depth_anything_3'
torch.set_num_threads(2)
torch.manual_seed(42)
np.random.seed(42)
torch.set_grad_enabled(False)
loaded = []
checks = []
scope = {'full_DA3_forward_calls': 0, 'pretrained_weights_loaded': 0, 'training_steps': 0,
         'GPU_calls': 0, 'dataset_downloads': 0, 'dependency_installs': 0,
         'random_tiny_head_forward_calls': 0, 'backbone_forward_calls': 0}

def namespace():
    return dict(torch=torch, nn=nn, F=F, np=np, Dict=dict, TyDict=dict,
                List=List, Tuple=Tuple, Sequence=Sequence, Union=Union, Optional=Optional)

def load(rel, names, ns, owner=None):
    p = C / rel
    raw = p.read_bytes()
    tree = ast.parse(raw.decode())
    candidates = tree.body if owner is None else next(n.body for n in tree.body if isinstance(n, ast.ClassDef) and n.name == owner)
    selected = [n for n in candidates if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]
    assert {n.name for n in selected} == set(names), (rel, names)
    for n in selected:
        # JIT decoration is omitted; the exact function body is executed eagerly on CPU.
        decorators = [ast.unparse(x) for x in getattr(n, 'decorator_list', [])]
        n.decorator_list = []
        loaded.append({'source': rel, 'name': n.name, 'owner': owner, 'lines': [n.lineno, n.end_lineno],
                       'file_sha256': hashlib.sha256(raw).hexdigest(), 'removed_decorators': decorators})
    module = ast.Module(body=[ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0)] + selected, type_ignores=[])
    ast.fix_missing_locations(module)
    exec(compile(module, str(p), 'exec'), ns)
    return ns

def passed(name, **details):
    checks.append({'name': name, 'passed': True, **details})
    print(name, 'passed', flush=True)

def close(a, b, atol=1e-5):
    a, b = np.asarray(a), np.asarray(b)
    assert np.allclose(a, b, atol=atol, rtol=1e-5), (a, b)

g = namespace()
load('utils/geometry.py', ['affine_inverse', 'affine_inverse_np', 'transpose_last_two_axes', 'as_homogeneous',
     'homogenize_points', 'inverse_intrinsic_matrix', 'pixel_space_to_camera_space',
     'camera_space_to_world_space', 'unproject_depth', 'quat_to_mat', 'mat_to_quat',
     '_sqrt_positive_part', 'standardize_quaternion'], g)
angle = 0.31
rot = torch.tensor([[math.cos(angle), 0, math.sin(angle)], [0, 1, 0], [-math.sin(angle), 0, math.cos(angle)]])
c2w = torch.eye(4)
c2w[:3, :3] = rot
c2w[:3, 3] = torch.tensor([1., 2., 3.])
w2c = g['affine_inverse'](c2w)
close(w2c @ c2w, np.eye(4))
close(g['affine_inverse_np'](c2w.numpy()), w2c)
K = torch.tensor([[2., 0, 0], [0, 2., 0], [0, 0, 1.]])[None,None]
depth = torch.full((1,1,2,3,1), 2.)
points = g['unproject_depth'](depth, K, c2w[None,None])
expected_cam = torch.tensor([2., 1., 2.])
close(points[0,0,1,2], rot @ expected_cam + c2w[:3,3])
assert float(expected_cam.norm()) == 3. and float(depth[0,0,1,2,0]) == 2.
passed('z_depth_and_rigid_direction', off_axis_Z=2, off_axis_range=3, point=points[0,0,1,2].tolist())

ray = dict(g)
load('utils/ray_utils.py', ['compute_optimal_rotation_intrinsics_batch', 'ql_decomposition',
     'find_homography_least_squares_weighted_torch', 'find_homography_least_squares_weighted_torch_batch',
     'ransac_find_homography_weighted_fast_batch', 'get_params_for_ransac', 'camray_to_caminfo'], ray)
ray_cases = []
for cx, cy in [(1.,1.), (1.25,0.8)]:
    h,w = 8,10
    yy,xx = torch.meshgrid((torch.arange(h)+.5)*2/h, (torch.arange(w)+.5)*2/w, indexing='ij')
    pp = torch.stack((xx,yy,torch.ones_like(xx)),-1)
    intr = torch.tensor([[1.6,0,cx],[0,1.2,cy],[0,0,1.]])
    dirs = torch.einsum('ij,hwj->hwi',rot @ torch.linalg.inv(intr),pp)
    centers = c2w[:3,3].expand(h,w,3)
    camray = torch.cat((dirs,centers),-1)[None,None]
    torch.manual_seed(42)
    rr,tt,ff,cp = ray['camray_to_caminfo'](camray,torch.ones(1,1,h,w))
    errs = {'rotation_max_abs':float((rr[0,0]-rot).abs().max()),
            'focal_max_abs':float((ff[0,0]-torch.tensor([1.6,1.2])).abs().max()),
            'principal_max_abs':float((cp[0,0]-torch.tensor([cx,cy])).abs().max())}
    close(tt[0,0],c2w[:3,3])
    if cx == 1:
        assert max(errs.values()) < 2e-4
    else:
        assert errs['rotation_max_abs'] > .05 and errs['principal_max_abs'] > .05
    ray_cases.append({'input_principal':[cx,cy], 'output_principal':cp[0,0].tolist(),
                      'output_focal':ff[0,0].tolist(), **errs})
passed('ray_decoder_paper_defined_ray_diagnostic', cases=ray_cases,
       interpretation='Centered ideal camera round-trip passes; literal paper noncentral rays do not. Actual trained ray targets/checkpoints are unexamined, so this is not a model-accuracy claim.')

H = rot @ torch.tensor([[1/1.6,0,-.25/1.6],[0,1/1.2,.2/1.2],[0,0,1.]])
Q,L = ray['ql_decomposition'](H)
close(Q @ L,H)
assert torch.allclose(L,torch.tril(L),atol=1e-6)
qr,upper = torch.linalg.qr(H)
signs = torch.sign(torch.diagonal(upper))
qr,upper = qr*signs[None,:],signs[:,None]*upper
close(qr,rot)
passed('ql_vs_qr_convention', ql_reconstructs_H=True, ql_is_lower=True, qr_recovers_paper_R=True,
       note='This oracle follows column-vector d=R K^-1 p; do not silently substitute it for unpublished training target conventions.')

b = namespace(); b.update({k:g[k] for k in ['mat_to_quat','_sqrt_positive_part','standardize_quaternion']})
load('bench/utils.py',['calculate_auc_np','compare_translation_by_angle','translation_angle','build_pair_index',
     'closed_form_inverse_se3','align_to_first_camera','rotation_angle','se3_to_relative_pose_error','compute_pose'],b)
errors = np.array([0.,.9999,1.,2.9999,3.,3.0001,10.])
auc,hist = b['calculate_auc_np'](errors,np.zeros_like(errors),3)
close(hist,np.array([2,1,2])/7)
close(auc,10/21)
continuous = float(np.maximum(0,1-errors/3).mean())
assert auc > continuous + .1
passed('binned_auc_endpoint_and_joint_error', errors=errors.tolist(), histogram=hist.tolist(),
       upstream_auc=float(auc), continuous_comparison=continuous, at_threshold_in_final_bin=True)
tgt = torch.tensor([[1.,0,0],[1.,0,0]])
tst = torch.tensor([[-1.,0,0],[0.,0,0]])
angles = b['translation_angle'](tgt,tst)
close(angles,[0.,90.],atol=1e-3)
passed('translation_sign_and_zero_vector', angle_degrees=angles.tolist(), metric_is_not_translation_magnitude=True)

a=namespace();load('utils/alignment.py',['least_squares_scale_scalar','apply_metric_scaling','compute_sky_mask',
    'compute_alignment_mask','set_sky_regions_to_max_depth'],a)
base=torch.tensor([1.,2.,4.]); s=a['least_squares_scale_scalar'](base*2,base);close(s,2.)
metric=a['apply_metric_scaling'](torch.ones(1,1,2,2),torch.tensor([[[[600.,0,0],[0,300.,0],[0,0,1.]]]]));close(metric,1.5)
mask=a['compute_alignment_mask'](torch.tensor([1.,2.,3.,4.]),torch.tensor([True,True,False,True]),
    torch.tensor([1.,1.,1.,0.]),torch.ones(4),torch.tensor(2.))
assert mask.tolist()==[False,True,False,False]
passed('nested_scale_focal_and_selection', shared_scale=float(s), canonical_focal=300, metric_multiplier=1.5,
       alignment_mask=mask.tolist(), scale_has_no_intercept=True)

tf=namespace(); load('model/utils/transform.py',['extri_intri_to_pose_encoding','pose_encoding_to_extri_intri',
    'quat_to_mat','mat_to_quat','_sqrt_positive_part','standardize_quaternion'],tf)
intr=torch.tensor([[[[500.,0,310.],[0,600.,230.],[0,0,1.]]]])
enc=tf['extri_intri_to_pose_encoding'](c2w[None,None],intr,(480,640))
ext2,intr2=tf['pose_encoding_to_extri_intri'](enc,(480,640))
close(ext2,c2w[None,None,:3])
close(intr2[0,0,:2,2],[320.,240.]);close(torch.diagonal(intr2[0,0])[:2],[500.,600.])
passed('camera_encoding_principal_point_loss', original_principal=[310,230], decoded_principal=[320,240],
       encoded_dimensions=9, rigid_roundtrip=True)

inp=namespace();load('utils/io/input_processor.py',['_resize_ixt','_crop_ixt'],inp,owner='InputProcessor')
orig=np.array([[800.,0,319.],[0,600.,239.],[0,0,1.]])
scaled=inp['_resize_ixt'](None,orig,640,480,320,240)
cropped=inp['_crop_ixt'](None,scaled,320,240,308,224)
close(cropped,[[400,0,153.5],[0,300,111.5],[0,0,1]])
close(orig,[[800,0,319],[0,600,239],[0,0,1]])
passed('resize_then_crop_intrinsics', output=cropped.tolist(), source_not_mutated=True, full_image_processor_executed=False)

mask_results=[]
for name, owner in [('eth3d','ETH3D'),('hiroom','HiRoom'),('sevenscenes','SevenScenes'),('scannetpp','ScanNetPP')]:
    ns=namespace()
    # Obtain the class name from AST; names above are labels, not assumed import interfaces.
    path=C/f'bench/datasets/{name}.py'
    actual=next(n.name for n in ast.parse(path.read_text('utf8')).body if isinstance(n,ast.ClassDef))
    load(f'bench/datasets/{name}.py',['_mask_invalid_depth'],ns,owner=actual)
    values=np.array([[np.nan,np.inf,-1.,2.]],dtype=np.float32)
    with np.errstate(invalid='ignore'):
        with_mask=ns['_mask_invalid_depth'](None,values,np.array([[False,False,True,True]]))
        without=ns['_mask_invalid_depth'](None,values,None)
    assert np.isnan(with_mask[0,0]) and np.isnan(with_mask[0,1]) and with_mask[0,2] == -1
    close(without,[[0,0,0,2]])
    mask_results.append({'file':name,'with_mask_nonfinite_count':int((~np.isfinite(with_mask)).sum()),
                         'with_mask_negative_preserved':True,'without_mask_values':without.tolist()})
passed('nonfinite_depth_mask_counterexamples', cases=mask_results,
       adoption='Our companion must use explicit finite/positive selection and fail invalid predictions; no upstream snapshot edited.')

# Execute tiny random head bodies only to resolve actual shapes; this is not a trained model.
head=namespace()
load('model/utils/head_utils.py',['Permute','position_grid_to_embed','make_sincos_pos_embed','create_uv_grid','custom_interpolate'],head)
load('model/dpt.py',['_make_scratch','_make_fusion_block','ResidualConvUnit','FeatureFusionBlock'],head)
load('model/dualdpt.py',['DualDPT'],head)
torch.manual_seed(19)
model=head['DualDPT'](dim_in=8,features=8,out_channels=(8,8,8,8),pos_embed=True,aux_out1_conv_num=1).eval()
features=[(torch.randn(1,3,6,8),torch.zeros(1,3,8)) for _ in range(4)]
out_all=model(features,28,42,0,chunk_size=None);scope['random_tiny_head_forward_calls']+=1
out_chunk=model(features,28,42,0,chunk_size=1);scope['random_tiny_head_forward_calls']+=1
assert list(out_all['depth'].shape)==[1,3,28,42]
assert list(out_all['ray'].shape)==[1,3,16,24,6]
for key in out_all:
    close(out_all[key],out_chunk[key],atol=2e-5)
passed('tiny_dualdpt_shapes_and_frame_chunking', shapes={k:list(v.shape) for k,v in out_all.items()},
       parameters=sum(p.numel() for p in model.parameters()), random_initialization=True, pretrained=False,
       output_container_adapter='dict in place of addict.Dict; same tensor bodies', chunk_max_error=max(float((out_all[k]-out_chunk[k]).abs().max()) for k in out_all))

schedule=[]
for name,layers,start in [('small',12,4),('base',12,4),('large',24,8),('giant',40,13)]:
    glob=[i for i in range(layers) if i>=start and i%2==1]
    schedule.append({'model':name,'layers':layers,'alt_start':start,'global_layers_zero_based':glob,
                     'local_layers':layers-len(glob),'global_count':len(glob)})
assert [x['global_count'] for x in schedule]==[4,4,8,14]
passed('current_attention_schedule_static_arithmetic', cases=schedule, backbone_executed=False,
       report_p7_first_two_thirds_local_differs=True)

out={'passed':True,'groups':len(checks),'checks':checks,'execution_scope':scope,
     'environment':{'python':sys.version.split()[0],'torch':torch.__version__,'numpy':np.__version__,'device':'cpu','threads':2},
     'loaded_definitions':loaded,'source_files_count':len({x['source'] for x in loaded}),
     'not_executed':['full DA3 backbone','trained checkpoint','evo trajectory alignment','cv2 full preprocessing','Open3D fusion/mesh sampling','benchmark datasets','training or backward'],
     'scope_limit':'AST body harness and analytic fixtures are not installation/integration acceptance or reproduction of paper metrics.'}
with (D/'finite-checks-v1.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump(out,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
print(json.dumps({'passed':True,'groups':len(checks),'scope':scope}))
