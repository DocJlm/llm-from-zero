"""Original tensor mechanisms; no optimizer, environment, random draws or network."""
from fractions import Fraction as F
import math
import torch


def number(pair):
    return F(*pair)


def tensor(data):
    return torch.tensor(data, dtype=torch.float64)


def advantages(reward, value, next_value, bootstrap, trace, gamma, lam, valid=None):
    """All inputs [B,T]; current/next values align to the same transition."""
    if valid is None:
        valid = torch.ones_like(reward)
    with torch.no_grad():
        delta = (reward + gamma * bootstrap * next_value - value) * valid
        result = torch.zeros_like(delta)
        carry = torch.zeros(reward.shape[0], dtype=reward.dtype)
        for t in range(reward.shape[1] - 1, -1, -1):
            carry = (delta[:, t] + gamma * lam * trace[:, t] * carry) * valid[:, t]
            result[:, t] = carry
    return delta, result


def tree(fixture, gamma, lam, errors):
    p, qa, qb = [float(number(x)) for x in fixture["probability_a"]]
    actions = tensor([[int(c == "A") for c in row] for row in fixture["paths"]])
    probabilities = tensor([p * qa, p * (1-qa), (1-p) * qb, (1-p) * (1-qb)])
    values = [1/3 + gamma, 2., .5]
    values = [v + float(number(e)) for v, e in zip(values, errors)]
    # torch.where(condition, two Python scalars) otherwise uses default float32.
    child = tensor([values[1] if path[0] == "A" else values[2] for path in fixture["paths"]])
    current = torch.stack((torch.full_like(child, values[0]), child), dim=1)
    nxt = torch.stack((child, torch.zeros_like(child)), dim=1)
    boundary = tensor([[1,0]] * 4)
    delta, adv = advantages(tensor(fixture["rewards"]), current, nxt, boundary, boundary, gamma, lam)
    gradients = torch.zeros((4,3), dtype=torch.float64)
    gradients[:, 0] = (actions[:, 0] - p) * adv[:, 0]
    gradients[:, 1] = actions[:, 0] * (actions[:, 1] - qa) * adv[:, 1]
    gradients[:, 2] = (1-actions[:, 0]) * (actions[:, 1] - qb) * adv[:, 1]
    mean = (probabilities[:, None] * gradients).sum(0)
    weighted = gradients * tensor([1, gamma, gamma])
    return {
        "probabilities": probabilities.tolist(), "values": values,
        "delta": delta.tolist(), "advantage": adv.tolist(),
        "gradient_samples": gradients.tolist(), "mean_no_time_weight": mean.tolist(),
        "mean_start_discounted": (probabilities[:, None] * weighted).sum(0).tolist(),
        "root_variance": (probabilities * (gradients[:,0]-mean[0]).square()).sum().item(),
    }


def baselines(fixture):
    p, qa, qb = map(number, fixture["probability_a"])
    masses = [p*qa,p*(1-qa),(1-p)*qb,(1-p)*(1-qb)]
    reward = list(map(lambda row: F(sum(row)), fixture["rewards"]))
    score = [1-p,1-p,-p,-p]
    rows = []
    for b in map(number, fixture["baselines"]):
        g = [(r-b)*s for r,s in zip(reward,score)]
        mean = sum(m*x for m,x in zip(masses,g))
        second = sum(m*x*x for m,x in zip(masses,g))
        rows.append({"baseline":str(b), "samples":list(map(str,g)), "mean":str(mean), "second_moment":str(second), "variance":str(second-mean*mean)})
    pair_rows = []
    for i, left in enumerate(fixture["paths"]):
        for j, right in enumerate(fixture["paths"]):
            avg = (reward[i]+reward[j])/2
            pair_rows.append({"paths":[left,right], "probability":str(masses[i]*masses[j]),
                "self_mean":str((score[i]*(reward[i]-avg)+score[j]*(reward[j]-avg))/2),
                "leave_one_out":str((score[i]*(reward[i]-reward[j])+score[j]*(reward[j]-reward[i]))/2)})
    return {"rows":rows,"pairs":pair_rows,
        "self_mean_expectation":str(sum(F(r["probability"])*F(r["self_mean"]) for r in pair_rows)),
        "leave_one_out_expectation":str(sum(F(r["probability"])*F(r["leave_one_out"]) for r in pair_rows)),
        "per_sample_fit_expectation":"0"}


