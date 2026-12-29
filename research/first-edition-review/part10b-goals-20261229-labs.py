"""Test the first LoRA update, backward path and payload boundaries on the frozen Lab53."""
from contextlib import redirect_stdout
from importlib import import_module
from io import StringIO,BytesIO
from pathlib import Path
import math
import re
import sys
import json
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import torch

replay=import_module('part10-replay-20261229')
SELF=Path(__file__).resolve()
ROOT=replay.ROOT
SHA=replay.sha
OUT=SELF.with_suffix('.json')
WIDGET=ROOT/'docs/.vitepress/theme/data/nf4-costs.json'
PAGES=[ROOT/'docs/zh-cn/course/10-finetuning'/(n+'.md') for n in ('lora-low-rank-updates','qlora-quantized-base')]
SMALL='docs/public/labs/shift-reload/shift-reload.zip'
LAB='labs/53-low-rank-adaptation/'
SIZES=[16,63,64,65,127,128,129,130,192,193,255,256,257,258,16384,16385,16449]
D=torch.float64


def updates(a,f,table):
    results=[]
    for frozen in [False,True]:
        base=a.values(f)
        if frozen:
            for key in ['W1','W2']:
                raw=a.quant.quantize(base[key],table,double=True)
                base[key]=a.quant.dequantize(raw).tolist()
        steps=[]
        for ratio in [1,.5,2]:
            scale=[ratio*s for s in a.scales(f)]
            params=a.tensors(base,('X',*a.ADAPTER))
            initial,pre=a.forward(params,scale)
            loss=torch.nn.functional.cross_entropy(initial,torch.tensor(a.labels(f)))
            loss.backward()
            assert all(params[k].grad is None for k in a.BASE)
            assert torch.all(params['X'].grad[-1]==0)
            assert all(params['A'+i].grad.abs().max()==0 for i in '12')
            first=initial.detach().clone()
            with torch.no_grad():
                for key in a.ADAPTER:
                    params[key].sub_(params[key].grad,alpha=.05)
                    params[key].grad=None
            d=[scale[i]*params['B'+str(i+1)]@params['A'+str(i+1)] for i in (0,1)]
            if ratio==1:
                deltas=[x.detach().clone() for x in d]
                reference=first
            else:
                assert torch.equal(first,reference)
                for now,saved in zip(d,deltas):
                    assert torch.equal(now,ratio**2*saved)
            out,_=a.forward(params,scale)
            loss2=torch.nn.functional.cross_entropy(out,torch.tensor(a.labels(f)))
            loss2.backward()
            grad=[params['A'+i].grad.abs().max().item() for i in '12']
            assert min(grad)>0
            steps.append(dict(ratio=ratio,delta=[v.detach().abs().max().item() for v in d],
                              first=loss.item(),after=loss2.item(),nextA=grad))
        tests=[]
        for stop in [False,True]:
            ts=a.tensors(base,('X',*a.ADAPTER))
            x=ts['X']
            z=x@ts['W1'].T+ts['b1']+2*(x@ts['A1'].T)@ts['B1'].T
            h=z.relu()
            main=h@ts['W2'].T+ts['b2']
            outputs=(main.detach() if stop else main)+1.5*(h@ts['A2'].T)@ts['B2'].T
            assert torch.equal(outputs,reference)
            torch.nn.functional.cross_entropy(outputs,torch.tensor(a.labels(f))).backward()
            tests.append([ts[k].grad.abs().max().item() for k in ['X','B1','B2']])
        assert min(tests[0])>0 and tests[1][:2]==[0.,0.] and tests[1][2]==tests[0][2]
        results.append(dict(nf4=frozen,steps=steps,path=tests))
    return results


