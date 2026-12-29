"""Enumerate exact rejection paths and compare bounded multi-step distributions."""
from collections import defaultdict
from fractions import Fraction as F
from functools import lru_cache
from importlib import import_module
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
from part11_proof import ROOT,digest,read,run,save,sha

PAGE='docs/zh-cn/course/13-inference-deployment/speculative-decoding.md'
READER=import_module('part13-reader-replay-20261230')
SELF=Path(__file__).resolve()
BASE='labs/78-speculative-probability/'
NAMES='ABCD'
vector=lambda values:tuple(F(it['exact']) for it in values)


def paths(p,q,wrong=False):
    assert len(p)==len(q)==4 and sum(p)==sum(q)==1 and min(*p,*q)>=0
    a=[min(F(1),x/y) if y else None for x,y in zip(p,q)]
    keep=[v*b if b is not None else F(0) for v,b in zip(q,a)]
    rejected=[v-k for v,k in zip(q,keep)]
    z=sum(rejected)
    needs=tuple(max(v-b,0) for v,b in zip(p,q))
    assert z==sum(needs)==sum(abs(x-y) for x,y in zip(p,q))/2
    correction=(p if wrong else tuple(x/z for x in needs)) if z else None
    cells=[[val*correction[i] if z else F(0) for i in range(4)] for val in rejected]
    totals=tuple(k+sum(row[i] for row in cells) for i,k in enumerate(keep))
    assert sum(totals)==1 and (wrong or totals==p)
    return a,keep,correction,cells,totals


def exercise(d):
    p=vector(d['target_p'])
    original=vector(d['draft_q'])
    a,keep,r,cells,final=paths(p,original)
    assert sum(keep)==F(7,12) and r==vector(d['residual_distribution'])
    assert final==vector(d['output_distribution']) and a==[1,F(2,3),None,0]
    assert len(d['accepted_paths'])==4 and len(d['rejected_paths'])==16
    for i,entry in enumerate(d['accepted_paths']):
        assert entry['draft_token']==entry['output_token']==NAMES[i] and F(entry['joint_probability']['exact'])==keep[i]
        assert entry['proposal_reachable']==bool(original[i])
        assert (entry['accept_probability_given_proposal'] is None)==(a[i] is None)
        if a[i] is not None:assert F(entry['accept_probability_given_proposal']['exact'])==a[i]
        for j,row in enumerate(d['rejected_paths'][i*4:i*4+4]):
            assert row['draft_token']==NAMES[i] and row['output_token']==NAMES[j]
            assert F(row['joint_probability']['exact'])==cells[i][j]
            assert F(row['residual_output_probability']['exact'])==r[j]
    cases={}
    for scenario,q in enumerate((original,p,(F(0),F(0),F(0),F(1)))):
        for bad in (0,1):
            a,keep,r,cells,out=paths(p,q,bad)
            if scenario==0 and bad:assert out==vector(d['wrong_redraw_target']['output_distribution'])
            for j in range(4):
                cases[f'{scenario}-{bad}-{j}']=dict(rows=[[s,str(q[i]),str(p[i]),str(out[i])] for i,s in enumerate(NAMES)],
                    accepted=str(sum(keep)),rejected=str(1-sum(keep)),kept=str(keep[j]),
                    conditional=str(r[j]) if r else None,matches=p==out,**{'from':[str(row[j]) for row in cells]})
    js="""import { draftMass } from './docs/.vitepress/theme/utils/draft-mass.mjs'
    console.log(JSON.stringify(process.argv.slice(1).map(k=>{const [s,w,j]=k.split('-').map(Number);return draftMass(s,!!w,j)})))"""
    assert json.loads(subprocess.check_output(['node','--input-type=module','-e',js,*cases],cwd=ROOT))==list(cases.values())
    return cases


