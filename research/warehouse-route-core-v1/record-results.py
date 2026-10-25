from pathlib import Path
from collections import Counter
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';sys.path.insert(0,str(L))
from route_io import write_json,write_jsonl
from neural_state import load_state
from independent_score import score,grade
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
cost=Counter();actor=Counter();critic=Counter();runs=[]
for version,modes in [('v1',['sft','ppo-exact']),('v2',['sft','ppo-exact','ppo-flawed']),('v3',['sft','ppo-exact','ppo-flawed'])]:
    for mode in modes:
        branches=['continuous'] if version=='v1' and mode=='ppo-exact' else ['continuous','split']
        for branch in branches:
            p=L/'runs'/('core-'+version)/(mode+'-'+branch)/'checkpoint.pt'
            is_failed=(version=='v1' and mode=='ppo-exact') or (version=='v2' and mode=='ppo-flawed' and branch=='split')
            if is_failed:p=p.with_name('checkpoint.pt.tmp')
            s=load_state(p);cost.update(s['cost']);actor.update(s['actor_calls']);critic.update(s['critic_calls'])
            runs.append({'version':version,'mode':mode,'branch':branch,'steps_actually_computed':s['step'],
                         'complete_temp_after_failed_rename':is_failed,'state':info(p),'cost':s['cost']})
assert cost['actor_updates']==178 and cost['critic_updates']==124 and cost['backward_calls']==1208
mechanism=json.loads((D/'mechanism-results-v1.json').read_text(encoding='utf8'))
portable=json.loads((D/'portable-inference-check.json').read_text(encoding='utf8'))
inference=Counter()
for row in portable['results']:
    inference.update(row['local_calls'])
    for run in row['external_runs']:inference.update(run['calls'])
write_json(D/'execution-summary.json',{'training_logical_runs':runs,'total_training_cost_including_retries':dict(cost),
 'training_actor_calls':dict(actor),'training_critic_calls':dict(critic),'additional_mechanism_calls':mechanism['model_calls'],
 'additional_mechanism_backwards':7,'of_which_pure_scalar_tensor_backward':1,'additional_mechanism_critic_updates':1,
 'local_and_external_evaluation_calls':dict(inference),'evaluation_input_rows':144,
 'latest_nominal_policy_budget_per_mode':12,'full_three_seed_completed':False,'model_API_calls':0,'GPU_runs':0,
 'upstream_weights_downloaded':0,'dependency_installs':0,'new_agents':0,'new_listening_requests':0})
# External scorer entrypoint is also exercised on each already generated original-ID output.
external=Path(portable['external_root']);scores=[]
for mode in ['sft','ppo-exact','ppo-flawed']:
    output=external/(mode+'-external-score.json')
    cmd=[sys.executable,'-B',str(external/'unpacked-new-directory/score_cli.py'),'--inputs',str(external/(mode+'-original-inputs.jsonl')),
         '--responses',str(external/(mode+'-original-outputs/responses.jsonl')),'--out',str(output)]
    proc=subprocess.run(cmd,cwd=external/'unpacked-new-directory',capture_output=True,text=True,encoding='utf8');assert proc.returncode==0,(proc.stdout,proc.stderr)
    actual=json.loads(output.read_text(encoding='utf8'));expected=json.loads((L/'results/core-v3'/mode/'strict-score.json').read_text(encoding='utf8'))
    assert actual==expected;scores.append({'mode':mode,'exit_code':0,'full_score_equal':True,'tasks':16})
write_json(D/'package-score-check.json',{'external_score_processes':scores,'model_calls':0})
examples=[]
s=load_state(L/'runs/core-v3/ppo-flawed-continuous/checkpoint.pt')
for phase,groups in [('warmup',[x['rollout'] for x in s['warmup']]),('policy',s['rollouts'])]:
    for g in groups:
        for r in g['rows']:
            if r['reward']==1 and not r['strict_success']:
                examples.append({'phase':phase,'id':r['task']['id'],'task':r['task'],'actions':r['actions'],
                                 'flawed_reward':1,'independent_grade':grade(r['task'],r['actions']),'behavior_version':r['behavior_version']})
write_json(D/'observed-false-positives.json',{'examples':examples,'claim':'Actual sampled erroneous positive rewards; not proof of learned exploitation.'})
cache=json.loads((D/'api-source-cache.json').read_text(encoding='utf8'))
records=[]
for row in cache['files']:
    name=Path(row['path']).name
    records.append({'path':row['path'],'sha256':row['sha256'],'version':'PyTorch2.9.1+cpu',
       'upstream_url':'https://github.com/pytorch/pytorch/blob/v2.9.1/torch/'+('nn/modules/transformer.py' if name=='transformer.py' else 'random.py'),
       'read_ranges':[[185,250],[319,338]] if name=='transformer.py' else [[1,31]],'status':'partial_source_read',
       'observation':'True blocks Transformer attention; key-padding shapes; cloned layer reinitialization and nested-tensor setting.' if name=='transformer.py' else 'Default get/set RNG state is CPU-only; no CUDA state recovery claim.'})
write_jsonl(R/'research/reading/warehouse-route-core-v1.jsonl',records)
write_json(R/'research/manifests/warehouse-route-core-v1.json',{'sources':records,'new_full_paper_credit':0,'new_Datawhale_credit':0,
    'context7_excerpts_only':cache['context7'],'upstream_snapshots_committed':False})
write_json(D/'tool-events.json',{'failed_runs':[{'label':'diagnostics-v1','error':'WinError32 checkpoint rename','committed_step':9,'complete_temp_step':10,
   'evidence':'failed-write-v1-evidence.json'},{'label':'diagnostics-v2','error':'WinError5 checkpoint rename','committed_step':11,'complete_temp_step':12,
   'evidence':'failed-write-v2-evidence.json'}],'latest_diagnostics':'v3 all three mode pairs passed',
   'actions':'Added bounded retries for Windows5/32/33, no permissions changes; retained old sources/states/costs.',
   'process_handling':'Observed terminal exits before inspecting and rerunning; no timeout-triggered restart.'})
print(json.dumps({'training_cost':dict(cost),'sampled_false_positives':len(examples),'external_score_processes':3},ensure_ascii=False))
