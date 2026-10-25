"""Original analytic geometry, derived from the book's geometry preflight.

Not imported by the observation reader or neural inference module.
"""
import itertools
import numpy as np
from .cameras import rays,unit

def box(center,half,color,label):
    c=np.asarray(center,dtype=float);h=np.asarray(half,dtype=float)
    return {'lo':c-h,'hi':c+h,'color':np.asarray(color,dtype=float),'label':label}
def scene(parameters,branch):
    p=np.asarray(parameters,dtype=float)
    if p.shape!=(6,) or not np.isfinite(p).all() or branch not in [0,1]:raise ValueError('Invalid scene')
    px,pw,pz,*rgb=p
    if pw<=0 or not np.all((p[3:]>=0)&(p[3:]<=1)):raise ValueError('Invalid geometry/color')
    boxes=[box((-3.05,1.5,-3),(.05,1.6,3.1),rgb,0),box((3.05,1.5,-3),(.05,1.6,3.1),rgb,0),
           box((0,-.05,-3),(3.1,.05,3.1),rgb,0),box((0,3.05,-3),(3.1,.05,3.1),rgb,0),
           box((0,1.5,-6.05),(3.1,1.6,.05),rgb,0),box((0,1.5,.05),(3.1,1.6,.05),rgb,0),
           box((px,1.5,pz),(pw,1.5,.1),[.55,.32,.16],1)]
    if branch:
        boxes += [box((x,.9,-4.7),(.04,.9,.2),[.08,.25,.65],2) for x in [-.46,.46]]
        boxes += [box((0,y,-4.7),(.42,.04,.2),[.08,.25,.65],2) for y in [.08,.9,1.72]]
        boxes += [box((0,.9,-4.88),(.42,.9,.02),[.08,.25,.65],2)]
    return boxes
def to_srgb(linear):
    linear=np.asarray(linear);s=np.where(linear<=.0031308,12.92*linear,1.055*np.maximum(linear,0)**(1/2.4)-.055)
    return np.clip(np.floor(s*255+.5),0,255).astype('uint8')
def render(boxes,k,t):
    origin,dirs=rays(k,t);shape=dirs.shape[:-1]
    best=np.full(shape,np.inf);color=np.zeros_like(dirs);normal=np.zeros_like(dirs)
    labels=np.full(shape,-1,dtype=np.int8);box_ids=labels.copy();face_ids=labels.copy()
    for bid,box_ in enumerate(boxes):
        lo,hi=box_['lo'],box_['hi'];nonzero=np.abs(dirs)>1e-14
        near=np.full_like(dirs,-np.inf);far=np.full_like(dirs,np.inf)
        a=np.divide(lo-origin,dirs,out=np.zeros_like(dirs),where=nonzero)
        b=np.divide(hi-origin,dirs,out=np.zeros_like(dirs),where=nonzero)
        near[nonzero]=np.minimum(a,b)[nonzero];far[nonzero]=np.maximum(a,b)[nonzero]
        outside=((~nonzero)&((origin<lo)|(origin>hi))).any(-1)
        first,last=near.max(-1),far.min(-1);inside=first<1e-8;depth=np.where(inside,last,first)
        good=(~outside)&(last>=np.maximum(first,1e-8))&(depth<best)
        axis=np.where(inside,far.argmin(-1),near.argmax(-1))
        selected=np.take_along_axis(dirs,axis[...,None],axis=-1)[...,0]
        sign=np.where(inside,np.sign(selected),-np.sign(selected));n=np.zeros_like(dirs)
        np.put_along_axis(n,axis[...,None],sign[...,None],axis=-1)
        best[good]=depth[good];labels[good]=box_['label'];color[good]=box_['color'];normal[good]=n[good]
        box_ids[good]=bid;face_ids[good]=(axis*2+(sign>0))[good]
    valid=np.isfinite(best)
    linear=color*(.35+.65*np.maximum(0,normal@unit([1.,2,1])))[...,None]
    return {'linear_rgb':linear.astype('float32'),'depth':np.where(valid,best,0).astype('float32'),
            'valid':valid,'labels':labels,'normals':normal.astype('float32'),'box_ids':box_ids,'face_ids':face_ids,
            'rgb':to_srgb(linear)}
def segment_box_distance2(a,b,lo,hi):
    a=np.asarray(a,dtype=float);v=np.asarray(b)-a;lo=np.asarray(lo);hi=np.asarray(hi);cuts={0.,1.}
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
        best=min(best,*(float(np.sum((c+s*k)**2)) for k in [left,right,float(t)]))
    return best
def collision_paths():
    paths=[]
    for x in [-2,2]:
        for k in range(16):paths.append(([x,.5+.1*k,-.5],[x,.5+.1*k,-5.5]))
    for x,y in itertools.product([-.3,-.1,.1,.3],[.6,1.1,1.6,2.1]):paths.append(([x,y,-1.5],[x,y,-3.5]))
    for x,y in itertools.product([-.46,0,.46,.22],[.3,.9,1.6,1.9]):paths.append(([x,y,-3.8],[x,y,-5.4]))
    return paths
