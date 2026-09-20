"""Read disclosed Lab58 numbers with a third arithmetic path; no Lab import."""
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/58-policy-gradient-tree'
OUTPUT = ROOT / 'research/reading/rl-foundations-independent-saved-arithmetic.json'


def sig(x):
    return 1/(1+math.exp(-x))


def close(x, y):
    assert math.isfinite(x) and math.isfinite(y) and abs(x-y) < 2e-12, (x,y)


def j(logits, fixture):
    p = list(map(sig,logits))
    result = 0.
    for a,b in product((0,1),repeat=2):
        path = ('A' if a else 'B')+('A' if b else 'B')
        prob = (p[0] if a else 1-p[0])*(p[1 if a else 2] if b else 1-p[1 if a else 2])
        result += prob*(fixture['first_reward'][path[0]]+fixture['last_reward'][path])
    return result


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    fixture = json.loads((LAB/'fixture.json').read_text(encoding='utf-8'))
    report_path=LAB/'outputs/cpu-formal-v1/report.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    rows=[]
    for variant, steps in report['variants'].items():
        for index, step in enumerate(steps):
            assert step['round_index']==index
            p=list(map(sig,step['before_logits']))
            g=[0.,0.,0.]
            loss=0.
            traces=step['traces']
            if variant=='exact_expectation':
                expected_actions=list(product((1,0),repeat=2))
            else:
                expected_actions=[]
                for u0,u1 in fixture['uniform_numerators'][index]:
                    a=int(u0/fixture['uniform_denominator']<p[0])
                    b=int(u1/fixture['uniform_denominator']<p[1 if a else 2])
                    expected_actions.append((a,b))
            assert [tuple(t['actions']) for t in traces]==expected_actions
            for trace in traces:
                a,b=trace['actions'];states=[0,1 if a else 2]
                path=('A' if a else 'B')+('A' if b else 'B')
                rewards=[fixture['first_reward'][path[0]],fixture['last_reward'][path]]
                assert trace['states']==states and trace['rewards']==rewards
                total=sum(rewards)
                assert trace['returns']==[total,rewards[1]]
                prob=1.
                logps=[]
                for state,action in zip(states,(a,b)):
                    pa=p[state] if action else 1-p[state]
                    prob*=pa;logps.append(math.log(pa))
                close(trace['probability'],prob)
                for actual,expected in zip(trace['logp'],logps):close(actual,expected)
                if variant=='exact_expectation':
                    loss-=prob*total
                    for state,action in zip(states,(a,b)):
                        g[state]+=prob*total*(action-p[state])
                else:
                    weights=[total,rewards[1]] if variant.endswith('reward_to_go') else [total,total]
                    for state,action,weight,logp in zip(states,(a,b),weights,logps):
                        g[state]+=weight*(action-p[state])/len(traces)
                        loss-=weight*logp/len(traces)
            close(loss,step['loss'])
            for k in range(3):
                close(g[k],step['ascent_direction'][k]);close(-g[k],step['loss_gradient'][k])
                close(step['before_logits'][k]+.1*g[k],step['after_logits'][k])
                close(p[k],step['before_probability_a'][k])
                close(sig(step['after_logits'][k]),step['after_probability_a'][k])
            close(j(step['before_logits'],fixture),step['exact_return_before'])
            close(j(step['after_logits'],fixture),step['exact_return_after'])
            rows.append({'variant':variant,'step':index+1,'all_traces':len(traces),
                         'loss':loss,'ascent':g,'exact_J_after':j(step['after_logits'],fixture)})
    p=Q(1,4)
    no_log_expected=p*3*p*(1-p)+(1-p)*(-p*(1-p))
    full_var=Q(1,4)-Q(1,4)**2
    rtg_var=(Q(1,4)+Q(1,12))*Q(3,4)**2-Q(1,4)**2
    assert no_log_expected==0 and full_var==Q(3,16) and rtg_var==Q(1,8)
    result={'status':'passed','steps_audited':len(rows),'saved_traces_audited':sum(r['all_traces'] for r in rows),
            'rows':rows,'exercise2_wrong_no_log_gradient':str(no_log_expected),
            'after_A_variance_full':str(full_var),'after_A_variance_reward_to_go':str(rtg_var),
            'report_sha256':sha256(report_path.read_bytes()).hexdigest(),
            'script_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Disclosed six saved steps, all forty path records, loss/score/SGD arithmetic and exact J checked with standard library. No Lab import, autograd, optimizer update, alternative candidate or score selection.'}
    with OUTPUT.open('x',encoding='utf-8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'status':'passed','steps':len(rows),'traces':sum(r['all_traces'] for r in rows)}))


if __name__=='__main__':main()
