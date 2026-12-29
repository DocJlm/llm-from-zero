"""Replay state boundaries and saved diffusion canvases, without expanding the ZIP on disk."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile
import contextlib
import importlib.util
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
DIR=ROOT/'docs/zh-cn/course/09-modern-architectures'
PAGES=[DIR/(n+'.md') for n in ('linear-attention-and-state','selective-state-spaces','diffusion-language-models')]
WIDGET=ROOT/'docs/.vitepress/theme/data/denoising-steps.json'
LABS={50:'50-linear-state',51:'51-selective-state',52:'52-diffusion-language'}
D=torch.float64


def read(p):
    return json.loads(p.read_bytes())


def sha(raw):
    return sha256(raw).hexdigest()


def module(n,key):
    src=ROOT/'labs'/LABS[n]/(key+'.py')
    name='probe'+str(n)+'_'+key
    spec=importlib.util.spec_from_file_location(name,src)
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    return m


def inputs():
    raw=subprocess.check_output(['git','show','HEAD:'+PACK],cwd=ROOT)
    replay=read(HERE/'part09-replay-20261229.json')
    assert replay['sha256']==sha(raw)
    cases,summary={},{}
    with ZipFile(BytesIO(raw)) as z:
        for n,folder in LABS.items():
            base='labs/'+folder+'/'
            files={}
            for f in z.namelist():
                if f.startswith('architecture-experiments/'+base) and len(f.split('/'))==4 and f.endswith(('.py','.json')):
                    blob=z.read(f)
                    rel=f.split('/',1)[1]
                    assert blob==(ROOT/rel).read_bytes()
                    files[rel]=sha(blob)
            version=1 if n==52 else 2
            path='architecture-experiments/'+base+f'runs/cpu-fixed-v{version}/report.json'
            report=z.read(path)
            row=next(r for r in replay['rows'] if r['lab']==n)
            assert sha(report)==row['saved']
            cases[n]=read(ROOT/base/'fixture.json'),json.loads(report)
            summary[str(n)]=dict(path=path,files=files,sha256=sha(report))
    return cases,summary,dict(path=PACK,sha256=sha(raw),bytes=len(raw))


def plans(length):
    for bits in range(1<<(length-1)):
        ends=[0]+[i+1 for i in range(length-1) if bits&(1<<i)]+[length]
        yield [b-a for a,b in zip(ends,ends[1:])]


def error(t,reference):
    other=reference if torch.is_tensor(reference) else torch.tensor(reference,dtype=D)
    assert t.shape==other.shape and torch.isfinite(t).all() and torch.isfinite(other).all()
    return (t.detach()-other).abs().max().item()


def linear(f,r):
    m=module(50,'linear_state')
    assert f==m.read_fixture()
    results=[]
    kinds=[('linear',kind,eps,'error') for kind in f['mappings'] for eps in [0.,1.e-6]]
    kinds.extend(('kda','positive',0.,method) for method in ('error','transition','ut'))
    for mode,kind,eps,method in kinds:
        reference=r['kda'] if mode=='kda' else r['linear'][f'{kind}/eps={eps:g}']
        highest=[0.,0.,0.]
        checks=0
        for plan in plans(6):
            x=m.inputs(f,mode,kind,True)
            y,s=m.chunked(x,f,mode,kind,eps,method,plan)
            m.objective(y,f['valid']).backward()
            state=max(error(torch.stack(s[k]),reference['state'][k]) for k in (['S','z'] if mode=='linear' else ['S']))
            delta=max(error(v.grad,reference['gradients'][k]) for k,v in x.items())
            highest=list(map(max,highest,[error(y,reference['output']),state,delta]))
            checks+=1
        assert checks==32 and max(highest)<1e-12
        results.append(dict(mode=mode,mapping=kind,epsilon=eps,method=method,count=checks,errors=highest))
    restored=[]
    for mode in ('linear','kda'):
        x=m.inputs(f,mode)
        y,final=m.chunked(x,f,mode)
        for cut in range(1,6):
            prefix,state=m.stream(x,f['doc'],f['valid'],mode,stop=cut)
            payload=json.loads(json.dumps(m.checkpoint(state,mode),allow_nan=False))
            cache=m.load_checkpoint(payload,f,mode)
            suffix,s=m.stream(x,f['doc'],f['valid'],mode,state=cache)
            assert error(y,torch.cat([prefix,suffix],dim=1))==0 and m.serialize(s)==m.serialize(final)
            assert all(not v.requires_grad for v in cache['S'])
            restored.append([mode,cut])
    x=m.inputs(f)
    _,st=m.stream(x,f['doc'],f['valid'],stop=3)
    assert st['doc_valid_count']==[2,3] and st['current_doc']==[10,20]
    assert st['z'][0].tolist()==[2,3] and st['S'][0].tolist()==[[2,3,2],[2,6,3]]
    # Metadata in serialize() shares Python lists with its caller. Decode fresh copies for each branch.
    snapshot=json.dumps(m.checkpoint(st,'linear'),allow_nan=False)
    restored_a=m.load_checkpoint(json.loads(snapshot),f,'linear')
    st=m.load_checkpoint(json.loads(snapshot),f,'linear')
    correct,_=m.stream(x,f['doc'],f['valid'],state=restored_a)
    assert st['current_doc']==[10,20]
    st['S'][0].zero_()
    st['z'][0].zero_()
    wrong,_=m.stream(x,f['doc'],f['valid'],state=st)
    assert error(wrong[0,0],[1,1,2])<1e-14 and error(correct[0,0],[10/12,19/12,16/12])<1e-14
    assert error(correct[0,1:],wrong[0,1:])==0
    return dict(plans=results,restored=restored,normal=correct[0].tolist(),reset=wrong[0].tolist())


def state_space(f,r):
    m=module(51,'mechanisms')
    assert 'mechanisms' not in sys.modules
    sys.modules['mechanisms']=m
    try:
        io=module(51,'state_io')
    finally:
        del sys.modules['mechanisms']
    args={k:f[k] for k in ['doc','valid','initial_doc']}
    ref=r['details']['runs']['run_recurrent']
    g=r['details']['gradients']
    worst=[0.,0.,0.]
    count=0
    for pieces in plans(7):
        x=m.tensors(f,requires_grad=True)
        y,final=m.run_chunked(**x,**args,chunk_plan=pieces)
        m.objective(y,f['valid']).backward()
        grad=max(error(t.grad,g[k]) for k,t in x.items())
        worst=list(map(max,worst,[error(y,ref['output']),error(final.values,ref['final_state']),grad]))
        count+=1
    assert count==64 and max(worst)<1e-12
    x=m.tensors(f)
    rows=[]
    for cut in range(1,7):
        pre,cache=m.run_recurrent(**x,**args,end=cut)
        frozen=json.loads(json.dumps(io.make_payload(cache,f),allow_nan=False))
        restarted=io.load_payload(frozen,f)
        tail,fin=m.run_chunked(**x,**args,cache=restarted,chunk_plan=[0,7-cut])
        assert error(torch.cat([pre,tail],dim=1),ref['output'])<1e-13
        assert error(fin.values,ref['final_state'])<1e-13
        wrong=io.load_payload(frozen,f)
        wrong.values.zero_()
        changed,_=m.run_chunked(**x,**args,cache=wrong)
        rows.append(dict(cut=cut,docs=cache.current_doc,counts=cache.counts,
                         cleared=[error(a,b) for a,b in zip(tail,changed,strict=True)]))
    assert rows[2]['cleared'][0]==0 and rows[2]['cleared'][1]>0
    assert rows[1]['cleared']==[0.,0.]
    return dict(count=count,worst=worst,restored=rows)


def diffuse(f,r):
    m=module(52,'mechanisms')
    oracle=module(52,'oracle')
    truth={'AA':F(1,2),'BB':F(1,2)}
    distribution={}
    for n in range(1,17):
        out=oracle.independent_reverse(truth,n)
        assert out['AB']==out['BA']==F(1,4*n)
        assert oracle.tv(truth,out)==F(1,2*n)
        distribution[str(n)]=str(oracle.tv(truth,out))
    assert oracle.exact_oracles()==r['exact_oracles']
    assert oracle.count_network_expectation(f)==r['mask_count_network']
    subsets=r['mask_count_network']['records']
    grouped=[math.fsum(v['normalized_estimate'] for v in subsets if len(v['subset'])==i)/math.comb(3,i)
             for i in range(1,4)]
    assert math.isclose(sum(grouped)/3,r['mask_count_network']['integrated_normalized'])
    params=m.parameters(f,False)
    train=f['training']
    noisy=m.corrupt(train['clean_ids'],train['target_eligible'],train['selected_mask'])
    doc,valid,position=[train[k] for k in ['doc_ids','valid','position_ids']]
    delta=torch.tensor(train['delta'],dtype=D)
    raw=m.predict(noisy,doc,valid,position,params,delta)
    cart=m.cart_weights(noisy,doc,valid,position,train['selected_mask'])
    losses=[]
    for case in r['training']:
        aligned,sources=m.align(raw,doc,valid,case['mode'])
        value,info=m.loss(aligned,train['clean_ids'],train['target_eligible'],train['selected_mask'],
                          doc,valid,sources,train['doc_t'],case['reduction'],cart)
        assert info['targets']==7 and info['masks']==5 and info['responses']==3
        assert sources==case['values']['sources'] and value.item()==case['values']['loss']
        losses.append(value.item())
    variants=[]
    for index,saved in enumerate(r['trajectories']):
        keys=('alignment','policy','schedule','greedy')
        args=[saved[k] for k in keys]
        current=m.decode(f,params,*args)
        assert current==saved
        other=oracle.replay_decode(f,*args)
        for k in ('final_ids','display_ids','calls','candidate_positions','physical_positions','valid_positions'):
            assert current[k]==other[k],k
        for s,t in zip(saved['steps'],other['steps'],strict=True):
            for k in ('before','after','budgets','selected','candidates'):
                assert s[k]==t[k]
            assert error(torch.tensor(s['probabilities'],dtype=D),t['probabilities'])<1e-13
        if index in (0,1,2,5):
            stripped=[{k:v for k,v in s.items() if k not in ('probabilities','confidence','after')} for s in saved['steps']]
            variants.append(dict(index=index,steps=stripped,display=saved['display_ids'],candidates=saved['candidate_positions']))
    return dict(tokens=list(sorted(f['vocab'],key=f['vocab'].get)),variants=variants),dict(
        tv=distribution,grouped=grouped,losses=losses,trajectories=len(r['trajectories']))


def examples():
    # Only reviewed examples from the three authored pages run here.
    here=ROOT/'labs'/LABS[50]
    records=[]
    sys.path.insert(0,str(here))
    try:
        for page in PAGES:
            for code in re.findall(r'^```python\n(.*?)^```',page.read_text('utf8'),re.M|re.S):
                s=StringIO()
                scope={}
                with contextlib.redirect_stdout(s):
                    exec(compile(code,page.name,'exec'),scope)
                lines=s.getvalue().splitlines()
                i=len(records)
                if i==0:
                    assert scope['S'].tolist()==[[4,5,6],[3,7,5]] and scope['z'].tolist()==[4,4]
                    assert error(scope['outputs'][2],[10/12,19/12,16/12])==0
                elif i==1:
                    assert lines==['0.857143 0.537883']
                elif i==2:
                    assert lines==['[0.666667, 0.0, 0.0]']
                elif i==3:
                    assert math.isclose(float(lines[-1]),.504)
                    assert error(scope['correct'],[[-.124,-.3664],[-.332,2.7448]])<1e-14
                elif i==4:
                    assert scope['bottom']==scope['top']==0 and float(lines[-1])==math.exp(-1)
                elif i==5:
                    assert scope['outputs']==[2.,1.,3.25]
                elif i==7:
                    f=json.loads((ROOT/'labs'/LABS[51]/'fixture.json').read_bytes())
                    assert f['X'][0][0][0]==scope['x'] and f['initial_state'][0][0]==scope['old']
                    assert scope['write']==[v*g for v,g in zip(f['B'][0][0][0],f['parameters']['write_gain'][0])]
                    assert lines==['[0.25, -0.17, 0.365]']
                elif i==6:
                    assert scope['exact']==1.5 and math.isclose(scope['simplified'],.5+2*math.log(2))
                elif i==8:
                    assert scope['tv']==F(1,2)
                elif i==9:
                    assert lines==['1 1/2','2 1/4','3 1/6','4 1/8','8 1/16']
                elif i==10:
                    assert lines==['[2, 2, 2, 1] [1, 1, 1, 0]']
                records.append(dict(page=page.stem,sha256=sha(code.encode()),stdout=lines))
    finally:
        sys.path.pop(0)
    assert len(records)==11
    return records


def main():
    assert __debug__ and sys.version_info[:3]==(3,12,10) and str(torch.__version__)=='2.8.0+cpu'
    torch.set_num_threads(1)
    cases,package,zipinfo=inputs()
    first=linear(*cases[50])
    second=state_space(*cases[51])
    board,third=diffuse(*cases[52])
    print('linear and KDA',sum(b['count'] for b in first['plans']),'SSD',second['count'],'diffusion',third)
    if '--probe' in sys.argv:
        return
    listings=examples()
    result=dict(driver=sha(SELF.read_bytes()),python=sys.version.split()[0],torch=str(torch.__version__),
                pages={p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in PAGES},archive=zipinfo,
                packages=package,linear=first,ssd=second,diffusion=third,cases=board,listings=listings,inMemory=True)
    if '--record' in sys.argv:
        for p,info in [(WIDGET,board),(SELF.with_suffix('.json'),result)]:
            with p.open('x',encoding='utf8',newline='\n') as f:
                f.write(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
    assert result==read(SELF.with_suffix('.json')) and board==read(WIDGET)


if __name__=='__main__':
    main()
