"""CPU float64 analytic velocities and a counted fixed-grid solver. No model or latent labels."""
import math
import numpy as np

from b_materials import schedule


def interval(name):
    return {"full":(0.,1.), "bridge":(.02,.98)}[name]


def grid(a, b, n, method):
    if n<=0 or not (0<=a<b<=1):
        raise ValueError("Bad mesh")
    nodes=[a+(b-a)*i/n for i in range(n+1)]
    nodes[0],nodes[-1]=a,b
    fractions={"euler":(0.,),"midpoint":(0.,.5),"rk4_3_8":(0.,1/3,2/3,1.)}[method]
    mesh=[]
    for left,right in zip(nodes[:-1],nodes[1:],strict=True):
        stages=tuple(left if c==0 else right if c==1 else (1-c)*left+c*right for c in fractions)
        if not all(a<=t<=b for t in stages):
            raise ValueError("Stage time outside fixed interval")
        mesh.append((right-left,stages))
    return mesh


class Field:
    def __init__(self, dist, path, mesh):
        self.calls=self.samples=0
        self.tag=dist["id"]
        self.coefficients={}
        means=np.array(dist["means"],dtype=np.float64)
        sq=np.square(np.array(dist["stds"],dtype=np.float64))
        weights=np.log(np.array(dist["weights"],dtype=np.float64))
        for _,times in mesh:
            for t in times:
                a,s,da,ds=schedule(t,path)
                var=a*a*sq+s*s
                slope=(da*a*sq+ds*s)/var
                if self.tag=="G":
                    self.coefficients[t]=(a*means[0],da*means[0],slope[0])
                else:
                    assert self.tag=="M8" and np.all(var==var[0,0]) and np.all(slope==slope[0,0])
                    # For equal covariances the component-independent quadratic cancels in the posterior.
                    centers=a*means
                    logits=(centers/var).T.copy()
                    offsets=weights-.5*(centers*centers/var).sum(axis=1)
                    self.coefficients[t]=(logits,offsets,da*means,slope[0,0],centers)

    def __call__(self,t,x):
        self.calls+=1
        self.samples+=len(x)
        if self.tag=="G":
            center,velocity,slope=self.coefficients[t]
            return velocity+slope*(x-center)
        matrix,offsets,velocity,slope,centers=self.coefficients[t]
        logits=x@matrix+offsets
        exps=np.exp(logits-logits.max(axis=1,keepdims=True))
        posterior=exps/exps.sum(axis=1,keepdims=True)
        return posterior@velocity+slope*(x-posterior@centers)


def integrate(field, mesh, start):
    if start.dtype!=np.float64 or start.shape!=(64,2) or not np.isfinite(start).all():
        raise ValueError("Expected one finite FP64 batch of 64 two-dimensional positions")
    x=start.copy()
    before=field.calls
    for h,ts in mesh:
        k1=field(ts[0],x)
        if len(ts)==1:
            x=x+h*k1
        elif len(ts)==2:
            k2=field(ts[1],x+h*k1/2)
            x=x+h*k2
        else:
            k2=field(ts[1],x+h*k1/3)
            k3=field(ts[2],x+h*(-k1/3+k2))
            k4=field(ts[3],x+h*(k1-k2+k3))
            x=x+h*(k1+3*k2+3*k3+k4)/8
    assert field.calls-before==sum(len(ts) for h,ts in mesh)
    return x


def exact_g(dist,path,a,b,x):
    assert dist["id"]=="G" and 0<=a<b<=1
    mu=np.array(dist["means"][0])
    tau=np.array(dist["stds"][0])
    def marginal(t):
        alpha,sigma,_,_=schedule(t,path)
        return alpha*mu,(alpha*alpha)*(tau*tau)+sigma*sigma
    ma,va=marginal(a)
    mb,vb=marginal(b)
    return mb+np.sqrt(vb/va)*(x-ma)


def error(x,y):
    assert x.shape==y.shape
    absolute=np.linalg.norm(x-y,axis=1)
    relative=absolute/(1+np.linalg.norm(y,axis=1))
    return absolute,relative


def stats(values):
    if not np.isfinite(values).all():
        return dict(mean=None,maximum=None,reason="nonfinite")
    return dict(mean=float(values.mean()),maximum=float(values.max()),worst_slot=int(values.argmax()))
