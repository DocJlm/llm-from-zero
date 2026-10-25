from pathlib import Path
import copy,json,shutil,sys,tempfile
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';sys.path.insert(0,str(L))
from neural_state import load_state,save_state,tree_hash
from neural_train import train
from route_io import write_json
root=Path(tempfile.mkdtemp(prefix='warehouse-recovery-v1-'));initial=L/'runs/core-v3/sft-continuous/model.pt'
reopened=[]
for mode in ['sft','ppo-exact','ppo-flawed']:
    original=L/'runs/core-v3'/(mode+'-continuous');out=root/mode;out.mkdir()
    shutil.copyfile(original/'checkpoint.pt',out/'checkpoint.pt')
    before=load_state(out/'checkpoint.pt');c=json.loads((L/'configs'/('diagnostic-'+mode+'.json')).read_text(encoding='utf8'))
    train(c,out,12,True,None if mode=='sft' else initial);after=load_state(out/'checkpoint.pt')
    assert tree_hash(before)==tree_hash(after)
    reopened.append({'mode':mode,'full_state_equal':True,'new_model_calls':0,'new_updates':0,'export_restored':(out/'model.pt').is_file()})

base=load_state(L/'runs/core-v3/ppo-exact-continuous/checkpoint.pt');config=base['contract']['config'];cases=[]
def mutate(label,fn):
    s=copy.deepcopy(base);fn(s);out=root/('bad-'+label);out.mkdir();save_state(out/'checkpoint.pt',s)
    try:train(config,out,12,True,initial)
    except (ValueError,RuntimeError,KeyError) as exc:cases.append({'case':label,'rejected':True,'error':str(exc)[:250]})
    else:raise AssertionError(label+' accepted')
mutate('total-budget',lambda s:s['contract']['config'].update(total_steps=13))
mutate('source',lambda s:s['contract']['sources'].update({'neural_model.py':'0'*64}))
mutate('data',lambda s:s['contract']['data'].update({'train/inputs.jsonl':'0'*64}))
mutate('runtime',lambda s:s['contract']['runtime'].update(threads=3))
mutate('initializer',lambda s:s['contract'].update(initializer_sha256='0'*64))
mutate('scheduler',lambda s:s['scheduler'].update(next_step=11))
mutate('history',lambda s:s['history'].pop())
mutate('history-order',lambda s:s['history'][0].update(step=2))
mutate('step',lambda s:s.update(step=13))
mutate('extra-pending',lambda s:s.update(pending={'epochs_done':1,'behavior_version':11,'rows':[]}))
mutate('actor-shape',lambda s:s['actor'].update({'head.weight':torch.zeros(1,1)}))
out=root/'bad-integrity';out.mkdir();save_state(out/'checkpoint.pt',base)
envelope=torch.load(out/'checkpoint.pt',weights_only=True);envelope['payload']['step']=11;torch.save(envelope,out/'checkpoint.pt')
try:train(config,out,12,True,initial)
except ValueError as exc:cases.append({'case':'integrity','rejected':True,'error':str(exc)})
else:raise AssertionError('integrity accepted')
write_json(D/'recovery-check.json',{'external_root':str(root),'completed_reopens':reopened,'rejection_cases':cases,
      'note':'Deliberate local corrupted fixtures; no fault results counted as model training.'})
print({'completed_noop_reopens':len(reopened),'rejections':len(cases)})
