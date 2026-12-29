"""Trace the three Lab44 MLA paths and replay the seven recorded hybrid stacks."""
from hashlib import sha256
from importlib import import_module
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile
import contextlib
import json
import math
import re
import subprocess
import sys

import torch

SELF=Path(__file__).resolve()
HERE=SELF.parent
ROOT=HERE.parents[1]
BASE=ROOT/'labs/44-latent-hybrid'
WIDGET=ROOT/'docs/.vitepress/theme/data/hybrid-paths.json'
LESSONS=[ROOT/'docs/zh-cn/course/09-modern-architectures'/(s+'-attention.md') for s in ['latent','hybrid']]
METER=import_module('part09a-goals-20261229-labs')
D=torch.float64


def sha(data):
    return sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def lab44():
    archive=METER.PACK
    raw=subprocess.check_output(['git','show','HEAD:'+archive],cwd=ROOT)
    replay=read(HERE/'part09-replay-20261229.json')
    assert sha(raw)==replay['sha256']
    prefix='architecture-experiments/labs/44-latent-hybrid/'
    with ZipFile(BytesIO(raw)) as z:
        cfg=read(BASE/'config.json')
        saved=z.read(prefix+'runs/2026-09-20-cpu-v1/report.json')
        assert sha(saved)==replay['rows'][2]['saved']==replay['rows'][2]['fresh']
        ref=json.loads(saved)
        assert ref['config']==cfg and len(ref['sources'])==7
        for filename,h in ref['sources'].items():
            data=z.read(prefix+filename)
            assert sha(data)==h and data==(BASE/filename).read_bytes()
        assert z.read(prefix+'config.json')==(BASE/'config.json').read_bytes()
    sys.path.insert(0,str(BASE))
    return ref,dict(path=archive,sha256=sha(raw),bytes=len(raw)),sha(saved)


def error(t,other):
    if not isinstance(other,torch.Tensor):
        other=torch.tensor(other,dtype=D)
    assert t.shape==other.shape and torch.isfinite(t).all() and torch.isfinite(other).all()
    return (t.detach()-other).abs().max().item()


class Contract(METER.Matrices):
    """A width-one contraction can be an elementwise product instead of a batch matmul."""
    def __init__(self):
        super().__init__()
        self.products=[]

    def __torch_dispatch__(self,op,types,args=(),kwargs=None):
        if op==torch.ops.aten.mul.Tensor and any(isinstance(a,torch.Tensor) and a.ndim==5 for a in args):
            self.products.append([list(a.shape) for a in args])
        return super().__torch_dispatch__(op,types,args,kwargs)


