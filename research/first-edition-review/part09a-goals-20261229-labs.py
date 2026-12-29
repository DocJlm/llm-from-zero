"""Record actual mm and bmm operand shapes for Lab41; audit the two lessons and saved CSV."""
from collections import Counter
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import csv
import importlib.util
import json
import math
import re
import subprocess
import sys

import torch
from torch.utils._python_dispatch import TorchDispatchMode

SELF=Path(__file__).resolve()
HERE=SELF.parent
ROOT=HERE.parents[1]
PACK='docs/public/labs/architecture-experiments/architecture-experiments.zip'
FOLDER=ROOT/'docs/zh-cn/course/09-modern-architectures'
LESSONS=[FOLDER/name for name in ['architecture-budgets.md','scaling-laws.md']]
SEED=20260920


def sha(data):
    return sha256(data).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


class Matrices(TorchDispatchMode):
    def __init__(self):
        super().__init__()
        self.rows=Counter()

    def __torch_dispatch__(self,op,types,args=(),kwargs=None):
        if op in (torch.ops.aten.mm.default,torch.ops.aten.bmm.default):
            left,right=args[:2]
            assert left.shape[:-2]==right.shape[:-2] and left.shape[-1]==right.shape[-2]
            self.rows[tuple(left.shape)+(right.shape[-1],)]+=1
        elif op in (torch.ops.aten.addmm.default,torch.ops.aten.baddbmm.default):
            raise AssertionError('unaccounted fused multiplication')
        return op(*args,**(kwargs or {}))

    def summary(self):
        def count(dims):
            return sum(2*math.prod(t)*n for t,n in self.rows.items() if len(t)==dims)
        return dict(projection=count(3),core=count(4),
                    shapes=[[*key,n] for key,n in sorted(self.rows.items())])


def run_case(module,variant,reference):
    c=module.Architecture(**reference['config'])
    model=module.TinyModel(c).double().eval()
    tied=model.embedding.weight is model.head.weight
    assert tied==reference['embedding_head_same_object']==c.tied
    unique=sum(p.numel() for p in model.parameters())
    assert unique==reference['budget']['unique_total']==reference['actual_unique_count']
    listed={name:dict(shape=list(p.shape),numel=p.numel()) for name,p in model.named_parameters()}
    assert listed==reference['parameter_listing']
    rows=[]
    for length in [4,8]:
        model.zero_grad(set_to_none=True)
        ids=torch.arange(2*length).reshape(2,length)%c.vocab
        with Matrices() as forward:
            logits=model(ids)
        assert list(logits.shape)==[2,length,11] and torch.isfinite(logits).all()
        with Matrices() as backward:
            logits.sum().backward()
        assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters())
        f,b=forward.summary(),backward.summary()
        assert all(b[k]==2*f[k] for k in ('projection','core'))
        assert sum(s[-1] for s in f['shapes'] if len(s)==4)==13+2*int(c.gated)
        assert sum(s[-1] for s in f['shapes'] if len(s)==5)==4
        assert sum(s[-1] for s in b['shapes'] if len(s)==4)==26+4*int(c.gated)
        assert sum(s[-1] for s in b['shapes'] if len(s)==5)==8
        assert [2*length,6,11,1] in f['shapes']
        budget=module.compute(c,2,length,100)
        assert f['core']==budget['forward_dense_attention_core_flops']
        assert f['projection']==budget['forward_projection_matmul_flops']
        storage=module.storage(c,2,length)
        if length==8:
            assert reference['compute']==budget and reference['storage']==storage
        kv=storage['kv_bytes']
        assert kv==2*2*length*c.kv_heads*(4+3)*2
        rows.append(dict(length=length,cache=kv,forward=f,backward=b))
    return dict(model=variant,parameters=unique,matrix=reference['budget']['matrix_weights_used_per_token'],
                tied=tied,weights=storage['weight_bytes'],adam=storage['fp32_adam_four_arrays_bytes'],rows=rows)


def snippets(temp):
    outputs=[['126 144 282 684'],['19392 7168 26560 7968000'],['448 1368','24.0 MiB'],
             ['N=25M, D=400M, function=2.200000','N=50M, D=200M, function=2.131371','N=100M, D=100M, function=2.200000'],
             ['340 49.545','341 50.119','函数值之差 0.0000007955'],None,['500 305.078125 320.921']]
    results=[]
    for file in LESSONS:
        source=file.read_text('utf8')
        for snippet in re.findall(r'^```python\n(.*?)^```',source,re.M|re.S):
            run=subprocess.run([sys.executable,'-B','-X','utf8','-c',snippet],capture_output=True,
                               cwd=temp,encoding='utf8',check=True)
            lines=run.stdout.splitlines()
            assert not run.stderr
            expected=outputs[len(results)]
            if expected is None:
                x,y,a,b=map(float,lines[0].split())
                assert x==50 and y==200 and math.isclose(a,b) and math.isclose(a,2/math.sqrt(50))
            else:
                assert lines==expected,lines
            results.append(dict(lesson=file.stem,sha256=sha(snippet.encode()),stdout=lines))
    assert len(results)==7
    return results


