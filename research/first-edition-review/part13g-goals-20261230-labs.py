"""Recalculate the two-weight exercise and test the fixed-grid update on the bundled small matrix."""
from fractions import Fraction as F
from importlib import import_module
from pathlib import Path
import json
import math
import subprocess
from part11_proof import HERE,ROOT,digest,save,sha

READER=import_module('part13-reader-replay-20261230')
PAGE='docs/zh-cn/course/13-inference-deployment/quantization-methods.md'
SELF=Path(__file__).resolve()
SOURCE='labs/77-affine-quantization/'
A=SOURCE+'fixture.json'
B=SOURCE+'outputs/rational-report.json'
C='labs/53-low-rank-adaptation/outputs/cpu-formal/report.json'


def independent():
    groups=[[(1,1),(1,0)],[(1,-1),(1,0)],[(1,1),(1,-1)]]
    out={}
    for i,fit in enumerate(groups):
        a,b,c=[2*sum(x[m]*x[n] for x in fit) for m,n in [(0,0),(0,1),(1,1)]]
        det=a*c-b*b
        assert det>0
        inv00,inv10=F(c,det),F(-b,det)
        step=F(1,10)
        adjusted=F(3,10)+step*inv10/inv00
        assert adjusted in (F(1,5),F(2,5),F(3,10))
        assert F(a,2)-b*b/F(2*c)==1/(2*inv00)
        assert F(a,det)-inv10**2/inv00==F(1,c)
        q=min([F(0),F(1,2),F(1)],key=lambda x:abs(x-adjusted))
        for j,test in enumerate(groups):
            paths=[]
            for r in [F(1,2),adjusted,q]:
                errs=[x*step+y*(r-F(3,10)) for x,y in test]
                loss=sum(x*x for x in errs)
                if i==j and r==adjusted:assert loss==step**2/(2*inv00)
                paths.append(dict(weights=[.5,float(r)],errors=list(map(float,errs)),loss=float(loss)))
            out[f'{i}-{j}']=dict(fit=fit,test=test,adjusted=float(adjusted),paths=paths)
    js="""import {calibratedLoss} from './docs/.vitepress/theme/utils/calibration-loss.mjs'
    console.log(JSON.stringify(process.argv.slice(1).map(k=>calibratedLoss(...k.split('-').map(Number)))))"""
    actual=json.loads(subprocess.check_output(['node','--input-type=module','-e',js,*out],cwd=ROOT))
    assert json.loads(json.dumps(list(out.values())))==actual
    return out


def experiment(fixture):
    import torch
    torch.set_num_threads(1)
    assert torch.__version__=='2.8.0+cpu'
    matrix=lambda xs:torch.tensor([[float(F(x)) for x in row] for row in xs],dtype=torch.float64)
    w=matrix(fixture['weights'])
    x=matrix([i['values'] for i in fixture['inputs']]).T.contiguous()
    h=2*x@x.T
    v=matrix([[0,1,0,-1]])
    assert not (v@x).any() and (v@matrix([[2,2,-2,5]]).T).item()==-3
    assert torch.linalg.matrix_rank(h).item()==2
    damp=.01*h.diag().mean().item()
    assert damp==.03
    h=h+damp*torch.eye(4,dtype=h.dtype)
    u=torch.linalg.cholesky(torch.linalg.inv(h),upper=True)
    torch.testing.assert_close(u.T@u,torch.linalg.inv(h),atol=1e-12,rtol=0)
    scale=w.abs().amax(dim=1)/7
    nearest=lambda v:torch.round(v/scale).clamp(-7,7)*scale
    direct=w.clone()
    # For each newly fixed column, solve for the remaining continuous displacements.
    for j in range(4):
        change=nearest(direct[:,j])-direct[:,j]
        if j<3:
            shift=torch.linalg.solve(h[j+1:,j+1:],-h[j+1:,j])
            direct[:,j+1:]+=torch.outer(change,shift)
        direct[:,j]+=change
    trials=[]
    for width in (1,2,4):
        a=w.clone()
        for start in range(0,4,width):
            end=start+width
            errors=[]
            for j in range(start,end):
                q=nearest(a[:,j])
                err=(a[:,j]-q)/u[j,j]
                errors.append(err)
                a[:,j:end]-=torch.outer(err,u[j,j:end])
            if end<4:a[:,end:]-=torch.stack(errors,dim=1)@u[start:end,end:]
        delta=(a-direct).abs().max().item()
        assert delta<1e-12
        trials.append([width,delta])
    assert (x.abs().amax(dim=1)>6).sum().item()==0
    sx=x.clone()
    sx[0,0]=7
    mask=sx.abs().amax(dim=1)>6
    assert mask.tolist()==[True,False,False,False]
    assert torch.equal(w@sx,w[:,mask]@sx[mask]+w[:,~mask]@sx[~mask])
    factors=matrix([[2,3,1,4]])[0]
    w1,x1=w*factors,sx/factors[:,None]
    close=lambda a,b:torch.testing.assert_close(a,b,atol=1e-12,rtol=0)
    close(w@sx,w1@x1)
    def restore(t):
        s=t.abs().max()/127
        return torch.round(t/s)*s
    ew,ex=restore(w1)-w1,restore(x1)-x1
    close(restore(w1)@restore(x1)-w@sx,w1@ex+ew@x1+ew@ex)
    close(restore(w1)@x1-w@sx,ew@x1)
    return dict(torch=str(torch.__version__),damping=damp,rank=2,updates=trials,
                codes=torch.round(direct/scale[:,None]).to(torch.int64).tolist(),
                adjusted_loss=((direct@x-w@x)**2).sum().item())


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    archive,files=READER.bundle(READER.BOOK)
    old=json.loads(files[B])
    assert [x['weight_mse']['exact'] for x in old['paths']]==['383/3136','195/3136']
    assert [[r['output_squared_error_sum']['exact'] for r in x['samples']] for x in old['paths']]==[
        ['65/49','17/49'],['17/49','16/49']]
    nf4=json.loads(files[C])['quantization_hand']['nf4']
    assert nf4['codebook'][7]==0 and nf4['codebook'][15]==1
    save(SELF,dict(archive=archive,pin=READER.PIN,pages={PAGE:digest(ROOT/PAGE)},cases=independent(),
                   sources={k:sha(files[k]) for k in (A,B,C)},toy=experiment(json.loads(files[A]))))
