"""Check the rounding table and the scaler example on CPU. No CUDA timing or model training."""
from fractions import Fraction as F
from pathlib import Path
from io import BytesIO
import ast
import re
import sys
import torch
from part11_proof import ROOT,digest,git,sha,save
from part12_bundle import PIN,record

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/12-training-systems/training-precision.md'
LAB32='labs/32-training-upgrade/training_upgrade.py'


def table():
    result={}
    for name,dtype in [('FP16',torch.float16),('BF16',torch.bfloat16)]:
        for sign in (-1,1):
            start=torch.tensor(1,dtype=dtype)
            other=torch.tensor(1+sign,dtype=dtype)
            gap=int(abs(float(torch.nextafter(start,other))-1)*8192)
            assert gap==({'FP16':4,'BF16':32}[name])*(2 if sign>0 else 1)
            for units in (1,4):
                rows=[]
                direct=start
                master=start.float()
                delta=sign*units/8192
                for step in range(9):
                    if step:
                        direct=direct+delta
                        master=master+delta
                    copy=master.to(dtype)
                    assert direct.dtype==copy.dtype==dtype and master.dtype==torch.float32
                    values=[(float(t)-1)*8192 for t in (direct,master,copy)]
                    assert values==list(map(int,values))
                    d,u,w=map(int,values)
                    assert u==sign*step*units and w==round(F(u,gap))*gap
                    assert d==round(F((rows[-1][0]+sign*units if step else 0),gap))*gap
                    rows.append([d,u,w,abs(w-u)*2==gap])
                result[f'{name}/{sign}/{units}']=[gap,rows]
    return result


def setup():
    p=torch.nn.Parameter(torch.tensor(1.0))
    opt=torch.optim.SGD([p],lr=.125,momentum=.5,foreach=False,fused=False)
    lr=torch.optim.lr_scheduler.StepLR(opt,step_size=1,gamma=.5)
    scaler=torch.amp.GradScaler('cpu',init_scale=8.,growth_interval=2)
    calls=[]
    opt.register_step_post_hook(lambda *args:calls.append(True))
    return p,opt,lr,scaler,calls


def play(parts,begin,end,applied):
    p,opt,lr,scaler,calls=parts
    result=[]
    for k in range(begin,end):
        assert p.grad is None
        before=p.detach().clone()
        value=scaler.get_scale()
        for total in (6.,3.):
            scaler.scale(p*total/3).backward()
        assert float(p.grad)==3*value
        if k==1:p.grad.fill_(float('inf')) # Deliberate injection, not a natural overflow.
        scaler.unscale_(opt)
        if k!=1:
            assert float(p.grad)==3.
            norm=torch.nn.utils.clip_grad_norm_([p],1.,error_if_nonfinite=True)
            assert float(norm)==3 and .99999<float(p.grad)<1.00001
        n=len(calls)
        assert scaler.step(opt) is None
        scaler.update()
        changed=len(calls)-n
        assert changed==int(k!=1)
        if changed:
            lr.step()
            applied+=1
        else:assert torch.equal(before,p)
        opt.zero_grad(set_to_none=True)
        state=scaler.state_dict()
        assert len(state)==5 and lr.last_epoch==applied and p.grad is None
        result.append([k+1,applied,scaler.get_scale(),state['_growth_tracker'],
                       opt.param_groups[0]['lr'],float(p.detach()),float(opt.state[p]['momentum_buffer'])])
    return result


def exercise():
    parts=setup()
    p,opt,lr,scaler,_=parts
    rows=play(parts,0,3,0)
    stream=BytesIO()
    torch.save(dict(p=p.detach(),opt=opt.state_dict(),lr=lr.state_dict(),scale=scaler.state_dict(),
                    attempts=3,applied=2,targets=9,cursor=3,rng=torch.get_rng_state()),stream)
    final=play(parts,3,4,2)
    rows+=final
    assert [r[:4] for r in rows]==[[1,1,8,1],[2,1,4,0],[3,2,4,1],[4,3,8,0]]
    assert rows[0][4:]==rows[1][4:]
    stream.seek(0)
    snap=torch.load(stream,weights_only=True,map_location='cpu')
    restored=setup()
    q,other,schedule,scale,_=restored
    with torch.no_grad():q.copy_(snap['p'])
    schedule.load_state_dict(snap['lr'])
    other.load_state_dict(snap['opt'])
    scale.load_state_dict(snap['scale'])
    assert snap['cursor']==snap['attempts']==snap['targets']//3
    assert schedule.get_last_lr()==[other.param_groups[0]['lr']]==[rows[2][4]]
    torch.set_rng_state(snap['rng'])
    assert play(restored,snap['cursor'],4,snap['applied'])==final
    assert torch.equal(p,q) and opt.state_dict()==other.state_dict()
    assert schedule.state_dict()==lr.state_dict() and scaler.state_dict()==scale.state_dict()
    assert torch.equal(torch.get_rng_state(),snap['rng'])
    return dict(rows=rows,restored=final[0],totalAttempts=5,totalCalls=4,synthetic=True)


def examples():
    src=(ROOT/PAGE).read_text('utf8')
    snippets=re.findall(r'^```python\n(.*?)^```$',src,re.M|re.S)
    assert len(snippets)==2
    for code in snippets:ast.parse(code)
    source=git(PIN,LAB32)
    assert source==(ROOT/LAB32).read_bytes()
    module=ast.parse(source)
    assert any(isinstance(node,ast.FunctionDef) and node.name=='loss_sum' for node in module.body)
    for fragment in [b'q.float() @ k.float()',b'device_type=x.device.type, enabled=False',
                     b'logits.float().flatten',b"precision not in ('fp32', 'bf16')",b'scaled.backward()']:
        assert fragment in source
    assert torch.finfo(torch.float16).max==65504
    def half(x):return float(torch.tensor(x,dtype=torch.float16))
    assert half(2**-26)==half(2**-25)==0 and half(8*2**-26)/8==2**-26
    assert half(1+2**-11)-1==0 and 1+half(-1+2**-11)==2**-11
    assert F(8*6+4*3,3*8)==F(5,2) and F(8*6+8*3,3*8)==3
    g=torch.tensor([3.,4.])
    clip=lambda v:v/v.norm().clamp(min=1.)
    assert torch.equal(clip(8*g/8),torch.tensor([.6,.8]))
    assert torch.equal(clip(8*g)/8,torch.tensor([.075,.1]))
    return [sha(s.encode()) for s in snippets]


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    assert sys.version_info[:2]==(3,12) and torch.__version__=='2.8.0+cpu'
    torch.set_num_threads(1)
    torch.manual_seed(1205)
    info,reference=record(68)
    assert reference['config']['dtype']=='float64' and reference['config']['device']=='cpu'
    code=examples()
    cases=table()
    result=exercise()
    print(result,flush=True)
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},lab32=digest(ROOT/LAB32),
                   torch=str(torch.__version__),cases=cases,parsedCuda=code,scaler=result))
