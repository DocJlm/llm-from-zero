from pathlib import Path
import copy,hashlib,json,sys
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import write_json
from neural_state import load_state,tree_hash
from neural_train import validate_state,contract
from neural_data import dataset

run=L/'neural-runs/core-v1';a=load_state(run/'continuous/checkpoint.pt');b=load_state(run/'split/checkpoint.pt');tensor_leaves=[];primitive_leaves=[]
def equal(x,y,path='state'):
    if isinstance(x,torch.Tensor):
        assert isinstance(y,torch.Tensor) and x.dtype==y.dtype and x.shape==y.shape and torch.equal(x,y),path;tensor_leaves.append(path)
    elif isinstance(x,dict):
        assert isinstance(y,dict) and set(x)==set(y),path
        for key in x:equal(x[key],y[key],path+'/'+str(key))
    elif isinstance(x,(list,tuple)):
        assert type(x)==type(y) and len(x)==len(y),path
        for i,(left,right) in enumerate(zip(x,y)):equal(left,right,path+'/'+str(i))
    else:assert type(x)==type(y) and x==y,path;primitive_leaves.append(path)
equal(a,b);assert tree_hash(a)==tree_hash(b)
middle=load_state(run/'split/checkpoint-step5.pt');assert middle['step']==5 and middle['config']['total_steps']==12 and middle['schedule']['next_step']==5
c=a['config'];locked=contract(L/'data-v1',c);val,records=dataset(L/'data-v1/diagnostic','validation');_,train_records=dataset(L/'data-v1/diagnostic','train')
validate_state(a,c,locked,len(train_records),len(val))
mutations=[
 ('format',lambda s:s.update(format='wrong')),
 ('config',lambda s:s['config'].update(learning_rate=.1)),
 ('source',lambda s:s['contract']['sources'].update({'neural_model.py':'wrong'})),
 ('data',lambda s:s['contract']['data'].update({'train/inputs.jsonl':'wrong'})),
 ('step',lambda s:s.update(step=13)),
 ('sampler_cursor',lambda s:s['sampler'].update(cursor=3)),
 ('sampler_order',lambda s:s['sampler']['order'].__setitem__(0,s['sampler']['order'][1])),
 ('optimizer_lr',lambda s:s['optimizer']['param_groups'][0].update(lr=.2)),
 ('optimizer_decay',lambda s:s['optimizer']['param_groups'][0].update(weight_decay=.2)),
 ('optimizer_moment',lambda s:s['optimizer']['state'][0]['exp_avg'].fill_(float('nan'))),
 ('best_weights',lambda s:s['best']['weights']['embedding.weight'].__setitem__((0,0),1.)),
 ('schedule',lambda s:s['schedule'].update(total=5)),
 ('torch_rng_shape',lambda s:s.update(torch_rng=torch.zeros(2,dtype=torch.uint8))),
 ('target_token_counter',lambda s:s.update(training_target_tokens=0)),
 ('missing_model_tensor',lambda s:s['model'].pop('norm.weight')),
 ('validation_schedule',lambda s:s['validation'].pop(0))]
rejections=[]
for name,mutate in mutations:
    altered=copy.deepcopy(a);mutate(altered)
    try:validate_state(altered,c,locked,len(train_records),len(val))
    except (ValueError,RuntimeError,TypeError,KeyError) as error:rejections.append({'name':name,'error':str(error)})
    else:raise AssertionError('invalid checkpoint accepted: '+name)
validation_equal=[]
for p in sorted((run/'continuous').glob('validation-*.json')):
    assert p.read_bytes()==(run/'split'/p.name).read_bytes();validation_equal.append(p.name)
assert tree_hash(load_state(run/'continuous/inference.pt'))==tree_hash(load_state(run/'split/inference.pt'))
work={k:a['work'][k]*2 for k in a['work']};summary={'passed':True,'comparison':'continuous12 vs new-process5+7 with total12 throughout','state_hash':tree_hash(a),
 'tensor_leaves_exact':len(tensor_leaves),'primitive_leaves_exact':len(primitive_leaves),'validation_files_byte_equal':validation_equal,
 'step5_sampler_cursor':middle['sampler']['cursor'],'step5_total_steps':middle['config']['total_steps'],'bad_checkpoint_rejections':rejections,
 'parameters':25312,'validation_successes':a['best']['successes'],'validation_denominator':8,'best_step':a['best']['step'],
 'two_run_optimizer_updates':24,'two_run_backwards':a['backwards']*2,'two_run_training_target_tokens':a['training_target_tokens']*2,'two_run_work':work,
 'full_training_executed':False,'actual_max_updates_one_model':12}
write_json(D/'recovery-check.json',summary);print(json.dumps({k:v for k,v in summary.items() if k!='bad_checkpoint_rejections'},ensure_ascii=False))
