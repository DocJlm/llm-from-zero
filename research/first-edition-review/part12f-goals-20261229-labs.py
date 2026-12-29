"""Check the closure counterexample, reader snippets, events and storage unions."""
from contextlib import chdir,redirect_stdout
from fractions import Fraction as F
from io import StringIO
from pathlib import Path
from importlib import util
import ast
import re
import sys
import torch
from part11_proof import ROOT,digest,save,sha
from part12_bundle import lab,record,unpack

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/12-training-systems/activation-recompute.md'
FIGURE='docs/public/images/training-systems/recompute-segments.svg'


def invoke(src,**env):
    out=StringIO()
    with redirect_stdout(out):
        exec(compile(src,PAGE,'exec'),env)
    return env,out.getvalue().splitlines()


def replay(src):
    cases={}
    reference=[]
    for coef in (2,3,-2):
        x=torch.tensor(1.5,dtype=torch.float64,requires_grad=True)
        (coef*x).square().backward()
        reference.append(float(x.grad))
    assert reference==[12.,27.,12.]
    for early in (False,True):
        text=src.replace('try_again(c, True)',f'try_again(c, {early})')
        _,lines=invoke(text)
        assert len(lines)==3
        for j,line in enumerate(lines):
            arg,value=line.split(' ',1)
            coef=int(arg)
            y,grad,events=ast.literal_eval(value)
            u=coef*1.5
            expected=[('乘完',3.),('平方后',9.),('乘完',u)]
            if not early:expected.append(('平方后',u*u))
            assert events==expected and y==9 and grad==4*u
            assert [2,3,-2][j]==coef
            cases[f'{coef}/{int(early)}']=dict(gradient=grad,output=y,events=events,independent=reference[j])
    return cases


def initial_forward(src,folder,report):
    spec=util.spec_from_file_location('example68',folder/'mechanism.py')
    mod=util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    model,opt=mod.make_model(mod.load_decoder(),report['config'])
    def load(name):
        return torch.load(folder/f'results/reference-v1/{name}.pt',weights_only=True,map_location='cpu')
    mod.restore_initial(model,opt,load('initial')['state'])
    ids=torch.tensor(report['arms']['checkpoint']['inputs'],dtype=torch.long)
    scope,_=invoke(src,model=model,ids=ids)
    logits=scope['logits']
    assert tuple(logits.shape)==(2,4,7) and logits.dtype==torch.float64
    assert tuple(scope['boundary_input'].shape)==tuple(scope['block_output'].shape)==(2,4,8)
    for n in ('ordinary','checkpoint'):
        assert torch.equal(logits,load(n)['forward']['logits'])
    assert all(p.grad is None for p in model.parameters())
    return dict(shape=list(logits.shape),dtype=str(logits.dtype),forwards=1,optimizerSteps=0)


def unions(report):
    summaries={}
    for name,arm in report['arms'].items():
        assert arm['parameter_numel']==1936 and arm['parameter_objects']==29 and arm['valid_targets']==8
        log=arm['region_events']
        history=[(r['event'],r.get('block')) for r in log]
        order=[('region_enter',None),('block_enter',0),('block_return',0),
               ('block_enter',1),('block_return',1),('region_return',None)]
        assert history==(order if name=='ordinary' else order+order[:4])
        assert all(r['phase']==('original_forward' if i<6 else 'backward') for i,r in enumerate(log))
        sample=arm['observation']['at_F']
        slots=sample['reachable_slots']
        def key(r):return (r['device'],r['storage_data_ptr'],r['storage_nbytes'])
        named={r['name']:key(r) for r in sample['named_objects']}
        groups={key(g):g for g in sample['storage_groups'] if g['storage_nbytes']}
        packed={key(s) for s in slots if s['storage_nbytes']}
        assert set(groups)==packed
        for k,g in groups.items():
            assert sorted(g['slots'])==sorted(r['slot'] for r in slots if key(r)==k)
            assert sorted(g['also_named_by'])==sorted(n for n,v in named.items() if v==k)
        block={v for n,v in named.items() if n.startswith('parameter.blocks.')}
        named=set(named.values())
        def total(keys):return sum(k[2] for k in keys)
        result=[total(named),total(packed),total(block&packed),total((named-block)&packed),
                total(packed-named),total(named-packed),total(named|packed)]
        summaries[name]=result
        assert total(packed)==sample['reachable_storage_bytes']
        assert sum(r['logical_bytes'] for r in slots)==sample['reachable_logical_bytes']
        if name=='ordinary':
            assert result==[17224,33096,12800,1728,18568,2696,35792]
            assert key(slots[12])==key(slots[14]) and key(slots[12])[-1]==512
            assert [slots[i]['shape'] for i in [12,14]]==[[2,2,4,4],[4,4,4]]
            assert key(slots[8])[2]==1536 and 'parameter.blocks.0.attention.qkv.weight' in groups[key(slots[8])]['also_named_by']
        else:
            assert result==[17224,2856,0,1728,1128,15496,18352]
            assert slots[2]['slot']==2 and slots[2]['storage_nbytes']==0
    return summaries


def exercises():
    for x0,w0,target,expected in [(1.5,2.,5.,[8,36,48]),(2.,1.,1.,[4.5,24,12])]:
        x,w=[torch.tensor(v,requires_grad=True,dtype=torch.float64) for v in (x0,w0)]
        loss=.5*((x*w)**2-target)**2
        loss.backward()
        assert [float(loss.detach()),float(w.grad),float(x.grad)]==expected
    assert [k+16//k for k in (1,2,4,8,16)]==[17,10,8,10,17]
    assert [2*(k+64//k) for k in (4,8,16)]==[40,32,40]
    assert F(384-288,384)==F(1,4)
    assert min((4*k+F(36,k),k) for k in range(1,37))==(24,3)
    assert F(400,300)==F(4,3) and F(360,300)==F(6,5)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    assert sys.version_info[:2]==(3,12) and torch.__version__=='2.8.0+cpu'
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    info,reference=record(68)
    code=re.findall(r'^```python\n(.*?)^```$',(ROOT/PAGE).read_text('utf8'),re.M|re.S)
    assert len(code)==4
    exercises()
    groups=unions(reference)
    with unpack(68) as (top,_,_),chdir(top):
        env,short=invoke(code[2])
        assert env['report']==reference and short[0].startswith('complete True ')
        assert short[-8:]==[r['name']+' True' for r in reference['checks']]
        _,combined=invoke(code[3])
        _,swapped=invoke(code[3].replace('size(packed - named)','size(named - packed)'))
        for j,(name,row) in enumerate(groups.items()):
            a,b,c,d,e,f,g=row
            for observed,x in [(combined,e),(swapped,f)]:
                assert observed[j]==' '.join(map(str,[name,a,b,c+d,x,g]))
        forward=initial_forward(code[0],top/lab(68),reference)
        cases=replay(code[1])
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},figure=digest(ROOT/FIGURE),
                   code=[sha(s.encode()) for s in code],cases=cases,groups=groups,forward=forward))
