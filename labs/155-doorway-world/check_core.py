"""Geometry, information-boundary, actual-network and objective checks."""
import argparse,copy,json,math,shutil
from pathlib import Path
import numpy as np
import torch
from doorway_world.io import read_json,write_json,digest
from doorway_world.cameras import K,LOW,HIGH,all_cameras,rays,features,pixel_features,validate_camera
from doorway_world.geometry import scene,render,segment_box_distance2
from doorway_world.inputs import load
from doorway_world.data import verify
from doorway_world.model import create
from doorway_world.learning import objective,lr_for,config

def main(data,out):
    data=Path(data);out=Path(out);out.mkdir(parents=True,exist_ok=False);checks=[]
    def check(name,ok,detail=None):
        if not bool(ok):raise AssertionError(name)
        checks.append({'name':name,'passed':True,'detail':detail})
    torch.set_num_threads(2);torch.use_deterministic_algorithms(True);torch.manual_seed(17)
    verify(data);index=read_json(data/'truth/index.json');rows=index['worlds'];cams=all_cameras()
    check('26_distinct_camera_ids',len(cams)==26 and len(set(cams))==26)
    for t in cams.values():validate_camera(K,t)
    check('proper_camera_rotations',True)
    o,d=rays(K,cams['C0']);x=o+d[32,48]*2.7
    cam=np.linalg.solve(cams['C0'][:3,:3],x-o);uv=K@cam;uv/=uv[2]
    check('integer_pixel_project_backproject',np.allclose(uv,[48,32,1]) and np.isclose(cam[2],2.7))
    check('Z_depth_not_ray_length',not np.isclose(np.linalg.norm(d[0,0]*2.7),2.7))
    lo=np.array([-1.,-1.,-1.]);hi=-lo
    check('rounded_corner_rejects_Linf_false_hit',segment_box_distance2([1.18,1.18,0],[1.18,1.18,0],lo,hi)>.04)
    check('rounded_edge_inside',segment_box_distance2([1.1,1.1,0],[1.1,1.1,0],lo,hi)<.04)
    check('face_tangency',math.isclose(segment_box_distance2([1.2,0,0],[1.2,0,0],lo,hi),.04))
    check('crossing_segment_hits',segment_box_distance2([2,0,0],[0,0,0],lo,hi)==0)
    root=Path(__file__).resolve().parents[2]
    old=read_json(root/'research/hunyuan-world-geometry-v1/scene-contract-results.json')
    for i in [0,8]:
        for b in [0,1]:
            for v in [0,1]:
                now=render(scene(old['rows'][i]['parameters'],b),K,list(cams.values())[v])
                with np.load(root/f'research/hunyuan-world-geometry-v1/scene-fixtures/pair{i:02d}-b{b}-v{v}.npz',allow_pickle=False) as prior:
                    check(f'prior_preflight_geometry_{i}_{b}_{v}',np.allclose(now['depth'],prior['depth'],atol=1e-6,rtol=0)
                          and np.array_equal(now['labels'],prior['label']) and np.allclose(now['linear_rgb'],prior['linear_rgb'],atol=1e-7,rtol=0))
    check('same_C0_pack_per_pair',all(rows[i]['single']==rows[i+1]['single'] for i in range(0,len(rows),2)))
    check('split_groups_disjoint',len({(r['group'],r['split']) for r in rows})==len(rows)//2)
    c=load(data/rows[0]['single']);dual=load(data/rows[0]['dual'])
    badroot=out/'bad-observation';shutil.copytree((data/rows[0]['dual']).parent,badroot)
    original=read_json(badroot/'input.json')
    mutations={
        'unknown_truth_field':lambda a:a.update(branch=1),
        'wrong_units':lambda a:a.update(units='centimetres'),
        'duplicate_view':lambda a:a['views'][1].update(id='C0'),
        'reflected_camera':lambda a:a['views'][0]['c2w'][0].__setitem__(0,-1),
        'zero_focal':lambda a:a['views'][0]['K'][0].__setitem__(0,0),
        'escaped_image':lambda a:a['views'][0].update(rgb='../elsewhere.png'),
        'missing_view':lambda a:a['views'][0].update(valid=False),
        'changed_image_hash':lambda a:a['views'][0].update(sha256='0'*64),
        'wrong_size':lambda a:a.update(size=[48,32])}
    for name,mut in mutations.items():
        a=copy.deepcopy(original);mut(a);write_json(badroot/'input.json',a)
        try:load(badroot/'input.json')
        except (ValueError,FileNotFoundError):check('reject_'+name,True)
        else:raise AssertionError(name)
    write_json(badroot/'input.json',original)
    m=create('M');s=create('S');v=create('V')
    check('declared_architecture_counts',sum(p.numel() for p in m.parameters())==409991 and sum(p.numel() for p in s.parameters())==409991
          and sum(p.numel() for p in v.parameters())==430597)
    a=m([c,c]);check('identical_C0_predictions',torch.equal(a['parameters'][0],a['parameters'][1]) and torch.equal(a['branch_logit'][0],a['branch_logit'][1]))
    reverse={**dual,'images':dual['images'][::-1].copy(),'cameras':dual['cameras'][::-1].copy()}
    b=m([dual,reverse]);check('view_order_invariance',torch.allclose(b['parameters'][0],b['parameters'][1],atol=1e-7,rtol=0))
    check('parameters_within_declared_bounds',torch.all(a['parameters']>=torch.tensor(LOW)) and torch.all(a['parameters']<=torch.tensor(HIGH)))
    cam=torch.tensor(features(K,cams['T00']))[None];pixels=torch.tensor(pixel_features(np.arange(512)))[None]
    pred=v([dual],cam,pixels);check('pixel_head_outputs',pred['rgb'].shape==(1,512,3) and pred['depth'].min()>.05 and pred['depth'].max()<10.05)
    targets={'valid':torch.tensor([[True,True,False,False]]),'rgb':torch.zeros(1,4,3),'depth':torch.ones(1,4)}
    base={'rgb':torch.ones(1,4,3),'depth':torch.ones(1,4)*3,'hit_logit':torch.tensor([[10.,10.,-10.,-10.]])}
    l,parts=objective('V',base,targets)
    wrong={**base,'hit_logit':torch.full((1,4),-10.)};l2,parts2=objective('V',wrong,targets)
    check('prediction_mask_cannot_shrink_error_denominator',torch.equal(parts['rgb_MAE'],parts2['rgb_MAE']) and torch.equal(parts['depth_MAE'],parts2['depth_MAE']) and l2>l)
    check('V_loss_numeric_oracle',abs(float(l)-(1+.04+math.log1p(math.exp(-10))))<1e-6)
    logit=torch.tensor(0.,requires_grad=True);bce=torch.nn.functional.binary_cross_entropy_with_logits(logit.expand(2),torch.tensor([0.,1.]));bce.backward()
    check('balanced_ambiguity_zero_logit_gradient',logit.grad.item()==0 and abs(float(bce.detach())-math.log(2))<1e-7)
    single_accuracy=float(np.mean(np.array([False,False])==np.array([False,True])))
    check('theoretical_single_view_calibration',single_accuracy==.5 and np.mean((np.array([0.,1.])-.5)**2)==.25)
    # Real model full-batch versus complete-pair microbatch gradient, global denominator 4.
    full=create('M');micro=copy.deepcopy(full);conds=[c,c,dual,dual]
    target={'unit_parameters':torch.zeros(4,6)+.4,'branch':torch.tensor([0.,1.,0.,1.])}
    objective('M',full(conds),target)[0].mean().backward()
    for i in [0,2]:objective('M',micro(conds[i:i+2]),{k:a[i:i+2] for k,a in target.items()})[0].sum().div(4).backward()
    err=max(float((a.grad-b.grad).abs().max()) for a,b in zip(full.parameters(),micro.parameters()))
    check('global_denominator_microbatch_gradient',err<2e-7,{'max_abs_gradient_difference':err})
    cfg=config('cpu-v1','M',17)
    check('warmup_and_cosine_update_endpoints',math.isclose(lr_for(1,cfg),3e-6,rel_tol=1e-14)
          and math.isclose(lr_for(100,cfg),3e-4,rel_tol=1e-14) and math.isclose(lr_for(4000,cfg),3e-5,rel_tol=1e-14))
    result={'passed':True,'checks':checks,'groups':len(checks),'actual_neural_top_level_forwards':6,'actual_autograd_calls':4,'optimizer_updates':0,
            'models':{'M':409991,'S':409991,'V':430597},'diagnostic_worlds_checked':len(rows)}
    write_json(out/'checks.json',result);print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();main(a.data,a.out)
