"""Bounded CPU source contracts. No pretrained model, optimizer, mesh kernel or render.

Source snapshots stay in ignored .references; AST definitions are read at runtime.
Framework-only scaffolding and structural recorders are explicitly inventoried.
"""
from pathlib import Path
import ast, copy, hashlib, json, math, sys, traceback
from types import SimpleNamespace
from typing import Union, List, Tuple, Optional
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

D=Path(__file__).resolve().parent
R=D.parents[1]
C=R/'.references/hunyuan-3d-code-v1'
OUT=D/'geometry-checks-v1.json'
assert not OUT.exists(), 'Use a new result version instead of overwriting evidence'
torch.set_num_threads(1)
torch.manual_seed(2201)
np.random.seed(2201)
results=[]; bindings=[]; observations={}
calls={'learned_module_top_level_forwards':0,'deterministic_fourier_forwards':0,
       'autograd_calls':0,'auxiliary_loss_forward':0,'optimizer_updates':0,
       'reference_recorder_entries':0,'mesh_extractor_recorder_entries':0,
       'camera_function_calls':0,'normalization_function_calls':0,'linear_plan_calls':0,
       'scheduler_step_entries':0,'scheduler_steps_completed':0,'guidance_statement_calls':0,
       'gaussian_samples':0,'weights_downloaded':0,'gpu_calls':0}
adaptations=[
 'AST definitions only: imports/download/loaders and unrelated module top-level code are not executed.',
 'Scheduler class bases and register_to_config decorator removed; config is a SimpleNamespace of explicit defaults; return_dict=False avoids framework output wrapper. Numeric methods unchanged.',
 'Reference attention chained processor only records arguments and returns hidden states; no attention neural operation is simulated.',
 'Marching-cubes recorder returns known endpoint grid vertices; extraction kernels are NOT executed. The source coordinate conversion is executed.',
 'MeshArray supplies bounds/translation/scaling over NumPy vertices for normalize_mesh only; no trimesh sampling or geometry operation.',
 'Lite guidance function contains only original AST assignment statements at lines355–361 and373, wrapped in a test function.',
 'Tiny AdaNorm and MoEGate use deterministic fixture parameters; they are real source modules, not the complete DINO/DiT/MoE expert model.'
]
def check(name, condition, details=None):
    passed=bool(condition)
    results.append({'name':name,'passed':passed,'details':details})
    if not passed: raise AssertionError(name)
def close(a,b,atol=1e-6,rtol=1e-6):
    return bool(np.allclose(a,b,atol=atol,rtol=rtol))
def compile_nodes(path,names,env=None,scheduler=False):
    p=C/path;tree=ast.parse(p.read_text('utf8'));ns={'torch':torch,'th':torch,'nn':nn,'F':F,'np':np,'math':math}
    if env:ns.update(env)
    selected=[]
    for name in names:
        parts=name.split('.')
        node=next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==parts[0])
        if len(parts)>1:node=next(n for n in node.body if isinstance(n,ast.FunctionDef) and n.name==parts[1])
        bindings.append({'path':path,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'name':name,
                         'lines':[node.lineno,node.end_lineno],
                         'ast_sha256':hashlib.sha256(ast.dump(node,include_attributes=False).encode()).hexdigest()})
        node=copy.deepcopy(node)
        if scheduler:
            node.bases=[]
            for child in node.body:
                if isinstance(child,ast.FunctionDef):
                    child.decorator_list=[d for d in child.decorator_list if not(isinstance(d,ast.Name) and d.id=='register_to_config')]
        selected.append(node)
    prefix=ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)
    module=ast.fix_missing_locations(ast.Module(body=[prefix]+selected,type_ignores=[]))
    exec(compile(module,str(p),'exec'),ns)
    return ns

