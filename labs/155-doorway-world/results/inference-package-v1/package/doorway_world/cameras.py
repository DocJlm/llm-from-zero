import itertools
import numpy as np
WIDTH,HEIGHT=96,64
K=np.array([[80.,0.,47.5],[0.,80.,31.5],[0.,0.,1.]])
LOW=np.array([-.12,.75,-2.7,.25,.25,.25],dtype=np.float32)
HIGH=np.array([.12,.95,-2.3,.75,.75,.75],dtype=np.float32)

def unit(x):
    x=np.asarray(x,dtype=np.float64);n=np.linalg.norm(x)
    if not np.isfinite(n) or n<1e-12:raise ValueError('Degenerate direction')
    return x/n
def camera(position,target):
    c=np.asarray(position,dtype=np.float64);f=unit(np.asarray(target)-c)
    right=unit(np.cross(f,[0,1,0]));down=np.cross(f,right)
    T=np.eye(4);T[:3,:3]=np.stack([right,down,f],axis=1);T[:3,3]=c
    validate_camera(K,T);return T
def validate_camera(k,t):
    k=np.asarray(k,dtype=np.float64);t=np.asarray(t,dtype=np.float64)
    if k.shape!=(3,3) or t.shape!=(4,4) or not np.isfinite(k).all() or not np.isfinite(t).all():raise ValueError('Nonfinite or wrong camera shape')
    if not np.array_equal(k[2],[0,0,1]) or k[0,1]!=0 or k[1,0]!=0 or k[0,0]<=0 or k[1,1]<=0:raise ValueError('Unsupported intrinsics')
    if not np.allclose(t[3],[0,0,0,1],rtol=0,atol=1e-9):raise ValueError('Affine bottom row')
    rot=t[:3,:3]
    if not np.allclose(rot.T@rot,np.eye(3),rtol=0,atol=1e-6) or not np.isclose(np.linalg.det(rot),1,rtol=0,atol=1e-6):raise ValueError('Camera rotation must be proper rigid')
    return k,t
def all_cameras():
    rows=[('C0',camera([0,1.4,-.5],[0,1.4,-4.7])),('C1',camera([2.2,1.4,-3.7],[0,1.1,-4.7]))]
    for prefix,xs,zs,ys in [('T',[-2,0,2],[-1,-3.5],[1.,1.8]),('N',[-2.4,0,2.4],[-1.3,-4.0],[.8,1.6])]:
        for i,(x,z,y) in enumerate(itertools.product(xs,zs,ys)):rows.append((f'{prefix}{i:02d}',camera([x,y,z],[0,1.,-4.7])))
    return dict(rows)
def rays(k,t):
    k,t=validate_camera(k,t)
    yy,xx=np.meshgrid(np.arange(HEIGHT),np.arange(WIDTH),indexing='ij')
    d=np.stack([(xx-k[0,2])/k[0,0],(yy-k[1,2])/k[1,1],np.ones_like(xx)],-1)
    return t[:3,3],d@t[:3,:3].T
def features(k,t):
    k,t=validate_camera(k,t)
    return np.r_[t[:3].ravel(),k[0,0]/WIDTH,k[1,1]/HEIGHT,k[0,2]/WIDTH,k[1,2]/HEIGHT].astype('float32')
def pixel_features(indices):
    p=np.asarray(indices);x=(p%WIDTH)*2/(WIDTH-1)-1;y=(p//WIDTH)*2/(HEIGHT-1)-1
    xy=np.stack([x,y],-1);phase=xy[...,None]*(np.pi*2.**np.arange(4))
    return np.concatenate([xy,np.sin(phase).reshape(*xy.shape[:-1],8),np.cos(phase).reshape(*xy.shape[:-1],8)],-1).astype('float32')
