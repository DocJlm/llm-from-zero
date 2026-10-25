from pathlib import Path
import json,sys
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';sys.path.insert(0,str(L))
from route_io import read_jsonl,write_json,write_jsonl
from neural_state import load_state
from neural_model import generate
from neural_infer import load_model
from independent_score import grade
from finite_routes import flawed_reward
from event_simulation import simulate,filter_groups
from run_report import report,seed_summary
from run_plan import create_plan,verify_plan
plan=create_plan(L/'plans/full-cpu-v1.json');assert verify_plan(plan)
tasks=[];splits={}
for split in ['test','length_ood','structure_ood']:
    for t in read_jsonl(L/'data-v1/diagnostic'/split/'inputs.jsonl'):tasks.append(t);splits[t['id']]=split
reports={}
for mode in ['sft','ppo-exact','ppo-flawed']:
    responses=read_jsonl(L/'results/core-v3'/mode/'responses.jsonl');r=report(tasks,responses,splits)
    stored=json.loads((L/'results/core-v3'/mode/'strict-score.json').read_text(encoding='utf8'));assert r['overall']==stored
    state=load_state(L/'runs/core-v3'/(mode+'-continuous')/'checkpoint.pt');c=state['contract']['config']
    r['seed_summary']=seed_summary([{'seed':17,'profile':c['profile'],'step':state['step'],'total_steps':c['total_steps'],
            'full_budget_matches_plan':False,'success_rate':r['overall']['success_rate']}])
    r['training_reward_scope']='separate from output scoring';r['training_cost_per_logical_run']=state['cost'];reports[mode]=r
write_json(L/'reports/run-v1.json',reports)
virtual_items=[{'id':t['id'],'duration':d} for t,d in zip(tasks[:8],[2,3,5,8,13,21,34,55])]
virtual={'durations_are_synthetic':True,'items':virtual_items,'cases':[simulate(virtual_items,4,q) for q in [1.,.5,.75]],
         'all_tasks_retained':True,'neural_model_calls':0}
write_json(L/'simulations/schedule-v1.json',virtual)
torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
config={'seed':73,'group_size':4,'prompts_per_batch':4,'target_nonconstant_strict_groups':2,'max_batches':4,
        'policy_version':2,'sampling_stop_criterion':'strict_reward','scope':'bounded grouped sampling/filtering only; no optimizer update'}
write_json(L/'group-sampling/v1/config.json',config)
model,_=load_model(L/'queue-policies-v1/version-2.pt');train=read_jsonl(L/'data-v1/diagnostic/train/inputs.jsonl')
rng=torch.Generator().manual_seed(config['seed']);groups=[];batches=0
for batch in range(config['max_batches']):
    for p in range(config['prompts_per_batch']):
        t=train[batch*config['prompts_per_batch']+p];rows=[]
        for sample in range(config['group_size']):
            x=generate(model,t,rng=rng);g=grade(t,x['actions'])
            rows.append({'sample_id':t['id']+'-'+str(sample),'status':'ok','actions':x['actions'],'logprobs':x['logprobs'],
                         'termination':x['termination'],'generated_tokens':len(x['actions']),
                         'strict_reward':int(g['success']),'training_reward':flawed_reward(t,x['actions']),'independent_reason':g['reason']})
        groups.append({'id':t['id'],'input':t,'rows':rows})
    batches+=1
    if filter_groups(groups,4,'strict_reward')['retained_groups']>=config['target_nonconstant_strict_groups']:break
strict=filter_groups(groups,4,'strict_reward');flawed=filter_groups(groups,4,'training_reward')
write_json(L/'group-sampling/v1/groups.json',groups)
write_json(L/'group-sampling/v1/summary.json',{'actual_batches':batches,'config':config,'strict_filter':strict,'flawed_filter_same_pool':flawed,
    'stop_reason':'target_reached' if strict['retained_groups']>=2 else 'sampling_budget_exhausted',
    'actual_model_calls':dict(model.calls),'optimizer_updates':0,
    'comparison':'Both filters inspect the same actually sampled pool; not two independently refilled training runs.'})
write_json(D/'analysis-summary.json',{'plan_jobs':21,'plan_commands':147,'full_training_executed':False,
    'report_modes':list(reports),'full_completed_seeds':[],'full_mean':None,'virtual_cases':3,
    'sampling_batches':batches,'sampled_groups':len(groups),'sampled_responses':strict['sampled_responses'],
    'strict_retained_groups':strict['retained_groups'],'flawed_retained_groups':flawed['retained_groups'],
    'model_calls':dict(model.calls),'optimizer_updates':0})
print(json.dumps({'plan_commands':147,'sampled_responses':strict['sampled_responses'],'strict_retained_groups':strict['retained_groups'],
                  'flawed_retained_groups':flawed['retained_groups'],'all_generated_tokens':strict['all_generated_tokens']}),flush=True)