def run():
    h1='Hunyuan3D-1/'
    h2='Hunyuan3D-2/hy3dgen/shapegen/'
    h21='Hunyuan3D-2.1/hy3dshape/'
    cam=compile_nodes(h1+'svrm/predictor.py',['MV23DPredictor.create_camera_to_world_matrix'])['create_camera_to_world_matrix']
    positions=[]
    for a in np.arange(6)*math.pi/3:
        m=cam(None,0,float(a));calls['camera_function_calls']+=1;positions.append(m[:3,3].tolist())
        check(f'camera orthonormal azimuth {a:.6f}',close(m[:3,:3].T@m[:3,:3],np.eye(3)) and close(np.linalg.det(m[:3,:3]),1))
        check(f'camera looks at origin {a:.6f}',close(m[:3,2],m[:3,3]/1.5) and close(m[3],[0,0,0,1]))
    check('camera front and opposite distinct',close(np.array(positions[0]),-np.array(positions[3])))
    observations['camera_positions']=positions

    normalize=compile_nodes(h21+'tools/watertight/watertight_and_sample.py',['normalize_to_unit_box'])['normalize_to_unit_box']
    verts=np.array([[-2.,1.,4.],[2.,3.,6.]])
    nv=normalize(verts);calls['normalization_function_calls']+=1
    check('watertight bbox min maps to zero',close(nv.min(0),[0,0,0]))
    check('watertight longest span 1/1.01',close(np.ptp(nv,axis=0).max(),1/1.01))
    check('watertight bbox is not origin centered',not close((nv.min(0)+nv.max(0))/2,[0,0,0]))
    class MeshArray:
        def __init__(self,v):self.vertices=v.copy()
        @property
        def bounds(self):return np.array([self.vertices.min(0),self.vertices.max(0)])
        def apply_translation(self,t):self.vertices+=t
        def apply_scale(self,s):self.vertices*=s
    nm=compile_nodes(h2+'surface_loaders.py',['normalize_mesh'])['normalize_mesh']
    mesh=nm(MeshArray(verts),scale=.98);calls['normalization_function_calls']+=1
    check('inference centered mesh',close(mesh.bounds.sum(0),[0,0,0]))
    check('inference longest span 1.96',close(np.ptp(mesh.vertices,axis=0).max(),1.96))
    observations['normalization']={'input':verts.tolist(),'watertight':nv.tolist(),'inference':mesh.vertices.tolist()}

    an=compile_nodes(h1+'svrm/ldm/modules/attention.py',['modulate','Fp32LayerNorm','AdaNorm'])['AdaNorm'](4)
    with torch.no_grad():
        an.adaLN_modulation[1].weight.fill_(.125)
        an.adaLN_modulation[1].bias.copy_(torch.arange(8)/10)
    x=torch.tensor([[[1.,2.,4.,8.],[2.,5.,7.,9.]]],requires_grad=True)
    a0=an(x,torch.zeros(1,4));calls['learned_module_top_level_forwards']+=1
    a1=an(x,torch.ones(1,4));calls['learned_module_top_level_forwards']+=1
    baseline=F.layer_norm(x,(4,),eps=1e-6)
    check('zero condition can still have affine modulation',not torch.allclose(a0,baseline))
    check('camera embedding changes AdaNorm output',not torch.allclose(a0,a1))
    a1.square().sum().backward();calls['autograd_calls']+=1
    check('AdaNorm input gradient finite and nonzero',bool(torch.isfinite(x.grad).all()) and bool((x.grad!=0).any()))

    gate_env=compile_nodes(h21+'hy3dshape/models/denoisers/moe_layers.py',['MoEGate','AddAuxiliaryLoss'])
    gate=gate_env['MoEGate'](4,num_experts=8,num_experts_per_tok=2)
    with torch.no_grad():gate.weight.copy_(torch.arange(32).reshape(8,4)/31-.5)
    gx=torch.tensor([[[1.,0.,.5,-.25],[.2,-.3,.6,.1]],[[.3,.2,-.1,.7],[-.1,.9,.4,-.2]]],requires_grad=True)
    idx,w,aux=gate(gx);calls['learned_module_top_level_forwards']+=1
    scores=F.linear(gx.reshape(-1,4),gate.weight).softmax(-1)
    check('gate selects top2 set',bool(torch.equal(idx.sort(-1).values,scores.argsort(-1)[:,-2:].sort(-1).values)))
    check('gate weights use original softmax',bool(torch.allclose(w,scores.gather(1,idx))))
    check('selected weights are not renormalized',bool((w.sum(-1)<1).all()))
    freq=torch.bincount(idx.flatten(),minlength=8).float()/idx.numel()
    expected_aux=(scores.mean(0)*freq*8).sum()*.01
    check('global auxiliary load uses selection frequency',bool(torch.allclose(aux,expected_aux)))
    aux.backward();calls['autograd_calls']+=1
    check('gate auxiliary gradient reaches learned weights',bool(torch.isfinite(gate.weight.grad).all()) and bool((gate.weight.grad!=0).any()))
    gate.eval();eidx,ew,eaux=gate(gx.detach());calls['learned_module_top_level_forwards']+=1
    check('gate eval keeps routes but omits auxiliary loss',torch.equal(idx,eidx) and torch.allclose(w,ew) and eaux is None)
    gate.norm_topk_prob=True;_,nw,_=gate(gx.detach());calls['learned_module_top_level_forwards']+=1
    check('optional gate normalization sums one',bool(torch.allclose(nw.sum(-1),torch.ones(4))))
    auxiliary=torch.tensor([3.],requires_grad=True);passthrough=torch.ones(2,requires_grad=True)
    y=gate_env['AddAuxiliaryLoss'].apply(passthrough,auxiliary.square().sum());calls['auxiliary_loss_forward']+=1
    (y.sum()*0).backward();calls['autograd_calls']+=1
    check('auxiliary custom gradient injected even zero external gradient',torch.equal(passthrough.grad,torch.zeros(2)) and torch.equal(auxiliary.grad,torch.tensor([6.])))
    observations['gate']={'routes':idx.tolist(),'selected_weight_sums':w.sum(-1).detach().tolist(),'auxiliary_loss':float(aux.detach())}

    class AttentionRecorder:
        def __init__(self):self.calls=[]
        def __call__(self,attn,hidden,encoder,mask):
            self.calls.append((hidden.clone(),encoder.clone(),mask));return hidden
    recorder=AttentionRecorder()
    Ref=compile_nodes(h1+'mvd/hunyuan3d_mvd_std_pipeline.py',['ReferenceOnlyAttnProc'])['ReferenceOnlyAttnProc']
    ref=Ref(recorder,enabled=True,name='fixture');bank={}
    r=torch.arange(12.).reshape(1,3,4);q=torch.ones(1,2,4)
    ref(None,r,mode='w',ref_dict=bank);calls['reference_recorder_entries']+=1
    check('reference writes whole feature sequence',torch.equal(bank['fixture'],r))
    ref(None,q,mode='r',ref_dict=bank);calls['reference_recorder_entries']+=1
    check('reference concatenates current then saved sequence',torch.equal(recorder.calls[-1][1],torch.cat([q,r],1)))
    check('reference read consumes bank entry',not bank)
    try:ref(None,q,mode='r',ref_dict=bank)
    except KeyError:missing=True
    else:missing=False
    calls['reference_recorder_entries']+=1
    check('second reference read rejected without new write',missing)

    lp=C/h1/'mvd/hunyuan3d_mvd_lite_pipeline.py';ltree=ast.parse(lp.read_text('utf8'))
    assignments=[n for n in ast.walk(ltree) if isinstance(n,ast.Assign) and (355<=n.lineno<=361 or n.lineno==373)]
    assert len(assignments)==8
    assignments.sort(key=lambda n:n.lineno)
    bindings.append({'path':lp.relative_to(C).as_posix(),'sha256':hashlib.sha256(lp.read_bytes()).hexdigest(),'name':'guidance assignments','lines':[355,373],
                     'ast_sha256':hashlib.sha256(''.join(ast.dump(n,include_attributes=False) for n in assignments).encode()).hexdigest()})
    wrapper=ast.parse('def guidance(latents,t):\n    return tmp_guidance_scale*adaptive_guidance_scale\n').body[0]
    wrapper.body=copy.deepcopy(assignments)+wrapper.body
    ns={'torch':torch};exec(compile(ast.fix_missing_locations(ast.Module(body=[wrapper],type_ignores=[])),str(lp),'exec'),ns)
    for t,expected in [(0,[2,5/3,4/3,1,4/3,5/3]),(1000,[18,15,12,9,12,15])]:
        grid=ns['guidance'](torch.zeros(1,4,120,80),t);calls['guidance_statement_calls']+=1
        actual=[grid[0,0,y,x].item() for y,x in [(20,20),(20,60),(60,20),(60,60),(100,20),(100,60)]]
        check(f'Lite six tile weights at t={t}',close(actual,expected))
    observations['lite_fixed_grid_shape']=[1,4,120,80]

    plan_ns=compile_nodes(h21+'hy3dshape/models/diffusion/transport/path.py',['expand_t_like_x','ICPlan'])
    plan=plan_ns['ICPlan']();z0=torch.tensor([[[2.,-1.]],[[3.,4.]],[[5.,-6.]]]);z1=torch.tensor([[[8.,2.]],[[7.,9.]],[[1.,2.]]]);t=torch.tensor([0.,.25,1.])
    _,zt,velocity=plan.plan(t,z0,z1);calls['linear_plan_calls']+=1
    check('linear path endpoints noise then data',torch.equal(zt[0],z0[0]) and torch.equal(zt[-1],z1[-1]))
    check('linear path interior and direction',torch.allclose(zt[1],.75*z0[1]+.25*z1[1]) and torch.equal(velocity,z1-z0))
    S=compile_nodes(h2+'schedulers.py',['FlowMatchEulerDiscreteScheduler'],scheduler=True)['FlowMatchEulerDiscreteScheduler']
    sch=S();sch.config=SimpleNamespace(num_train_timesteps=1000,shift=1.,use_dynamic_shifting=False)
    sch.set_timesteps(sigmas=np.linspace(0,1,4),device='cpu')
    check('scheduler duplicates terminal one',torch.equal(sch.sigmas[-2:],torch.ones(2)))
    state=torch.tensor([2.]);steps=[]
    for timestep in sch.timesteps:
        before=state.clone();calls['scheduler_step_entries']+=1
        state=sch.step(torch.tensor([6.]),timestep,state,return_dict=False)[0];calls['scheduler_steps_completed']+=1
        steps.append(float((state-before).item()))
    check('positive Euler steps reach data endpoint',torch.allclose(state,torch.tensor([8.])) and all(v>=0 for v in steps))
    check('terminal call has zero displacement',steps[-1]==0.)
    try:sch.step(torch.tensor([1.]),0,state,return_dict=False)
    except ValueError:integer_rejected=True
    else:integer_rejected=False
    calls['scheduler_step_entries']+=1
    check('scheduler rejects enumerate integer instead of timestep',integer_rejected)
    observations['euler']={'timesteps':sch.timesteps.tolist(),'sigmas':sch.sigmas.tolist(),'increments':steps,'result':state.tolist()}

    dense=compile_nodes(h2+'models/autoencoders/volume_decoders.py',['generate_dense_grid_points'])['generate_dense_grid_points']
    xyz,size,length=dense(np.array([-1.]*3),np.array([1.]*3),4)
    check('dense grid has5 endpoints and4 intervals',size==[5,5,5] and close(xyz[0,0,0],[-1]*3) and close(xyz[-1,-1,-1],[1]*3))
    class MarchingCubesRecorder:
        def __init__(self):self.received=[]
        def marching_cubes(self,grid,level,method):
            self.received.append((grid.copy(),level,method))
            return np.array([[0.,0.,0.],[4.,4.,4.]]),np.array([[0,1,0]]),None,None
    converted=[]
    for source in [h2+'models/autoencoders/surface_extractors.py',h21+'hy3dshape/models/autoencoders/surface_extractors.py']:
        mc=MarchingCubesRecorder();ens=compile_nodes(source,['SurfaceExtractor','MCSurfaceExtractor'],{'measure':mc})
        v,faces=ens['MCSurfaceExtractor']().run(torch.zeros(5,5,5),mc_level=0.,bounds=1.,octree_resolution=4);calls['mesh_extractor_recorder_entries']+=1
        check('MC recorder confirms scalar-field pass-through '+source.split('/')[0],mc.received[0][1:]==(0.,'lewiner'))
        check('MC coordinate uses5 divisor for4 intervals '+source.split('/')[0],close(v,[[-1]*3,[.6]*3]))
        converted.append(v.tolist())
    observations['mesh_coordinate_recorder']={'known_grid_endpoints':[[0,0,0],[4,4,4]],'source_outputs':converted,'true_dense_endpoint':[1.,1.,1.],'not_a_marching_cubes_run':True}

    fns=compile_nodes(h21+'hy3dshape/models/autoencoders/attention_blocks.py',['FourierEmbedder'])
    fourier=fns['FourierEmbedder'](num_freqs=2,input_dim=3)
    fc=torch.tensor([[[0.,.5,1.]]]);fe=fourier(fc);calls['deterministic_fourier_forwards']+=1
    check('Fourier frequencies actual pi and2pi',torch.allclose(fourier.frequencies,torch.tensor([math.pi,2*math.pi])))
    check('Fourier raw coordinates are first',fe.shape==(1,1,15) and torch.equal(fe[...,:3],fc))
    none=fns['FourierEmbedder'](num_freqs=0,include_input=False);out=none(fc);calls['deterministic_fourier_forwards']+=1
    check('zero frequency preserves input despite include_input False',torch.equal(out,fc))

    Gaussian=compile_nodes(h2+'models/autoencoders/model.py',['DiagonalGaussianDistribution'])['DiagonalGaussianDistribution']
    gauss=Gaussian([torch.ones(2,3,4),torch.zeros(2,3,4)],feat_dim=-1)
    check('Gaussian mode is mean',torch.equal(gauss.mode(),torch.ones(2,3,4)))
    rng=torch.get_rng_state();sample=gauss.sample();calls['gaussian_samples']+=1
    torch.set_rng_state(rng);same=gauss.sample();calls['gaussian_samples']+=1
    check('Gaussian sampling reproducible from global Torch state',torch.equal(sample,same))
    check('Gaussian default KL dims invalid for3D latents',gauss.mean.ndim==3)
    try:gauss.kl()
    except IndexError:bad_dims=True
    else:bad_dims=False
    check('actual Gaussian default KL raises IndexError',bad_dims)
    check('explicit KL dims give mean based0.5',torch.allclose(gauss.kl(dims=(1,2)),torch.full((2,),.5)))

error=None
try:run()
except Exception:
    error=traceback.format_exc();print(error)
payload={'status':'passed' if error is None else 'failed','checks':results,'counts':calls,'bindings':bindings,
         'observations':observations,'adaptations':adaptations,'error':error,
         'environment':{'python':sys.version,'torch':torch.__version__,'numpy':np.__version__,'device':'cpu'},
         'not_claimed':['full model generation','MoE expert FeedForward execution','DINO execution','trained weights','IGL/skimage/diso execution','rendering','geometry quality','training run']}
OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({'status':payload['status'],'checks':len(results),'counts':calls},ensure_ascii=False))
sys.exit(0 if error is None else 1)
