"""Independent scalar/closed-form PPO oracle. No tensor implementation imports."""
from fractions import Fraction as Q
from functools import lru_cache
import math

SHAPE=(2,4)
XS=[[-1,-1,0,0],[0,1,1,0]]
ACTIONS=[[1,0,1,0],[0,1,0,0]]
ADV=[[2,-2,2,0],[-2,-1,1,0]]
VALID=[[1,1,1,0],[1,1,1,0]]
SNAPSHOTS=[("old_point",[0.,0.]),("inside",[.1,-.1]),
           ("mixed",[math.log(3),math.log(3)])]


def probability(z):
    return 1/(1+math.exp(-z))


def selected_log_probability(z,a):
    return -math.log1p(math.exp(-z)) if a else -math.log1p(math.exp(z))


def piece(ratio,adv):
    if adv>0:return adv*min(ratio,1.2)
    if adv<0:return adv*max(ratio,.8)
    return 0.


def active(ratio,adv):
    return (adv>0 and ratio<1.2) or (adv<0 and ratio>.8)


def kl(old,new):
    return old*math.log(old/new)+(1-old)*math.log((1-old)/(1-new))


def point(name,theta):
    keys=["probability_a","log_probability","old_log_probability","ratio",
          "unclipped","bounded","objective_terms","outside","plateau"]
    arrays={key:[] for key in keys}
    grad=[0.,0.]
    loss=0.;outside=plateaus=0
    for row in range(2):
        cells={key:[] for key in keys}
        for column in range(4):
            x,a,adv,valid=XS[row][column],ACTIONS[row][column],ADV[row][column],VALID[row][column]
            p=probability(theta[0]+theta[1]*x)
            lp=math.log(p if a else 1-p)
            ratio=(p if a else 1-p)/.5
            raw=ratio*adv
            bounded=min(max(ratio,.8),1.2)*adv
            term=piece(ratio,adv)
            out=bool(valid and (ratio<.8 or ratio>1.2))
            plateau=bool(valid and ((adv>0 and ratio>1.2) or (adv<0 and ratio<.8)))
            loss-=valid*term/6
            if valid and active(ratio,adv):
                d=-adv*ratio*(a-p)/6
                grad[0]+=d;grad[1]+=d*x
            values=[p,lp,math.log(.5),ratio,raw,bounded,term,out,plateau]
            for key,value in zip(keys,values):cells[key].append(value)
            outside+=int(out);plateaus+=int(plateau)
        for key in keys:arrays[key].append(cells[key])
    probs=[probability(theta[0]+theta[1]*x) for x in [-1,0,1]]
    full_kl=sum(kl(.5,p) for p in probs)/3
    entropy=sum(-p*math.log(p)-(1-p)*math.log1p(-p) for p in probs)/3
    sampled=sum(VALID[i][j]*(math.log(.5)-arrays["log_probability"][i][j])
                for i in range(2) for j in range(4))/6
    reference=sum(kl(p,.25) for p in probs)/3
    return {"name":name,"parameters":list(theta),"shape":[2,4],"valid_count":6,
            **arrays,"loss":loss,"loss_gradient":grad,"clip_fraction":outside/6,
            "plateau_fraction":plateaus/6,
            "diagnostics":{"full_old_current_kl":full_kl,"sampled_k1":sampled,
                "entropy":entropy,"full_current_reference_kl":reference,
                "exceeds_1_5_target":full_kl>.015}}


def fixed_loss(theta):
    total=0.
    for i in range(2):
        for j in range(4):
            if VALID[i][j]:
                lp=selected_log_probability(theta[0]+theta[1]*XS[i][j],ACTIONS[i][j])
                total-=piece(math.exp(lp-math.log(.5)),ADV[i][j])/6
    return total


@lru_cache(maxsize=1)
def differences():
    rows=[];h=1e-6
    for name,theta in SNAPSHOTS:
        gradient=point(name,theta)["loss_gradient"]
        for k in range(2):
            plus=theta.copy();minus=theta.copy()
            plus[k]+=h;minus[k]-=h
            derivative=(fixed_loss(plus)-fixed_loss(minus))/(2*h)
            rows.append({"snapshot":name,"coordinate":k,"h":h,
                "derivative":derivative,"analytic":gradient[k],
                "absolute_error":abs(derivative-gradient[k])})
    return rows


def scalar_cases():
    rows=[]
    for adv in [Q(2),Q(-2)]:
        for r in [Q(1,2),Q(4,5),Q(1),Q(6,5),Q(3,2)]:
            raw=r*adv
            clipped=min(max(r,Q(4,5)),Q(6,5))*adv
            simplified=adv*min(r,Q(6,5)) if adv>0 else adv*max(r,Q(4,5))
            rows.append({"advantage":str(adv),"ratio":str(r),"raw":str(raw),
                         "bounded":str(clipped),"minimum":str(min(raw,clipped)),
                         "piecewise":str(simplified)})
    return {"table":rows,
        "zero_advantage":[{"ratio":"1/2","value":"0"},{"ratio":"3/2","value":"0"}],
        "one_sided_slopes":[
            {"advantage":"2","ratio":"4/5","left":"2","right":"2","differentiable":True},
            {"advantage":"2","ratio":"6/5","left":"2","right":"0","differentiable":False},
            {"advantage":"-2","ratio":"4/5","left":"0","right":"-2","differentiable":False},
            {"advantage":"-2","ratio":"6/5","left":"-2","right":"-2","differentiable":True}],
        "clip_only_wrong":[{"advantage":"2","ratio":"1/2","correct":"1","wrong":"8/5"},
                           {"advantage":"-2","ratio":"3/2","correct":"-3","wrong":"-12/5"}],
        "aggregate_min_wrong":{"elementwise_sum":"-3/5","min_after_sums":"0"}}


def counterexamples():
    hard=[]
    for p in [.6,.99]:
        objective=(min(2*p,1.2)-max(2*(1-p),.8))/2
        hard.append({"p":p,"ratios":[2*p,2*(1-p)],"objective":objective,
                     "full_old_current_kl":kl(.5,p)})
    return {"hard_bound":hard,
        "negative_sample":{"k1":math.log(.5/.75),"full_kl":kl(.5,.75)},
        "reference_roles":{"old_parameters":[0.,0.],"current_parameters":[0.,0.],
                           "reference_parameters":[-math.log(3),0.],
                           "ratio":1.,"old_current_kl":0.,"current_reference_kl":kl(.5,.25)}}


def expected():
    points=[point(name,theta) for name,theta in SNAPSHOTS]
    mixed=points[2]
    return {"points":points,"scalar":scalar_cases(),"counterexamples":counterexamples(),
            "shared_plateau":{"self_loss_gradient":[0.,0.],
                "total_objective_gradient":[-g for g in mixed["loss_gradient"]],
                "probability_directional_derivative":Q(41,800)},
            "detach":{"old_log_probability_gradient":None,"advantage_gradient":None,
                      "parameter_gradient":mixed["loss_gradient"]},
            "roles":{"old_parameters":[0.,0.],"old_log_probability":math.log(.5),
                     "reference_parameters":[-math.log(3),0.],"advantage_normalization":"none"},
            "budget":{"autograd_calls":5,"optimizer_steps":0,"critic_fit_steps":0,"rollout_samples":0}}
