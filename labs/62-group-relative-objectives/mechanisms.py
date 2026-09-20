"""Ordered finite groups and token-wise GRPO surrogates. Standard library only."""
from fractions import Fraction as Q
from itertools import product
import math


def stats(rewards, epsilon):
    if len(rewards)<2:raise ValueError("G must be at least two")
    if any(not math.isfinite(float(x)) for x in rewards):raise ValueError("Nonfinite reward")
    r=[Q(x) for x in rewards];g=len(r);mean=sum(r)/g
    centered=[x-mean for x in r];ss=sum(x*x for x in centered)
    sp=math.sqrt(float(ss/g));ssample=math.sqrt(float(ss/(g-1)))
    if epsilon<0 or (epsilon==0 and sp==0):raise ValueError("Undefined normalized advantage")
    return {"mean":str(mean),"population_variance":str(ss/g),"sample_variance":str(ss/(g-1)),
            "population_std":sp,"sample_std":ssample,
            "centered_exact":[str(x) for x in centered],
            "loo_exact":[str(g*x/(g-1)) for x in centered],
            "advantages":{"centered":list(map(float,centered)),
              "loo":[float(g*x/(g-1)) for x in centered],
              "population_std_advantage":[float(x)/(sp+epsilon) for x in centered],
              "sample_std_advantage":[float(x)/(ssample+epsilon) for x in centered]}}


def probabilities(theta):
    weights=[math.exp(theta[0]),math.exp(theta[1]),1.0]
    return [x/sum(weights) for x in weights]


def theta_for(cfg, point):
    p=list(map(Q,cfg["model"][point+"_probabilities"]))
    return [math.log(float(p[0]/p[2])),math.log(float(p[1]/p[2]))]


def ordered_groups(cfg, state):
    responses={r["branch"]:r for r in cfg["model"]["responses"]}
    names=cfg["model"]["branch_order"];g=cfg["scope"]["group_size"]
    old=dict(zip(names,map(Q,cfg["model"]["old_probabilities"])))
    width=cfg["model"]["max_response_length"];eps=float(Q(cfg["statistics"]["epsilon"]))
    output=state["results"]["ordered_groups"]=[]
    for index,branches in enumerate(product(names,repeat=g)):
        state["current_unit"]={"ordered_group":index}
        state["counters"]["ordered_started"]+=1
        lengths=[responses[b]["length"] for b in branches]
        rewards=[responses[b]["reward"] for b in branches]
        row={"id":"".join(branches),"branches":list(branches),
             "counts":[branches.count(b) for b in names],
             "old_probability":str(math.prod(old[b] for b in branches)),
             "lengths":lengths,"rewards":rewards,
             "tokens":[responses[b]["tokens"]+["PAD"]*(width-responses[b]["length"]) for b in branches],
             "mask":[[1]*n+[0]*(width-n) for n in lengths],
             "old_log_probability":[[math.log(float(old[b]))]+[0.0]*(width-1) for b in branches],
             "statistics":stats(rewards,eps)}
        output.append(row);state["counters"]["ordered_completed"]+=1
    return output


def definitions(cfg):
    definitions=[]
    for recipe in cfg["comparison_recipes"]:
        for point in ["old","probe"]:
            definitions.append({"id":recipe["name"]+"@"+point,"point":point,"recipe":dict(recipe)})
    for diagnostic in cfg["isolated_diagnostics_at_old"]:
        recipe=dict(diagnostic,epsilon_low="1/5",epsilon_high="1/5",beta="0")
        definitions.append({"id":diagnostic["name"]+"@old","point":"old","recipe":recipe})
    return definitions


