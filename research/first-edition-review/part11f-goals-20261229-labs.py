"""Enumerate the four draws afresh. Check all 13 reducers/points against Lab62."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from math import sqrt,prod
from part11_proof import ROOT,COURSE,digest,listings,save
from part11_evidence import record

SELF=Path(__file__).resolve()
PAGE=COURSE+'group-relative-objectives.md'
OLD=[F(1,4),F(1,2),F(1,4)]
PROBE=[F(5,16),F(7,16),F(1,4)]
ORDER=['sequence_token_mean','group_token_mean','fixed_length_mean','sequence_sum_mean']


def compare(x,y):
    assert abs(x-y)<1e-13,(x,y)


def evaluate(rec,point,group,lengths,advantages):
    p={'old':OLD,'probe':PROBE}[point]
    hi,lo=1+F(rec['epsilon_high']),1-F(rec['epsilon_low'])
    assert F(rec['beta'])==0
    out=[F(0)]*3
    for i,(branch,n,a) in enumerate(zip(group,lengths,advantages[rec['advantage']],strict=True)):
        denominator=[4*n,sum(lengths),20,4][ORDER.index(rec['reducer'])]
        r=p[branch]/OLD[branch]
        assert r not in (hi,lo)
        take=not ((a>0 and r>hi) or (a<0 and r<lo))
        out[0]+=(min(a*r,a*min(hi,max(lo,r)))+(n-1)*a)/denominator
        if take:
            for j in range(2):
                out[j+1]+=a*r*((branch==j)-p[j])/denominator
    return out


def check(b,standardize):
    runs=b['evaluations']
    assert len(runs)==13 and len(b['ordered_groups'])==81
    totals={r['id']:[F(0)]*3 for r in runs}
    assert len(totals)==13
    cases={}
    for index,g in enumerate(product(range(3),repeat=4)):
        key=''.join('ABC'[i] for i in g)
        mass=prod(OLD[i] for i in g)
        lengths=[[2,3,5][i] for i in g]
        reward=[int(i==0) for i in g]
        mean=F(sum(reward),4)
        a=[x-mean for x in reward]
        variance=sum(x*x for x in a)/3
        adv=dict(centered=a,loo=[x*F(4,3) for x in a],
                 sample_std_advantage=standardize(reward),
                 population_std_advantage=[float(x)/(sqrt(variance*F(3,4))+1e-6) for x in a])
        archived=b['ordered_groups'][index]
        assert archived['id']==key and mass==F(archived['old_probability'])
        assert archived['lengths']==lengths and archived['mask']==[[1]*n+[0]*(5-n) for n in lengths]
        stats=archived['statistics']
        assert F(stats['sample_variance'])==variance and F(stats['mean'])==mean
        for name,values in adv.items():
            for x,y in zip(values,stats['advantages'][name],strict=True):
                compare(x,y)
        rows={}
        for r in runs:
            result=evaluate(r['recipe'],r['point'],g,lengths,adv)
            actual=r['groups'][index]
            assert actual['id']==key and len(r['groups'])==81
            for j,(x,y) in enumerate(zip(result,[actual['objective'],*actual['gradient']],strict=True)):
                compare(x,y)
                totals[r['id']][j]+=mass*x
            if r['point']=='old' and r['recipe']['advantage']=='centered':
                rows[r['recipe']['reducer']]=result
        assert all(x==0 for x in rows[ORDER[0]][:1])
        cases[key]=[sum(lengths),*[float(x) for name in ORDER for x in rows[name]]]
    for r in runs:
        for x,y in zip(totals[r['id']],[r['objective'],*r['gradient']],strict=True):
            compare(x,y)
    truth=[OLD[0]*(1-OLD[0]),-OLD[0]*OLD[1]]
    exact=b['exact_means']
    assert list(map(str,truth))==exact['true_gradient']
    for name in ORDER+['loo']:
        run={'sequence_sum_mean':'centered_score','loo':'loo_score'}.get(name,'centered_'+name)
        x,y=totals[run+'@old'][1:]
        assert [str(x),str(y)]==exact['means'][name]
        assert str(x*truth[1]-y*truth[0])==exact['determinants_vs_true'][name]
    assert cases['ABBC'][1:4]==[0.,161/1920,-59/960]
    return cases,exact


def budget(d):
    keep=[1-p**4-(1-p)**4 for p in [F(1,4),F(1,2),F(3,4)]]
    assert str(sum(keep)/3)==d['overall_acceptance']=='143/192'
    assert [str(p/sum(keep)) for p in keep]==d['retained_class_probabilities']
    flow=d['flow']
    assert flow['used_ids']==['q2','q4'] and flow['optimizer_steps']==0
    for name,tokens,count in [('used',25,8),('rejected_homogeneous',44,12),
                              ('dropped_qualified_surplus',9,4),('generated',78,24)]:
        groups=[g for g in flow['groups'] if name=='generated' or g['destination']==name]
        assert sum(dict(A=2,B=3,C=5)[s] for g in groups for s in g['branches'])==tokens
        assert len(groups)*4==count and flow['budget'][name]==dict(groups=len(groups),responses=count,response_tokens=tokens)
    assert d['cap_failure']['reason']=='max-batches' and d['data_failure']['reason']=='insufficient-data'
    assert d['length']['statistics_before_mask']['centered_exact'][1]=='1/16'
    assert d['length']['statistics_after_deletion']['centered_exact'][1]=='-1/12'
    return flow['budget']


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    info,report=record(62)
    (scope,listing),=listings(PAGE,1)
    fn=scope['group_advantages']
    for args in [([],),([1],),([1,float('inf')],),([1,0],0),([1,0],float('nan'))]:
        try:fn(*args)
        except ValueError:continue
        raise AssertionError(args)
    cases,exact=check(report['results'],fn)
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},listings=[listing],cases=cases,exact=exact,
                   evaluations=13*len(cases),budget=budget(report['results']['metadata'])))