def mla(ref):
    import latent
    cfg=ref['config']
    x,w,d=latent.make_inputs(cfg['mla'],cfg['seed'])
    original=ref['mla']
    assert error(x,original['inputs'])==0 and all(error(t,original['weights'][k])==0 for k,t in w.items())
    assert sum(v.numel() for v in w.values())==original['parameter_count']==129
    target=original['computations']['expanded']
    rows=[]
    for mode in ('expanded','absorbed','output_absorbed'):
        for plan in ([7],[3,2,1,1],[1]*7):
            z=x.clone().requires_grad_()
            weights={k:v.clone().requires_grad_() for k,v in w.items()}
            start,cache,outputs,steps=0,None,[],[]
            for n in plan:
                with Contract() as trace:
                    out,cache,_=latent.forward(z[:,start:start+n],weights,d,mode,start,cache)
                outputs.append(out)
                start+=n
                assert cache.positions==tuple(range(start))
                measured=trace.summary()
                total=measured['projection']+measured['core']
                # The meter separates mm and bmm by rank. Projections can also be bmm.
                core=8*n*start*(6 if mode=='expanded' else 8)
                expansion=96*start if mode=='expanded' else 0
                outside=312*n+(96*n if mode=='expanded' else 192*n)
                compose=144 if mode=='output_absorbed' else 0
                unit=(mode!='expanded' and start==1)
                assert trace.products==([[[2,2,1,1,1],[2,1,1,3,1]]] if unit else [])
                products=12 if unit else 0
                estimate=core+expansion+outside+compose
                assert total+2*products==estimate,(mode,n,start,total,measured)
                steps.append(dict(n=n,end=start,core=core,expansion=expansion,other=outside,compose=compose,
                                  matmul=total,unitProducts=products,estimate=estimate))
            y=torch.cat(outputs,1)
            y.square().sum().backward()
            saved=target['gradients_full']
            grad=max([error(z.grad,saved['input'])]+[error(t.grad,saved['parameters'][k]) for k,t in weights.items()])
            diff=error(y,target['output'])
            size=sum(t.untyped_storage().nbytes() for t in (cache.latent,cache.rotary))
            assert size==560 and diff<1e-13 and grad<1e-13
            rows.append(dict(mode=mode,chunks=plan,steps=steps,flops=sum(s['estimate'] for s in steps),
                             matmul=sum(s['matmul'] for s in steps),
                             cache=size,outputError=diff,gradientError=grad))
    # Control: replace sqrt(content+rotary) with sqrt(latent+rotary) with everything else unchanged.
    latent_c=latent.norm(x@w['down'].T,w['gain'],d.epsilon)
    qc=(x@w['query_content'].T).view(2,7,2,2).transpose(1,2)
    qr=latent.rotate((x@w['query_rotary'].T).view(2,7,2,2).transpose(1,2),range(7))
    key=torch.einsum('btr,hkr->bhtk',latent_c,w['key_up'])
    q=torch.cat((qc,qr),-1)
    k=torch.cat((key,cache.rotary[:,None].expand(-1,2,-1,-1)),-1)
    raw=q@k.transpose(-1,-2)
    allowed=torch.ones(7,7).tril().bool()
    correct=(raw/2).masked_fill(~allowed,-torch.inf).softmax(-1)
    wrong=(raw/math.sqrt(5)).masked_fill(~allowed,-torch.inf).softmax(-1)
    assert error(correct,target['probabilities'])<1e-14
    return dict(rows=rows,wrongDenominator=error(correct,wrong))


def stacks(ref):
    import hybrid
    cfg=ref['config']['hybrid']
    cases=[]
    for group,record in ref['hybrid'].items():
        docs=record['documents']
        leak=group=='leaking_global'
        assert record['leak_global']==leak
        for pattern,case in record['patterns'].items():
            z,w=hybrid.make_inputs(cfg,len(pattern))
            jac=hybrid.input_jacobian(z,w,pattern,3,docs,leak)
            assert error(jac,case['input_gradient'])==0
            g=jac.abs().sum(-1)
            visible=[]
            # Store direct rows, then walk backwards from each final query to the inputs.
            for kind in pattern:
                visible.append([[j for j in range(t+1) if (kind=='G' or t-j<3) and
                                  (docs[j]==docs[t] or (kind=='G' and leak))] for t in range(7)])
            for t in range(7):
                paths={t}
                for layer in reversed(visible):
                    paths={j for k in paths for j in layer[k]}
                assert sorted(paths)==case['reachability'][-1][t]
                assert paths==set(torch.where(g[t]>0)[0].tolist())
            with torch.no_grad():
                y,caches=hybrid.run(z,w,pattern,3,docs,[2,5],'compact',leak)
                assert error(y,case['outputs']['full_full']['output'])<1e-14
                stats=hybrid.footprint(caches)
                assert stats==case['outputs']['compact_chunks']['cache']
            cases.append(dict(group=group,pattern=pattern,bytes=stats['storage_bytes'],
                              gradient=[[round(v,9) for v in line] for line in g.tolist()]))
    assert len(cases)==7
    x,w=hybrid.make_inputs(cfg,2)
    w[0]['output'].zero_()
    control=hybrid.input_jacobian(x,w,'GL',3,[0]*7)
    assert control[6,0].abs().sum().item()==0 and cases[1]['gradient'][6][0]>0
    assert hybrid.early_eviction_probe(cfg)==ref['early_eviction']
    a=torch.tensor(math.log(6),dtype=D,requires_grad=True)
    result,p=hybrid.sink_attention(torch.tensor([0.,math.log(2)],dtype=D),torch.tensor([[2.],[4.]],dtype=D),a)
    result.sum().backward()
    assert abs(result.item()-10/9)<1e-14 and abs(a.grad.item()+20/27)<1e-14
    return cases,dict(zeroGlobal=control[6].abs().sum(-1).tolist(),sink=[result.item(),a.grad.item()],
                     evicted=ref['early_eviction']['probes']['one_value_changed']['maximum_error'])


