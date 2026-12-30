"""Reintegrate the archived 2-D paths from frozen author inputs; check the distributed reader examples."""
import sys, os, json, math, re, subprocess, platform
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from part11_proof import ROOT, HERE, read, sha, digest, git
import numpy as np

SELF=Path(__file__).resolve()
PIN='c57e38a54ec391f03aee1208c8db7f614bc8a2f2'
if not __debug__:raise ValueError('Enable assertions')
lab='labs/111-flow-matching/'
base='research/first-edition-review/part16-lab111/oracle-v1/'
assert sys.version_info[:2]==(3,12) and np.__version__=='1.26.4'
packages=[]
inputs={}
def material(rel):
    raw=git(PIN,rel)
    inputs[rel]=sha(raw)
    return raw
def unpack(name):
    path=f'docs/public/labs/{name}/{name}.zip'
    b=git(PIN,path)
    assert sha(b)+'  '+path[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    with ZipFile(BytesIO(b)) as z:
        keys=z.namelist()
        assert len(keys)==len(set(keys))=={'flow-errors':6,'flow-points':454}[name]
        for k in keys:
            assert k.startswith(name+'/') and '..' not in k and '//' not in k and re.fullmatch('[-a-zA-Z0-9_./]+',k)
            rel=k.split('/',1)[1]
            data=z.read(k)
            p=work/rel
            assert p.resolve().is_relative_to(work)
            if p.exists():
                assert rel in ('START.txt','LICENSE.md','THIRD_PARTY_NOTICES.md')
                continue
            if rel.endswith('.py'):assert material(rel)==data
            p.parent.mkdir(exist_ok=True,parents=True)
            p.write_bytes(data)
    packages.append(dict(path=path,sha256=sha(b),bytes=len(b),entries=len(keys)))

def command(*cmd):
    return json.loads(subprocess.check_output([sys.executable,'-B','-S','-X','utf8',lab+cmd[0],*cmd[1:]],cwd=work,timeout=90))

def integrate(steps,algorithm):
    mesh=solver.grid(lo,hi,steps,algorithm)
    field=solver.Field(dist,path,mesh)
    result=np.empty_like(initial)
    for j in range(0,len(initial),64):
        result[j:j+64]=solver.integrate(field,mesh,initial[j:j+64])
    budget=steps*{'euler':1,'midpoint':2,'rk4_3_8':4}[algorithm]
    assert field.calls==len(initial)//64*budget and field.samples==len(initial)*budget
    return result,field.samples

def verify_endpoint(x,p):
    ref=np.load(p,allow_pickle=False)
    assert x.dtype==ref.dtype==np.float64 and x.shape==ref.shape and np.isfinite(x).all()
    err=np.abs(x-ref).max()
    assert err<1e-11,(p,err)
    return dict(max_absolute_difference=float(err),identical=x.tobytes()==ref.tobytes(),sha256=sha(x.tobytes()))

with TemporaryDirectory(dir=ROOT/'tmp',prefix='flow111-') as tmp:
    work=Path(tmp).resolve()
    unpack('flow-errors')
    unpack('flow-points')
    for rel in ['b_materials.py','b_integrate.py','b-inputs-v1.json']:
        (work/lab/rel).write_bytes(material(lab+rel))
    demos=[command('a_playground.py','pair'),command('a_playground.py','budget','--nfe','16')]
    for n in (5,64):
        demos.append(command('a_playground.py','gaussian','--method','euler','--start','1','--mean','2','--bias','0.2','--nfe',str(n)))
    cancellation=command('a_cancellation.py')
    assert len(cancellation['cases'])==45 and not cancellation['trained_models']
    assert cancellation==read(work/'docs/.vitepress/theme/data/flow-cancellation.json')
    examples=[command('b_read_points.py','--slot','63'),command('b_read_points.py','--slot','63','--method','rk4_3_8'),
              command('b_read_points.py','--route','G/linear/full','--method','euler','--nfe','1','--split','dev')]
    sys.path.insert(0,str(work/lab))
    import b_read_points as reader
    import b_integrate as solver
    distributions=read(work/lab/'b-inputs-v1.json')['distributions']
    observed=[]
    reference=[]
    evals=0
    for route in reader.ROUTES:
        dataset,path,span=route.split('/')
        dist,=[r for r in distributions if r['id']==dataset]
        lo,hi=solver.interval(span)
        key=route.replace('/','--')
        root=work/base/('oracle-reference--'+key)
        for split,total in reader.COUNTS.items():
            samples=read(root/'slots.json')[split]
            suffix='noise' if span=='full' else 'bridge_start'
            raw=material(lab+'results/materials-first-v1/'+dataset+'/sample-'+split+'-'+suffix+'.npy')
            assert sha(raw)==samples['source_sha256']
            initial=np.load(BytesIO(raw),allow_pickle=False)
            assert initial.shape==(total,2) and samples['ids']==[f'{dataset}:sample-{split}:505:{i:06}' for i in range(total)]
            y,n=integrate(256,'rk4_3_8')
            evals+=n
            ref=verify_endpoint(y,root/(split+'-fine.npy'))
            if dataset=='G':
                error=solver.error(y,solver.exact_g(dist,path,lo,hi,initial))[0]
                ref['vs_exact_max']=float(error.max())
            reference.append(dict(route=route,split=split,points=total,**ref))
            for budget in [1,4,16,64]:
                for method,stages in [('euler',1),('midpoint',2),('rk4_3_8',4)]:
                    if budget%stages:continue
                    arr,n=integrate(budget//stages,method)
                    evals+=n
                    dest=work/base/f'oracle-sample-eval--{key}--{method}-nfe{budget}'
                    saved=verify_endpoint(arr,dest/(split+'-points.npy'))
                    stats=reader.compare(route,split,method,budget,63,with_projection=True)
                    errors=solver.error(arr,y)[0]
                    assert n==budget*total and stats['n']==total and stats['steps']==budget//stages
                    assert abs(float(errors.mean())-stats['mean_distance'])<1e-11
                    observed.append(dict(route=route,method=method,split=split,nfe=budget,steps=budget//stages,
                                         points=total,mean_distance=stats['mean_distance'],maximum=stats['max_distance'],
                                         worst_slot=stats['worst_slot'],sliced=stats['sliced_w2_squared'],**saved))
            print(route,split,len(observed),evals,flush=True)
assert not work.exists()
assert len(reference)==12 and len(observed)==120 and sum(v['points'] for v in observed)==307200
assert evals==6*5120*(1024+1+3*(4+16+64))
result=dict(pin=PIN,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),packages=packages,inputs=inputs,
            python=platform.python_version(),numpy=np.__version__,analytic_point_evaluations=evals,
            examples=examples,playground=sha(json.dumps(demos,sort_keys=True).encode()),cases=len(cancellation['cases']),
            observed=observed,reference=reference,released=True,network_calls=0,updates=0)
if '--record' in sys.argv:
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(result,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')
print('released',len(observed),evals)
