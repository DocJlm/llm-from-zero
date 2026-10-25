from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';sys.path.insert(0,str(L))
from neural_state import load_state,tree_hash
from route_io import write_json
out=L/'runs/core-v1/ppo-exact-continuous';rows=[]
for name in ['checkpoint.pt','checkpoint.pt.tmp']:
    p=out/name;s=load_state(p)
    rows.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'payload_integrity_passed':True,
                'step':s['step'],'cost':s['cost'],'actor_calls':s['actor_calls'],'critic_calls':s['critic_calls'],
                'pending_epochs_done':s['pending']['epochs_done'] if s['pending'] else None})
a=load_state(L/'runs/core-v1/sft-continuous/checkpoint.pt');b=load_state(L/'runs/core-v1/sft-split/checkpoint.pt')
assert tree_hash(a)==tree_hash(b)
write_json(D/'failed-write-v1-evidence.json',{'terminal_process_exit':1,'error':'WinError32 during atomic os.replace of checkpoint',
    'snapshots':rows,'known_failed_run_completed_work':rows[-1],'old_SFT_full_state_match':True,'old_SFT_cost_per_run':a['cost'],
    'old_SFT_actor_calls_per_run':a['actor_calls'],'repair':'bounded sharing-violation rename retries; new core-v2 runs retain v1 evidence'})
print(json.dumps({'snapshots':[(x['path'],x['step']) for x in rows],'sft_old_equal':True}))
