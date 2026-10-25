"""Produce genuine PPO versions0/2/4 from the same registered training lineage."""
from pathlib import Path
import hashlib,json,subprocess,sys,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';sys.path.insert(0,str(L))
from neural_state import load_state,save_state,tree_hash
from neural_model import ARCH,VOCAB,state_hash
from route_io import write_json
out=L/'runs/queue-policy-v1';snapshots=L/'queue-policies-v1';snapshots.mkdir(exist_ok=False)
initial=L/'runs/core-v3/sft-continuous/model.pt';base=load_state(initial);rows=[]
save_state(snapshots/'version-0.pt',dict(base,policy_update=0))
rows.append({'version':0,'file':'version-0.pt','model_hash':base['model_hash'],'actual_PPO_updates':0})
for step in [2,4]:
    command=[sys.executable,'-B','-X','utf8',str(L/'neural_train_cli.py'),'--config',str(L/'configs/diagnostic-ppo-exact.json'),
        '--out',str(out),'--until',str(step),'--initial',str(initial)]
    if step==4:command.append('--resume')
    start=time.time();log=D/f'policy-until-{step}.log'
    with log.open('xb') as stream:r=subprocess.run(command,cwd=R,stdout=stream,stderr=subprocess.STDOUT)
    write_json(D/f'policy-until-{step}.status.json',{'command':command,'exit_code':r.returncode,'seconds':time.time()-start})
    assert r.returncode==0,step
    state=load_state(out/'checkpoint.pt');assert state['step']==step
    original=load_state(L/'runs/core-v3/ppo-exact-continuous/checkpoint.pt')
    expected=[g['behavior_hash'] for g in original['rollouts'] if g['behavior_version']==step];assert len(expected)==1
    assert state_hash(state['actor'])==expected[0]
    bundle={'format':'warehouse-model-v1','architecture':ARCH,'vocabulary':list(VOCAB),'model':state['actor'],'model_hash':expected[0],
            'selection':{'policy_update_snapshot':step,'validation_selection':False},'training_contract_hash':tree_hash(state['contract']),
            'parameters':261003,'policy_update':step}
    save_state(snapshots/f'version-{step}.pt',bundle);rows.append({'version':step,'file':f'version-{step}.pt','model_hash':expected[0],'actual_PPO_updates':step})
for row in rows:row['sha256']=hashlib.sha256((snapshots/row['file']).read_bytes()).hexdigest()
write_json(snapshots/'manifest.json',{'format':'warehouse-policy-lineage-v1','policies':rows,'initial_SFT_model_hash':base['model_hash'],
    'lineage':'registered diagnostic PPO-exact, shared initial SFT; snapshots equal original core-v3 behavior hashes',
    'schedule':[{'at_event':0,'version':0},{'at_event':4,'version':2},{'at_event':12,'version':4}],
    'max_staleness':2,'seed':71,'scope':'predetermined replay of real snapshots, not concurrent learner updates'})
write_json(D/'snapshot-training-cost.json',{'cost':state['cost'],'actor_calls':state['actor_calls'],'critic_calls':state['critic_calls'],
    'additional_actual_training':True,'states_match_prior_lineage':True,'policy_updates':4,'critic_warmup_updates':2})
print({'snapshots':[x['version'] for x in rows],'cost':state['cost']})
