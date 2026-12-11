"""Original, offline finite-distribution experiments; not a language-model benchmark."""
from __future__ import annotations

if not __debug__:
    raise SystemExit("Checks require assertions. Run without -O, -OO or PYTHONOPTIMIZE.")


import argparse
from collections import defaultdict
from fractions import Fraction as F
import hashlib
import itertools
import json
import math
from pathlib import Path
import platform
import random
import sys
import time


def simplex(denominator=8):
    return [tuple(F(x, denominator) for x in (a, b, denominator-a-b))
            for a in range(denominator+1) for b in range(denominator+1-a)]


def corrected(p, q):
    """Joint accepted mass and rejection correction, using exact rational arithmetic."""
    assert len(p) == len(q) and sum(p) == sum(q) == 1
    assert min(p) >= 0 and min(q) >= 0
    accepted = tuple(qi * min(F(1), pi/qi) if qi else F(0) for pi, qi in zip(p, q))
    rejected = 1-sum(accepted)
    residual_mass = tuple(max(F(0), pi-qi) for pi, qi in zip(p, q))
    assert sum(residual_mass) == rejected
    residual = tuple(x/rejected for x in residual_mass) if rejected else None
    output = tuple(a + (rejected*r if residual else 0) for a, r in
                   zip(accepted, residual or (F(0),)*len(p)))
    return accepted, rejected, residual, output


def delta_draft(q):
    chosen = max(range(len(q)), key=lambda i: q[i])  # first index breaks ties
    return tuple(F(i == chosen) for i in range(len(q)))


def exact_grid():
    rows = []
    for p, q in itertools.product(simplex(), repeat=2):
        a, reject, residual, out = corrected(p, q)
        assert out == p
        tv = sum(abs(pi-qi) for pi, qi in zip(p, q))/2
        assert sum(a) == 1-tv
        at, rt, _, ot = corrected(p, delta_draft(q))
        assert ot == p and sum(at) == p[max(range(3), key=lambda i: q[i])]
        rows.append({'p':p, 'q':q, 'rs_accept':sum(a), 'to_accept':sum(at),
                     'tv':tv, 'rs_reject':reject, 'rs_residual':residual})
    return rows


def target(prefix):
    if len(prefix) == 0:
        return F(9,10), F(1,10)
    if len(prefix) == 1:
        return (F(3,4), F(1,4)) if prefix[0] == 0 else (F(9,10), F(1,10))
    code = 2*prefix[0]+prefix[1]
    return F(code+1,5), 1-F(code+1,5)


def draft(prefix):
    if not prefix:
        return F(1,2), F(1,2)
    return (F(3,4), F(1,4)) if prefix[0] == 0 else (F(1,10), F(9,10))


def fill_target(prefix, mass, result):
    if len(prefix) == 3:
        result[prefix] += mass
        return
    for token, prob in enumerate(target(prefix)):
        fill_target(prefix+(token,), mass*prob, result)


def enumerate_block(mode='rs', wrong_bonus=False):
    """Enumerate each proposed chain, each accept/reject branch and its correction.

    After the block, direct target draws fill to three tokens. This lets variable
    block lengths be compared against the same fixed-length joint distribution.
    """
    result, length_mass = defaultdict(F), defaultdict(F)
    proposal = (lambda h: delta_draft(draft(h))) if mode == 'to' else draft
    for ys in itertools.product(range(2), repeat=2):
        proposal_mass = proposal(())[ys[0]] * proposal(ys[:1])[ys[1]]
        if not proposal_mass:
            continue
        active = proposal_mass
        for i, y in enumerate(ys):
            prefix = ys[:i]; p, q = target(prefix), proposal(prefix)
            accept = min(F(1), p[y]/q[y])
            if accept < 1:
                _, _, residual, _ = corrected(p, q)
                branch = active*(1-accept)
                length_mass[i] += branch
                assert residual is not None
                for token, prob in enumerate(residual):
                    fill_target(prefix+(token,), branch*prob, result)
            active *= accept
        length_mass[2] += active
        # The extra token must condition on BOTH accepted drafts.
        bonus = target(ys[:-1] if wrong_bonus else ys)
        for token, prob in enumerate(bonus):
            fill_target(ys+(token,), active*prob, result)
    assert sum(result.values()) == sum(length_mass.values()) == 1
    return result, length_mass


