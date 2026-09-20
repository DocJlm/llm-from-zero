"""Independent scalar decoder and DPO arithmetic. Standard library only.

The model equations match the declared Lab28 architecture. No torch/NumPy,
Lab28 forward, upstream trainer or tensor loss helper is imported here.
"""
from __future__ import annotations
import copy
import math
import time


def coordinates(value, prefix=()):
    if isinstance(value,list):
        for index, child in enumerate(value):
            yield from coordinates(child,prefix+(index,))
    else:
        yield prefix


def item(value, index):
    for i in index:value=value[i]
    return value


def assign(value,index,new):
    for i in index[:-1]:value=value[i]
    value[index[-1]]=new


def max_difference(left,right):
    if isinstance(left,list):
        if not isinstance(right,list) or len(left)!=len(right):raise ValueError("shape mismatch")
        return max((max_difference(a,b) for a,b in zip(left,right)),default=0.)
    return abs(left-right)


def softmax(values):
    m=max(values)
    terms=[math.exp(value-m) for value in values]
    z=math.fsum(terms)
    return [value/z for value in terms]


def logsumexp(values):
    m=max(values)
    return m+math.log(math.fsum(math.exp(value-m) for value in values))


def sigmoid(value):
    if value>=0:return 1/(1+math.exp(-value))
    e=math.exp(value)
    return e/(1+e)


def softplus_negative(value):
    return max(-value,0)+math.log1p(math.exp(-abs(value)))


def linear(x,weight,bias=None):
    return [math.fsum(w*v for w,v in zip(row,x))+(0 if bias is None else bias[i])
            for i,row in enumerate(weight)]


def norm(x,weight,bias,eps):
    mean=math.fsum(x)/len(x)
    variance=math.fsum((v-mean)**2 for v in x)/len(x)
    denominator=math.sqrt(variance+eps)
    return [(v-mean)/denominator*g+b for v,g,b in zip(x,weight,bias)]


def network(parameters,input_ids,config):
    """Full raw logits [sequences,time,vocab], including right-PAD positions."""
    c,h=config["width"],config["heads"]
    dh=c//h
    eps=config["eps"]
    # Repeated candidates within this exact batch share forward values. The
    # cache is local to one call, so a parameter perturbation never reuses it.
    cache={}
    results=[]
    for ids in input_ids:
        key=tuple(ids)
        if key in cache:
            results.append(cache[key]);continue
        x=[[parameters["token_embedding.weight"][token][j]+parameters["position_embedding.weight"][t][j]
            for j in range(c)] for t,token in enumerate(ids)]
        for layer in range(config["layers"]):
            prefix=f"blocks.{layer}."
            normalized=[norm(row,parameters[prefix+"norm1.weight"],parameters[prefix+"norm1.bias"],eps) for row in x]
            qkv=[linear(row,parameters[prefix+"attention.qkv.weight"],parameters[prefix+"attention.qkv.bias"]) for row in normalized]
            attended=[]
            for t in range(len(ids)):
                joined=[]
                for head in range(h):
                    start=head*dh
                    query=qkv[t][start:start+dh]
                    scores=[math.fsum(query[j]*qkv[s][c+start+j] for j in range(dh))/math.sqrt(dh)
                            for s in range(t+1)]
                    probabilities=softmax(scores)
                    joined.extend(math.fsum(probabilities[s]*qkv[s][2*c+start+j] for s in range(t+1)) for j in range(dh))
                attended.append(linear(joined,parameters[prefix+"attention.out.weight"],parameters[prefix+"attention.out.bias"]))
            x=[[a+b for a,b in zip(row,branch)] for row,branch in zip(x,attended)]
            next_x=[]
            for row in x:
                n=norm(row,parameters[prefix+"norm2.weight"],parameters[prefix+"norm2.bias"],eps)
                up=linear(n,parameters[prefix+"ffn.up.weight"],parameters[prefix+"ffn.up.bias"])
                activated=[.5*v*(1+math.erf(v/math.sqrt(2))) for v in up]
                down=linear(activated,parameters[prefix+"ffn.down.weight"],parameters[prefix+"ffn.down.bias"])
                next_x.append([a+b for a,b in zip(row,down)])
            x=next_x
        logits=[linear(norm(row,parameters["final_norm.weight"],parameters["final_norm.bias"],eps),parameters["head.weight"]) for row in x]
        results.append(logits);cache[key]=logits
    return results


def sequence_logps(logits,labels,reduction="sum"):
    scores,counts,token_terms=[],[],[]
    for sequence,target_row in zip(logits,labels):
        terms=[]
        for t in range(len(sequence)-1):
            target=target_row[t+1]
            if target==-100:continue
            terms.append(sequence[t][target]-logsumexp(sequence[t]))
        if not terms:raise ValueError("empty shifted response")
        counts.append(len(terms));token_terms.append(terms)
        scores.append(math.fsum(terms)/(len(terms) if reduction=="mean" else 1))
    return scores,counts,token_terms