def examples(paths,ref):
    expected=[['[4.0, 2.0]','[0.25, 3.5]'],['[0.25, 3.5, 3.75]'],
              ['[1.697056, 1.131371]','[1.176697, 0.784465]'],
              ['(5880, 6664, 6808)','(6408, 5576, 6152)','(6888, 5320, 6328)'],
              ['LL [2, 3, 4, 5, 6]']+[k+' [0, 1, 2, 3, 4, 5, 6]' for k in ['GL','LG','LLL']],
              ['原缓存 112 112','尾部视图 48 112','紧凑副本 48 48'],
              ['[0.166667, 0.333333, 0.5]','1.666667']]
    results=[]
    for page in LESSONS:
        for src in re.findall(r'^```python\n(.*?)^```',page.read_text('utf8'),re.M|re.S):
            stream=StringIO()
            scope={}
            with contextlib.redirect_stdout(stream):
                exec(compile(src,page.name,'exec'),scope)
            lines=stream.getvalue().splitlines()
            assert lines==expected[len(results)],lines
            if 'count' in scope:
                modes=['expanded','absorbed','output_absorbed']
                for row in paths['rows']:
                    assert scope['count'](row['chunks'])[modes.index(row['mode'])]==row['flops']
            results.append(dict(page=page.stem,sha256=sha(src.encode()),stdout=lines))
    assert len(results)==7
    u=torch.tensor([[0.,1.,0.],[1.,0.,1.],[0.,0.,1.],[1.,1.,0.]])
    assert (u@torch.tensor([1.,2.,3.])).tolist()==[2.,4.,3.,3.]
    assert (torch.tensor([2.,-1.])@u[:2]).tolist()==[-1.,2.,-1.]
    cfg=ref['config']['hybrid']
    x=torch.tensor(cfg['inputs'],dtype=D)
    v=torch.tensor(cfg['value'],dtype=D)
    assert error(x[1:4]@v.T,[[.15,.15]]*3)<1e-14
    x[1,0]+=.1
    assert error(x[1]@v.T,[.17,.16])<1e-14
    share=ref['depth_sharing']
    assert share['sources'][-5:]==[18]*4+[19]
    budgets=[]
    for sources in [list(range(25)),sorted(set(share['sources']))]:
        budgets.append([32*sum(3 if cut and share['types'][i]=='L' else 7 for i in sources) for cut in (False,True)])
    assert budgets==[[5600,3040],[4480,2432]]
    return results


def main():
    assert __debug__ and sys.version_info[:3]==(3,12,10) and str(torch.__version__)=='2.8.0+cpu'
    torch.set_num_threads(1)
    ref,archive,saved=lab44()
    paths=mla(ref)
    cases,checks=stacks(ref)
    print([(t['mode'],len(t['chunks']),t['flops'],t['outputError'],t['gradientError']) for t in paths['rows']])
    print(paths['wrongDenominator'],checks)
    if '--probe' in sys.argv:
        return
    listings=examples(paths,ref)
    result=dict(driver=sha(SELF.read_bytes()),python=sys.version.split()[0],torch=str(torch.__version__),
                meter=sha(METER.SELF.read_bytes()),archive=archive,report=saved,sources=ref['sources'],
                cases=cases,checks=checks,paths=paths,listings=listings,inMemory=True,
                pages={p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in LESSONS})
    view=dict(cases=cases,zeroGlobal=checks['zeroGlobal'])
    if '--record' in sys.argv:
        for path,value in [(WIDGET,view),(SELF.with_suffix('.json'),result)]:
            with path.open('x',encoding='utf-8',newline='\n') as f:
                f.write(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    assert read(WIDGET)==view and read(SELF.with_suffix('.json'))==result


if __name__=='__main__':
    main()
