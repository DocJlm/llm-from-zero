"""Independent numerical checks for the five exercises, without importing the five solutions."""
from cmath import exp, log
from fractions import Fraction as F
from itertools import product
from math import isclose
from part17_reader_zip import HERE, ROOT, digest, read, write
from pathlib import Path


def budget(reference):
    masses = [F(1)]
    curve = []
    for i in range(1,12):
        masses = [(a+7*b)/8 for a,b in zip(masses+[0],[0]+masses)]
        assert sum(masses)==1
        curve.append(sum(masses[8:],F(0)))
    target=reference["oversampling"]
    assert str(curve[9])==target["chance_at_least_target"]["exact"]
    assert str(curve[10])==target["chance_at_95_percent_budget"]["exact"]
    assert min(i for i,v in enumerate(curve,1) if v>=F(19,20))==11
    costs={}
    for row in reference["probability_grid"]:
        p,k=F(row["p"]),row["k"]
        # Stop at the first disagreement with the initial answer.
        q=sum((p**(j-1)*(1-p) + (1-p)**(j-1)*p for j in range(2,k+1)),F(0))
        assert q==F(row["useful_probability"]["exact"])
        if p==F(1,2) and k in (4,8):
            costs[str(k)]=str(k/q)
    assert costs=={"4":"32/7","8":"1024/127"}
    return dict(chances=[str(x) for x in curve],costs=costs,groups=len(reference["probability_grid"]))


def derivatives(reference):
    errors=[]
    boundary=0
    for row in reference["rows"]:
        p,r,a,key=(row[k] for k in ("p","ratio","advantage","mode"))
        if r in (.8,1.28):
            boundary+=1
            assert row["boundary"] and row["finite_difference"] is None
            continue
        # At a fixed smooth branch, extract the first-order imaginary part for a logit perturbation.
        h=1e-20
        current=1/(1+(1-p)/p*exp(-1j*h))
        ratio=current/row["rollout_probability"]
        clipped=min(1.28,max(.8,r))
        if key=="ratio":
            val=a*ratio
        elif key=="ppo":
            val=a*(ratio if r*a<=clipped*a else clipped)
        elif key=="cispo":
            val=clipped*a*log(current)
        else:
            assert key in ("hard_detach","hard_literal")
            weight=ratio if key=="hard_literal" else r
            val=a*weight*log(current) if .8<r<1.28 else 0j
        errors.append(abs(val.imag/h-row["gradient"]))
    assert len(errors)==120 and boundary==40 and max(errors)<1e-12
    return dict(smooth=len(errors),boundary_excluded=boundary,max_error=max(errors))


def proposals(reference):
    keys=set()
    tie_cases=0
    witness=[]
    for row in reference["grid"]:
        p,q=[tuple(F(x) for x in row[key]) for key in ("p","q")]
        assert sum(p)==sum(q)==1 and (p,q) not in keys
        keys.add((p,q))
        keep=[b*(min(F(1),a/b) if b else 0) for a,b in zip(p,q)]
        residual=[a-k for a,k in zip(p,keep)]
        reject=sum(residual)
        assert sum(keep)==F(row["rs_accept"]) and reject==F(row["tv"])
        assert row["rs_residual"]==([str(x/reject) for x in residual] if reject else None)
        idx=q.index(max(q))
        assert p[idx]==F(row["to_accept"])
        tie_cases+=q.count(q[idx])>1
        if p==(F(1,2),F(1,4),F(1,4)) and q==(F(3,4),F(1,4),0):
            witness=list(map(str,residual))
    assert len(keys)==2025 and witness==["0","0","1/4"]
    tree=reference["chain"]["rs"]
    mass=tree["draft_length_mass"]
    accepted=sum(int(n)*F(v) for n,v in mass.items())
    assert accepted==F(28,25)==F(tree["mean_accepted_drafts"])
    assert accepted+1==F(tree["mean_block_output"])
    return dict(pairs=len(keys),tie_cases=tie_cases,witness=witness,accepted=str(accepted))


def actions(reference):
    def field(x):
        return F(x["fraction"])
    seen=set()
    for row in reference["cases"]:
        v=list(map(field,row["values"]))+[field(row["bootstrap"])]
        g,lam,r=[field(row[k]) for k in ("gamma","lambda","last_reward")]
        seen.add(tuple(v+[g,lam,r]))
        # Mix returns that stop after 1, 2, ... actions. The final term keeps the remaining mass.
        for t in range(3):
            remaining=3-t
            returns=sum((1-lam)*lam**(k-1)*g**k*v[t+k] for k in range(1,remaining))
            returns+=lam**(remaining-1)*g**(remaining-1)*(r+g*v[-1])
            assert returns-v[t]==field(row["advantage"][t])
    assert len(seen)==972
    both=[]
    for lam in (F(9,10),F(1)):
        skip=F(1,5)+lam*F(3,5)
        with_obs=8-F(1,5)+lam*(F(2,5)-8+lam*F(3,5))
        both.append([str(skip),str(with_obs)])
    assert both==[["37/50","723/500"],["4/5","4/5"]]
    return dict(cases=len(seen),components=3*len(seen),with_and_without_observation=both)


def mixing(reference):
    witness=reference["finite_20_iteration_counterexample"]
    for row in reference["finite_normalization_cases"]:
        a=row["matrix"]
        for matrix,k in [(a,"row_error"),(list(zip(*a)),"column_error")]:
            error=max(abs(sum(line)-1) for line in matrix)
            assert isclose(error,row[k],abs_tol=1e-14)
    column=sum(line[0] for line in witness["matrix"])
    assert isclose(column-1,witness["column_error"])
    # At (1,0), the difference of the inputs changes by 2h along (1,-1).
    h=1e-20
    a,b=1+1j*h,-1j*h
    weight=1/(1+exp(-10*(a-b-1)))
    derivative=[x.imag/h for x in (weight*a+(1-weight)*b,(1-weight)*a+weight*b)]
    assert all(isclose(x,y) for x,y in zip(derivative,[5,-5]))
    assert isclose(reference["input_dependent_example"]["jacobian_spectral_norm"],5)
    return dict(residual_pairs=len(reference["finite_normalization_cases"]),first_column=column,direction=derivative)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    old=read(HERE/"glm-five-downloads.json")["runs"]
    checks={}
    for n,fn in [(130,budget),(131,derivatives),(132,proposals),(134,actions),(135,mixing)]:
        folder,=(ROOT/"docs/public/labs").glob(str(n)+"-*")
        path=folder/("cpu-reference-v2.json" if n==131 else "cpu-reference-v1.json")
        assert digest(path)==old[folder.name[4:]]["report"]
        checks[str(n)]=dict(source=digest(path),**fn(read(path)))
    write(Path(__file__).with_suffix(".json"),dict(checker=digest(Path(__file__)),checks=checks))
    print({n:{k:v for k,v in row.items() if k!="source"} for n,row in checks.items()})