def token_evaluation(group,cfg,theta,recipe):
    p=probabilities(theta);names=cfg["model"]["branch_order"]
    old=list(map(lambda s:float(Q(s)),cfg["model"]["old_probabilities"]))
    adv=group["statistics"]["advantages"][recipe["advantage"]]
    low=1-float(Q(recipe["epsilon_low"]));high=1+float(Q(recipe["epsilon_high"]))
    g=len(group["branches"]);n=sum(group["lengths"]);width=cfg["model"]["max_response_length"]
    objective=0.0;gradient=[0.0,0.0];ratios=[];terms=[];weights=[];token_gradients=[]
    for i,b in enumerate(group["branches"]):
        bi=names.index(b);length=group["lengths"][i];a=adv[i]
        divisor={"sequence_sum_mean":g,"sequence_token_mean":g*length,
                 "group_token_mean":n,"fixed_length_mean":g*width}[recipe["reducer"]]
        rr=[];tt=[];ww=[];gg=[]
        for t in range(width):
            valid=group["mask"][i][t]
            ratio=p[bi]/old[bi] if t==0 else 1.0
            raw=ratio*a;clipped=min(max(ratio,low),high)*a
            term=min(raw,clipped) if valid else 0.0
            active=not ((a>0 and ratio>high) or (a<0 and ratio<low))
            grad=[0.0,0.0]
            if valid and t==0 and active:
                grad=[a*ratio*((1.0 if bi==j else 0.0)-p[j])/divisor for j in range(2)]
            weight=1/divisor if valid else 0.0
            objective+=term*weight
            for j in range(2):gradient[j]+=grad[j]
            rr.append(ratio);tt.append(term);ww.append(weight);gg.append(grad)
        ratios.append(rr);terms.append(tt);weights.append(ww);token_gradients.append(gg)
    return {"id":group["id"],"objective":objective,"gradient":gradient,"ratios":ratios,
            "terms":terms,"weights":weights,"weighted_token_gradients":token_gradients}


def aggregate(groups,cfg,theta,recipe,entry,state=None):
    entry.update(theta=list(theta),current_probabilities=probabilities(theta),groups=[],objective=0.0,gradient=[0.0,0.0])
    for group in groups:
        if state is not None:
            state["current_unit"]={"evaluation":entry["id"],"group":group["id"]}
            state["counters"]["group_evaluations_started"]+=1
        row=token_evaluation(group,cfg,theta,recipe);entry["groups"].append(row)
        mass=float(Q(group["old_probability"]))
        entry["objective"]+=mass*row["objective"]
        for j in range(2):entry["gradient"][j]+=mass*row["gradient"][j]
        if state is not None:state["counters"]["group_evaluations_completed"]+=1
    return entry


def evaluate_all(cfg,state):
    output=state["results"]["evaluations"]=[]
    for definition in definitions(cfg):
        row={"id":definition["id"],"point":definition["point"],"recipe":definition["recipe"]}
        output.append(row)
        aggregate(state["results"]["ordered_groups"],cfg,theta_for(cfg,row["point"]),row["recipe"],row,state)
    return output


def finite_differences(cfg,state):
    # Finite differences use the independent counted objective, exactly four coordinates.
    import oracle
    return oracle.finite_reference(cfg,state)


def dynamic_flow(cfg,batches,max_batches,sink=None):
    spec=cfg["dynamic_batch_tape"];responses={r["branch"]:r for r in cfg["model"]["responses"]}
    records=[];kept=[];reason=None
    if sink is not None:sink.update(status="in-progress",groups=records)
    for batch_index in range(max_batches):
        if batch_index>=len(batches):
            reason="insufficient-data";break
        for group in batches[batch_index]:
            bs=group["branches"];k=sum(Q(responses[b]["reward"])==1 for b in bs)
            mixed=0<k<len(bs)
            row={"id":group["id"],"batch":batch_index+1,"branches":bs,
                 "correct_count":k,"response_count":len(bs),
                 "response_tokens":sum(responses[b]["length"] for b in bs),
                 "destination":"qualified-pending" if mixed else "rejected_homogeneous"}
            records.append(row)
            if mixed:kept.append(row)
        if len(kept)>=spec["target_retained_groups"]:break
    if len(kept)>=spec["target_retained_groups"]:
        used=kept[:spec["target_retained_groups"]];surplus=kept[spec["target_retained_groups"]:]
        for row in used:row["destination"]="used"
        for row in surplus:row["destination"]="dropped_qualified_surplus"
        status="complete";reason=None
    else:
        used=[];status="insufficient";reason=reason or "max-batches"
    def count(rows):
        return {"groups":len(rows),"responses":sum(r["response_count"] for r in rows),
                "response_tokens":sum(r["response_tokens"] for r in rows)}
    budgets={"generated":count(records)}
    for dest in ["used","rejected_homogeneous","dropped_qualified_surplus","qualified-pending"]:
        budgets[dest]=count([r for r in records if r["destination"]==dest])
    result={"status":status,"reason":reason,"groups":records,"budget":budgets,
            "used_ids":[r["id"] for r in used],"optimizer_steps":0}
    if sink is not None:sink.update(result)
    return result


