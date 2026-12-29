"""Count the actual causal rows in each paper case. Inspect Lab43 and the CPU score comparisons."""
from fractions import Fraction as F
from pathlib import Path
from part11_proof import HERE,ROOT,digest,read,save
from part13_attention import attention

PAGE='docs/zh-cn/course/13-inference-deployment/prefill-and-decode.md'
SELF=Path(__file__).resolve()
GEN=HERE/'part13-generation-cpu-20261230.json'
SCORES=HERE/'part13-cached-logits-20261230.json'


def counts(p,n):
    # Each list holds the query positions which actually run on the corresponding call.
    all_rows=[list(range(p+i)) for i in range(n)]
    reused=[all_rows[0]]+[[row[-1]] for row in all_rows[1:]]
    weights=2*sum(m*k for m,k in [(8,8),(4,8),(4,8),(8,8),(16,8),(8,16)])
    assert weights==896
    pairs=lambda row:len([(q,k) for q in row for k in range(q+1)])
    width=lambda path:sum(map(len,path))
    paths=(all_rows,reused)
    out=dict(old=len(reused[0])+n-2 if n>1 else 0,length=p+n-1,total=p+n,
             input=[len(path[-1]) for path in paths],current=[pairs(path[-1]) for path in paths],
             rows=[width(path) for path in paths],linear=[width(path)*2*2*weights for path in paths],
             attention=[sum(map(pairs,path))*2*2*2*2*(4+4) for path in paths],
             head=n*2*2*8*32,byte_count=width(reused)*2*2*(4+4)*2)
    assert out['rows']==[n*p+n*(n-1)//2,p+n-1]
    assert out['length']==out['old']+len(reused[-1])
    return out


def scores():
    first,report=read(GEN),read(SCORES)
    assert report['released'] and report['driver']==digest(SCORES.with_suffix('.py'))
    assert report['reference']==digest(GEN) and report['rtol']==0 and report['atol']==1e-6
    for row,n,limit in zip(report['rows'],[2,32],[8e-9,3e-8],strict=True):
        p=len(row['prompt'])
        assert row['cached']==[row['prompt']]+[[x] for x in row['tail'][:-1]]
        assert row['widths']==row['kv']==list(range(p,p+n))
        assert row['values']==17*n and len(row['errors'])==n
        assert len(row['example'][0])==17 and 0<max(row['errors'])<limit
        assert max(abs(x-y) for x,y in zip(*row['example'],strict=True))==row['errors'][-1]
    a,b=report['rows']
    assert a['prompt']+a['tail']==first['forced'][0]['ids']
    assert b['prompt']==first['first']['prompt'] and b['tail']==first['first']['tokens']
    return [max(x['errors']) for x in (a,b)]


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    book,r=attention()
    cases={f'{p}-{n}':counts(p,n) for p in [4,6] for n in range(1,7)}
    ref=cases['4-3']
    assert ref['linear']==[53760,21504] and ref['attention']==[5888,2688] and ref['head']==3072
    assert cases['4-1']['linear']==[14336]*2 and cases['4-1']['attention']==[1280]*2
    assert cases['4-2']['byte_count']==320 and cases['6-2']['byte_count']==448
    assert 2*2*2*2*(4+4)*4**2==2048
    ticks=[0,12,37,40,55,73,80]
    intervals=[b-a for a,b in zip(ticks[3:5],ticks[4:6])]
    assert ticks[3]-ticks[0]==40 and ticks[2]-ticks[1]==25 and intervals==[15,18]
    assert F(sum(intervals),len(intervals))==F(33,2) and F(ticks[-1],3)==F(80,3)
    roof=[]
    for m in (1,8,128):
        compute=F(2*m*3*10**9*1000,30*10**12)
        memory=F(6*10**9*1000,300*10**9)
        roof.append([float(compute),float(memory),float(max(compute,memory))])
    assert roof==[[.2,20,20],[1.6,20,20],[25.6,20,25.6]]
    save(SELF,dict(**book,pages={PAGE:digest(ROOT/PAGE)},cases=cases,roof=roof,intervals=intervals,
                   hf=digest(GEN),comparison=digest(SCORES),maxima=scores()))
