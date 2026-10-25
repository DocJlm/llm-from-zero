from pathlib import Path
import copy,json,sys
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_infer import load_bundle
from reservation_io import read_jsonl
from reservation_train import evaluate
from reservation_plan import execute_plan
torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
model,vocab,_=load_bundle(L/'runs/core-v2/sft-continuous/model.pt')
x=read_jsonl(L/'data-v2/diagnostic/validation/inputs.jsonl');truth=read_jsonl(L/'data-v2/diagnostic/validation/truth.jsonl')
a=evaluate(model,vocab,x,truth,8);b=evaluate(model,vocab,x,list(reversed(truth)),3)
checks=[]
def check(name,value):assert value,name;checks.append(name)
def rejects(name,fn):
    try:fn()
    except ValueError:checks.append(name)
    else:raise AssertionError(name)
check('unequal_chunks_keep_complete_input_count',a['summary']['total']==b['summary']['total']==8 and b['batches']==3)
check('global_valid_target_denominator_identical',a['tokens']==b['tokens'])
check('chunked_loss_agrees_with_whole_batch_within_roundoff',abs(a['loss']-b['loss'])<1e-6)
check('decoded_outputs_same_for_observed_fixture',a['responses']==b['responses'])
check('summary_same_for_observed_fixture',a['summary']==b['summary'])
rejects('zero_validation_batch_rejected',lambda:evaluate(model,vocab,x,truth,0))
rejects('duplicate_validation_input_rejected',lambda:evaluate(model,vocab,[x[0]]*8,truth,3))
rejects('missing_validation_truth_rejected',lambda:evaluate(model,vocab,x,truth[:-1],3))
plan_path=L/'plans/cpu-full-v1/plan.json';plan=json.loads(plan_path.read_text('utf8'))
check('three_registered_seeds_all_supported_modes',len(plan['commands'])==12 and plan['seeds']==[17,29,43])
check('F_budget_explicitly_pending',plan['pending_F']['implemented'] is False and plan['pending_F']['planned_steps_per_seed']==1000)
check('GPU_runtime_not_claimed',not plan['GPU_design']['runtime_implemented'])
check('memory_formula_not_reported_as_peak_or_measured_cost',all(v['not_peak_memory'] for v in plan['memory_components_only'].values()) and plan['hardware_cost'] is None)
dry=execute_plan(plan_path,'teacher-seed17',until=5)
check('dry_run_does_not_execute_or_shrink_schedule',not dry['executed'] and dry['planned_total_steps']==2000 and '--until' in dry['argv'] and not (L/'runs/cpu-full-v1').exists())
rejects('plan_unknown_run_rejected',lambda:execute_plan(plan_path,'fusion-seed17'))
rejects('plan_stop_past_budget_rejected',lambda:execute_plan(plan_path,'sft-seed17',until=1001))
result={'passed':True,'checks':len(checks),'cases':checks,'whole_loss':a['loss'],'chunked_loss':b['loss'],'valid_tokens':a['tokens'],
        'actual_model_calls':dict(model.calls),'neural_backward_calls':0,'updates':0,'full_budget_executed':False,'GPU_executed':False}
(D/'validation-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(result))