def count_record(a,tab,n):
    # The byte budget assumes packed codes, FP32 metadata, no shape/header/shared table.
    x=torch.linspace(-2,3,n,dtype=D)
    plain=a.quant.quantize(x,tab)
    dq=a.quant.quantize(x,tab,double=True)
    assert plain['packed']==dq['packed']
    scale=dq['scale_state']
    assert len(plain['scales'])==len(scale['codes'])
    def size(t,bits):
        return len(bytes(t)) if bits==8 else torch.tensor(t,dtype=torch.float32).numel()*4
    packed=size(plain['packed'],8)
    groups=size(scale['codes'],8)
    level2=size(scale['scales'],32)
    offset=size([scale['offset']],32)
    assert a.quant.dequantize(dq).shape==(n,)
    if n%2:
        assert dq['packed'][-1]%16==7
    assert packed==(n+1)//2 and groups==(n+63)//64 and level2==4*((groups+255)//256)
    return [packed,groups,level2//4,packed+size(plain['scales'],32),packed+groups+level2+offset]


def costs(a,tab):
    cache={}
    examples=[]
    for n in SIZES:
        results=[]
        for lengths in [[n],[(n+1)//2,n//2]]:
            for t in lengths:
                if t not in cache:
                    cache[t]=count_record(a,tab,t)
            results.append([sum(row) for row in zip(*(cache[t] for t in lengths))])
        examples.append(dict(n=n,single=results[0],split=results[1]))
    return examples


def cancel(a,table):
    x=torch.tensor([1,.75,.75,.75,2,1.36,1.36,1.36,4,0,0,0,8,0,0,0],dtype=D)
    one,two=[a.quant.quantize(x,table,4,flag,4) for flag in [False,True]]
    assert one['packed']==two['packed'] and two['scale_state']['codes']==[25,41,176,255]
    y,z=map(a.quant.dequantize,[one,two])
    stats=a.quant.error_decomposition(x,y,z)
    assert stats['total_mse']<stats['nf4_mse'] and abs(stats['identity_residual'])<1e-15
    return stats


def lessons(a,r,stats):
    out=[]
    mask=[]
    for i,p in enumerate(PAGES):
        scope={}
        blocks=re.findall(r'^(?:```|~~~)python\n(.*?)^(?:```|~~~)',p.read_text('utf8'),re.S|re.M)
        for j,src in enumerate(blocks):
            if (i,j)==(0,1):
                for replace,rebuild in [(False,False),(True,False),(True,True)]:
                    model=torch.nn.Module()
                    model.A=torch.nn.Parameter(scope['A1'].detach().clone())
                    model.B=torch.nn.Parameter(scope['B1'].detach().clone())
                    optimizer=torch.optim.SGD(model.parameters(),lr=.01)
                    if replace:
                        model.A=torch.nn.Parameter(model.A.detach().clone())
                        model.B=torch.nn.Parameter(torch.zeros_like(model.B))
                    if rebuild:
                        optimizer=torch.optim.SGD(model.parameters(),lr=.01)
                    scope.update(model=model,optimizer=optimizer)
                    with redirect_stdout(StringIO()):
                        exec(compile(src,p.name,'exec'),scope)
                    mask.append(scope['missing'])
                assert mask==[[],['A','B'],[]]
            s=StringIO()
            with redirect_stdout(s):
                exec(compile(src,p.name,'exec'),scope)
            lines=s.getvalue().splitlines()
            if (i,j)==(0,0):
                assert scope['logits'][0].tolist()==[.5,-.125,.09375]
                assert abs(scope['loss'].item()-r['gradient_cases']['zero_B']['loss'])<1e-14
                assert lines[-1].endswith('1.098485805')
            elif (i,j)==(0,2):
                assert lines==[str(bool(k))+' '+str([round(x,6) for x in row]) for k,row in enumerate(stats[0]['path'])]
            elif (i,j)==(0,3):
                assert len(scope['targets'])==len(set(scope['targets']))==7
            elif (i,j)==(1,0):
                assert scope['codes']==[0,4,7,15] and scope['packed']==[4,127]
            elif (i,j)==(1,1):
                assert scope['codes']==[25,41,176,255] and float(scope['restored'][0])==1.0240234375
            out.append(dict(lesson=1004+i,block=j,source=SHA(src.encode()),stdout=lines))
    assert len(out)==6
    return out,mask


def reload_rows():
    import subprocess
    b=replay.git('show','HEAD:'+SMALL)
    assert SHA(b)=='8a829d92b42af270123fb0264c43a8c0f21c32a679c735bf2f525911424499e6'
    runs=[]
    with TemporaryDirectory(prefix='lora10-') as tmp:
        top=Path(tmp).resolve()
        with ZipFile(BytesIO(b)) as z:
            assert all((top/n).resolve().is_relative_to(top) for n in z.namelist())
            z.extractall(top)
        for s in range(3):
            cmd=[sys.executable,'-B','-X','utf8','shift-reload/'+LAB+'verify_boundaries.py','--scale',str(s)]
            data=json.loads(subprocess.check_output(cmd+(['--labs'] if s==1 else []),cwd=top))
            row=data['adapter']
            assert row['separate']==row['restored']==8-2*s and row['duplicated']==8-4*s
            if s==1:
                assert data['fixtures']['duplicate_refused']
            runs.append(row)
    assert not top.exists()
    return runs,dict(path=SMALL,bytes=len(b),sha256=SHA(b))


def main():
    assert sys.version_info[:3]==(3,12,10) and torch.__version__=='2.8.0+cpu'
    torch.set_num_threads(1)
    old,files=replay.frozen()
    report=files[LAB+'outputs/cpu-formal/report.json']
    assert SHA(report)==old['reports']['53']['reference_sha256']
    r=json.loads(report)
    for k in r['sources']:
        assert (ROOT/LAB/k).read_bytes()==files[LAB+k] and SHA(files[LAB+k])==r['sources'][k]
    sys.path.insert(0,str(ROOT/LAB))
    import adaptation as a
    f=a.fixture()
    assert f==r['fixture']
    tab=f['nf4']['codes']
    stats=updates(a,f,tab)
    rows=costs(a,tab)
    cancel_case=cancel(a,tab)
    print(stats[0],cancel_case)
    listings,ids=lessons(a,r,stats)
    reloaded,small=reload_rows()
    # Count each of the 28 projection matrices separately.
    lens=[256*256]*16+[256*768]*12
    total=sum((n+1)//2+(n+63)//64+4*((n+16383)//16384)+4 for n in lens)
    adapters=8*(16*(256+256)+12*(256+768))
    floating=2*1024*256+9*256
    assert total==r['memory']['quantized_base_bytes'] and adapters==163840
    assert total+floating*2+adapters*12==r['memory']['static_core_bytes']==4777392
    cases=dict(records=rows,report=SHA(report))
    archive=dict(path=replay.BUNDLE,bytes=len(replay.git('show','HEAD:'+replay.BUNDLE)),sha256=replay.LOCK)
    result=dict(driver=SHA(SELF.read_bytes()),python=sys.version.split()[0],torch=str(torch.__version__),
                pages={p.relative_to(ROOT).as_posix():SHA(p.read_bytes()) for p in PAGES},
                archive=archive,extra=small,updates=stats,cancellation=cancel_case,cases=cases,listings=listings,
                missing=ids,reload=reloaded,released=True)
    if '--record' in sys.argv:
        for p,value in [(WIDGET,cases),(OUT,result)]:
            with p.open('x',encoding='utf8',newline='\n') as f:
                f.write(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    assert result==json.loads(OUT.read_bytes()) and cases==json.loads(WIDGET.read_bytes())


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    main()
