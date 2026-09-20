"""Check all saved fields against an independent oracle and actual resume results."""
from fractions import Fraction as F
import math
import torch
import oracle
import policy

def compare(actual,expected,path='root',tol=2e-12):
    if isinstance(expected,dict):
        assert actual.keys()==expected.keys(),path
        for k,v in expected.items():compare(actual[k],v,f'{path}.{k}',tol)
    elif isinstance(expected,list):
        assert len(actual)==len(expected),path
        for i,v in enumerate(expected):compare(actual[i],v,f'{path}[{i}]',tol)
    elif isinstance(expected,float):
        assert math.isfinite(actual) and abs(actual-expected)<tol,(path,actual,expected)
    else:assert actual==expected,(path,actual,expected)

def check_report(report,fixture,resumed):
    checks=[];fd_errors=[]
    p,qa,qb=F(1,3),F(3,4),F(1,4)
    j=4*p*qa+2*(1-p)*qb
    grad=[p*(1-p)*(4*qa-2*qb),4*p*qa*(1-qa),2*(1-p)*qb*(1-qb)]
    assert j==F(4,3) and grad==[F(5,9),F(1,4),F(1,4)]
    checks.append({'name':'initial_fraction_oracle','passed':True,'J':str(j),'gradient':[str(x) for x in grad]})
    for variant in fixture['variants']:
        saved=report['variants'][variant]
        assert len(saved)==2
        assert saved[0]['before_logits']==policy.initial_logits(fixture)
        assert saved[1]['before_logits']==saved[0]['after_logits']
        for step in saved:
            expected=oracle.expected_step(step['before_logits'],fixture,variant,step['round_index'])
            compare(step,expected)
            checks.append({'name':f'{variant}_step_{step["round_index"]+1}_all_fields_oracle','passed':True})
            numerical=oracle.finite_differences(step['before_logits'],fixture,variant,step['round_index'])
            for i,(a,b) in enumerate(zip(step['loss_gradient'],numerical)):
                error=abs(a-b);fd_errors.append(error)
                assert error<fixture['finite_difference_tolerance'],(variant,step['round_index'],i,error)
                checks.append({'name':f'{variant}_step_{step["round_index"]+1}_gradient_{i}','passed':True,
                               'autograd':a,'independent_difference':b,'absolute_error':error})
        assert resumed[variant]['step']==saved[1],variant
        checks.append({'name':f'{variant}_fresh_process_resume_exact_equality','passed':True})

    # A real alternate reduction: flatten 8 episodes x 2 actions before averaging.
    logits=policy.parameter(policy.initial_logits(fixture))
    traces=report['variants']['fixed_tape_full_return'][0]['traces']
    terms=[]
    for trace in traces:
        for state,action in zip(trace['states'],trace['actions']):
            terms.append(policy.action_logp(logits,state,action)*trace['returns'][0])
    wrong_loss=-torch.stack(terms).mean();wrong_loss.backward()
    correct=oracle.expected_step(policy.initial_logits(fixture),fixture,'fixed_tape_full_return',0)['loss_gradient']
    compare(logits.grad.tolist(),[g/2 for g in correct])
    checks.append({'name':'averaging_actions_instead_of_episodes_changes_scale','passed':True,
                   'episode_mean_gradient':correct,'action_mean_gradient':logits.grad.tolist()})

    threshold=[0.,math.log(3),-math.log(3)];h=fixture['finite_difference_h']
    rows=[]
    for z in (h,-h):
        first=int(.5<oracle.sigmoid(z));second=int(.1<oracle.sigmoid(threshold[1 if first else 2]))
        path=('A' if first else 'B')+('A' if second else 'B')
        rows.append({'root_logit':z,'path':path,'return':fixture['first_reward'][path[0]]+fixture['last_reward'][path]})
    assert [x['path'] for x in rows]==['AA','BA']
    assert [x['return'] for x in rows]==[4,2]
    checks.append({'name':'resampling_during_finite_difference_changes_the_question','passed':True,
                   'evaluations':rows,'sampled_return_difference':(4-2)/(2*h),
                   'exact_expected_return_derivative':oracle.exact(threshold)[1][0]})
    assert len(fd_errors)==18
    return {'status':'passed','count':len(checks),'finite_difference_coordinates':len(fd_errors),
            'finite_difference_max_absolute_error':max(fd_errors),'tolerance':fixture['finite_difference_tolerance'],
            'checks':checks}
