"""Three trainable logits. All environment inputs are fixed in fixture.json."""
from itertools import product
import math
import torch
import torch.nn.functional as F

def initial_logits(fixture):
    return [math.log(n/(d-n)) for n,d in fixture['initial_probability_a']]

def parameter(logits):
    return torch.nn.Parameter(torch.tensor(logits,dtype=torch.float64,device='cpu'))

def action_logp(logits,state,action):
    return F.logsigmoid(logits[state] if action else -logits[state])

def path_data(logits,actions,fixture,uniforms=None):
    first,second=actions
    states=[0,1 if first else 2]
    names=''.join('A' if a else 'B' for a in actions)
    rewards=[fixture['first_reward'][names[0]],fixture['last_reward'][names]]
    logps=[action_logp(logits,s,a) for s,a in zip(states,actions)]
    return {'actions':list(actions),'states':states,'uniforms':uniforms,
            'rewards':rewards,'returns':[sum(rewards),rewards[1]],
            'logp':[float(x.detach()) for x in logps],
            'probability':float(torch.exp(torch.stack(logps).sum()).detach())},logps

def exact_return(logits,fixture):
    values=[]
    for actions in product((1,0),repeat=2):
        trace,logps=path_data(logits,actions,fixture)
        values.append(torch.exp(torch.stack(logps).sum())*trace['returns'][0])
    return torch.stack(values).sum()

def loss_and_traces(logits,fixture,variant,round_index):
    traces=[]; terms=[]
    if variant=='exact_expectation':
        for actions in product((1,0),repeat=2):
            trace,logps=path_data(logits,actions,fixture)
            traces.append(trace)
            terms.append(torch.exp(torch.stack(logps).sum())*trace['returns'][0])
        return -torch.stack(terms).sum(),traces
    if variant not in ('fixed_tape_full_return','fixed_tape_reward_to_go'):
        raise ValueError('Unknown variant')
    probabilities=torch.sigmoid(logits.detach()).tolist()
    for pair in fixture['uniform_numerators'][round_index]:
        uniforms=[u/fixture['uniform_denominator'] for u in pair]
        first=int(uniforms[0]<probabilities[0])
        second=int(uniforms[1]<probabilities[1 if first else 2])
        trace,logps=path_data(logits,(first,second),fixture,uniforms)
        weights=([trace['returns'][0]]*2 if variant=='fixed_tape_full_return'
                 else trace['returns'])
        terms.append(sum(lp*w for lp,w in zip(logps,weights)))
        traces.append(trace)
    # Sum the two action terms within each episode, then average episodes.
    return -torch.stack(terms).mean(),traces

def take_step(logits,fixture,variant,round_index):
    optimizer=torch.optim.SGD([logits],lr=fixture['learning_rate'][0]/fixture['learning_rate'][1],momentum=0,weight_decay=0)
    before=logits.detach().tolist()
    before_prob=torch.sigmoid(logits.detach()).tolist()
    j_before=float(exact_return(logits,fixture).detach())
    optimizer.zero_grad()
    loss,traces=loss_and_traces(logits,fixture,variant,round_index)
    loss.backward()
    gradient=logits.grad.detach().tolist()
    optimizer.step()
    return {'round_index':round_index,'before_logits':before,'before_probability_a':before_prob,
            'traces':traces,'loss':float(loss.detach()),'loss_gradient':gradient,
            'ascent_direction':[-g for g in gradient],
            'after_logits':logits.detach().tolist(),'after_probability_a':torch.sigmoid(logits.detach()).tolist(),
            'exact_return_before':j_before,'exact_return_after':float(exact_return(logits,fixture).detach())}