def exact_chain():
    reference = defaultdict(F); fill_target((), F(1), reference)
    rows = {}
    for mode in ['rs','to']:
        result, lengths = enumerate_block(mode)
        assert result == reference
        rows[mode] = {'joint':{' '.join(map(str,k)):v for k,v in sorted(result.items())},
                      'draft_length_mass':dict(sorted(lengths.items())),
                      'mean_accepted_drafts':sum(k*v for k,v in lengths.items()),
                      'mean_block_output':1+sum(k*v for k,v in lengths.items())}
    bad, _ = enumerate_block(wrong_bonus=True)
    mismatch = max(abs(bad[k]-reference[k]) for k in reference)
    assert mismatch > 0
    a1 = F(3,5)
    joint2 = F(1,2)*1 + F(1,10)*F(1,5)
    conditional2 = joint2/a1
    unconditional2 = F(1,2)*1 + F(1,2)*F(1,5)
    assert rows['rs']['mean_accepted_drafts'] == a1 + joint2
    rows['conditional_vs_marginal'] = {
        'a1':a1,'a2_given_first_accepted':conditional2,
        'a2_under_unfiltered_draft_prefixes':unconditional2,
        'correct_EL':a1+joint2,'wrong_product_of_marginals_EL':a1+a1*unconditional2}
    rows['wrong_bonus_max_joint_error'] = mismatch
    return rows


def gradient_experiments(lr):
    import torch
    rng = random.Random(132)
    rows=[]; fd_errors=[]; analytic_errors=[]
    for case in range(48):
        rawp=[rng.uniform(.1,1) for _ in range(3)]
        p=torch.tensor([x/sum(rawp) for x in rawp],dtype=torch.float64)
        z0=torch.tensor([rng.uniform(-2,2) for _ in range(3)],dtype=torch.float64)
        q0=z0.softmax(-1)
        assert float((p-q0).abs().min()) > 1e-5
        for name in ['ce','forward_kl','tv','reverse_kl']:
            def loss(z):
                logq=z.log_softmax(-1);q=logq.exp()
                if name=='ce': return -(p*logq).sum()
                if name=='forward_kl': return (p*(p.log()-logq)).sum()
                if name=='tv': return 1-torch.minimum(p,q).sum()
                return (q*(logq-p.log())).sum()
            z=z0.clone().requires_grad_();value=loss(z);value.backward()
            q=z.detach().softmax(-1)
            if name in ['ce','forward_kl']: analytic=q-p
            elif name=='tv':
                mask=(q<p).double();s=(q*mask).sum();analytic=q*(s-mask)
            else:
                ratio=q.log()-p.log();analytic=q*(ratio-(q*ratio).sum())
            fd=[]
            for i in range(3):
                offset=torch.zeros(3,dtype=torch.float64);offset[i]=1e-6
                fd.append(float((loss(z0+offset)-loss(z0-offset))/(2e-6)))
            ae=float((z.grad-analytic).abs().max())
            fe=float((z.grad-torch.tensor(fd,dtype=torch.float64)).abs().max())
            analytic_errors.append(ae);fd_errors.append(fe)
            assert ae<2e-12 and fe<2e-8
            updated=(z.detach()-lr*z.grad).softmax(-1)
            rows.append({'case':case,'objective':name,'p':p.tolist(),'q':q.tolist(),
                         'loss':float(value.detach()),'gradient':z.grad.tolist(),
                         'finite_difference':fd,'q_after_one_step':updated.tolist()})
    # Equal elements of minimum split gradients in this installed torch version.
    q=torch.tensor([.25,.25,.5],dtype=torch.float64,requires_grad=True)
    p=torch.tensor([.25,.5,.25],dtype=torch.float64)
    (1-torch.minimum(p,q).sum()).backward()
    assert q.grad.tolist()==[-.5,-1.,0.]
    equality={'p':p.tolist(),'q':q.detach().tolist(),'d_loss_d_q':q.grad.tolist(),
              'note':'probability-coordinate derivative; not the logit gradient'}
    # A rising logit need not mean a rising probability when all logits move.
    p=torch.tensor([.2,.75,.05],dtype=torch.float64)
    z=torch.tensor([.01,.7,.29],dtype=torch.float64).log().requires_grad_()
    q=z.softmax(-1);tv=1-torch.minimum(p,q).sum();tv.backward()
    newz=z.detach()-lr*z.grad;newq=newz.softmax(-1)
    assert newz[0]>z.detach()[0] and newq[0]<q.detach()[0]
    coupled={'p':p.tolist(),'q_before':q.detach().tolist(),'q_after':newq.tolist(),
             'logit0_change':float(newz[0]-z.detach()[0]),'gradient':z.grad.tolist()}
    zc=z.detach().clone().requires_grad_()
    raw=1-torch.minimum(p,zc.softmax(-1)).sum();raw.clamp(0,.1).backward()
    assert zc.grad.abs().sum()==0 and z.grad.abs().sum()>0
    clamp={'raw_loss':float(raw.detach()),'cap':.1,'gradient_when_clamped':zc.grad.tolist(),
           'unclamped_gradient':z.grad.tolist()}
    return {'rows':rows,'backward_calls':len(rows)+3,'one_step_logit_updates':len(rows)+1,
            'finite_difference_components':len(rows)*3,
            'max_analytic_error':max(analytic_errors),'max_fd_error':max(fd_errors),
            'equality':equality,'coupled_logits':coupled,'clamp':clamp,
            'torch_version':torch.__version__}


