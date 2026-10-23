from pathlib import Path
import json,hashlib,math
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for version in ['v1','v2']:
 source=read(D/f'runtime-source-{version}.json')
 for row in source['files']:
  p=R/row['path'] if version=='v2' else D/'before/runtime-v1'/Path(row['path']).name
  assert sha(p)==row['sha256'],p
assert (L/'train-full-v1/metrics.jsonl').read_bytes()==(L/'train-full-v2/metrics.jsonl').read_bytes()
assert read(L/'train-full-v1/summary.json')['model_sha256']==read(L/'train-full-v2/summary.json')['model_sha256']
timing=[]
for name in ['generate-full-v1','generate-full-v2','generate-paused-v2','generate-resumed-v2','generate-split-v2']:
 summary=read(L/name/'summary.json');rows=read(L/name/'timings.json')['rows'];assert len(rows)==summary['forward_calls_this_invocation'];assert sum(row['processed_input_tokens'] for row in rows)==summary['processed_positions_this_invocation']
 for row in rows:assert all(type(row[k]) in [int,float] and math.isfinite(row[k]) and row[k]>=0 for k in ['model_seconds','sampling_seconds'])
 model=sum(x['model_seconds'] for x in rows);sampling=sum(x['sampling_seconds'] for x in rows);assert model+sampling<=summary['elapsed_seconds_this_invocation']+.01
 timing.append({'run':name,'measured_calls':len(rows),'model_call_seconds_sum':model,'sampling_seconds_sum':sampling,'scope':'component timers; not end-to-end TTFT or service latency; concurrent diagnostic processes are not controlled speed benchmarks'})
full=read(L/'generate-full-v2/timings.json')['rows'];parts=read(L/'generate-paused-v2/timings.json')['rows']+read(L/'generate-resumed-v2/timings.json')['rows']
keys=['request_id','token_index','prefill','processed_input_tokens'];assert [{k:r[k] for k in keys} for r in full]==[{k:r[k] for k in keys} for r in parts]
result={'passed':True,'runtime_source_v1_retained_and_v2_fixed':True,'v1_v2_training_metrics_same_bytes':True,'v1_v2_trained_model_identity_same':True,'optimizer_validator_change_did_not_change_training_computation':True,'full_and_resumed_work_trace_same':True,'timing_components':timing,'timing_values_not_compared_for_equality':True}
with (D/'run-audit.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'timing_runs':len(timing),'work_trace_entries':len(full)})
