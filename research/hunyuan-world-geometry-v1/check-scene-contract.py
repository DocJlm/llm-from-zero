"""Original room geometry preflight; paired analytic fixtures, no learned model."""
from pathlib import Path
import itertools,json,math,hashlib
import numpy as np
from PIL import Image
D=Path(__file__).resolve().parent;R=D.parents[1];O=D/'scene-fixtures';O.mkdir(exist_ok=False)
K=np.array([[80.,0,47.5],[0,80.,31.5],[0,0,1.]])
def unit(x):return x/np.linalg.norm(x)
def camera(c,target):
    c=np.array(c,dtype=float);f=unit(np.array(target)-c);r=unit(np.cross(f,[0,1,0]));d=np.cross(f,r)
    T=np.eye(4);T[:3,:3]=np.stack([r,d,f],axis=1);T[:3,3]=c
    assert np.allclose(T[:3,:3].T@T[:3,:3],np.eye(3)) and np.isclose(np.linalg.det(T[:3,:3]),1)
    return T
cameras=[camera([0,1.4,-.5],[0,1.4,-4.7]),camera([2.2,1.4,-3.7],[0,1.1,-4.7])]
def box(center,half,color,label):return (np.array(center)-half,np.array(center)+half,np.array(color),label)
def scene(p,b):
    px,pw,pz,*rgb=p
    boxes=[box((-3.05,1.5,-3),(.05,1.6,3.1),rgb,0),box((3.05,1.5,-3),(.05,1.6,3.1),rgb,0),
      box((0,-.05,-3),(3.1,.05,3.1),rgb,0),box((0,3.05,-3),(3.1,.05,3.1),rgb,0),
      box((0,1.5,-6.05),(3.1,1.6,.05),rgb,0),box((0,1.5,.05),(3.1,1.6,.05),rgb,0),
      box((px,1.5,pz),(pw,1.5,.1),[.55,.32,.16],1)]
    if b:
        boxes += [box((x,.9,-4.7),(.04,.9,.2),[.08,.25,.65],2) for x in [-.46,.46]]
        boxes += [box((0,y,-4.7),(.42,.04,.2),[.08,.25,.65],2) for y in [.08,.9,1.72]]
        boxes += [box((0,.9,-4.88),(.42,.9,.02),[.08,.25,.65],2)]
    return boxes
yy,xx=np.meshgrid(np.arange(64),np.arange(96),indexing='ij');rays=np.stack([(xx-47.5)/80,(yy-31.5)/80,np.ones_like(xx)],-1)
def render(boxes,T):
    dirs=rays@T[:3,:3].T;origin=T[:3,3];best=np.full((64,96),np.inf);color=np.zeros((64,96,3));label=np.full((64,96),-1);normal=np.zeros_like(color)
    for lo,hi,rgb,tag in boxes:
        near=np.full_like(dirs,-np.inf);far=np.full_like(dirs,np.inf)
        nonzero=np.abs(dirs)>1e-14
        t1=np.divide(lo-origin,dirs,out=np.zeros_like(dirs),where=nonzero);t2=np.divide(hi-origin,dirs,out=np.zeros_like(dirs),where=nonzero)
        near[nonzero]=np.minimum(t1,t2)[nonzero];far[nonzero]=np.maximum(t1,t2)[nonzero]
        parallel_out=((~nonzero)&((origin<lo)|(origin>hi))).any(-1)
        tnear=near.max(-1);tfar=far.min(-1);inside=tnear<1e-8;t=np.where(inside,tfar,tnear)
        good=(~parallel_out)&(tfar>=np.maximum(tnear,1e-8))&(t<best)
        which=np.where(inside,far.argmin(-1),near.argmax(-1))
        n=np.zeros_like(dirs)
        selected=np.take_along_axis(dirs,which[...,None],axis=-1)[...,0]
        np.put_along_axis(n,which[...,None],np.where(inside,np.sign(selected),-np.sign(selected))[...,None],axis=-1)
        best[good]=t[good];label[good]=tag;normal[good]=n[good];color[good]=rgb
    assert np.isfinite(best).all()
    linear=color*(.35+.65*np.maximum(0,normal@unit(np.array([1.,2,1]))))[...,None]
    srgb=np.where(linear<=.0031308,12.92*linear,1.055*np.power(linear,1/2.4)-.055)
    pixels=np.clip(np.floor(srgb*255+.5),0,255).astype(np.uint8)
    return pixels,best,label,linear