def counterexamples():
    entropy=lambda p:-sum(float(x)*math.log(float(x)) for x in p if x)
    a=(F(600,1000),F(399,1000),F(1,1000));b=(F(7,10),F(15,100),F(15,100))
    assert entropy(b)>entropy(a) and max(b)>max(a)
    p=(F(9,10),F(1,20),F(1,20));q=(F(34,100),F(33,100),F(33,100))
    rs=sum(corrected(p,q)[0]);to=sum(corrected(p,delta_draft(q))[0]);assert rs<to
    alphas=[F(9,10),F(1,10),F(9,10)]
    derivatives=[sum(math.prod(alphas[i] for i in range(k+1) if i!=j)
                     for k in range(j,3)) for j in range(3)]
    assert derivatives[1]>derivatives[0]
    return {'entropy_and_max':{'a':a,'b':b,'H_a':entropy(a),'H_b':entropy(b),
                              'max_a':max(a),'max_b':max(b)},
            'rs_not_always_better':{'p':p,'q':q,'rs':rs,'to':to},
            'matched_uniform':{'H':math.log(3),'rs':F(1),'to':F(1,3)},
            'e2e_weights':{'alpha':alphas,'d_EL_d_alpha':derivatives},
            'fixed_draft_target_rank_swap':{'p_before':[.31,.29,.20,.20],
                'p_after':[.29,.31,.20,.20],'q':[.4,.3,.15,.15],
                'TO_before':.31,'TO_after':.29,
                'note':'fixed draft argmax=0; acceptance changes continuously, not 1 to 0'}}


def serializable(x):
    if isinstance(x,F):return str(x)
    if isinstance(x,dict):return {str(k):serializable(v) for k,v in x.items()}
    if isinstance(x,(tuple,list)):return [serializable(v) for v in x]
    return x


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--lr',type=float,default=.001)
    args=parser.parse_args()
    if not math.isfinite(args.lr) or not 0<args.lr<=.01:
        parser.error('--lr must be finite and in (0, 0.01]')
    if args.out.exists():parser.error('--out must not already exist')
    start=time.perf_counter()
    grid=exact_grid();chain=exact_chain();grads=gradient_experiments(args.lr)
    results={'scope':'exact categorical probabilities and CPU scalar/vector autograd; no model training',
             'learning_rate':args.lr,'exact_grid_pairs':len(grid),'grid':grid,'chain':chain,
             'counterexamples':counterexamples(),'gradients':grads}
    payload=(json.dumps(serializable(results),ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'results.json').write_bytes(payload)
    prov={'python':platform.python_version(),'torch':grads['torch_version'],'device':'cpu',
          'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'results_sha256':hashlib.sha256(payload).hexdigest(),'elapsed_seconds':time.perf_counter()-start,
          'command':sys.argv,'randomness':'stdlib Random(132) only creates gradient test points; no rollout sampling',
          'no_upstream_code_executed':True,'exact_pairs':len(grid),
          'backward_calls':grads['backward_calls'],'finite_difference_components':grads['finite_difference_components']}
    (args.out/'provenance.json').write_bytes((json.dumps(prov,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps(prov,ensure_ascii=False))


if __name__=='__main__':main()
