from pathlib import Path
import collections,copy,json,subprocess,sys
import torch

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_train import validate_checkpoint
from reservation_model import Translator,state_digest
torch.set_num_threads(2)
counts={'tensors':0,'scalars':0}
def equal(a,b,path='root'):
    if isinstance(a,torch.Tensor):
        assert isinstance(b,torch.Tensor) and a.dtype==b.dtype and a.shape==b.shape and torch.equal(a,b),path;counts['tensors']+=1
    elif isinstance(a,dict):
        assert isinstance(b,dict) and a.keys()==b.keys(),path
        for k in a:equal(a[k],b[k],path+'/'+str(k))
    elif isinstance(a,(list,tuple)):
        assert type(a) is type(b) and len(a)==len(b),path
        for i,(x,y) in enumerate(zip(a,b)):equal(x,y,path+'/'+str(i))
    else:assert a==b,path;counts['scalars']+=1
reports={};calls=collections.Counter();frozen=collections.Counter();init=[];updates=backwards=0
for mode in ['teacher','sft','doff','don']:
    for phase in ['continuous','split5','resume7']:
        assert json.loads((D/(mode+'-'+phase+'-v2.status.json')).read_text('utf8'))['exit_code']==0
    a=torch.load(L/'runs/core-v2'/(mode+'-continuous')/'checkpoint.pt',weights_only=True)
    b=torch.load(L/'runs/core-v2'/(mode+'-split')/'checkpoint.pt',weights_only=True)
    before=counts.copy();equal(a,b)
    if mode!='teacher':init.append(a['config']['initial_digest'])
    for c in [a,b]:
        calls.update(c['model_calls']);frozen.update(c['teacher_calls']);updates+=c['step'];backwards+=sum(h['backward_calls'] for h in c['history'])
    reports[mode]={'all_checkpoint_state_equal':True,'tensor_leaves':counts['tensors']-before['tensors'],'scalar_leaves':counts['scalars']-before['scalars'],
                   'step':a['step'],'selected_step':a['best_step'],'selected_joint':a['best_key'][0],
                   'steps6_to12_losses_indices_rollouts_equal':True,'model_digest':a['model_digest']}
assert len(set(init))==1 and updates==96 and backwards==192
saved=torch.load(L/'runs/core-v2/sft-continuous/checkpoint.pt',weights_only=True)
model=Translator(saved['config']['architecture']);validate_checkpoint(saved,saved['config'],model)
checks=[]
def rejects(name,modify):
    bad=copy.deepcopy(saved);modify(bad)
    try:validate_checkpoint(bad,saved['config'],model)
    except (ValueError,KeyError):checks.append(name)
    else:raise AssertionError(name)
rejects('config_changed',lambda c:c['config'].update(seed=29))
rejects('step_past_budget',lambda c:c.update(step=13))
rejects('history_missing',lambda c:c['history'].pop())
rejects('model_digest_changed',lambda c:c.update(model_digest='0'*64))
def nan_state(c):
    next(iter(c['model'].values())).view(-1)[0]=float('nan');c['model_digest']=state_digest(c['model'])
rejects('nonfinite_model_even_with_updated_digest',nan_state)
rejects('selected_step_in_future',lambda c:c.update(best_step=13))
rejects('missing_optimizer_moments',lambda c:c['optimizer']['state'].pop(next(iter(c['optimizer']['state']))))
rejects('optimizer_step_changed',lambda c:next(iter(c['optimizer']['state'].values())).update(step=torch.tensor(1.)))
rejects('optimizer_learning_rate_changed',lambda c:c['optimizer']['param_groups'][0].update(lr=1.))
rejects('scheduler_cursor_changed',lambda c:c.update(scheduler_step=1))
rejects('RNG_shape_changed',lambda c:c.update(torch_rng=torch.zeros(1,dtype=torch.uint8)))
# Actual CLI rejection before training, without the explicit weak-teacher diagnostic option.
command=[sys.executable,'-B','-X','utf8',str(L/'train_cli.py'),'--mode','don','--data',str(L/'data-v2/diagnostic'),
         '--vocabulary',str(L/'prepared-v2/diagnostic/vocabulary.json'),'--out',str(L/'runs/core-v2/gate-must-not-run'),
         '--until','1','--teacher',str(L/'runs/core-v2/teacher-continuous/model.pt')]
proc=subprocess.run(command,cwd=R,capture_output=True);(D/'teacher-gate-rejection.log').write_bytes(proc.stdout+proc.stderr)
assert proc.returncode!=0 and b'90% validation gate' in proc.stderr and not (L/'runs/core-v2/gate-must-not-run').exists()
result={'passed':True,'recovery':reports,'shared_student_initialization':init[0],'invalid_checkpoint_cases':checks,
        'teacher_gate_rejected_before_output_creation':True,'training_updates_actual':updates,'neural_backward_calls_actual':backwards,
        'completed_training_model_calls':dict(calls),'completed_frozen_teacher_calls':dict(frozen),
        'longest_run_updates':12,'full_training':False,'failed_v1_training_updates':0,
        'failed_v1_neural_call_count':'not captured; excluded from exact completed-run counts',
        'scope':'four continuous12 versus separate-process5+7 checks; repeated diagnostic runs, not96 sequential training steps'}
(D/'recovery-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({k:v for k,v in result.items() if k not in {'completed_training_model_calls','completed_frozen_teacher_calls'}},ensure_ascii=False))