def segment_box_distance2(a,b,lo,hi):
    a=np.array(a,dtype=float);v=np.array(b)-a;cuts={0.,1.}
    for i in range(3):
        if abs(v[i])>1e-14:
            for edge in [lo[i],hi[i]]:
                t=(edge-a[i])/v[i]
                if 0<t<1:cuts.add(float(t))
    best=float('inf');cuts=sorted(cuts)
    for left,right in zip(cuts,cuts[1:]):
        mid=a+(left+right)*.5*v;active=(mid<lo)|(mid>hi)
        boundary=np.where(mid<lo,lo,hi);c=np.where(active,a-boundary,0);s=np.where(active,v,0)
        A=float(s@s);B=float(2*s@c)
        t=np.clip(-B/(2*A),left,right) if A>0 else left
        for candidate in [left,right,float(t)]:best=min(best,float(np.sum((c+s*candidate)**2)))
    return best
lo=np.array([-1.,-1.,-1.]);hi=-lo
assert segment_box_distance2([1.18,1.18,0],[1.18,1.18,0],lo,hi)>.2**2
assert segment_box_distance2([1.1,1.1,0],[1.1,1.1,0],lo,hi)<.2**2
assert abs(segment_box_distance2([1.2,0,0],[1.2,0,0],lo,hi)-.2**2)<1e-12
assert segment_box_distance2([2,0,0],[0,0,0],lo,hi)==0
paths=[]
for x in [-2,2]:
    for k in range(16):paths.append(([x,.5+.1*k,-.5],[x,.5+.1*k,-5.5],'corridor'))
for x,y in itertools.product([-.3,-.1,.1,.3],[.6,1.1,1.6,2.1]):paths.append(([x,y,-1.5],[x,y,-3.5],'panel'))
for x,y in itertools.product([-.46,0,.46,.22],[.3,.9,1.6,1.9]):paths.append(([x,y,-3.8],[x,y,-5.4],'shelf'))
assert len(paths)==64
rng=np.random.Generator(np.random.PCG64(20261026));parameters=[]
for px,pw,pz in itertools.product([-.12,.12],[.75,.95],[-2.7,-2.3]):parameters.append([px,pw,pz,.5,.5,.5])
for _ in range(32):parameters.append([rng.uniform(-.12,.12),rng.uniform(.75,.95),rng.uniform(-2.7,-2.3),*rng.uniform(.25,.75,3)])
rows=[];render_calls=0
for i,p in enumerate(parameters):
    paired=[];collisions=[]
    for b in [0,1]:
        boxes=scene(p,b);views=[render(boxes,T) for T in cameras];render_calls+=2;paired.append(views)
        collision=[any(segment_box_distance2(a,z,lo,hi)<=.2**2+1e-12 for lo,hi,_,_ in boxes) for a,z,_ in paths]
        assert sum(collision)==(16 if b==0 else 32),(i,b,sum(collision))
        collisions.append(collision)
        if i in [0,8]:
            for v,(pixels,depth,label,linear) in enumerate(views):
                prefix=O/f'pair{i:02d}-b{b}-v{v}'
                Image.fromarray(pixels).save(prefix.with_suffix('.png'))
                np.savez(prefix.with_suffix('.npz'),depth=depth,label=label,linear_rgb=linear,c2w=cameras[v],K=K)
    for a,b in zip(paired[0][0],paired[1][0]):assert np.array_equal(a,b),(i,'C0 differs')
    assert not (paired[1][0][2]==2).any()
    visible=float(np.mean(paired[1][1][2]==2));assert visible>=.01,(i,visible)
    assert not (paired[0][1][2]==2).any()
    pixels_different=float(np.mean(np.any(paired[0][1][0]!=paired[1][1][0],axis=-1)));assert pixels_different>=.01
    rows.append({'pair':i,'parameters':list(map(float,p)),'C0_all_arrays_equal':True,'C1_shelf_fraction':visible,'C1_different_pixels_fraction':pixels_different,
       'collision_true_counts':[sum(c) for c in collisions],'collision_labels_by_branch':collisions})
probs=np.array([.5,.5]);labels=np.array([0,1]);brier=float(np.mean((probs-labels)**2));bce=float(-np.mean(labels*np.log(probs)+(1-labels)*np.log(1-probs)))
assert brier==.25 and math.isclose(bce,math.log(2)) and np.mean((probs>.5)==labels)==.5
result={'passed':True,'layout_pairs':40,'worlds':80,'analytic_view_renders':render_calls,'CPU_data_fixture_only':True,
 'training_dataset_created':False,'new_neural_calls':0,'new_optimizer_updates':0,'camera_K':K.tolist(),'camera_c2w':[T.tolist() for T in cameras],
 'minimum_C1_shelf_fraction':min(r['C1_shelf_fraction'] for r in rows),'rows':rows,'sphere_box_sentinels':4,'collision_queries':len(rows)*2*64,
 'p_half':{'Brier':brier,'BCE':bce,'argmax_accuracy':.5},
 'fixtures':[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(O.iterdir())]}
with (D/'scene-contract-results.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:result[k] for k in ['passed','layout_pairs','worlds','analytic_view_renders','minimum_C1_shelf_fraction','collision_queries']}))
