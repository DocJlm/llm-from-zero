from pathlib import Path
import json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import read_jsonl,write_json,write_jsonl
from run_layer import prepare,make_plan,aggregate_seeds,grid,full_run_proof
prepare(L/'data-v1','diagnostic',L/'prepared-diagnostic-v1');prepare(L/'data-v1','full',L/'prepared-full-v1')
plan=make_plan(Path('labs/158-two-counter'),Path('labs/158-two-counter/full-plan-v1'))
write_json(L/'full-plan-v1/current-completion.json',aggregate_seeds([17,29,43],[],plan['plan_signature']))
tasks=read_jsonl(L/'neural-outputs/core-v1/inputs.jsonl');selections=[('U',0),('S-0',1),('F-16',2),('H-0',3),('F-0',4),('H-16',5)];requests=[];expected=[]
for label,index in selections:
    t=tasks[index];key=label+'::'+t['id'];p=grid()[label];requests.append({'request_id':key,'task':t,'policy':p})
    byid={r['id']:r for r in read_jsonl(L/'neural-outputs/core-v1'/(label+'.responses.jsonl'))};expected.append({'request_id':key,'response':byid[t['id']]})
write_jsonl(D/'queue-requests.jsonl',requests);write_jsonl(D/'queue-reference.jsonl',expected)
pairs=json.loads((L/'data-v1/interventions/pairs.json').read_text(encoding='utf8'));it={t['id']:t for t in read_jsonl(L/'data-v1/interventions/inputs.jsonl')};inter=[]
for pair in pairs:
    for suffix in ['a','b']:
        label='S-'+str(pair['policy_'+suffix]['thinking_budget']);t=it[pair[suffix]]
        inter.append({'request_id':label+'::'+t['id'],'task':t,'policy':pair['policy_'+suffix]})
write_jsonl(D/'intervention-requests.jsonl',inter)
try:full_run_proof({},L/'full-plan-v1/plan.json',L/'neural-runs/core-v1/continuous',D/'nonexistent-state.json',D/'queue-requests.jsonl',[],17)
except ValueError as exc:
    assert str(exc)=='full training not complete';rejected=str(exc)
else:raise AssertionError('diagnostic checkpoint accepted as full training')
write_json(D/'preparation.json',{'full_requests':7072,'diagnostic_requests':624,'full_plan_commands':len(plan['commands']),'full_plan_signature':plan['plan_signature'],
 'queue_requests':len(requests),'intervention_requests':len(inter),'full_completed_seeds':[],'full_mean':None,'diagnostic_full_proof_rejected':rejected,'new_model_calls':0})
print({'full_requests':7072,'commands':len(plan['commands']),'queue_requests':6,'intervention_requests':32,'full_training_executed':False})
