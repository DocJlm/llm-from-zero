"""Explicit shifted token scores and pair reduction; no model or optimizer setup."""
import math
import torch
import torch.nn.functional as F


def per_token_logps(logits,labels):
    if logits.ndim!=3 or labels.shape!=logits.shape[:2]:raise ValueError('score_shape')
    targets=labels[:,1:];valid=targets!=-100
    if not torch.all(valid.sum(-1)>0):raise ValueError('zero_target')
    if torch.any(targets[valid]<0) or torch.any(targets[valid]>=logits.shape[-1]):raise ValueError('target_id')
    chosen=targets.masked_fill(~valid,0)
    logps=F.log_softmax(logits[:,:-1].float(),dim=-1).gather(-1,chosen.unsqueeze(-1)).squeeze(-1)
    return logps.masked_fill(~valid,0)


def score(logps,labels,weights,mode):
    if logps.shape!=labels[:,1:].shape or weights.shape!=labels.shape:raise ValueError('score_shape')
    mask=labels[:,1:]!=-100
    if not torch.all(mask.sum(-1)>0):raise ValueError('zero_target')
    if not torch.isfinite(logps[mask]).all():raise ValueError('nonfinite_logp')
    values=logps.masked_fill(~mask,0)
    if mode=='sequence_sum':return values.sum(-1)
    if mode=='target_mean':return values.sum(-1)/mask.sum(-1)
    if mode!='weighted_mean':raise ValueError('score_mode')
    w=weights[:,1:].to(values.dtype)
    if not torch.isfinite(w).all() or torch.any(w[mask]<=0) or torch.any(w[~mask]!=0):raise ValueError('invalid_weight')
    return (values*w).sum(-1)/w.sum(-1)


def pair_loss(chosen,rejected,reference_chosen,reference_rejected,beta):
    if isinstance(beta,bool) or not isinstance(beta,(int,float)) or not math.isfinite(beta) or beta<=0:raise ValueError('invalid_beta')
    if reference_chosen.requires_grad or reference_rejected.requires_grad:raise ValueError('reference_has_gradient')
    if not (chosen.shape==rejected.shape==reference_chosen.shape==reference_rejected.shape):raise ValueError('pair_shape')
    if not all(torch.isfinite(x).all() for x in [chosen,rejected,reference_chosen,reference_rejected]):raise ValueError('nonfinite_score')
    margin=beta*((chosen-reference_chosen)-(rejected-reference_rejected))
    return F.softplus(-margin),margin


def attach_zero(loss,parameters):
    """Local zero-gradient bridge. For DDP put this in the wrapped forward itself."""
    return loss+sum(p.reshape(-1)[0]*0 for p in parameters)
