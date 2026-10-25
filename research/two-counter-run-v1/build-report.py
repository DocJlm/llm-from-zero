from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import read_jsonl,write_json,write_jsonl
from run_layer import summaries,grid,aggregate_seeds
from prefix_queue import load_checkpoint,requests as read_requests,signature,validate_state,result_path,load_json
prepared=L/'prepared-diagnostic-v1';registry=read_jsonl(prepared/'registry.jsonl');byid={r['id']:r for r in registry}
main=[r for r in read_jsonl(prepared/'requests.jsonl') if byid[r['task']['id']]['split']!='intervention'];records=[]
core={label:{r['id']:r for r in read_jsonl(L/'neural-outputs/core-v1'/(label+'.responses.jsonl'))} for label in grid()}
for request in main:
    label=next(k for k,p in grid().items() if p==request['policy']);records.append({'request_id':request['request_id'],'response':core[label][request['task']['id']]})
inter=read_requests(D/'intervention-requests.jsonl');queue=L/'queues/run-v1/interventions';model=L/'neural-runs/core-v1/continuous/inference.pt'
state=validate_state(load_checkpoint(queue/'state.json'),inter,signature(model,D/'intervention-requests.jsonl'),queue);assert state['cursor']==32 and state['current'] is None
inter_records=read_jsonl(queue/'responses.jsonl');assert inter_records==[load_json(result_path(queue,i)) for i in range(32)]
requests=main+inter;records+=inter_records;pairs=json.loads((prepared/'pairs.json').read_text(encoding='utf8'))
assert len(requests)==len(records)==240
report=summaries(requests,records,registry,pairs)
assert report['submission_valid'] and report['missing_responses']==0 and all(x['result']['success'] is False for x in report['details'])
assert len(report['pairs'])==16 and all(p['both_correct'] is False for p in report['pairs'])
out=L/'reports/run-v1';out.mkdir(parents=True,exist_ok=False)
write_jsonl(out/'registered-requests.jsonl',requests);write_jsonl(out/'responses.jsonl',records);write_json(out/'diagnostic-report.json',report)
completion=aggregate_seeds([17,29,43],[],json.loads((L/'full-plan-v1/plan.json').read_text(encoding='utf8'))['plan_signature']);write_json(out/'full-completion.json',completion)
main_groups=[g for g in report['groups'] if g['length']=='all' and g['split']!='intervention']
write_json(D/'report-check.json',{'passed':True,'registered_diagnostic_requests':240,'reused_core_requests':208,'new_intervention_requests':32,'all_request_successes':0,
 'primary_conditions':13,'primary_denominator_each':16,'intervention_pairs':16,'both_correct_pairs':0,'both_complete_pairs':sum(p['both_complete'] for p in report['pairs']),
 'observed_answer_change_null_pairs':sum(p['observed_answer_change'] is None for p in report['pairs']),
 'raw_ids_equal_pairs':sum(p['raw_generated_ids_equal'] is True for p in report['pairs']),
 'length_strata_groups':sum(g['length']!='all' for g in report['groups']),'full_mean':None,'intervention_queue_cost':state['runtime_cost'],'intervention_logical_cost':state['logical_cost'],
 'scope':'Primary13x16 plus the16 preregistered pairs only. Other384 intervention/policy combinations in the exploratory diagnostic preparation were not executed. Full plan retains7072 requests per seed.',
 'weights_sha256':hashlib.sha256(model.read_bytes()).hexdigest()})
print({'diagnostic_requests':240,'primary_successes':[0,16],'pairs_correct':[0,16],'length_strata':sum(g['length']!='all' for g in report['groups']),'full_mean':None})
