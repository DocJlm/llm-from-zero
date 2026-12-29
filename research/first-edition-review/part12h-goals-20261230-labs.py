"""Use the printed merge function on every Lab70 block. Count the separate GPU design only."""
from pathlib import Path
from itertools import product
from fractions import Fraction as F
import math
import sys
from part11_proof import ROOT,digest,read,listings,save
from part12_bundle import lab,record,unpack

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/12-training-systems/flash-attention.md'
DESIGNS=["research/reading/training-systems-flash-attention-design.md","research/reading/training-systems-flash-attention-execution-design.md"]


def equal(a,b):
    if isinstance(a,(tuple,list)):
        assert len(a)==len(b)
        for x,y in zip(a,b):equal(x,y)
    elif a is None:assert b is None
    else:assert math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12),(a,b)


def dot(a,b):
    return math.fsum(x*y for x,y in zip(a,b,strict=True))


def trace(cfg,ref,merge):
    def legal(i,j):
        return (cfg['key_valid'][j] and cfg['q_documents'][i]==cfg['k_documents'][j]
                and cfg['k_positions'][j]<=cfg['q_positions'][i])
    def check(stats,record):
        assert record['valid']==(stats is not None)
        equal(stats or (None,0,[0,0]),[record['m'],record['ell'],record['u']])
    dense=ref['dense_base']
    q,k,v=(cfg[name] for name in 'qkv')
    cases={}
    for mode,case in [('wide','tiled_bc3'),('reverse','tiled_reverse'),('narrow','tiled_bc2')]:
        source=ref[case]
        width=source['key_block']
        order=list(range(0,len(k),width))
        if source['reverse']:order.reverse()
        rows=[]
        for i,query in enumerate(q):
            valid=[j for j in range(len(k)) if legal(i,j)]
            assert valid==dense['legal_keys'][i]==cfg['expected_legal_keys'][i]
            steps=[]
            state=None
            events=[r for r in source['events'] if r['query']==i]
            for start,event in zip(order,events,strict=True):
                keys=list(range(start,min(start+width,len(k))))
                use=[j for j in keys if legal(i,j)]
                assert keys==event['key_indices'] and use==event['legal_keys']
                block=None
                if use:
                    scores=[dot(query,k[j])/math.sqrt(2) for j in use]
                    peak=max(scores)
                    weights=[math.exp(x-peak) for x in scores]
                    block=(peak,sum(weights),tuple(dot(weights,[v[j][c] for j in use]) for c in (0,1)))
                check(block,event['block'])
                check(state,event['before'])
                old=state
                state=merge(old,block)
                check(state,event['after'])
                factors=[None,None]
                if old is not None and block is not None:
                    factors=[math.exp(part[0]-state[0]) for part in (old,block)]
                equal(factors,[event['alpha'],event['beta']])
                output=[x/state[1] for x in state[2]] if state else None
                steps.append(dict(keys=keys,use=use,scales=factors,state=state,output=output))
            assert bool(state)==source['valid_distribution'][i]==dense['valid_distribution'][i]
            for path in (source,dense):
                equal(output or [0,0],path['output'][i])
                equal(state[0]+math.log(state[1]) if state else None,path['lse'][i])
            rows.append(steps)
        cases[mode]=rows
    assert sum(len(r) for paths in cases.values() for r in paths)==50
    return cases


def backward(cfg,cases):
    dense=cases['dense_base']
    rebuild=cases['backward_rebuild']
    jac=cases['backward_jacobian']
    q,k,v=(cfg[name] for name in 'qkv')
    grads={n:[[0.,0.] for _ in cfg[n]] for n in 'qkv'}
    for i,g in enumerate(cfg['loss_weights']):
        D=dot(dense['output'][i],g)
        equal(D,rebuild['D'][i])
        ds=[]
        for j,key in enumerate(k):
            if j in dense['legal_keys'][i]:
                s=dot(q[i],key)/math.sqrt(2)
                p=math.exp(s-dense['lse'][i])
            else:p=0.
            equal(p,dense['probabilities'][i][j])
            z=p*(dot(g,v[j])-D)
            ds.append(z)
            for c in (0,1):
                grads['q'][i][c]+=z*key[c]/math.sqrt(2)
                grads['k'][j][c]+=z*q[i][c]/math.sqrt(2)
                grads['v'][j][c]+=p*g[c]
        equal(ds,jac['dS'][i])
        equal(sum(ds),0.)
    for n in 'qkv':
        for source in (jac,rebuild):equal(grads[n],source['gradients'][n])
    def loss(saved):
        return sum(dot(x,g) for x,g in zip(saved['output'],cfg['loss_weights'],strict=True))
    spec=cfg['finite_difference']
    errors=[]
    for n,i,c in spec['coordinates']:
        num=(loss(cases['fd_'+n+'_plus'])-loss(cases['fd_'+n+'_minus']))/(2*spec['h'])
        target=jac['gradients'][n][i][c]
        assert abs(num-target)<=spec['absolute']+spec['relative']*abs(target)
        errors.append(abs(num-target))
    return dict(D=rebuild['D'],compared=sum(len(t)*2 for t in grads.values()),errors=errors)


def budget():
    # Enumerate the workload without loading a GPU library or allocating example tensors.
    small=[(37,37,False),(37,37,True),(5,7,True),(7,5,True)]
    lengths=(512,2048)
    tests=[(2,shape,dtype) for shape,dtype in product(small,['fp16','bf16'])]
    tests.extend((8,(n,n,True),'fp16') for n in lengths)
    correct=list(product(tests,('fp64','explicit','fa2')))
    groups=list(product(lengths,('explicit','fa2'),('F','F+B')))
    rows=[(kind,phase) for _,_,phase in groups for kind,n in
            [('time_warmup',10),('time',30),('memory_warmup',10),('memory',1)] for _ in range(n)]
    forward=len(correct)+len(rows)
    back=len(correct)+sum(phase=='F+B' for _,phase in rows)
    assert (forward,back)==(438,234)
    assert sum(kind=='time' for kind,_ in rows)==240
    assert len(groups)==8 and len(correct)==30
    return dict(designOnly=True,forward=forward,backward=back,timedSamples=240,measured=False)


def exercises(fn):
    equal(fn((0,1,(2,)),(math.log(2),1,(4,))),(math.log(2),1.5,(5,)))
    equal(fn((0,2,(4,)),(math.log(4),1,(5,))),(math.log(4),1.5,(6,)))
    assert fn(None,None) is None
    for n in (2048,4096):assert 8*n*n*2=={2048:64,4096:256}[n]*2**20
    for q,k,expected in [(2,5,[4,5]),(5,2,[0,0,0,1,2]),(6,3,[0,0,0,1,2,3]),(7,5,[0,0,1,2,3,4,5])]:
        assert [sum(j<=i+k-q for j in range(k)) for i in range(q)]==expected
    assert [p*(d-10) for p,d in [(F(1,4),4),(F(3,4),12)]]==[F(-3,2),F(3,2)]


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    info,ref=record(70)
    with unpack(70) as (top,_,_):
        cfg=read(top/lab(70)/'config.json')
    (scope,listing),=listings(PAGE,1)
    merge=scope['merge_stats']
    exercises(merge)
    cases=trace(cfg,ref['cases'],merge)
    gradients=backward(cfg,ref['cases'])
    print(gradients,flush=True)
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},cases=cases,listings=[listing],
                   gradients=gradients,budget=budget(),designs={n:digest(ROOT/n) for n in DESIGNS}))
