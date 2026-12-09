"""Two-dimensional population metrics for the fixed splits, distinct from ODE solver errors."""
import math
from pathlib import Path
import numpy as np

import b_materials as pop
from b_integrate import interval

LAB=Path(__file__).resolve().parent
BANDWIDTHS=(.1,.5,1.,2.)


def target_sample(dist,part,region):
    stream="reference-"+part
    y=np.load(LAB/"results/materials-first-v1"/dist["id"]/(stream+"-target.npy"),allow_pickle=False)
    if region=="full":
        return y
    assert region=="bridge"
    noise=np.array([pop.normal_pair(dist["id"],stream,606,i,"noise") for i in range(len(y))])
    return .98*y+.02*noise


def kernel_mean(x,y,within):
    if within and x is not y:
        raise ValueError("Within-group diagonal must refer to the same rows")
    total=0.
    for i in range(0,len(x),128):
        for j in range(0,len(y),128):
            left,right=x[i:i+128],y[j:j+128]
            d2=(left[:,None,0]-right[None,:,0])**2+(left[:,None,1]-right[None,:,1])**2
            block=np.zeros_like(d2)
            for sigma in BANDWIDTHS:
                block+=np.exp(-d2/(2*sigma*sigma))
            block/=4.
            if within and i==j:
                np.fill_diagonal(block,0.)
            total+=float(block.ravel(order="C").sum(dtype=np.float64))
    return total/(len(x)*(len(y)-int(within)))


def mmd(x,y):
    if min(len(x),len(y))<2:
        return None
    return kernel_mean(x,x,True)+kernel_mean(y,y,True)-2*kernel_mean(x,y,False)


def sliced(x,y):
    directions=[]
    for j in range(64):
        angle=math.pi*j/64
        v=np.array([math.cos(angle),math.sin(angle)])
        a=np.sort(x@v,kind="stable")
        b=np.sort(y@v,kind="stable")
        directions.append(float(((a-b)**2).mean()))
    return directions


def measure(dist,path,region,result,target):
    n=len(target)
    x=np.asarray(result,dtype=np.float64)
    if x.ndim!=2 or x.shape[1]!=2 or len(x)>n or not np.isfinite(target).all():
        raise ValueError("Unexpected output or reference shape or invalid target")
    count=int(np.isfinite(x).all(axis=1).sum())
    record=dict(planned=n,produced=len(x),finite=count,missing=n-len(x),nonfinite=len(x)-count,
                sliced_w2_squared=None,mmd2_unbiased=None,mean_l2=None,raw_second_frobenius=None,
                target_nll=None,responsibility_tv=None)
    if count!=n or n<2:
        return dict(record,status="invalid",reason="missing_or_nonfinite" if count!=n else "too_few_points")
    end=interval(region)[1]
    a,s,_,_=pop.schedule(end,path)
    weights=np.array(dist["weights"],dtype=np.float64)
    centers=a*np.array(dist["means"])
    var=(a*a)*np.square(np.asarray(dist["stds"]))+s*s
    mean=weights@centers
    moment=centers.T@(weights[:,None]*centers)+np.diag(weights@var)
    oracle=pop.oracle(dist,x,end,path)
    direction_errors=sliced(x,target)
    record.update(status="complete",sliced_w2_squared=sum(direction_errors)/64,
                  squared_by_direction=direction_errors,mmd2_unbiased=mmd(x,target),
                  mean_l2=float(np.linalg.norm(x.mean(axis=0)-mean)),
                  raw_second_frobenius=float(np.linalg.norm(x.T@x/n-moment)),
                  target_nll=float(-oracle["log_density"].mean()))
    if dist["id"]=="M8":
        masses=oracle["posterior"].mean(axis=0)
        record.update(responsibility_tv=float(np.abs(masses-weights).sum()*.5),masses=masses.tolist())
    else:
        record["tv_reason"]="single_gaussian"
    return record