def boundaries(fixture):
    cfg = fixture["boundary"]
    gamma = float(number(cfg["gamma"]))
    values = [float(number(v)) for v in cfg["values"]]
    nxt = [float(number(v)) for v in cfg["next_values"]]
    rows = []
    for kind in ["terminal","truncated"]:
        for lam_q in fixture["lambdas"]:
            lam = float(number(lam_q))
            d,a = advantages(tensor([cfg["rewards"]]), tensor([values]), tensor([nxt]), tensor([cfg[kind+"_bootstrap"]]), tensor([cfg["trace"]]), gamma, lam)
            tail = gamma**2 * cfg[kind+"_bootstrap"][-1] * nxt[-1]
            far = [cfg["rewards"][0]+gamma*cfg["rewards"][1]+tail, cfg["rewards"][1]+gamma*cfg[kind+"_bootstrap"][-1]*nxt[-1]]
            rows.append({"kind":kind,"lambda":str(number(lam_q)),"delta":d[0].tolist(),"advantage":a[0].tolist(),"lambda_target":(tensor(values)+a[0]).tolist(),"farthest_target":far})
    c = fixture["concatenated"]
    current = [float(number(v)) for v in c["values"]]
    nexts = [float(number(v)) for v in c["next_values"]]
    joined = {}
    for name,boot,trace in [("correct",c["bootstrap"],c["trace"]),("wrong_zero_tail",[1,0,0],c["trace"]),("wrong_trace",c["bootstrap"],c["bootstrap"])]:
        d,a = advantages(tensor([c["rewards"]]),tensor([current]),tensor([nexts]),tensor([boot]),tensor([trace]),gamma,.8)
        joined[name] = {"delta":d[0].tolist(),"advantage":a[0].tolist()}
    # Explicitly retain the missing-mass counterexample, not as a valid estimator.
    wrong_mixture = (1-.8)*(-.05+.8*1.3)
    # The only approved padding extension: no additional valid transition.
    d,a = advantages(tensor([[1,2,0],[1,2,0]]),tensor([[1.5,.5,0]]*2),tensor([[.5,4,0]]*2),tensor([[1,0,0],[1,1,0]]),tensor([[1,0,0]]*2),gamma,.8,tensor([fixture["padding"]["valid"]]*2))
    return {"rows":rows,"joined":joined,"wrong_finite_mixture":wrong_mixture,"padding":{"delta":d.tolist(),"advantage":a.tolist(),"valid_count":int(tensor([fixture["padding"]["valid"]]*2).sum().item())}}


def actor_probe(fixture):
    p = [float(number(v)) for v in fixture["probability_a"]]
    z = tensor([math.log(q/(1-q)) for q in p]).requires_grad_()
    paths = fixture["fixed_paths"]
    actions = tensor([[int(c=="A") for c in path] for path in paths])
    states = torch.tensor([[0,1 if path[0]=="A" else 2] for path in paths], dtype=torch.long)
    reward_map = dict(zip(fixture["paths"],fixture["rewards"]))
    reward = tensor([reward_map[path] for path in paths])
    gamma,lam = float(number(fixture["actor_gamma"])),float(number(fixture["actor_lambda"]))
    old_values = tensor([1/3+gamma,2,.5])
    value = old_values[states]
    nxt = torch.stack((value[:,1],torch.zeros(len(paths),dtype=torch.float64)),dim=1)
    boundary = tensor([[1,0]]*len(paths))
    _,adv = advantages(reward,value,nxt,boundary,boundary,gamma,lam)
    selected = z[states]
    logp = actions * torch.nn.functional.logsigmoid(selected) + (1-actions) * torch.nn.functional.logsigmoid(-selected)
    weight = tensor([1,gamma])
    loss = -(logp*adv.detach()*weight).sum(1).mean()
    grad = torch.autograd.grad(loss,z)[0]
    return {"paths":paths,"logits":z.detach().tolist(),"states":states.tolist(),"actions":actions.tolist(),"rewards":reward.tolist(),"old_values":value.tolist(),"advantages":adv.tolist(),"log_probs":logp.detach().tolist(),"time_weights":weight.tolist(),"loss":loss.item(),"loss_gradient":grad.tolist(),"shape":list(adv.shape),"optimizer_steps":0}


def shared_probe(fixture):
    prob = float(number(fixture["shared_probe"]["probability_a"]))
    z = tensor(math.log(prob/(1-prob))).requires_grad_()
    logp = torch.nn.functional.logsigmoid(z)
    coefficient = fixture["shared_probe"]["reward"]-z
    stopped = -logp*coefficient.detach()
    attached = -logp*coefficient
    gs = torch.autograd.grad(stopped,z,retain_graph=True)[0]
    ga = torch.autograd.grad(attached,z)[0]
    return {"z":z.item(),"probability_a":prob,"coefficient":coefficient.item(),"stopped_gradient":gs.item(),"attached_gradient":ga.item(),"difference":(ga-gs).item(),"log_probability":logp.item(),"optimizer_steps":0}


def compute(fixture):
    torch.set_num_threads(fixture["threads"])
    rows=[]
    for gamma_q in fixture["gammas"]:
        for lam_q in fixture["lambdas"]:
            for name,errors in fixture["critic_errors"].items():
                rows.append({"gamma":str(number(gamma_q)),"lambda":str(number(lam_q)),"critic":name,**tree(fixture,float(number(gamma_q)),float(number(lam_q)),errors)})
    return {"baseline":baselines(fixture),"tree":rows,"boundary":boundaries(fixture),"actor":actor_probe(fixture),"shared":shared_probe(fixture)}
