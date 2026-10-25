"""Independent continuous segment/triangle distances and collision-file checks."""
import numpy as np
from .spatial import TriangleIndex

def point_tri_distance2(p,tri):
    p=np.asarray(p)[:,None,:];a=tri[None,:,0];u=tri[None,:,1]-a;v=tri[None,:,2]-a;w=p-a
    uu=(u*u).sum(-1);uv=(u*v).sum(-1);vv=(v*v).sum(-1);wu=(w*u).sum(-1);wv=(w*v).sum(-1);den=uu*vv-uv*uv
    s=(vv*wu-uv*wv)/den;t=(uu*wv-uv*wu)/den
    d=((w-s[...,None]*u-t[...,None]*v)**2).sum(-1);d=np.where((s>=0)&(t>=0)&(s+t<=1),d,np.inf)
    for i,j in [(0,1),(1,2),(2,0)]:
        e=tri[None,:,j]-tri[None,:,i];q=p-tri[None,:,i]
        k=np.clip((q*e).sum(-1)/(e*e).sum(-1),0,1)
        d=np.minimum(d,((q-k[...,None]*e)**2).sum(-1))
    return np.maximum(d,0)
def segment_segment_distance2(a,b,c,d):
    # Broadcasting: a/b N,1,3; c/d 1,M,3.
    u=b-a;v=d-c;w=a-c;A=(u*u).sum(-1);B=(u*v).sum(-1);C=(v*v).sum(-1);D=(u*w).sum(-1);E=(v*w).sum(-1)
    den=A*C-B*B;s=np.divide(B*E-C*D,den,out=np.zeros_like(den),where=abs(den)>1e-24)
    t=np.divide(A*E-B*D,den,out=np.zeros_like(den),where=abs(den)>1e-24)
    best=np.where((abs(den)>1e-24)&(s>=0)&(s<=1)&(t>=0)&(t<=1),((w+s[...,None]*u-t[...,None]*v)**2).sum(-1),np.inf)
    for p,x,y in [(a,c,d),(b,c,d),(c,a,b),(d,a,b)]:
        e=y-x;q=p-x;length=(e*e).sum(-1)
        k=np.clip(np.divide((q*e).sum(-1),length,out=np.zeros_like(best),where=length>1e-24),0,1)
        best=np.minimum(best,((q-k[...,None]*e)**2).sum(-1))
    return np.maximum(best,0)
def segment_tri_distance2(a,b,tri):
    a=np.asarray(a,dtype=float);b=np.asarray(b,dtype=float);tri=np.asarray(tri,dtype=float)
    if not len(tri):return np.full((len(a),0),np.inf)
    best=np.minimum(point_tri_distance2(a,tri),point_tri_distance2(b,tri))
    for i,j in [(0,1),(1,2),(2,0)]:best=np.minimum(best,segment_segment_distance2(a[:,None],b[:,None],tri[None,:,i],tri[None,:,j]))
    u=tri[:,1]-tri[:,0];v=tri[:,2]-tri[:,0];normal=np.cross(u,v)
    den=((b-a)[:,None,:]*normal[None]).sum(-1)
    t=np.divide(((tri[None,:,0]-a[:,None])*normal[None]).sum(-1),den,out=np.zeros_like(den),where=abs(den)>1e-14)
    p=a[:,None]+t[...,None]*(b-a)[:,None];w=p-tri[None,:,0]
    A=(u*u).sum(-1);B=(u*v).sum(-1);C=(v*v).sum(-1);D=(w*u).sum(-1);E=(w*v).sum(-1);det=A*C-B*B
    x=(C*D-B*E)/det;y=(A*E-B*D)/det
    crossing=(abs(den)>1e-14)&(t>=0)&(t<=1)&(x>=-1e-12)&(y>=-1e-12)&(x+y<=1+1e-12)
    return np.where(crossing,0,best)
def mesh_hits(mesh,paths,radius=.2):
    if not 0<radius<10:raise ValueError('Sphere radius')
    a=np.asarray([x[0] for x in paths]);b=np.asarray([x[1] for x in paths]);hit=np.zeros(len(a),dtype=bool)
    for component in mesh['boxes']:
        ids=component['faces'];faces=mesh['faces'][ids];tri=mesh['vertices'][faces]
        broad=(np.maximum(a,b)+radius>=component['lo']).all(-1)&(np.minimum(a,b)-radius<=component['hi']).all(-1)
        active=np.flatnonzero(broad&~hit)
        if not len(active):continue
        index=TriangleIndex(mesh['vertices'],faces)
        inside=index.contains(a[active])|index.contains(b[active])
        distances=segment_tri_distance2(a[active],b[active],tri).min(-1)
        hit[active]=inside|(distances<=radius**2+1e-12)
    return hit
def box_segment_distance2(a,b,lo,hi):
    # Independently written scalar minimization over distance-to-box regions.
    a=np.asarray(a,float);d=np.asarray(b,float)-a;lo=np.asarray(lo,float);hi=np.asarray(hi,float)
    boundaries=[0.,1.]
    for k in range(3):
        if abs(d[k])>1e-14:
            boundaries.extend(float(t) for t in [(lo[k]-a[k])/d[k],(hi[k]-a[k])/d[k]] if 0<t<1)
    boundaries=sorted(set(boundaries));minimum=np.inf
    def distance(t):
        p=a+t*d;return float(np.square(p-np.clip(p,lo,hi)).sum())
    for l,r in zip(boundaries,boundaries[1:]):
        mid=a+(l+r)*d/2;active=(mid<lo)|(mid>hi);edge=np.where(mid<lo,lo,hi)
        A=float(np.square(d[active]).sum());B=float((d[active]*(a-edge)[active]).sum())
        candidates=[l,r]
        if A>0:candidates.append(float(np.clip(-B/A,l,r)))
        minimum=min(minimum,*(distance(t) for t in candidates))
    return minimum
def box_hits(boxes,paths,radius=.2):
    return np.array([any(box_segment_distance2(a,b,x['lo'],x['hi'])<=radius**2+1e-12 for x in boxes) for a,b in paths])
