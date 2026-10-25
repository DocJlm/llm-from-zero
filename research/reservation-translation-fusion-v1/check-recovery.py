from pathlib import Path
from collections import Counter
import json,sys
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';torch.set_num_threads(2)
counts={'tensors':0,'scalars':0}
def equal(a,b,path='root'):
    if isinstance(a,torch.Tensor):assert isinstance(b,torch.Tensor) and a.dtype==b.dtype and a.shape==b.shape and torch.equal(a,b),path;counts['tensors']+=1
    elif isinstance(a,dict):
        assert isinstance(b,dict) and a.keys()==b.keys(),path
        for key in a:equal(a[key],b[key],path+'/'+str(key))
    elif isinstance(a,(list,tuple)):
        assert type(a) is type(b) and len(a)==len(b),path
        for i,(x,y) in enumerate(zip(a,b)):equal(x,y,path+'/'+str(i))
    else:assert a==b,path;counts['scalars']+=1
for item in json.loads((D/'run-plan.json').read_text('utf8')):assert json.loads((D/(item['label']+'.status.json')).read_text('utf8'))['exit_code']==0
a=torch.load(L/'runs/fusion-v1/continuous/checkpoint.pt',weights_only=True);b=torch.load(L/'runs/fusion-v1/split/checkpoint.pt',weights_only=True);equal(a,b)
old=json.loads((L/'runs/core-v2/sft-continuous/process-0000-0012.json').read_text('utf8'))
assert a['config']['common_initial_digest']==old['initial_digest']
calls=Counter(a['model_calls']);calls.update(b['model_calls'])
result={'passed':True,'continuous12_vs_5_plus_7_all_state_equal':True,'tensor_leaves':counts['tensors'],'scalar_leaves':counts['scalars'],
        'steps6_to12_losses_indices_input_lengths_equal':True,'common_initial_digest':a['config']['common_initial_digest'],'same_common_initialization_as_SFT':True,
        'selected_step':a['best_step'],'selected_validation_joint':a['best_key'][0],'selected_validation_loss':-a['best_key'][1],
        'updates_actual_repeated':a['step']+b['step'],'neural_backward_calls':sum(h['backward_calls'] for c in [a,b] for h in c['history']),
        'training_model_calls':dict(calls),'longest_run':12,'full_training_executed':False}
assert result['updates_actual_repeated']==24 and result['neural_backward_calls']==48
(D/'recovery-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(result))
