"""Original CPU arithmetic, not QLoRA training or a bitsandbytes reproduction.

Fixed rational fixture; never imports upstream code, installs packages or loads models.
Run with .venv/Scripts/python.exe -X utf8 research/adaptation-primary-probe.py.
Default stdout only; --output FILE uses exclusive creation.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import platform
import torch

NF4 = [-1.0, -0.6961928009986877, -0.5250730514526367,
       -0.39491748809814453, -0.28444138169288635, -0.18477343022823334,
       -0.09105003625154495, 0.0, 0.07958029955625534, 0.16093020141124725,
       0.24611230194568634, 0.33791524171829224, 0.44070982933044434,
       0.5626170039176941, 0.7229568362236023, 1.0]


def quantize(values, block=64):
    """Independent nearest-codebook teaching rule; ties choose lower index.

    All-zero block explicitly maps to exact zero; odd final nibble is padding.
    No DQ simulation or claim of CUDA threshold bitwise identity.
    """
    if not values or block <= 0 or any(not math.isfinite(x) for x in values):
        raise ValueError('nonempty finite values and positive block required')
    codes, scales, decoded = [], [], []
    for start in range(0, len(values), block):
        row = values[start:start+block]
        scale = max(map(abs, row))
        scales.append(scale)
        for value in row:
            norm = value / scale if scale else 0.0
            code = min(range(16), key=lambda i: (abs(norm-NF4[i]), i))
            codes.append(code)
            decoded.append(NF4[code] * scale)
    packed = bytes((codes[j] << 4) | (codes[j+1] if j+1 < len(codes) else 7)
                   for j in range(0, len(codes), 2))
    unpacked = [n for b in packed for n in [b >> 4, b & 15]][:len(codes)]
    assert unpacked == codes
    return dict(codes=codes, scales=scales, decoded=decoded, packed_hex=packed.hex())


def storage(n):
    blocks = math.ceil(n/64)
    codes = (n+1)//2
    # Includes per-tensor FP32 offset for DQ; excludes shared maps/metadata.
    return dict(n=n, raw_fp32_scale_bytes=codes+4*blocks,
                dq_bytes=codes+blocks+4*math.ceil(blocks/256)+4,
                excluded='codebooks, tensor metadata, unquantized layers, adapters, activations, optimizer')


def run():
    torch.set_num_threads(1)
    dtype = torch.float64
    X = torch.tensor([[1., -.5, .25, 2.], [-1., .75, .5, .25]], dtype=dtype, requires_grad=True)
    W = torch.tensor([[.1, -.2, .3, .5], [-.5, .25, .1, -.3], [.7, .15, -.1, .2]], dtype=dtype)
    A = torch.tensor([[.25, -.5, .75, .125], [-.25, .5, .125, -.75]], dtype=dtype, requires_grad=True)
    B = torch.tensor([[.5, -.25], [.125, .75], [-.5, .25]], dtype=dtype, requires_grad=True)
    G = torch.tensor([[.5, -.25, .125], [-.125, .5, .75]], dtype=dtype)
    scale = 1.5
    y = X@W.T + scale*(X@A.T)@B.T
    grads = torch.autograd.grad((y*G).sum(), [X, A, B])
    xx, aa, bb, gg, ww = [x.detach().tolist() for x in [X, A, B, G, W]]
    oracle_B = [[scale*sum(gg[i][o]*sum(aa[r][k]*xx[i][k] for k in range(4)) for i in range(2))
                 for r in range(2)] for o in range(3)]
    oracle_A = [[scale*sum(sum(bb[o][r]*gg[i][o] for o in range(3))*xx[i][k] for i in range(2))
                 for k in range(4)] for r in range(2)]
    oracle_X = [[sum(gg[i][o]*(ww[o][k]+scale*sum(bb[o][r]*aa[r][k] for r in range(2)))
                    for o in range(3)) for k in range(4)] for i in range(2)]
    analytic_error = max((g-torch.tensor(v, dtype=dtype)).abs().max().item()
                         for g,v in zip(grads, [oracle_X, oracle_A, oracle_B]))
    step, fd_errors = 1e-6, []
    for index, value in enumerate([X,A,B]):
        for j in range(value.numel()):
            arguments = [X.detach().clone(), A.detach().clone(), B.detach().clone()]
            losses=[]
            for direction in [1, -1]:
                values=[v.clone() for v in arguments]
                values[index].view(-1)[j] += direction*step
                x,a,b=values
                losses.append(((x@W.T+scale*(x@a.T)@b.T)*G).sum().item())
            fd_errors.append(abs((losses[0]-losses[1])/(2*step)-grads[index].view(-1)[j].item()))
    zero_b=torch.zeros_like(B, requires_grad=True)
    ga,gb=torch.autograd.grad(((X@W.T+scale*(X@A.T)@zero_b.T)*G).sum(), [A,zero_b])
    zero_a=torch.zeros_like(A, requires_grad=True)
    zero_b2=torch.zeros_like(B, requires_grad=True)
    both=torch.autograd.grad((scale*(X@zero_a.T)@zero_b2.T*G).sum(), [zero_a,zero_b2])
    merged=X@(W+scale*B@A).T
    mask=torch.tensor([[2.,0.,2.,0.],[0.,2.,0.,2.]], dtype=dtype)
    dropout_y=X@W.T+scale*((X*mask)@A.T)@B.T
    delta=(scale*B@A).detach()
    q_w=quantize(W.flatten().tolist())
    q_merged=quantize((W+delta).flatten().tolist())
    separate=torch.tensor(q_w['decoded'], dtype=dtype).reshape_as(W)+delta
    requantized=torch.tensor(q_merged['decoded'], dtype=dtype).reshape_as(W)
    zero_case=quantize([0.,0.,0.])
    odd_case=quantize([-1.,0.,1.])
    assert odd_case['packed_hex']=='07f7' and zero_case['decoded']==[0.,0.,0.]
    assert analytic_error < 1e-12 and max(fd_errors)<1e-8
    assert ga.abs().max()==0 and gb.abs().max()>0
    assert all(g.abs().max()==0 for g in both)
    assert (y-merged).abs().max()<1e-12
    assert (dropout_y-merged).abs().max()>0.1
    assert (separate-requantized).abs().max()>0.01
    # Partial block overhead can outweigh DQ savings at very small sizes.
    assert storage(3)['dq_bytes']>storage(3)['raw_fp32_scale_bytes']
    assert storage(65_000_000_000)['dq_bytes']<storage(65_000_000_000)['raw_fp32_scale_bytes']
    lora_gpt3=96*2*4*(12288+12288)
    return dict(kind='original CPU arithmetic, no pretrained weights or training',
                environment=dict(python=platform.python_version(),torch=torch.__version__,dtype=str(dtype),device='cpu'),
                fixture=dict(X=xx,W=ww,A=aa,B=bb,G=gg,scale=scale,loss='sum of y*G; no implicit mean'),
                gradients=dict(analytic_max_error=analytic_error,central_difference_max_error=max(fd_errors),
                               checked_elements=len(fd_errors),initial_B_zero_A_gradient=ga.tolist(),
                               initial_B_zero_B_gradient=gb.tolist(),both_zero_stuck=True),
                merge=dict(no_dropout_max_error=(y-merged).abs().max().item(),
                           fixed_dropout_counterexample=(dropout_y-merged).abs().max().item(),
                           quantize_then_add_vs_add_then_requantize=(separate-requantized).abs().max().item()),
                nf4=dict(source='QLoRA v1 appendix E p24; original nearest-code implementation',
                         codes=NF4,zero=zero_case,odd=odd_case,weight=q_w,
                         mse=sum((a-b)**2 for a,b in zip(W.flatten().tolist(),q_w['decoded']))/W.numel()),
                memory=dict(asymptotic_dq_bits=4+8/64+32/(64*256),
                            saved_bits_per_parameter=32/64-(8/64+32/(64*256)),
                            tables=[storage(n) for n in [3,64,65,16384,7_000_000_000,65_000_000_000]],
                            gpt3_qv_r4_params=lora_gpt3,gpt3_adapter_bf16_MiB=lora_gpt3*2/2**20,
                            llama7b_all7_rank64_params=32*64*(4*(4096+4096)+3*(4096+11008))),
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=run()
    encoded=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if args.output:
        with args.output.open('x',encoding='utf-8',newline='\n') as h:h.write(encoded)
        print(f'Saved {args.output}; analytic/FD/merge/zero/packing/budget checks passed')
    else:
        print(encoded,end='')
