"""Independent analytic sentinels and shape/gradient checks, without training."""
import argparse
import json
import time
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from star3d.geometry import generate_object,field,box_field,ring_field,materials,polygon,in_polygon,training_queries,sample_surface,normals
from star3d.render import rays,camera,intersections,render_object,shade,unit,to_srgb,from_srgb
from star3d.model import create,fourier
from star3d.train import objective
from star3d.data import make_plan
from star3d.io import write_json

def main(out):
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True);t=time.perf_counter();checks=[]
    def check(name,ok,detail=None):
        assert bool(ok),(name,detail)
        checks.append({'name':name,'passed':True,'detail':detail})
    rng=np.random.default_rng(984);obj=generate_object(rng);obj['handle']=True
    check('box_signs',box_field(np.array([[0,0,0],[1,0,0],[.4,0,0]]),[.4,.4,.1]).tolist()==[-.1,.6,0.])
    c=camera(0,0);o,d=rays(c,64)
    hit,depth,p=intersections(lambda p:box_field(p,[.4,.3,.1]),o,d)
    expected=(abs(o[:,0])<.4)&(abs(o[:,1])<.3)
    check('box_analytic_ray_hits',np.array_equal(hit,expected))
    check('box_analytic_depth',np.max(abs(depth[hit]-2.9))<2e-9,{'max_error':float(np.max(abs(depth[hit]-2.9)))})
    sphere=lambda p:np.linalg.norm(p,axis=-1)-.4
    hit,depth,p=intersections(sphere,o,d);radial=o[:,0]**2+o[:,1]**2;expected=radial<.16
    expected_depth=3-np.sqrt(.16-radial[expected])
    check('sphere_independent_quadratic',np.array_equal(hit,expected) and np.max(abs(depth[hit]-expected_depth))<2e-9)
    hit,depth,p=intersections(lambda p:ring_field(p,obj),o,d)
    radial=np.linalg.norm(o[:,:2]-[obj['a']+.12,0],axis=-1)-obj['r'];expected=abs(radial)<obj['h']
    exact=3-np.sqrt(obj['h']**2-radial[expected]**2)
    check('ring_independent_front_intersection',np.array_equal(hit,expected) and np.max(abs(depth[hit]-exact))<2e-9)
    centre=np.array([[obj['cx'],obj['cy'],obj['c']],[obj['cx'],obj['cy'],-obj['c']]])
    check('front_star_blank_back',materials(centre,obj)[3].tolist()==[True,False])
    check('polygon_vertices_included',in_polygon(polygon(obj),polygon(obj)).all())
    surf=sample_surface(obj,1000,rng);check('union_surface_sampler',np.max(abs(field(surf,obj)))<1e-8)
    norm=normals(surf,obj);check('outward_normals',np.mean(field(surf+norm*1e-3,obj)>0)>.99)
    samples=[training_queries(generate_object(rng),64,rng) for _ in range(20)]
    check('balanced_surface_and_boundary_occupancy',all(x['surface'].sum()==16 and x['star'][x['surface']].sum()==8 and not x['occupancy_valid'][x['surface']].any() for x in samples))
    low=render_object(obj,45,size=64);high=render_object(obj,45,size=256)
    o2,d2=rays(camera(45),64);basehit,basedepth,_=intersections(lambda p:field(p,obj),o2,d2)
    check('bounds_do_not_change_hits',np.array_equal(basehit,low['mask'].ravel()) and np.max(abs(basedepth[basehit]-low['depth'].ravel()[basehit]))<3e-7)
    reference=high['mask'].reshape(64,4,64,4).mean((1,3))>=.5
    disagreement=float(np.mean(low['mask']!=reference))
    check('thin_structure_supersampling',disagreement<.02,{'mask_disagreement_fraction':disagreement,'direct':64,'reference':256})
    front=render_object(obj,0);back=render_object(obj,180)
    check('rendered_back_has_no_star',front['star'].sum()>0 and back['star'].sum()==0,{'front_pixels':int(front['star'].sum()),'back_pixels':int(back['star'].sum())})
    linear=np.linspace(0,1,1000);check('sRGB_inverse',np.max(abs(from_srgb(to_srgb(linear))-linear))<1e-12)
    color=np.array([[.2,.4,.6]]);n=np.array([[0.,0.,1.]])
    hdr=shade(n,n,[0,0,1],color,np.ones(1),np.array([.5]))
    check('metal_normal_incidence',np.allclose(hdr,color/(4*np.pi*.5**4)))
    check('backlight_guard_finite',np.isfinite(shade(n,n,[0,0,-1],color,np.ones(1),np.array([.08]))).all())
    plan=make_plan('diagnostic');check('split_disjoint',len({x['object_id'] for x in plan})==20 and {s:sum(x['split']==s for x in plan) for s in ['train','val','test','ood']}=={'train':8,'val':4,'test':4,'ood':4})
    check('OOD_axes_separate',all((.17<=x['parameters']['c']<=.20 and x['parameters']['s']<=.18) if x['domain']=='thickness' else (.19<=x['parameters']['s']<=.22 and x['parameters']['c']<=.16) for x in plan if x['split']=='ood'))
    torch.set_num_threads(2);torch.manual_seed(17);ims=torch.randn(2,2,4,64,64);poses=torch.randn(2,2,16)
    check('feature_dimensions',fourier(torch.zeros(2,3)).shape[-1]==39 and fourier(torch.zeros(2,2)).shape[-1]==26)
    counts={'neural_top_level_forwards':0,'autograd_calls':0,'optimizer_updates':0};model_rows=[]
    for variant in ['shared','single_view','no_consistency','independent_views']:
        net=create(variant)
        if variant=='independent_views':
            q=torch.randn(2,64,2);cam=torch.randn(2,64,12);out1=net(ims,poses,q,cam);out2=net(ims+.01,poses,q,cam)
            target={'surface':torch.arange(64).expand(2,-1)%2==0,'mask':(torch.arange(64).expand(2,-1)%2==0).float(),
                    'depth':torch.ones(2,64)*2.9,'material':torch.rand(2,64,5),'star':torch.randint(0,2,(2,64)).float()}
        else:
            target={k:torch.from_numpy(np.stack([samples[i][k] for i in [0,1]])) for k in samples[0]};q=target['xyz']
            out1=net(ims,poses,q);out2=net(ims+.01,poses,q)
        counts['neural_top_level_forwards']+=2
        loss,_=objective(out1,out2,target,variant);loss.backward();counts['autograd_calls']+=1
        grads=[p.grad for p in net.parameters() if p.grad is not None]
        check(variant+'_finite_gradient',torch.isfinite(loss) and all(torch.isfinite(g).all() for g in grads) and sum(float(g.abs().sum()) for g in grads)>0)
        model_rows.append({'variant':variant,'parameters':sum(p.numel() for p in net.parameters()),'loss_synthetic_fixture':float(loss.detach())})
    tiles=[]
    for data in [front,back,low]:
        for li in range(2):tiles.append(np.round(to_srgb(data['hdr'][li]/(1+data['hdr'][li]))*255).astype('uint8'))
    grid=np.concatenate([np.concatenate(tiles[:3],1),np.concatenate(tiles[3:],1)],0)
    Image.fromarray(grid).resize((768,512),resample=Image.Resampling.NEAREST).save(out/'analytic-fixture.png')
    result={'passed':True,'checks':checks,'counts':counts,'models':model_rows,'seconds':time.perf_counter()-t,
            'scope':'analytic source geometry and synthetic tensor gradients, no trained quality claim','fixture_object':obj}
    write_json(out/'checks.json',result);print(json.dumps({'passed':True,'checks':len(checks),'counts':counts}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);main(p.parse_args().output)