def grid():
    vs=[tuple(F(x,6) for x in v) for v in product(range(7),repeat=4) if sum(v)==6]
    same=disjoint=mistakes=0
    for p,q in product(vs,repeat=2):
        _,keep,r,_,out=paths(p,q)
        same+=r is None
        disjoint+=not sum(keep)
        mistakes+=paths(p,q,True)[-1]!=p
    assert same==84 and len(vs)**2==7056
    return dict(pairs=len(vs)**2,identical=same,disjoint=disjoint,wrong=mistakes)


def tree(p,q):
    # Rotate the four symbols after each committed prefix. Symbol 2 is EOS.
    eos=2
    def distributions(prefix):
        def rotate(v,n):return v[n:]+v[:n]
        return rotate(p,(sum(prefix)+len(prefix))%4),rotate(q,(2*sum(prefix)+len(prefix))%4)
    @lru_cache(None)
    def exact(prefix,left):
        if not left or prefix[-1:]==(eos,):return {prefix:F(1)}
        out={}
        for j,mass in enumerate(distributions(prefix)[0]):
            if mass:out.update({k:mass*v for k,v in exact(prefix+(j,),left-1).items()})
        return out
    @lru_cache(None)
    def propose(prefix,k):
        if k==0:return [((),F(1))]
        return [((i,)+tail,w*v) for i,w in enumerate(distributions(prefix)[1]) if w
                for tail,v in propose(prefix+(i,),k-1)]
    @lru_cache(None)
    def speculate(prefix,left,g):
        if not left or prefix[-1:]==(eos,):return {prefix:F(1)}
        result=defaultdict(F)
        def commit(addition,mass):
            assert 0<len(addition)<=left and eos not in addition[:-1]
            for s,v in speculate(prefix+addition,left-len(addition),g).items():result[s]+=mass*v
        for draft,mass in propose(prefix,min(g,left-1)):
            accepted=()
            for j in draft:
                a,b=distributions(prefix+accepted)
                prob,_,r,_,_=paths(a,b)
                if prob[j]<1:
                    for i,w in enumerate(r):
                        if w:commit(accepted+(i,),mass*(1-prob[j])*w)
                mass*=prob[j]
                if not mass:break
                accepted+=(j,)
                if j==eos:
                    commit(accepted,mass)
                    break
            else:
                for i,w in enumerate(distributions(prefix+accepted)[0]):
                    if w:commit(accepted+(i,),mass*w)
        assert sum(result.values())==1
        return dict(result)
    lengths=[]
    for n in range(5):
        truth=exact((),n)
        for g in range(4):assert truth==speculate((),n,g)
        lengths.append(len(truth))
    return dict(budgets=5,draft_caps=4,eos=eos,leaves=lengths)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    archive,files=READER.bundle(READER.BOOK)
    sources={path:sha(v) for path,v in files.items() if path.startswith(BASE)}
    with TemporaryDirectory(prefix='verify-draft-') as d:
        top=Path(d)
        for name in sources:
            (top/name).parent.mkdir(exist_ok=True,parents=True)
            (top/name).write_bytes(files[name])
        output=BASE+'outputs/my-report.json'
        run(top,'-S',BASE+'speculative_probability.py','--output',output)
        previous=read(top/BASE/'outputs/rational-report.json')
        actual=read(top/output)
        evidence=READER.compare(actual,previous,['created_utc','python'])
        assert all(digest(top/k)==v for k,v in sources.items())
    assert not top.exists()
    cases=exercise(actual)
    p,q=map(vector,[actual['target_p'],actual['draft_q']])
    rates=[]
    for pair in ([(1,1),(0,0)],[(1,0),(0,1)]):
        counts=[next((i for i,v in enumerate(row) if not v),len(row)) for row in pair]
        rates.append([counts,sum(counts)/4,1+sum(counts)/2])
    assert 1+F(4,5)+F(4,5)**2==F(61,25) and F(61,25)/F(6,5)==F(61,30)
    save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},pin=READER.PIN,archive=archive,sources=sources,
        cases=cases,rates=rates,grid=grid(),tree=tree(p,q),comparison=evidence))
