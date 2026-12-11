"""Original CPU scalar experiment: importance weights are not just forward values.

No model, tokenizer, sampler, upstream framework, or network is used.
All objectives below are MAXIMIZED. A training loss would negate them.
"""
from __future__ import annotations

if not __debug__:
    raise SystemExit("Checks require assertions. Run without -O, -OO or PYTHONOPTIMIZE.")

import argparse, hashlib, json, math, platform
from pathlib import Path
import torch

MODES = ('ratio', 'hard_detach', 'hard_literal', 'ppo', 'cispo')
RATIOS = (0.5, 0.7, 0.8, 0.9, 1.0, 1.28, 1.4, 2.0)
LOW, HIGH = 0.8, 1.28

def sigmoid(x):
    return 1 / (1 + math.exp(-x))

def oracle(mode, p, ratio, advantage):
    inside = LOW < ratio < HIGH
    clipped = min(HIGH, max(LOW, ratio))
    g = 1 - p
    if mode == 'ratio':
        return ratio * advantage, ratio * advantage * g
    if mode in ('hard_detach', 'hard_literal'):
        w = ratio if inside else 0.0
        return w * advantage * math.log(p), w * advantage * g * (1 + math.log(p) if mode == 'hard_literal' else 1)
    if mode == 'cispo':
        return clipped * advantage * math.log(p), clipped * advantage * g
    active = ratio <= HIGH if advantage > 0 else ratio >= LOW
    return min(ratio * advantage, clipped * advantage), ratio * advantage * g if active else 0.0

def finite_objective(mode, z, base_p, base_ratio, advantage):
    p = sigmoid(z)
    r = base_ratio * p / base_p
    if mode == 'ratio':
        return r * advantage
    if mode == 'ppo':
        return min(r * advantage, min(HIGH, max(LOW, r)) * advantage)
    if mode == 'hard_literal':
        return (r if LOW < r < HIGH else 0) * advantage * math.log(p)
    # Freeze the numerical weight at the reference point for a stop-gradient
    # derivative. Recomputing it in each finite-difference evaluation would test
    # the literal objective instead of the detached local surrogate.
    w = min(HIGH, max(LOW, base_ratio)) if mode == 'cispo' else (base_ratio if LOW < base_ratio < HIGH else 0)
    return w * advantage * math.log(p)

def scalar_case(mode, p, ratio, advantage, lr):
    q = p / ratio
    assert 0 < q < 1
    z0 = math.log(p / (1 - p))
    z = torch.tensor(z0, dtype=torch.float64, requires_grad=True)
    logp = torch.nn.functional.logsigmoid(z)
    # Stable reference-centered ratio; at z=z0 it is EXACTLY the fixture ratio.
    # Algebraically p_theta/q, with fixed q=p0/ratio0. This lets the boundary
    # cases test < versus <= without exp(log(r)) rounding across the threshold.
    r = ratio * torch.exp(logp - logp.detach())
    # logp.detach() here captures a fixed reference VALUE for this one backward.
    # It does not remove the numerator derivative. The finite oracle holds p0 fixed.
    clamp = r.clamp(LOW, HIGH)
    hard = torch.where((r > LOW) & (r < HIGH), r, torch.zeros_like(r))
    if mode == 'ratio':
        objective = r * advantage
    elif mode == 'hard_detach':
        objective = hard.detach() * advantage * logp
    elif mode == 'hard_literal':
        objective = hard * advantage * logp
    elif mode == 'cispo':
        objective = clamp.detach() * advantage * logp
    else:
        objective = torch.minimum(r * advantage, clamp * advantage)
    objective.backward()
    value, gradient = float(objective.detach()), float(z.grad)
    expected_value, expected_gradient = oracle(mode, p, ratio, advantage)
    assert math.isclose(value, expected_value, abs_tol=1e-12)
    assert math.isclose(gradient, expected_gradient, abs_tol=1e-12)
    fd = None
    if ratio not in (LOW, HIGH):
        h = 1e-5
        fd = (finite_objective(mode, z0+h, p, ratio, advantage)-finite_objective(mode, z0-h, p, ratio, advantage))/(2*h)
        assert math.isclose(gradient, fd, rel_tol=1e-8, abs_tol=1e-9), (mode, p, ratio, gradient, fd)
    with torch.no_grad():
        z.add_(lr * z.grad)
    return dict(mode=mode, p=p, rollout_probability=q, ratio=ratio, advantage=advantage,
                objective=value, gradient=gradient, analytic_gradient=expected_gradient,
                finite_difference=fd, finite_difference_scope='frozen_weight_local_surrogate' if mode in ('hard_detach','cispo') else 'ordinary_objective',
                after_one_ascent_step=float(z.detach().sigmoid()), boundary=ratio in (LOW,HIGH))

