"""Check grouped gradients, all 64 chunkings and four second-block paths on Lab43."""
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import contextlib
import importlib.util
import io
import json
import math
import re
import subprocess
import sys

import torch

SELF=Path(__file__).resolve()
HERE=SELF.parent
ROOT=HERE.parents[1]
PACK='docs/public/labs/architecture-experiments/architecture-experiments.zip'
FOLDER=ROOT/'docs/zh-cn/course/09-modern-architectures'
PAGES=[FOLDER/name for name in ('shared-key-values.md','rotary-and-long-context.md')]
WIDGET=ROOT/'docs/.vitepress/theme/data/second-block.json'
D=torch.float64


def sha(data):
    return sha256(data).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def diff(a,b):
    assert a.shape==b.shape and torch.isfinite(a).all() and torch.isfinite(b).all()
    return (a-b).abs().max().item()


def backward(m,x,weights,shape,pieces=None,detach=False):
    tokens=x.detach().clone().requires_grad_()
    w={k:v.detach().clone().requires_grad_() for k,v in weights.items()}
    if not pieces:
        y,cache,_=m.forward(tokens,w,shape)
    else:
        start,cache,chunks=0,None,[]
        for n in pieces:
            out,cache,probs=m.forward(tokens[:,start:start+n],w,shape,start,cache)
            chunks.append(out)
            end=start+n
            assert cache.positions==tuple(range(end))
            visible=torch.arange(end)[None,:]<=torch.arange(start,end)[:,None]
            assert (probs>0).eq(visible).all()
            if detach:
                cache=replace(cache,key=cache.key.detach(),value=cache.value.detach())
            start=end
        assert start==7
        y=torch.cat(chunks,dim=1)
    y.square().sum().backward()
    return dict(output=y.detach(),key=cache.key.detach(),value=cache.value.detach(),input=tokens.grad,
                **{k:v.grad for k,v in w.items()})


def routes(m,x,w,c,ref):
    results=[]
    for scale in (1,2):
        shape=replace(c,rope_scale=float(scale))
        full=backward(m,x,w,shape)
        if scale==1:
            assert diff(full['output'],torch.tensor(ref['output'],dtype=D))==0
            assert diff(full['input'],torch.tensor(ref['input_gradient'],dtype=D))==0
        maximum={k:0. for k in full}
        partitions=set()
        for bits in range(64):
            ends=[0]+[i+1 for i in range(6) if bits&(1<<i)]+[7]
            pieces=tuple(b-a for a,b in zip(ends,ends[1:]))
            partitions.add(pieces)
            got=backward(m,x,w,shape,pieces)
            maximum={k:max(maximum[k],diff(full[k],got[k])) for k in full}
        assert len(partitions)==64 and max(maximum.values())<5e-13
        cut=backward(m,x,w,shape,[3,2,1,1],True)
        delta={k:diff(v,cut[k]) for k,v in full.items()}
        assert max(delta[k] for k in ('output','key','value','q','o'))<5e-13
        assert min(delta[k] for k in ('input','k','v'))>1e-4
        results.append(dict(scale=scale,count=len(partitions),maxErrors=maximum,detached=delta))
    return results


def grouped(m,x,w,c):
    shared=backward(m,x,w,c)
    other,shape=m.expanded_mha(w,c)
    copies=backward(m,x,other,shape)
    checks={k:diff(shared[k],copies[k]) for k in ('input','q','o','output')}
    assert max(checks.values())<5e-13
    gradients={}
    for key,d in [('k',4),('v',3)]:
        pair=copies[key].reshape(2,2,d,6)
        together=shared[key].reshape(2,d,6)
        error=diff(together,pair.sum(1))
        avg=diff(together,pair.mean(1))
        assert error<5e-13 and avg>1e-3
        gradients[key]=dict(first=[float(v) for v in pair[0,:,0,0]],total=together[0,0,0].item(),
                            sumError=error,meanError=avg)
    # A pure permutation of query heads is compatible only if the output columns follow it.
    order=[0,2,1,3]
    q,k,v=m.project(x,w,c)
    positions=tuple(range(7))
    q,k=m.rope(q,positions),m.rope(k,positions)
    mapping=torch.tensor([0,1,0,1])
    def alternate(query,output):
        heads,_=m.attention_core(query,k,v,positions,positions,mapping)
        return heads.transpose(1,2).reshape(2,7,12)@output.T
    bad=diff(shared['output'],alternate(q,w['o']))
    wo=w['o'].reshape(6,4,3)[:,order].reshape(6,12)
    good=diff(shared['output'],alternate(q[:,order],wo))
    assert good<5e-13 and bad>1e-3
    return dict(copied=checks,gradients=gradients,unmatched=bad,permuted=good)