def surface(blob,report):
    grid=list(csv.DictReader(StringIO(blob.decode('utf8'))))
    assert len(grid)==601
    rows=[{k:float(v) for k,v in r.items()} for r in grid]
    assert rows==report['surface']['grid']
    for i,r in enumerate(rows):
        x,y=r['N']/1e6,r['D']/1e6
        assert math.isclose(x,10**(i/200),rel_tol=1e-13)
        assert math.isclose(x*y,10000,rel_tol=1e-13)
        assert math.isclose(r['six_N_D'],6e16,rel_tol=1e-13)
        assert math.isclose(r['loss'],1+4/math.sqrt(x)+.08*math.sqrt(x),rel_tol=1e-13)
    best=min(range(len(rows)),key=lambda j:rows[j]['loss'])
    assert best==340 and rows[best]==report['surface']['grid_minimum']
    assert rows[best-1]['N']<50e6<rows[best]['N']
    target=1+8/math.sqrt(50)
    assert math.isclose(target,report['surface']['optimum']['loss'])
    assert math.isclose(1+4/math.sqrt(12.5),target)
    assert 1+4/math.sqrt(10)>target
    y=(8/(target-1-4/math.sqrt(25)))**2
    extra=6*25e6*y*1e6-6e16
    life=report['surface']['lifecycle']
    assert math.isclose(y*1e6,life['D']) and math.isclose(extra/50e6,life['break_even_inference_tokens'])
    assert math.isclose(1+4/math.sqrt(25)+8/math.sqrt(y),target)
    repetition=report['repetition']['rows'][3]
    assert repetition['presentations']==500 and repetition['effective_exact_geometric']==305.078125
    assert round(repetition['effective_exponential_approx'],3)==320.921
    p=12*42*4096**2+13*42*4096+(50257+2048)*4096
    assert p==8672194560 and round(p/1e6)==8672
    budgets=[6*n*10**6*178*10**9 for n in [8672,9293]]
    assert budgets[0]==report['paper_arithmetic']['budget_rows'][2]['six_N_D']
    assert [round(n/1e21,2) for n in budgets]==[9.26,9.92]
    return dict(csv=sha(blob),points=len(rows),best=best+1,gap=rows[best]['loss']-target,
                limitMillions=12.5,at25Millions=y,breakEven=extra/50e6,parameters=p,budgets=budgets)


def main():
    assert __debug__ and sys.version_info[:3]==(3,12,10) and torch.__version__=='2.8.0+cpu'
    torch.set_num_threads(1)
    torch.manual_seed(SEED)
    replay=read(HERE/'part09-replay-20261229.json')
    raw=subprocess.check_output(['git','show','HEAD:'+PACK],cwd=ROOT)
    assert sha(raw)==replay['sha256']
    prefix='architecture-experiments/labs/41-architecture-scaling/'
    with ZipFile(BytesIO(raw)) as z:
        code=z.read(prefix+'budgets.py')
        folder=prefix+'runs/2026-09-20-cpu-v1/'
        saved=z.read(folder+'report.json')
        blob=z.read(folder+'surface.csv')
        report=json.loads(saved)
        assert sha(code)==report['sources']['script_sha256']
        assert sha(saved)==replay['rows'][0]['fresh']==replay['rows'][0]['saved']
    with TemporaryDirectory(prefix='shapes-41-') as name:
        temp=Path(name)
        (temp/'surface.csv').write_bytes(blob)
        src=temp/'budgets.py'
        src.write_bytes(code)
        spec=importlib.util.spec_from_file_location('probe_budget',src)
        module=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=module
        spec.loader.exec_module(module)
        cases=[run_case(module,variant,ref) for variant,ref in zip(
            ['base','untied','gated','twoKV'],report['architectures'],strict=True)]
        listings=snippets(temp)
        points=surface(blob,report)
    assert not temp.exists()
    result=dict(driver=sha(SELF.read_bytes()),python=sys.version.split()[0],torch=str(torch.__version__),
                seed=SEED,archive=dict(path=PACK,sha256=sha(raw),bytes=len(raw)),lab=sha(code),report=sha(saved),
                pages={p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in LESSONS},
                cases=cases,listings=listings,surface=points,released=True)
    out=SELF.with_suffix('.json')
    if '--record' in sys.argv:
        with out.open('x',encoding='utf8',newline='\n') as handle:
            handle.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    assert read(out)==result
    print('verified',len(cases)*2,'forward/backward pairs',len(listings),'snippets',points,flush=True)


if __name__=='__main__':
    main()
