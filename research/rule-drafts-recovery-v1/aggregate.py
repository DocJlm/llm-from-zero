from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts'
def read(p):return json.loads(p.read_bytes())
rows=[]
for p in sorted(L.rglob('summary.json')):
 x=read(p)
 if 'model_counters' in x:rows.append({'path':p.relative_to(R).as_posix(),'counters':x['model_counters'],'backward_calls':x.get('backward_calls',0),'optimizer_updates':x.get('optimizer_updates_this_invocation',0)})
for name in ['boundaries-v1','generation-check-v1']:
 p=L/name/'results.json';x=read(p);rows.append({'path':p.relative_to(R).as_posix(),'counters':x['model_counters'],'backward_calls':0,'optimizer_updates':0})
portable=read(D/'portability-check.json');assert portable['passed']
for name,x in portable['neural_runs'].items():rows.append({'path':str(Path(portable['root'])/name/'summary.json'),'counters':x['model_counters'],'backward_calls':x.get('backward_calls',0),'optimizer_updates':x.get('optimizer_updates_this_invocation',0)})
counts={k:sum(r['counters'][k] for r in rows) for k in rows[0]['counters']};updates=sum(r['optimizer_updates'] for r in rows);backwards=sum(r['backward_calls'] for r in rows);assert updates==backwards==20
scores={k:read(L/f'score-greedy-{k}-v1/scores.json')['overall'] for k in ['base','single','double']}
result={'runs':rows,'captured_model_counters':counts,'captured_main_plus_draft_attempts':counts['main_attempts']+counts['draft_attempts'],'combined_calls_already_include_main_and_draft':True,'backward_calls':backwards,'optimizer_updates_total_across_separate_runs':updates,'longest_training_trajectory_updates':6,'additional_manual_replay_not_counter_captured':{'main_calls_derived':3,'draft_calls_derived':3,'reference':'manual-and-failed-runs.json'},'full_greedy_scores':scores,'complete_payload_training_recovery':True,'complete_payload_random_recovery':True,'portable_payloads_equal':len(portable['equal_payloads']),'no_learning_or_speedup_claim':True}
with (D/'run-summary.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:result[k] for k in ['captured_model_counters','backward_calls','optimizer_updates_total_across_separate_runs','longest_training_trajectory_updates']})
