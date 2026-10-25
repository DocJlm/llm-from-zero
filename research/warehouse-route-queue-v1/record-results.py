from pathlib import Path
from collections import Counter
import hashlib,json,sys,urllib.request
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';sys.path.insert(0,str(L))
from route_io import write_json,write_jsonl
from neural_state import load_state,tree_hash
from neural_model import ACTIONS,BOS,encode_task,pad,log_distribution
from neural_infer import load_model
torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
state=load_state(L/'queues/version-v2/continuous/state.pt');manifest=json.loads((L/'queue-policies-v1/manifest.json').read_text(encoding='utf8'))
models={v['version']:load_model(L/'queue-policies-v1'/v['file'])[0] for v in manifest['policies']}
tasks=[json.loads(line) for line in (L/'data-v1/diagnostic/test/inputs.jsonl').read_text(encoding='utf8').splitlines()]
max_error=0.;count=0;mixed=[]
for task,row in zip(tasks,state['rows']):
    if len({t['version'] for t in row['tokens']})>1:mixed.append(row['id'])
    for tokens in [row['tokens']]+[d['tokens'] for d in row['discarded']]:
        prefix=[BOS]
        for token in tokens:
            model=models[token['version']]
            with torch.no_grad():lp=log_distribution(model(pad([encode_task(task)],0),torch.tensor([prefix])),[task])[0,-1]
            action=ACTIONS.index(token['action']);error=abs(float(lp[action])-token['logprob']);max_error=max(max_error,error)
            assert error<3e-5;prefix.append(action);count+=1
calls=Counter()
for m in models.values():calls.update(m.calls)
write_json(D/'probability-replay.json',{'audited_tokens_including_discarded':count,'maximum_logprob_error':max_error,
 'mixed_version_final_rows':mixed,'actual_model_calls':dict(calls),'sampling_calls':0,'backward_calls':0,
 'claim':'Recomputed each saved chosen-token conditional probability under its recorded version and prefix; not an unbiasedness proof.'})
queue_calls=Counter();queue_tokens=0;logical=[]
for version,cases in [('v1',['continuous','split','fault']),('v2',['continuous','split','fault'])]:
    for case in cases:
        root=L/'queues'/('version-'+version)/case;s=load_state(root/'state.pt');cost=dict(s['cost']);queue_tokens+=cost.pop('generated_tokens');queue_calls.update(cost)
        logical.append({'version':version,'case':case,'committed_tokens':s['cost']['generated_tokens'],'state_sha256':hashlib.sha256((root/'state.pt').read_bytes()).hexdigest()})
        if case=='fault':
            f=json.loads((root/'fault.json').read_text(encoding='utf8'));queue_calls.update(f['uncommitted_model_calls']);queue_tokens+=f['uncommitted_tokens']
old_a=load_state(L/'queues/version-v1/continuous/state.pt');old_b=load_state(L/'queues/version-v1/split/state.pt');assert tree_hash(old_a)==tree_hash(old_b)
portable=json.loads((D/'portable-check.json').read_text(encoding='utf8'))
for report in portable['successful_invocations']:
    queue_calls.update(report['new_model_calls']);queue_tokens+=report['new_events']
assert queue_tokens==400 and queue_calls['forward_calls']==400
group=json.loads((L/'group-sampling/v1/summary.json').read_text(encoding='utf8'))
all_rows=[r for g in json.loads((L/'group-sampling/v1/groups.json').read_text(encoding='utf8')) for r in g['rows']]
write_json(D/'execution-summary.json',{'snapshot_training':json.loads((D/'snapshot-training-cost.json').read_text(encoding='utf8')),
 'queue_logical_runs':logical,'queue_actual_generated_tokens_including_uncommitted_and_portable':queue_tokens,'queue_actual_model_calls':dict(queue_calls),
 'additional_probability_replay_model_calls':dict(calls),'group_sampling_model_calls':group['actual_model_calls'],
 'group_strict_successes':sum(r['strict_reward'] for r in all_rows),'group_training_reward_positives':sum(r['training_reward'] for r in all_rows),
 'group_criterion_optimization_updates':0,'full_CPU_training_executed':False,'model_API_calls':0,'GPU_runs':0,
 'dependency_installs':0,'upstream_weights_downloaded':0,'new_agents':0,'new_listening_requests':0})
write_json(D/'tool-events.json',{'first_fault_trial':{'status':'failed_before_intended_self_termination',
 'error':'PermissionError reading terminate.ready after its creation','harness_exit':1,'raw_actual_worker_exit_code_not_saved':True,
 'committed_tokens':6,'computed_uncommitted_tokens':1,'no_forced_termination_credit':True,
 'retained_sources':['before/prefix_queue-v1.py','before/run-queue-checks-v1.py'],'logs':['queue-checks-v1.log','queue-self-terminate.log']},
 'repair':'Bounded wait/retry for the test control file; persist actual terminal code before asserting it.',
 'second_fault_trial':{'actual_worker_pid':34468,'launcher_pid':35988,'handle_before_exit_code':259,'handle_after_exit_code':86,
 'terminal_verified_before_recovery':True,'source':'queue-self-terminate-v2.status.json'},
 'same_input_old_continuous_and_split_states_equal':True})
C=R/'.references/warehouse-route-queue-v1';C.mkdir(exist_ok=False)
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}));sources=[]
for name,url,scope,note in [
 ('python-msvcrt.html','https://docs.python.org/3.13/library/msvcrt.html','File Operations: locking and LK_* constants',
  'Nonblocking byte-range locking fails immediately on conflict; range starts at current file position and may extend past EOF.'),
 ('terminate-process.html','https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-terminateprocess',
  'Parameters, return value, Remarks','Self-termination does not return; wait on an actual process handle to establish termination before recovery.')]:
    with opener.open(url,timeout=30) as response:raw=response.read()
    path=C/name;path.write_bytes(raw);sources.append({'url':url,'path':path.relative_to(R).as_posix(),'sha256':hashlib.sha256(raw).hexdigest(),
         'bytes':len(raw),'reading_status':'adopted_sections_read_via_official_web_view','scope':scope,'observation':note,'full_page_credit':0})
write_jsonl(R/'research/reading/warehouse-route-queue-v1.jsonl',sources)
write_json(R/'research/manifests/warehouse-route-queue-v1.json',{'sources':sources,'new_full_paper_credit':0,'new_Datawhale_credit':0,'upstream_snapshots_committed':False})
print(json.dumps({'queue_actual_tokens':queue_tokens,'replay_tokens':count,'logprob_max_error':max_error,'mixed_final_rows':mixed,
 'group_strict_successes':sum(r['strict_reward'] for r in all_rows),'group_reward_positives':sum(r['training_reward'] for r in all_rows)},ensure_ascii=False))
