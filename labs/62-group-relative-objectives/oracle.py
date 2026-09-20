"""Independent multinomial-count and closed-form oracle; no mechanisms import."""
from fractions import Fraction as F
import math


def count_rows(cfg,state=None):
    p=list(map(F,cfg["model"]["old_probabilities"]));g=cfg["scope"]["group_size"]
    rows=[]
    if state is not None:state["results"]["counted_groups"]=rows
    for a in range(g+1):
        for b in range(g-a+1):
            n=[a,b,g-a-b];multiplicity=math.factorial(g)
            for k in n:multiplicity//=math.factorial(k)
            mass=F(multiplicity)
            for k,prob in zip(n,p):mass*=prob**k
            row={"counts":n,"ordered_multiplicity":multiplicity,"probability":str(mass)}
            rows.append(row)
            if state is not None:
                state["current_unit"]={"counted_group":n}
                state["counters"]["counted_completed"]+=1
    return rows


def softmax(theta):
    m=max(theta+[0.0]);e=[math.exp(v-m) for v in theta+[0.0]]
    z=math.fsum(e)
    return [v/z for v in e]


def point(cfg,name):
    p=[F(x) for x in cfg["model"][name+"_probabilities"]]
    return [math.log(float(p[i]/p[2])) for i in [0,1]]


def settings(cfg):
    rows=[]
    for r in cfg["comparison_recipes"]:
        rows.extend([{"id":r["name"]+"@"+p,"point":p,"recipe":r} for p in ["old","probe"]])
    for r in cfg["isolated_diagnostics_at_old"]:
        rows.append({"id":r["name"]+"@old","point":"old","recipe":dict(r,epsilon_low="1/5",epsilon_high="1/5",beta="0")})
    return rows


def group_statistics(rewards,epsilon):
    r=[F(x) for x in rewards];g=len(r)
    mean=sum(r,F(0))/g
    center=[x-mean for x in r];square=sum((x*x for x in center),F(0))
    pv=square/g;sv=square/(g-1);ps=math.sqrt(float(pv));ss=math.sqrt(float(sv))
    return {"mean":str(mean),"population_variance":str(pv),"sample_variance":str(sv),
            "population_std":ps,"sample_std":ss,"centered_exact":[str(x) for x in center],
            "loo_exact":[str(x*F(g,g-1)) for x in center],
            "advantages":{"centered":[float(x) for x in center],
                "loo":[float(x*F(g,g-1)) for x in center],
                "population_std_advantage":[float(x)/(ps+epsilon) for x in center],
                "sample_std_advantage":[float(x)/(ss+epsilon) for x in center]}}


def branch_values(cfg,counts,theta,recipe):
    g=sum(counts);mu=F(counts[0],g)
    centers=[1-mu,-mu,-mu];ep=float(F(cfg["statistics"]["epsilon"]))
    kind=recipe["advantage"]
    if kind=="centered":a=list(map(float,centers))
    elif kind=="loo":a=[float(x*F(g,g-1)) for x in centers]
    else:
        variance=mu*(1-mu)
        if kind=="sample_std_advantage":variance*=F(g,g-1)
        denominator=math.sqrt(float(variance))+ep
        a=[float(x)/denominator for x in centers]
    p=softmax(theta);old=list(map(lambda x:float(F(x)),cfg["model"]["old_probabilities"]))
    lens=[r["length"] for r in cfg["model"]["responses"]]
    total=sum(k*l for k,l in zip(counts,lens));width=cfg["model"]["max_response_length"]
    lo=1-float(F(recipe["epsilon_low"]));hi=1+float(F(recipe["epsilon_high"]))
    rows=[]
    for i in range(3):
        r=p[i]/old[i];ai=a[i]
        if ai>0:term=ai*min(r,hi);active=r<hi
        elif ai<0:term=ai*max(r,lo);active=r>lo
        else:term=0.0;active=False
        reducer=recipe["reducer"]
        if reducer=="sequence_token_mean":weight=1/(g*lens[i])
        elif reducer=="group_token_mean":weight=1/total
        elif reducer=="fixed_length_mean":weight=1/(g*width)
        else:weight=1/g
        grad=[(ai*r*((1 if i==j else 0)-p[j])*weight if active else 0.0) for j in [0,1]]
        rows.append({"ratio":r,"advantage":ai,"first_term":term,"weight":weight,
                     "objective":weight*(term+(lens[i]-1)*ai),"gradient":grad})
    return rows


def count_value(cfg,counts,theta,recipe):
    terms=branch_values(cfg,counts,theta,recipe)
    return {"objective":math.fsum(n*r["objective"] for n,r in zip(counts,terms)),
        "gradient":[math.fsum(n*r["gradient"][j] for n,r in zip(counts,terms)) for j in [0,1]]}


def aggregate(cfg,theta,recipe):
    records=[]
    for row in count_rows(cfg):
        records.append(dict(row,**count_value(cfg,row["counts"],theta,recipe)))
    return {"objective":math.fsum(float(F(r["probability"]))*r["objective"] for r in records),
            "gradient":[math.fsum(float(F(r["probability"]))*r["gradient"][j] for r in records) for j in [0,1]],
            "groups":records}


