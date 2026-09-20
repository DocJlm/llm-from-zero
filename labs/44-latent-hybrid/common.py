"""Small explicit CPU primitives used by the new batch/gradient experiments."""
import math
import torch


def positive(value,name):
    if type(value) is not int or value<=0:raise ValueError(f'{name} must be a positive integer')


def finite64(x,shape=None):
    if not isinstance(x,torch.Tensor) or x.device.type!='cpu' or x.dtype!=torch.float64:
        raise ValueError('expected CPU float64 tensor')
    if x.numel()==0 or not torch.isfinite(x).all():raise ValueError('expected nonempty finite tensor')
    if shape is not None and tuple(x.shape)!=tuple(shape):raise ValueError(f'expected shape {shape}, got {tuple(x.shape)}')


def rotate(x,positions):
    """[B,H,T,D], adjacent pairs, base10000. Positions may restart for isolated documents."""
    finite64(x)
    if x.ndim!=4 or x.shape[-1]%2 or len(positions)!=x.shape[2]:raise ValueError('invalid rotation shape')
    if any(type(p) is not int or p<0 for p in positions):raise ValueError('invalid positions')
    freq=10000**(-torch.arange(0,x.shape[-1],2,dtype=x.dtype)/x.shape[-1])
    angle=torch.tensor(positions,dtype=x.dtype)[:,None]*freq
    a,b=x[...,0::2],x[...,1::2]
    return torch.stack((a*angle.cos()-b*angle.sin(),a*angle.sin()+b*angle.cos()),-1).flatten(-2)


def norm(x,gain,epsilon=1e-6):
    if not math.isfinite(epsilon) or epsilon<=0:raise ValueError('epsilon must be finite and positive')
    return x/torch.sqrt(x.square().mean(-1,keepdim=True)+epsilon)*gain


def chunk_sizes(chunks,length):
    if not chunks or any(type(n) is not int or n<=0 for n in chunks) or sum(chunks)!=length:
        raise ValueError('positive chunks must exactly cover sequence length')


def maximum_error(a,b):
    return (a-b).abs().max().item()


def leaf_weights(weights):
    return {k:v.detach().clone().requires_grad_(True) for k,v in weights.items()}
