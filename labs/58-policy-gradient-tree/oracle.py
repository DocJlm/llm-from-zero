"""Independent standard-library oracle. Does not import the training module."""
from itertools import product
import math

def sigmoid(z):return 1/(1+math.exp(-z))

def exact(logits):
    p,qa,qb=map(sigmoid,logits)
    objective=4*p*qa+2*(1-p)*qb
    ascent=[p*(1-p)*(4*qa-2*qb),4*p*qa*(1-qa),2*(1-p)*qb*(1-qb)]
    return objective,ascent

def paths(logits,fixture,variant,round_index):
    probs=list(map(sigmoid,logits))
    specs=[]
    if variant=='exact_expectation':specs=[(list(a),None) for a in product((1,0),repeat=2)]
    else:
        for pair in fixture['uniform_numerators'][round_index]:
            uniforms=[x/fixture['uniform_denominator'] for x in pair]
            a=int(uniforms[0]<probs[0]);b=int(uniforms[1]<probs[1 if a else 2])
            specs.append(([a,b],uniforms))
    result=[]
    for actions,uniforms in specs:
        states=[0,1 if actions[0] else 2]
        path=''.join('A' if x else 'B' for x in actions)
        rewards=[fixture['first_reward'][path[0]],fixture['last_reward'][path]]
        logp=[math.log(probs[s] if a else 1-probs[s]) for s,a in zip(states,actions)]
        result.append({'actions':actions,'states':states,'uniforms':uniforms,'rewards':rewards,
                       'returns':[sum(rewards),rewards[-1]],'logp':logp,'probability':math.exp(sum(logp))})
    return result

def frozen_sample_loss(logits,traces,variant):
    probs=list(map(sigmoid,logits));total=0.
    for trace in traces:
        weights=[trace['returns'][0]]*2 if variant=='fixed_tape_full_return' else trace['returns']
        for state,action,w in zip(trace['states'],trace['actions'],weights):
            total+=w*math.log(probs[state] if action else 1-probs[state])
    return -total/len(traces)

def expected_step(logits,fixture,variant,round_index):
    traces=paths(logits,fixture,variant,round_index)
    j,ascent=exact(logits)
    if variant=='exact_expectation':loss=-j
    else:
        probs=list(map(sigmoid,logits));ascent=[0.,0.,0.]
        for t in traces:
            weights=[t['returns'][0]]*2 if variant=='fixed_tape_full_return' else t['returns']
            for state,action,w in zip(t['states'],t['actions'],weights):
                ascent[state]+=w*(action-probs[state])/len(traces)
        loss=frozen_sample_loss(logits,traces,variant)
    gradient=[-x for x in ascent];lr=fixture['learning_rate'][0]/fixture['learning_rate'][1]
    after=[z-lr*g for z,g in zip(logits,gradient)]
    return {'round_index':round_index,'before_logits':logits,'before_probability_a':list(map(sigmoid,logits)),
            'traces':traces,'loss':loss,'loss_gradient':gradient,'ascent_direction':ascent,
            'after_logits':after,'after_probability_a':list(map(sigmoid,after)),
            'exact_return_before':j,'exact_return_after':exact(after)[0]}

def finite_differences(logits,fixture,variant,round_index):
    traces=paths(logits,fixture,variant,round_index)
    fn=(lambda z:-exact(z)[0]) if variant=='exact_expectation' else (lambda z:frozen_sample_loss(z,traces,variant))
    h=fixture['finite_difference_h'];result=[]
    for i in range(3):
        plus=logits.copy();minus=logits.copy();plus[i]+=h;minus[i]-=h
        result.append((fn(plus)-fn(minus))/(2*h))
    return result
