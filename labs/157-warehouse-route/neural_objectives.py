"""Small per-trajectory GAE and globally normalized PPO objectives."""
import math
import torch
from neural_model import log_distribution


def advantages(reward, values, policy_lambda):
    if not values or not 0 <= policy_lambda <= 1 or not all(math.isfinite(x) for x in [reward, *values]):
        raise ValueError('invalid GAE input')
    # Both a STOP terminal and a finite task-budget terminal have zero future value.
    carry = 0.; out = [0.]*len(values)
    for i in reversed(range(len(values))):
        td = (reward if i == len(values)-1 else 0.) + (values[i+1] if i+1 < len(values) else 0.) - values[i]
        carry = td + policy_lambda*carry; out[i] = carry
    return out, [reward]*len(values)  # critic lambda=1, gamma=1 Monte Carlo target


def selected_and_entropy(logits, tasks, labels):
    lp = log_distribution(logits, tasks); valid = labels.ne(-100)
    chosen = lp.gather(-1, labels.clamp_min(0).unsqueeze(-1)).squeeze(-1)
    entropy = -(lp.exp()*lp.masked_fill(~torch.isfinite(lp), 0.)).sum(-1)
    return chosen.masked_fill(~valid, 0.), entropy.masked_fill(~valid, 0.), valid


def ppo_terms(logits, tasks, labels, old_lp, adv, low, high):
    chosen, entropy, valid = selected_and_entropy(logits, tasks, labels)
    ratio = (chosen-old_lp).exp()
    unclipped = ratio*adv; clipped = ratio.clamp(1-low, 1+high)*adv
    loss = -torch.minimum(unclipped, clipped)
    if not bool(torch.isfinite(loss[valid]).all()): raise ValueError('non-finite PPO loss')
    return loss.masked_fill(~valid, 0.), chosen, entropy, ratio


def reduction_weights(lengths, reduction):
    if not lengths or min(lengths) < 1: raise ValueError('empty trajectory')
    if reduction == 'token': return [1/sum(lengths)]*len(lengths)
    if reduction == 'response': return [1/(len(lengths)*n) for n in lengths]
    raise ValueError('unknown reduction')
