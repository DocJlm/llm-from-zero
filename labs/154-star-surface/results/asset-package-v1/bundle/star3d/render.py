"""Deterministic orthographic rays and explicitly approximate teaching BRDF."""
import numpy as np

def unit(v):
    v=np.asarray(v,dtype=np.float64)
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)

LIGHTS=unit([[1,1,2],[-1,1,2]])
EVAL_LIGHTS=unit([[2,.5,1],[-2,1,.5],[.5,2,-1],[-.5,1,-2]])
EVAL_CAMERAS=[(x,15) for x in range(0,360,45)]+[(0,60),(0,-60)]

def camera(azimuth,elevation=15):
    az,el=np.radians([azimuth,elevation])
    backward=np.array([np.cos(el)*np.sin(az),np.sin(el),np.cos(el)*np.cos(az)])
    right=unit(np.cross([0,1,0],backward));up=np.cross(backward,right)
    c2w=np.eye(4);c2w[:3,:3]=np.stack([right,up,backward],axis=1);c2w[:3,3]=3*backward
    return c2w

def rays(c2w,size=64,width=2.2):
    coords=((np.arange(size)+.5)/size-.5)*width
    x,y=np.meshgrid(coords,-coords)
    o=c2w[:3,3]+x[...,None]*c2w[:3,0]+y[...,None]*c2w[:3,1]
    d=np.broadcast_to(-c2w[:3,2],o.shape).copy()
    return o.reshape(-1,3),d.reshape(-1,3)

def intersections(query,o,d,step=1/512,bisections=20,bounds=None):
    # Slab handling avoids 0/0 for parallel rays; origin is outside [-1,1]^3.
    parallel=np.abs(d)<1e-14
    safe=np.where(parallel,1,d)
    lower,upper=(np.full(3,-1.),np.full(3,1.)) if bounds is None else bounds
    t1=(lower-o)/safe;t2=(upper-o)/safe
    lo=np.where(parallel,-np.inf,np.minimum(t1,t2));hi=np.where(parallel,np.inf,np.maximum(t1,t2))
    valid=~np.any(parallel&((o<lower)|(o>upper)),axis=1)
    begin=np.maximum(np.max(lo,axis=1),0);end=np.min(hi,axis=1)
    valid&=begin<=end
    hit=np.zeros(len(o),dtype=bool);depth=np.full(len(o),np.nan)
    active=np.flatnonzero(valid);start=begin.copy()
    while len(active):
        ts=start[active,None]+step*np.arange(64)[None,:]
        s=query(o[active,None,:]+ts[...,None]*d[active,None,:])
        negative=(s<=0)&(ts<=end[active,None])
        found=negative.any(axis=1);chosen=active[found]
        if len(chosen):
            k=negative[found].argmax(axis=1);high=ts[found,k];low=np.maximum(begin[chosen],high-step)
            for _ in range(bisections):
                mid=(low+high)/2;inside=query(o[chosen]+mid[:,None]*d[chosen])<=0
                high=np.where(inside,mid,high);low=np.where(inside,low,mid)
            depth[chosen]=(low+high)/2;hit[chosen]=True
        active=active[~found];start[active]+=64*step
        active=active[start[active]<=end[active]+step]
    points=o+np.nan_to_num(depth)[:,None]*d
    return hit,depth,points

def shade(n,v,l,color,metal,rough):
    n=unit(n);v=unit(v);l=np.broadcast_to(unit(l),n.shape)
    hsum=v+l;h=unit(hsum)
    nv=np.sum(n*v,axis=-1);nl=np.sum(n*l,axis=-1);nh=np.sum(n*h,axis=-1)
    vh=np.clip(np.sum(v*h,axis=-1),0,1);alpha=np.maximum(rough,.08)**2
    dist=alpha**2/(np.pi*(nh**2*(alpha**2-1)+1)**2)
    def g(x):
        x=np.maximum(x,0)
        return 2*x/(x+np.sqrt(alpha**2+(1-alpha**2)*x*x))
    f0=.04*(1-metal[:,None])+color*metal[:,None]
    fresnel=f0+(1-f0)*(1-vh[:,None])**5
    spec=fresnel*(dist*g(nv)*g(nl)/np.maximum(4*nv*nl,1e-8))[:,None]
    diffuse=(1-fresnel)*(1-metal[:,None])*color/np.pi
    active=(nv>0)&(nl>0)&(np.linalg.norm(hsum,axis=-1)>1e-8)
    return np.where(active[:,None],(spec+diffuse)*np.maximum(nl,0)[:,None],0)+.03*(1-metal[:,None])*color

def to_srgb(linear):
    x=np.clip(linear,0,1)
    return np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)

def from_srgb(encoded):
    x=np.asarray(encoded)
    return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)

def render_object(obj,azimuth,elevation=15,size=64,lights=LIGHTS):
    from .geometry import field,normals,materials
    c2w=camera(azimuth,elevation);o,d=rays(c2w,size)
    xmax=obj['a']+.12+obj['r']+obj['h'] if obj['handle'] else obj['a']
    bounds=(np.array([-obj['a'],-obj['b'],-obj['c']]),np.array([xmax,obj['b'],obj['c']]))
    mask,depth,p=intersections(lambda xyz:field(xyz,obj),o,d,bounds=bounds)
    n=np.zeros_like(p);n[mask]=normals(p[mask],obj)
    color=np.zeros_like(p);metal=np.zeros(len(p));rough=np.zeros(len(p));star=np.zeros(len(p),bool)
    color[mask],metal[mask],rough[mask],star[mask]=materials(p[mask],obj)
    hdr=[]
    for l in lights:
        img=np.zeros_like(p);img[mask]=shade(n[mask],-d[mask],l,color[mask],metal[mask],rough[mask]);hdr.append(img.reshape(size,size,3))
    return {'hdr':np.array(hdr,dtype='float32'),'mask':mask.reshape(size,size),'depth':depth.reshape(size,size).astype('float32'),
            'points':p.reshape(size,size,3).astype('float32'),'normal':n.reshape(size,size,3).astype('float32'),
            'material':np.concatenate([color,metal[:,None],rough[:,None]],axis=1).reshape(size,size,5).astype('float32'),
            'star':star.reshape(size,size),'camera':c2w.astype('float32')}
