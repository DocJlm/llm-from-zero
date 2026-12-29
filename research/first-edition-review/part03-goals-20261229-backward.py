"""Check the 308 example against reverse-mode AD and an independent central difference."""
from pathlib import Path
import json
import sys
import torch

def loss(w,b):
    return (2*w+b-6)**2 + (3*w+b-6)**2

def check():
    theta=torch.tensor([2.,1.],dtype=torch.float64,requires_grad=True)
    def prediction(pair):
        w,b=pair
        return torch.stack([2*w+b,3*w+b])
    z=prediction(theta)
    jacobian=torch.autograd.functional.jacobian(prediction,theta)
    total=((z-6)**2).sum()
    g,=torch.autograd.grad(total,z,retain_graph=True)
    dw,=torch.autograd.grad(total,theta,retain_graph=True)
    mean_dw,=torch.autograd.grad(total/2,theta)
    assert z.tolist()==[5,7] and total.item()==2 and g.tolist()==[-2,2]
    assert jacobian.tolist()==[[2,1],[3,1]]
    assert torch.equal(jacobian.T@g,dw) and dw.tolist()==[2,0]
    assert mean_dw.tolist()==[1,0] and (jacobian@g).tolist()==[-2,-4]
    fd=[]
    for h in (1e-2,1e-4,1e-6):
        a=(loss(2+h,1)-loss(2-h,1))/(2*h)
        b=(loss(2,1+h)-loss(2,1-h))/(2*h)
        assert abs(a-2)<2e-9 and abs(b)<2e-9
        fd.append([h,a,b])
    for h in [-.5,-.25,.25,.5]:
        assert loss(2,1+h)==2+2*h*h
    return dict(torch=str(torch.__version__),device=theta.device.type,dtype=str(theta.dtype),z=z.tolist(),
                J=jacobian.tolist(),g=g.tolist(),sumGradient=dw.tolist(),meanGradient=mean_dw.tolist(),
                wrongDirection=(jacobian@g).tolist(),central=fd)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    data=check()
    print(data)
    if '--record' in sys.argv:
        Path(__file__).with_suffix('.json').write_bytes((json.dumps(data,indent=2)+'\n').encode())