def pair_loss(policy_scores,reference_scores,beta,reference_free=False):
    pairs=len(policy_scores)//2
    rows=[]
    for i in range(pairs):
        raw_policy=policy_scores[i]-policy_scores[i+pairs]
        raw_reference=reference_scores[i]-reference_scores[i+pairs]
        margin=beta*(raw_policy-(0 if reference_free else raw_reference))
        rows.append({"margin":margin,"loss":softplus_negative(margin),
                     "policy_log_odds":raw_policy,"reference_log_odds":raw_reference,
                     "chosen_coefficient_before_pair_mean":-beta*sigmoid(-margin)})
    return math.fsum(row["loss"] for row in rows)/pairs,rows


def loss_and_logit_gradient(logits,labels,reference_scores,beta):
    scores,counts,terms=sequence_logps(logits,labels)
    loss,pair_rows=pair_loss(scores,reference_scores,beta)
    pairs=len(scores)//2
    gradient=[[[0.]*len(row) for row in sequence] for sequence in logits]
    coefficients=[row["chosen_coefficient_before_pair_mean"]/pairs for row in pair_rows]
    coefficients += [-v for v in coefficients]
    for b,sequence in enumerate(logits):
        for t,row in enumerate(sequence[:-1]):
            target=labels[b][t+1]
            if target==-100:continue
            probabilities=softmax(row)
            gradient[b][t]=[coefficients[b]*((v==target)-p) for v,p in enumerate(probabilities)]
    return {"loss":loss,"scores":scores,"counts":counts,"token_logps":terms,"pairs":pair_rows,"logit_gradient":gradient}


def parameter_differences(parameters,fixture,reference_scores,analytic,progress=None):
    """Every scalar coordinate, grouped by the 17 declared parameter tensors."""
    state=copy.deepcopy(parameters)
    h=fixture["checks"]["parameter_fd_step"]
    output={}
    total=0;overall=0.
    for name,values in state.items():
        started=time.perf_counter()
        numerical=copy.deepcopy(values)
        maximum=0.;worst=None;count=0
        for index in coordinates(values):
            original=item(values,index)
            try:
                assign(values,index,original+h)
                plus=sequence_logps(network(state,fixture["input_ids"],fixture["model"]),fixture["labels_unshifted"])[0]
                positive=pair_loss(plus,reference_scores,fixture["loss"]["beta"])[0]
                assign(values,index,original-h)
                minus=sequence_logps(network(state,fixture["input_ids"],fixture["model"]),fixture["labels_unshifted"])[0]
                negative=pair_loss(minus,reference_scores,fixture["loss"]["beta"])[0]
            finally:
                assign(values,index,original)
            value=(positive-negative)/(2*h)
            assign(numerical,index,value)
            expected=item(analytic[name],index)
            error=abs(value-expected)
            if error>maximum:maximum=error;worst={"index":list(index),"numerical":value,"autograd":expected}
            count+=1
        elapsed=time.perf_counter()-started
        output[name]={"coordinates":count,"max_absolute_error":maximum,"worst_coordinate":worst,
                      "seconds":elapsed,"finite_differences":numerical}
        total+=count;overall=max(overall,maximum)
        if progress:progress(name,count,maximum,elapsed)
    return {"coordinates":total,"max_absolute_error":overall,"step":h,"per_tensor":output}


def finite_examples(fixture):
    f=fixture["finite_gibbs_example"]
    q,beta=f["reference"],f["beta"]
    r=[beta*math.log(n) for n in [1,2,4]]
    unnorm=[p*math.exp(v/beta) for p,v in zip(q,r)]
    z=math.fsum(unnorm);star=[v/z for v in unnorm]
    def kl(p,q):return math.fsum(a*math.log(a/b) for a,b in zip(p,q))
    def objective(p):return math.fsum(a*b for a,b in zip(p,r))-beta*kl(p,q)
    candidates=[q,[.3,.4,.3],star]
    gaps=[{"policy":p,"objective":objective(p),"gap_to_optimum":objective(star)-objective(p),"beta_kl_to_optimum":beta*kl(p,star)} for p in candidates]
    c=fixture["declining_chosen_example"]
    theta=c["theta"];gradient=-2*c["beta"]*sigmoid(-2*c["beta"]*theta)
    next_theta=theta-c["learning_rate"]*gradient
    before=softmax([-theta,-3*theta,0]);after=softmax([-next_theta,-3*next_theta,0])
    f=fixture["length_mean_counterexample"]
    chosen=math.fsum(math.log(p/q) for p,q in zip(f["policy_chosen"],f["reference_chosen"]))
    rejected=math.fsum(math.log(p/q) for p,q in zip(f["policy_rejected"],f["reference_rejected"]))
    return {"gibbs":{"reference":q,"beta":beta,"reward":r,"z":z,"optimal_policy":star,"gaps":gaps,
                      "canonical_reward":[beta*math.log(p/q_) for p,q_ in zip(star,q)],"bt_last_over_first":sigmoid(r[2]-r[0])},
            "chosen_decline":{"theta_before":theta,"theta_gradient":gradient,"theta_after":next_theta,
                "probabilities_before":before,"probabilities_after":after,
                "loss_before":softplus_negative(2*theta),"loss_after":softplus_negative(2*next_theta),"scope":"one scalar model, not TinyDecoder results"},
            "length_mean":{"sum_margin":chosen-rejected,"mean_margin":chosen/3-rejected/2},
            "extremes":[{"margin":m,"loss":softplus_negative(m),"derivative":-sigmoid(-m)} for m in [-1000.,0.,1000.]]}
