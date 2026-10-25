from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';sys.path.insert(0,str(L))
from neural_state import load_state,tree_hash
from route_io import write_json
rows=[]
for name in ['checkpoint.pt','checkpoint.pt.tmp']:
    p=L/'runs/core-v2/ppo-flawed-split'/name;s=load_state(p)
    rows.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
                'step':s['step'],'cost':s['cost'],'actor_calls':s['actor_calls'],'critic_calls':s['critic_calls'],'integrity_passed':True})
completed=[]
for mode in ['sft','ppo-exact']:
    a=load_state(L/'runs/core-v2'/(mode+'-continuous')/'checkpoint.pt');b=load_state(L/'runs/core-v2'/(mode+'-split')/'checkpoint.pt')
    assert tree_hash(a)==tree_hash(b)
    completed.append({'mode':mode,'full_state_equal':True,'cost_per_run':a['cost'],'actor_calls_per_run':a['actor_calls'],'critic_calls_per_run':a['critic_calls']})
c=load_state(L/'runs/core-v2/ppo-flawed-continuous/checkpoint.pt')
write_json(D/'failed-write-v2-evidence.json',{'terminal_exit':1,'error':'WinError5 during atomic checkpoint rename; file attributes Archive, not ReadOnly',
 'snapshots':rows,'successful_pairs':completed,'flawed_continuous_cost':c['cost'],'flawed_continuous_actor_calls':c['actor_calls'],
 'flawed_continuous_critic_calls':c['critic_calls'],'repair':'include Windows error5 in bounded rename retries; no permissions changed'})
print(json.dumps({'snapshots':[(x['path'],x['step']) for x in rows],'completed_pairs':len(completed)}))
