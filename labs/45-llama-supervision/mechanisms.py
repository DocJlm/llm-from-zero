"""Original CPU mechanisms; no Llama weights, tokenizer, or training recipe clone."""
from __future__ import annotations
import math
import torch
import torch.nn.functional as F

VOCAB = ['PAD', 'BOS', 'USER', '说短句', 'ASSISTANT', '先看例子', 'END',
         '再短一点', '看例子', '什么是参数', '可学习的数', '请解释']


def ghost_attention_example():
    """Original symbolic formatting example; no claim of learned instruction memory."""
    generation = ['BOS','USER','说短句','问题甲','ASSISTANT','答甲','END',
                'USER','说短句','问题乙','ASSISTANT','答乙','END']
    training = ['BOS','USER','说短句','问题甲','ASSISTANT','答甲','END',
                'USER','问题乙','ASSISTANT','答乙','END']
    inference = ['BOS','USER','说短句','问题甲','ASSISTANT','答甲','END',
                 'USER','问题乙','ASSISTANT']
    return {'synthetic_generation_tokens':generation,'training_tokens':training,'final_answer_target_positions':[10,11],
            'next_token_mask':[i in (10,11) for i in range(1,len(training))],
            'inference_prompt':inference,'scope':'format and supervision transformation only'}


def dialogue_batch():
    # Targets are positions 1 onward. The flags below refer to ORIGINAL positions.
    rows = [([1,2,3,4,5,6,2,7,4,8,6], {4,5,9,10}, {9,10}),
            ([1,2,9,11,4,10,6], {5,6}, {5,6})]
    size = max(len(row[0]) for row in rows)
    full = torch.zeros(len(rows), size, dtype=torch.long)
    masks = {name: torch.zeros(len(rows), size-1, dtype=torch.bool)
             for name in ['assistant', 'last_assistant', 'all_nonpad']}
    for b, (tokens, assistant, last) in enumerate(rows):
        full[b,:len(tokens)] = torch.tensor(tokens)
        for target in range(1,len(tokens)):
            masks['assistant'][b,target-1] = target in assistant
            masks['last_assistant'][b,target-1] = target in last
            masks['all_nonpad'][b,target-1] = True
    return full[:,:-1], full[:,1:], masks


class TinyCausalNet(torch.nn.Module):
    """Each next-token logit reads the mean of preceding embeddings, then tanh.

    A deliberately small shared computation graph, not an attention/RNN replica.
    Padding only follows real tokens, so it cannot alter an earlier valid target.
    """
    def __init__(self):
        super().__init__()
        self.embedding = torch.nn.Embedding(len(VOCAB), 4, dtype=torch.float64)
        self.output = torch.nn.Linear(4,len(VOCAB),bias=False,dtype=torch.float64)
        with torch.no_grad():
            self.embedding.weight.copy_(torch.sin(torch.arange(48,dtype=torch.float64).reshape(12,4)*.37)*.4)
            self.output.weight.copy_(torch.cos(torch.arange(48,dtype=torch.float64).reshape(12,4)*.29)*.6)

    def forward(self, ids):
        embedded = self.embedding(ids)
        denominator = torch.arange(1,ids.shape[1]+1,dtype=embedded.dtype).view(1,-1,1)
        state = torch.tanh(embedded.cumsum(1)/denominator)
        return self.output(state)


def masked_nll(logits, targets, mask):
    if logits.ndim != 3 or logits.shape[:2] != targets.shape or mask.shape != targets.shape:
        raise ValueError('expected logits[B,T,V], targets[B,T], mask[B,T]')
    if targets.dtype != torch.long or mask.dtype != torch.bool:
        raise ValueError('targets must be int64 and mask must be bool')
    if not torch.isfinite(logits).all() or not mask.any():
        raise ValueError('finite logits and at least one selected target required')
    if targets.min() < 0 or targets.max() >= logits.shape[-1]:
        raise ValueError('target outside vocabulary')
    values = -F.log_softmax(logits,dim=-1).gather(-1,targets.unsqueeze(-1)).squeeze(-1)
    return values[mask].mean(), values


def reward_pair_loss(chosen_score, rejected_score, margin=0.):
    if not math.isfinite(margin) or margin < 0:
        raise ValueError('margin must be finite and nonnegative')
    return F.softplus(-(chosen_score-rejected_score-margin))


def answer_logps(logits, include_format=False):
    """Rows: body; END after chosen body; END after rejected body.

    Each row has three alternatives. Both answers share the same prompt/header.
    No actual model tokenizer IDs or generated answers are used.
    """
    if logits.shape != (3,3) or not torch.isfinite(logits).all():
        raise ValueError('finite 3x3 logits required')
    lp = F.log_softmax(logits,dim=-1)
    chosen, rejected = lp[0,0], lp[0,1]
    if include_format:
        chosen, rejected = chosen+lp[1,0], rejected+lp[2,0]
    return chosen, rejected


def preference_loss(logits, reference, beta=.1, alpha=.2, include_format=False):
    if not math.isfinite(beta) or beta <= 0 or not math.isfinite(alpha) or alpha < 0:
        raise ValueError('positive beta and nonnegative alpha required')
    chosen, rejected = answer_logps(logits,include_format)
    ref_chosen, ref_rejected = answer_logps(reference.detach(),include_format)
    delta = beta*((chosen-rejected)-(ref_chosen-ref_rejected))
    preference = F.softplus(-delta)
    # Original experiment convention: one BODY target, so sum=mean here.
    chosen_nll = -F.log_softmax(logits,dim=-1)[0,0]
    return preference+alpha*chosen_nll, preference, chosen_nll


def shared_scalar_update(alpha, step=.5):
    """Three candidate probabilities share one scalar; exposes relative preference."""
    t = torch.tensor(0.,dtype=torch.float64,requires_grad=True)
    coefficients = torch.tensor([2.,1.,5.],dtype=torch.float64)
    lp = F.log_softmax(t*coefficients,dim=0)
    loss = F.softplus(-.1*(lp[0]-lp[1])) - alpha*lp[0]
    loss.backward()
    new_t = t.detach()-step*t.grad
    new_lp = F.log_softmax(new_t*coefficients,dim=0)
    return {'alpha':alpha,'before_t':t.item(),'gradient':t.grad.item(),'after_t':new_t.item(),
            'before_probabilities':lp.exp().detach().tolist(),
            'after_probabilities':new_lp.exp().tolist(),
            'before_log_odds':(lp[0]-lp[1]).item(),
            'after_log_odds':(new_lp[0]-new_lp[1]).item()}