def group_structure(cfg,branches):
    names=cfg["model"]["branch_order"];responses={r["branch"]:r for r in cfg["model"]["responses"]}
    old=dict(zip(names,map(F,cfg["model"]["old_probabilities"])))
    width=cfg["model"]["max_response_length"]
    lens=[len(responses[b]["tokens"]) for b in branches]
    mass=F(1)
    for b in branches:mass*=old[b]
    rewards=[responses[b]["reward"] for b in branches]
    eps=float(F(cfg["statistics"]["epsilon"]))
    return {"id":"".join(branches),"branches":list(branches),
      "counts":[sum(x==b for x in branches) for b in names],"old_probability":str(mass),
      "lengths":lens,"rewards":rewards,
      "tokens":[responses[b]["tokens"]+["PAD"]*(width-lens[i]) for i,b in enumerate(branches)],
      "mask":[[int(t<l) for t in range(width)] for l in lens],
      "old_log_probability":[[math.log(float(old[b]))]+[0.0]*(width-1) for b in branches],
      "statistics":group_statistics(rewards,eps)}


def token_detail(cfg,group,theta,recipe):
    values=branch_values(cfg,group["counts"],theta,recipe)
    names=cfg["model"]["branch_order"];width=cfg["model"]["max_response_length"]
    ratios=[];terms=[];weights=[];grads=[]
    for b,l in zip(group["branches"],group["lengths"]):
        r=values[names.index(b)]
        ratios.append([r["ratio"]]+[1.0]*(width-1))
        terms.append([r["first_term"]]+[r["advantage"]]*(l-1)+[0.0]*(width-l))
        weights.append([r["weight"]]*l+[0.0]*(width-l))
        grads.append([r["gradient"]]+[[0.0,0.0] for _ in range(width-1)])
    overall=count_value(cfg,group["counts"],theta,recipe)
    return {"id":group["id"],"objective":overall["objective"],"gradient":overall["gradient"],
            "ratios":ratios,"terms":terms,"weights":weights,"weighted_token_gradients":grads}


def exact_centered_means(cfg):
    p=list(map(F,cfg["model"]["old_probabilities"]));ls=[r["length"] for r in cfg["model"]["responses"]]
    scores=[[F(int(i==j))-p[j] for j in [0,1]] for i in range(3)]
    g=cfg["scope"]["group_size"]
    kinds=["sequence_sum_mean","loo","sequence_token_mean","group_token_mean","fixed_length_mean"]
    totals={k:[F(0),F(0)] for k in kinds}
    for group in count_rows(cfg):
        ns=group["counts"];mu=F(ns[0],g);advantages=[1-mu,-mu,-mu]
        n=sum(n*l for n,l in zip(ns,ls));mass=F(group["probability"])
        for kind in kinds:
            for j in [0,1]:
                value=F(0)
                for i in range(3):
                    divisor={"sequence_sum_mean":g,"loo":g-1,"sequence_token_mean":g*ls[i],
                             "group_token_mean":n,"fixed_length_mean":g*5}[kind]
                    value+=F(ns[i],divisor)*advantages[i]*scores[i][j]
                totals[kind][j]+=mass*value
    true=[p[0]*(1-p[0]),-p[0]*p[1]]
    return {"true_gradient":[str(x) for x in true],
            "means":{k:[str(x) for x in v] for k,v in totals.items()},
            "determinants_vs_true":{k:str(v[0]*true[1]-v[1]*true[0]) for k,v in totals.items()}}


# Once per process, the four fixed coordinates. Audit reuses this immutable cache.
_FD_CACHE={}
def finite_reference(cfg,state=None):
    import copy
    import json
    key=json.dumps(cfg,sort_keys=True,separators=(",",":"))
    if key in _FD_CACHE:return copy.deepcopy(_FD_CACHE[key])
    recipes={r["name"]:r for r in cfg["comparison_recipes"]}
    h=float(F(cfg["finite_differences"]["step"]));rows=[]
    if state is not None:state["results"]["finite_differences"]=rows
    for spec in cfg["finite_differences"]["coordinates"]:
        row=dict(spec,step=h,status="started");rows.append(row)
        if state is not None:state["counters"]["fd_coordinates_started"]+=1
        base=point(cfg,spec["point"]);j=["z_A","z_B"].index(spec["coordinate"])
        recipe=recipes[spec["objective"]]
        for side,sign in [("plus",1),("minus",-1)]:
            theta=base.copy();theta[j]+=sign*h
            partial={"side":side,"coordinate":dict(spec),"completed_count_groups":[]}
            if state is not None:
                state["available_partial"]=partial
                state["counters"]["fd_evaluations_started"]+=1
            for count in count_rows(cfg):
                value=count_value(cfg,count["counts"],theta,recipe)
                partial["completed_count_groups"].append(dict(count,**value))
                if state is not None:state["current_unit"]={"fd":dict(spec),"side":side,"counts":count["counts"]}
            row[side]=math.fsum(float(F(r["probability"]))*r["objective"] for r in partial["completed_count_groups"])
            if state is not None:state["counters"]["fd_evaluations_completed"]+=1
        row["derivative"]=(row["plus"]-row["minus"])/(2*h)
        row["analytic"]=aggregate(cfg,base,recipe)["gradient"][j]
        row["absolute_error"]=abs(row["derivative"]-row["analytic"]);row["status"]="completed"
        if state is not None:
            state["counters"]["fd_coordinates_completed"]+=1
            state["available_partial"]=None
    _FD_CACHE[key]=copy.deepcopy(rows)
    return rows

