"""Analytic ground truth only. Never import this module in model inference."""
import hashlib
import json
import numpy as np

BODY_COLORS = np.array([[.65,.08,.05],[.05,.35,.65],[.08,.55,.15],
                        [.45,.12,.55],[.55,.35,.08],[.15,.18,.22]])
STAR_COLORS = np.array([[.85,.75,.15],[.75,.80,.85],[.08,.08,.08]])

def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def identity(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()

def generate_object(rng,ood=None):
    obj={k:round(float(rng.uniform(lo,hi)),12) for k,lo,hi in
         [('a',.34,.44),('b',.36,.48),('c',.08,.16),('r',.16,.20),('h',.035,.055),
          ('s',.11,.18),('cx',-.08,.08),('cy',-.08,.08)]}
    if ood=='thickness':obj['c']=round(float(rng.uniform(.17,.20)),12)
    elif ood=='star_size':obj['s']=round(float(rng.uniform(.19,.22)),12)
    elif ood is not None:raise ValueError(ood)
    obj['handle']=bool(rng.integers(2))
    obj['body_color']=BODY_COLORS[int(rng.integers(6))].tolist()
    possible=STAR_COLORS[np.linalg.norm(STAR_COLORS-np.array(obj['body_color']),axis=1)>=.35]
    obj['star_color']=possible[int(rng.integers(len(possible)))].tolist()
    for region in ['body','star']:
        obj[region+'_metal']=int(rng.integers(2))
        obj[region+'_rough']=float(rng.choice([.2,.5,.8]))
    return obj

def box_field(p,half):
    q=np.abs(p)-np.array(half)
    return np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(np.max(q,axis=-1),0)

def ring_field(p,obj):
    radial=np.linalg.norm(p[...,:2]-[obj['a']+.12,0],axis=-1)-obj['r']
    return np.sqrt(radial**2+p[...,2]**2)-obj['h']

def field(p,obj):
    p=np.asarray(p,dtype=np.float64)
    s=box_field(p,[obj['a'],obj['b'],obj['c']])
    return np.minimum(s,ring_field(p,obj)) if obj['handle'] else s

def normals(p,obj,eps=1e-4):
    p=np.asarray(p,dtype=np.float64)
    axes=np.eye(3)*eps
    grad=np.stack([field(p+e,obj)-field(p-e,obj) for e in axes],axis=-1)
    return grad/np.maximum(np.linalg.norm(grad,axis=-1,keepdims=True),1e-12)

def polygon(obj):
    angles=np.pi/2+np.arange(10)*np.pi/5
    radii=np.where(np.arange(10)%2==0,obj['s'],.45*obj['s'])
    return np.stack([obj['cx']+radii*np.cos(angles),obj['cy']+radii*np.sin(angles)],axis=-1)

def in_polygon(p,vertices,tolerance=1e-6):
    p=np.asarray(p);inside=np.zeros(p.shape[:-1],dtype=bool);edge=np.zeros_like(inside)
    for a,b in zip(vertices,np.roll(vertices,-1,axis=0)):
        d=b-a;fraction=np.clip(np.sum((p-a)*d,axis=-1)/(d@d),0,1)
        edge|=np.linalg.norm(p-a-fraction[...,None]*d,axis=-1)<=tolerance
        if abs(d[1])>1e-15:
            crossing=((a[1]>p[...,1])!=(b[1]>p[...,1]))
            inside^=crossing&(p[...,0]<(d[0]*(p[...,1]-a[1])/d[1]+a[0]))
    return inside|edge

def materials(p,obj,copy_back=False):
    p=np.asarray(p);face=np.abs(p[...,2]-obj['c'])<=1e-6
    if copy_back:face|=np.abs(p[...,2]+obj['c'])<=1e-6
    star=face&in_polygon(p[...,:2],polygon(obj))
    color=np.where(star[...,None],obj['star_color'],obj['body_color'])
    metal=np.where(star,obj['star_metal'],obj['body_metal'])
    rough=np.where(star,obj['star_rough'],obj['body_rough'])
    return color,metal,rough,star

def _surface_proposals(obj,n,rng):
    a,b,c=(obj[k] for k in ['a','b','c'])
    areas=np.array([4*b*c]*2+[4*a*c]*2+[4*a*b]*2+[4*np.pi**2*obj['r']*obj['h'] if obj['handle'] else 0])
    choices=rng.choice(7,n,p=areas/areas.sum())
    points=rng.uniform(-1,1,(n,3))*[a,b,c]
    for i in range(6):
        sel=choices==i;axis=i//2;points[sel,axis]=[a,b,c][axis]*(1 if i%2 else -1)
    sel=choices==6;count=int(sel.sum())
    if count:
        # Rejection gives the torus area element (r+h*cos(v)) du dv.
        vs=[];have=0
        while have<count:
            proposed=rng.uniform(0,2*np.pi,2*(count-have)+8)
            accepted=proposed[rng.random(len(proposed))<(obj['r']+obj['h']*np.cos(proposed))/(obj['r']+obj['h'])]
            vs.extend(accepted.tolist());have=len(vs)
        v=np.array(vs[:count]);u=rng.uniform(0,2*np.pi,count);radius=obj['r']+obj['h']*np.cos(v)
        points[sel]=np.stack([obj['a']+.12+radius*np.cos(u),radius*np.sin(u),obj['h']*np.sin(v)],axis=-1)
    return points

def sample_surface(obj,n,rng,balanced=False,max_proposals=None):
    groups=[[],[]] if balanced else [[]];counts=np.zeros(len(groups),dtype=int)
    needs=np.array([n//2,n-n//2] if balanced else [n]);used=0
    budget=100*n if max_proposals is None else max_proposals
    while np.any(counts<needs):
        amount=min(max(128,4*(n-int(counts.sum()))),budget-used)
        if amount<=0:raise RuntimeError('Surface rejection exceeded explicit proposal budget')
        p=_surface_proposals(obj,amount,rng);used+=amount
        p=p[np.abs(field(p,obj))<1e-8]
        star=materials(p,obj)[3] if balanced else np.zeros(len(p),dtype=bool)
        for i in range(len(groups)):
            mask=(star==(i==0)) if balanced else np.ones(len(p),dtype=bool)
            chosen=p[mask][:max(0,needs[i]-counts[i])];groups[i].append(chosen);counts[i]+=len(chosen)
    p=np.concatenate([np.concatenate(g) for g in groups]);return p[rng.permutation(n)]

def training_queries(obj,n,rng):
    if n%8:raise ValueError('Q must be a multiple of 8')
    surf=sample_surface(obj,n//4,rng,balanced=True,max_proposals=100*n)
    near=sample_surface(obj,n//4,rng);near+=normals(near,obj)*rng.normal(0,.015,(len(near),1))
    p=np.concatenate([rng.uniform(-1,1,(n//2,3)),near,surf])
    valid=np.arange(n)>=3*n//4
    raw=field(p,obj);color,metal,rough,star=materials(p,obj)
    return {'xyz':p.astype('float32'),'sdf':np.clip(raw/.05,-1,1).astype('float32'),
            'inside':(raw<0).astype('float32'),'occupancy_valid':np.abs(raw)>1e-6,'surface':valid,
            'material':np.concatenate([color,metal[:,None],rough[:,None]],axis=-1).astype('float32'),
            'star':star.astype('float32')}
