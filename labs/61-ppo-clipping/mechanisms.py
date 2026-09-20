"""Original float64 tensor implementation. Fixed probes, no optimizer or sampling."""
from fractions import Fraction as Q
import math
import torch


def tensor(values):
    return torch.tensor(values,dtype=torch.float64)


def raw_model(theta,x,actions,old_logp,adv,valid):
    z=theta[0]+theta[1]*x
    p=torch.sigmoid(z)
    lp=torch.where(actions.bool(),torch.nn.functional.logsigmoid(z),
                   torch.nn.functional.logsigmoid(-z))
    ratio=torch.exp(lp-old_logp.detach())
    fixed_adv=adv.detach()
    raw=ratio*fixed_adv
    bounded=ratio.clamp(.8,1.2)*fixed_adv
    terms=torch.minimum(raw,bounded)
    loss=-(terms*valid).sum()/valid.sum()
    return loss,dict(probability_a=p,log_probability=lp,old_log_probability=old_logp.detach(),
                     ratio=ratio,unclipped=raw,bounded=bounded,objective_terms=terms)


def compute(fixture,counter):
    torch.set_num_threads(1)
    packed=fixture["packed"]
    x=tensor(packed["x"]);actions=torch.tensor(packed["action_A_is_one"])
    adv=tensor(packed["advantages"]);valid=tensor(packed["valid"])
    old_logp=torch.full_like(x,math.log(.5)).detach().clone()
    def grad(loss,inputs,**kwargs):
        counter["autograd_calls"]+=1
        if counter["autograd_calls"]>5:raise RuntimeError("Exceeded fixed autograd budget")
        return torch.autograd.grad(loss,inputs,**kwargs)
    snapshots=[("old_point",[0.,0.]),("inside",[.1,-.1]),("mixed",[math.log(3),math.log(3)])]
    rows=[]
    for name,values in snapshots:
        theta=tensor(values).requires_grad_()
        loss,arr=raw_model(theta,x,actions,old_logp,adv,valid)
        gradient=grad(loss,theta)[0]
        ratio=arr["ratio"].detach()
        out=((ratio<.8)|(ratio>1.2))&valid.bool()
        plateau=(((adv>0)&(ratio>1.2))|((adv<0)&(ratio<.8)))&valid.bool()
        context=tensor([-1,0,1])
        p=torch.sigmoid(theta.detach()[0]+theta.detach()[1]*context)
        q=torch.full_like(p,.5);ref=torch.full_like(p,.25)
        d=(q*(q/p).log()+(1-q)*((1-q)/(1-p)).log()).mean().item()
        h=-(p*p.log()+(1-p)*torch.log1p(-p)).mean().item()
        rkl=(p*(p/ref).log()+(1-p)*((1-p)/(1-ref)).log()).mean().item()
        sample=((old_logp-arr["log_probability"].detach())*valid).sum().item()/6
        rows.append({"name":name,"parameters":values,"shape":[2,4],"valid_count":6,
            **{k:v.detach().tolist() for k,v in arr.items()},
            "outside":out.tolist(),"plateau":plateau.tolist(),
            "loss":loss.item(),"loss_gradient":gradient.tolist(),
            "clip_fraction":out.sum().item()/6,"plateau_fraction":plateau.sum().item()/6,
            "diagnostics":{"full_old_current_kl":d,"sampled_k1":sample,"entropy":h,
                "full_current_reference_kl":rkl,"exceeds_1_5_target":d>.015}})

    # Two extra autograd calls, no steps. This is the plateau pair at x=0.
    theta=tensor([math.log(3),math.log(3)]).requires_grad_()
    _,arr=raw_model(theta,x,actions,old_logp,adv,valid)
    plateau_loss=-(arr["objective_terms"][0,2]+arr["objective_terms"][1,0])/6
    plateau_gradient=grad(plateau_loss,theta)[0]
    objective_gradient=[-g for g in rows[2]["loss_gradient"]]
    derivative=.75*.25*objective_gradient[0]
    theta=tensor([math.log(3),math.log(3)]).requires_grad_()
    old_leaf=old_logp.clone().requires_grad_();adv_leaf=adv.clone().requires_grad_()
    loss,_=raw_model(theta,x,actions,old_leaf,adv_leaf,valid)
    parameter_grad,old_grad,adv_grad=grad(loss,(theta,old_leaf,adv_leaf),allow_unused=True)

    # Fraction implementation uses min/clamp; scalar oracle uses closed cases.
    table=[]
    for a in fixture["scalar_advantages"]:
        for pair in fixture["scalar_ratios"]:
            r=Q(*pair);bounded=min(max(r,Q(4,5)),Q(6,5))*a;raw=r*a
            simplified=a*min(r,Q(6,5)) if a>0 else a*max(r,Q(4,5))
            table.append({"advantage":str(a),"ratio":str(r),"raw":str(raw),
                "bounded":str(bounded),"minimum":str(min(raw,bounded)),"piecewise":str(simplified)})
    # These are exact one-sided slopes of the scalar piecewise formula.
    scalar={"table":table,
        "zero_advantage":[{"ratio":str(Q(*r)),"value":"0"} for r in fixture["zero_advantage_ratios"]],
        "one_sided_slopes":[
            {"advantage":"2","ratio":"4/5","left":"2","right":"2","differentiable":True},
            {"advantage":"2","ratio":"6/5","left":"2","right":"0","differentiable":False},
            {"advantage":"-2","ratio":"4/5","left":"0","right":"-2","differentiable":False},
            {"advantage":"-2","ratio":"6/5","left":"-2","right":"-2","differentiable":True}],
        "clip_only_wrong":[{"advantage":"2","ratio":"1/2","correct":"1","wrong":"8/5"},
                           {"advantage":"-2","ratio":"3/2","correct":"-3","wrong":"-12/5"}],
        "aggregate_min_wrong":{"elementwise_sum":"-3/5","min_after_sums":"0"}}
    hard=[]
    for pair in fixture["hard_bound_counterexample"]["current_p"]:
        p=float(Q(*pair));r=tensor([p/.5,(1-p)/.5]);a=tensor([1,-1])
        objective=torch.minimum(r*a,r.clamp(.8,1.2)*a).mean().item()
        d=.5*math.log(.5/p)+.5*math.log(.5/(1-p))
        hard.append({"p":p,"ratios":r.tolist(),"objective":objective,"full_old_current_kl":d})
    counters={"hard_bound":hard,
        "negative_sample":{"k1":math.log(.5/.75),"full_kl":.5*math.log(.5/.75)+.5*math.log(.5/.25)},
        "reference_roles":{"old_parameters":[0.,0.],"current_parameters":[0.,0.],
            "reference_parameters":[-math.log(3),0.],"ratio":1.,"old_current_kl":0.,
            "current_reference_kl":.5*math.log(.5/.25)+.5*math.log(.5/.75)}}
    return {"points":rows,"scalar":scalar,"counterexamples":counters,
        "shared_plateau":{"self_loss_gradient":plateau_gradient.tolist(),
            "total_objective_gradient":objective_gradient,"probability_directional_derivative":derivative},
        "detach":{"old_log_probability_gradient":None if old_grad is None else old_grad.tolist(),
            "advantage_gradient":None if adv_grad is None else adv_grad.tolist(),"parameter_gradient":parameter_grad.tolist()},
        "roles":{"old_parameters":[0.,0.],"old_log_probability":math.log(.5),
            "reference_parameters":[-math.log(3),0.],"advantage_normalization":"none"},
        "budget":{"autograd_calls":counter["autograd_calls"],"optimizer_steps":0,"critic_fit_steps":0,"rollout_samples":0}}