def metadata(cfg,state):
    out=state["results"]["metadata"]={}
    da=cfg["dynamic_acceptance"];acceptance=[]
    out["acceptance"]=acceptance
    for pstr in da["answer_success_probabilities"]:
        p=Q(pstr);rows=[];total=Q(0)
        entry={"p":pstr,"patterns":rows,"acceptance":None};acceptance.append(entry)
        for pattern in product([0,1],repeat=4):
            mass=math.prod(p if x else 1-p for x in pattern);keep=0<sum(pattern)<4
            rows.append({"pattern":list(pattern),"probability":str(mass),"keep":keep})
            if keep:total+=mass
        entry["acceptance"]=str(total)
    priors=list(map(Q,da["prompt_class_probabilities"]))
    total=sum(w*Q(r["acceptance"]) for w,r in zip(priors,acceptance))
    out["overall_acceptance"]=str(total)
    out["retained_class_probabilities"]=[str(w*Q(r["acceptance"])/total) for w,r in zip(priors,acceptance)]
    out["ideal_unbounded_attempts"]=str(Q(cfg["dynamic_batch_tape"]["target_retained_groups"])/total)
    tape=cfg["dynamic_batch_tape"]["batches"]
    for key,batches,limit in [("flow",tape,2),("cap_failure",tape,1),("data_failure",tape[:1],2)]:
        out[key]={}
        dynamic_flow(cfg,batches,limit,out[key])
    multi=cfg["multiple_prompt_and_microbatch_reduction"]
    lens=multi["valid_token_counts"];values=list(map(Q,multi["synthetic_token_values_by_group"]))
    out["multi_prompt"]={"group_mean":str(sum(values)/len(values)),
        "token_mean":str(sum(n*v for n,v in zip(lens,values))/sum(lens)),
        "weighted_microbatch_mean":str(sum(Q(n,sum(lens))*v for n,v in zip(lens,values)))}
    ls=cfg["length_shaping_metadata"]
    penalties=[min(Q(0),Q(ls["soft_region_starts"]-n,ls["buffer_length"]))*Q(ls["penalty_factor"]) for n in ls["lengths"]]
    rewards=[Q(r)+v for r,v in zip(ls["base_correctness_scores"],penalties)]
    eps=float(Q(cfg["statistics"]["epsilon"]))
    kept=[r for r,m in zip(rewards,ls["truncation_loss_mask"]) if m]
    out["length"]={"penalties":list(map(str,penalties)),"rewards":list(map(str,rewards)),
       "acc_keep":len(set(ls["acc"]))>1,"reward_keep":len(set(rewards))>1,
       "statistics_before_mask":stats(rewards,eps),"statistics_after_deletion":stats(kept,eps),
       "mask":ls["truncation_loss_mask"],"truncation_flags":ls["truncation_flags"],
       "mask_loss_evaluated":False}
    ar=cfg["affine_reward_diagnostic"];base=list(map(Q,ar["base_rewards"]))
    scale=Q(ar["positive_scale"]);shift=Q(ar["shift"])
    out["affine"]={"base":stats(base,eps),"shift":stats([r+shift for r in base],eps),
        "scaled":stats([scale*r for r in base],eps),"base_zero_epsilon":stats(base,0.0),
        "scaled_zero_epsilon":stats([scale*r for r in base],0.0)}
    out["invalid_statistics"]=[]
    for name,args in [("G-one",([Q(1)],eps)),("nonfinite",([float("nan"),0],eps))]:
        try:stats(*args)
        except ValueError as error:out["invalid_statistics"].append({"name":name,"rejected":True,"message":str(error)})
        else:out["invalid_statistics"].append({"name":name,"rejected":False})
    return out
