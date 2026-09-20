"""Independent scalar calculations, not calls back into the mechanisms."""
import math


def log_probs(row):
    maximum=max(row)
    norm=maximum+math.log(sum(math.exp(x-maximum) for x in row))
    return [x-norm for x in row]


def causal_logits(ids, embedding, weights):
    result=[]
    for row in ids:
        states=[]
        for stop in range(1,len(row)+1):
            mean=[sum(embedding[token][d] for token in row[:stop])/stop for d in range(4)]
            states.append([sum(w[d]*math.tanh(mean[d]) for d in range(4)) for w in weights])
        result.append(states)
    return result


def token_loss(logits,targets,mask):
    selected=[]
    for brow,trow,mrow in zip(logits,targets,mask):
        for row,target,include in zip(brow,trow,mrow):
            if include:selected.append(-log_probs(row)[target])
    if not selected:raise ValueError('empty selected targets')
    return sum(selected)/len(selected)


def softplus(x):
    return max(x,0.)+math.log1p(math.exp(-abs(x)))


def preference(logits,reference,beta=.1,alpha=.2,include_format=False):
    rows=[log_probs(r) for r in logits]
    ref=[log_probs(r) for r in reference]
    gap=rows[0][0]-rows[0][1]
    baseline=ref[0][0]-ref[0][1]
    if include_format:
        gap+=rows[1][0]-rows[2][0]
        baseline+=ref[1][0]-ref[2][0]
    return softplus(-beta*(gap-baseline))-alpha*rows[0][0]


def central_difference(fn,x,epsilon=1e-6):
    return (fn(x+epsilon)-fn(x-epsilon))/(2*epsilon)