def second(m,x,w,c):
    records=[]
    # Batch 0 only. Wrong-mask and wrong-phase interventions are separate.
    for mode in ('standard','reset','mask','pi'):
        s=replace(c,rope_scale=2. if mode=='pi' else 1.)
        _,cache,_=m.forward(x[:,:3],w,s)
        y,history,p=m.forward(x[:,3:5],w,s,3,cache,'reset_phase' if mode=='reset' else None)
        query=(0,1) if mode=='mask' else (3,4)
        phase=(0,1) if mode=='reset' else (3,4)
        q=m.project(x[:,3:5],w,s)[0]
        rotated=m.rope(q,phase,s.rope_base,s.rope_scale)
        heads,actual=m.attention_core(rotated,history.key,history.value,query,tuple(range(5)),m.head_map(s))
        out=heads.transpose(1,2).reshape(2,2,12)@w['o'].T
        if mode!='mask':
            assert diff(out,y)==diff(actual,p)==0
        else:
            assert diff(out,y)>0.01
        reference=m.forward(x,w,s)[0][:,3:5]
        difference=diff(out,reference)
        assert (difference<1e-12)==(mode in ('standard','pi'))
        # Verify each probability by a scalar dot product and only normalize over visible keys.
        for h in range(4):
            for local,limit in enumerate(query):
                scores=[math.fsum((rotated[0,h,local]*history.key[0,h//2,j]).tolist())/2 for j in range(limit+1)]
                normalizer=math.fsum(math.exp(a) for a in scores)
                expected=[math.exp(a)/normalizer for a in scores]+[0.]*(4-limit)
                row=actual[0,h,local]
                assert diff(row,torch.tensor(expected,dtype=D))<1e-14
                records.append(dict(mode=mode,head=h,position=local+3,kv=h//2,
                                    coordinate=phase[local]/s.rope_scale,last=limit,
                                    probabilities=[round(t,9) for t in row.tolist()]))
    assert len(records)==32
    return records


def examples(m,x,w,c):
    results=[]
    for page in PAGES:
        blocks=re.findall(r'^```python\n(.*?)^```',page.read_text('utf8'),re.M|re.S)
        for index,src in enumerate(blocks):
            # Each reviewed, authored listing has a clean scope and the CPU default dtype.
            scope={}
            stream=io.StringIO()
            with contextlib.redirect_stdout(stream):
                exec(compile(src,page.name,'exec'),scope)
            if page==PAGES[0]:
                if index==0:
                    assert stream.getvalue().splitlines()==['1 [0, 0, 0, 0]','2 [0, 0, 1, 1]','4 [0, 1, 2, 3]']
                elif index==1:
                    assert torch.equal(x,scope['x'])
                    assert all(torch.equal(value,scope['w'+key]) for key,value in w.items())
                    q,k,v=m.project(x,w,c)
                    full=tuple(range(7))
                    heads,p=m.attention_core(q,k,v,full,full,m.head_map(c))
                    assert diff(scope['probs'],p)==0
                    assert diff(scope['output'],heads.transpose(1,2).reshape(2,7,12)@w['o'].T)==0
                elif index==2:
                    assert scope['after']==[.5,.5] and math.isclose(scope['before'][0],1/(1+math.exp(-2)))
            else:
                if index==0:
                    assert math.isclose(scope['left'],scope['right'],abs_tol=1e-14)
                elif index==1:
                    assert diff(scope['y'],m.rope(scope['x'],(0,3)))==0
                elif index==2:
                    assert scope['allowed'].sum(1).tolist()==[4,5]
                elif index==3:
                    assert len(scope['plans'])==64 and stream.getvalue().strip()=='(3, 2, 1, 1)'
            results.append(dict(page=page.stem,index=index,sha256=sha(src.encode()),stdout=stream.getvalue().splitlines()))
    assert len(results)==7
    return results


def main():
    assert __debug__ and sys.version_info[:3]==(3,12,10) and torch.__version__=='2.8.0+cpu'
    torch.set_num_threads(1)
    replay=read(HERE/'part09-replay-20261229.json')
    archive=subprocess.check_output(['git','show','HEAD:'+PACK],cwd=ROOT)
    assert sha(archive)==replay['sha256']
    root='architecture-experiments/labs/43-attention-positions/'
    with ZipFile(BytesIO(archive)) as z:
        code=z.read(root+'attention_positions.py')
        saved=z.read(root+'runs/2026-09-20-cpu-v1/report.json')
        assert sha(saved)==replay['rows'][1]['fresh']==replay['rows'][1]['saved']
        ref=json.loads(saved)
        assert code==(ROOT/'labs/43-attention-positions/attention_positions.py').read_bytes()
    with TemporaryDirectory(prefix='positions-43-') as name:
        src=Path(name)/'attention_positions.py'
        src.write_bytes(code)
        spec=importlib.util.spec_from_file_location('attention_lab43',src)
        m=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=m
        spec.loader.exec_module(m)
        x,w,c=m.make_inputs(ref['config'])
        assert x.tolist()==ref['inputs'] and all(v.tolist()==ref['weights'][k] for k,v in w.items())
        group=grouped(m,x,w,c)
        runs=routes(m,x,w,c,ref)
        records=second(m,x,w,c)
    assert not src.parent.exists()
    print(group,runs,records[0],records[2],records[8],records[16],records[24],flush=True)
    if '--probe' in sys.argv:
        return
    snippets=examples(m,x,w,c)
    data=dict(python=sys.version.split()[0],torch=str(torch.__version__),driver=sha(SELF.read_bytes()),
              archive=dict(path=PACK,sha256=sha(archive),bytes=len(archive)),source=sha(code),report=sha(saved),
              cases=records,group=group,runs=runs,listings=snippets,released=True,
              pages={p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in PAGES})
    if '--record' in sys.argv:
        for path,content in [(WIDGET,records),(SELF.with_suffix('.json'),data)]:
            with path.open('x',encoding='utf8',newline='\n') as f:
                f.write(json.dumps(content,ensure_ascii=False,indent=2)+'\n')
    assert read(WIDGET)==records and read(SELF.with_suffix('.json'))==data


if __name__=='__main__':
    main()