def trace_checks():
    # Two ORIGINAL toy segmentations with the same visible text, not GLM IDs.
    vocabulary = {1:'a', 2:'b', 3:'ab', 4:'!'}
    sampled, retokenized = [1,2,4], [3,4]
    decode = lambda ids: ''.join(vocabulary[i] for i in ids)
    assert decode(sampled) == decode(retokenized) == 'ab!'
    sampled_action_mask = [1,1,0]  # last item is an observation in this toy
    rollout_logprobs = [-1.0,-1.4,None]
    assert len(sampled) == len(sampled_action_mask) == len(rollout_logprobs)
    assert len(retokenized) != len(rollout_logprobs)
    versions, current, tau = [5,7,9], 10, 4
    assert current-versions[0] > tau and current-versions[-1] <= tau
    equality_kept = current-6 <= tau
    # One possible deterministic completion; the paper does not specify WHICH
    # valid sample is duplicated. Compare unique records with padded count.
    valid_rewards = [1.0,0.0,0.0]
    padded = valid_rewards + [valid_rewards[0]]
    centered_before = [x-sum(valid_rewards)/3 for x in valid_rewards]
    centered_after = [x-sum(padded)/4 for x in padded]
    assert sum(centered_after)==0 and math.isclose(sum(centered_before),0,abs_tol=1e-15)
    assert sum(valid_rewards)/3 != sum(padded)/4
    return dict(toy_tokens=dict(sampled=sampled,retokenized=retokenized,text=decode(sampled),
                                action_mask=sampled_action_mask,rollout_logprobs=rollout_logprobs),
                staleness=dict(versions=versions,current=current,tau=tau,drop_using_oldest=True,
                               would_keep_using_latest=True,equality_kept=equality_kept),
                group=dict(target=4,valid_unique=3,rows_after_padding=4,rewards_before=valid_rewards,
                           rewards_after=padded,advantages_before=centered_before,advantages_after=centered_after,
                           exactly_half_valid_drops=(2<=4/2)))

def run(lr):
    rows=[scalar_case(mode,p,r,a,lr) for p in (0.1,0.4) for r in RATIOS for a in (-1.0,1.0) for mode in MODES]
    detached=next(x for x in rows if x['mode']=='hard_detach' and x['p']==0.1 and x['ratio']==1 and x['advantage']==1)
    literal=next(x for x in rows if x['mode']=='hard_literal' and x['p']==0.1 and x['ratio']==1 and x['advantage']==1)
    assert detached['objective']==literal['objective']
    assert detached['gradient']>0>literal['gradient']
    return dict(schema_version=1,scope='original_scalar_CPU_not_GLM_training',maximize_objective=True,
                epsilon_low=0.2,epsilon_high=0.28,thresholds_origin='chosen_teaching_fixture_not_paper_agent_hyperparameters',
                learning_rate=lr,counts=dict(scalar_backward=160,scalar_updates=160,finite_differences=120,
                                             boundary_autograd_checks=40,model_runs=0,sampled_rollouts=0),
                counterexample=dict(detached=detached,literal=literal),rows=rows,trace_checks=trace_checks())

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--lr',type=float,default=0.01)
    args=parser.parse_args()
    if not math.isfinite(args.lr) or not 0<args.lr<=0.1:
        parser.error('--lr must be finite and in (0, 0.1]')
    if args.out.exists():
        parser.error('--out already exists; use a new result directory')
    torch.set_num_threads(1)
    result=run(args.lr)
    args.out.mkdir(parents=True)
    blob=(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    (args.out/'results.json').write_bytes(blob)
    provenance=dict(python=platform.python_version(),torch=torch.__version__,device='cpu',dtype='float64',
                    script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    results_sha256=hashlib.sha256(blob).hexdigest(),**result['counts'])
    (args.out/'provenance.json').write_bytes((json.dumps(provenance,indent=2)+'\n').encode())
    print(json.dumps(provenance))

if __name__=='__main__':main()
