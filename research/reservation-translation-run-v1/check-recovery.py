from pathlib import Path
from collections import Counter
import hashlib,json,subprocess,sys
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
torch.set_num_threads(2);counts={'tensors':0,'scalars':0}
def equal(a,b,path='root'):
    if isinstance(a,torch.Tensor):assert isinstance(b,torch.Tensor) and a.dtype==b.dtype and a.shape==b.shape and torch.equal(a,b),path;counts['tensors']+=1
    elif isinstance(a,dict):
        assert isinstance(b,dict) and a.keys()==b.keys(),path
        for k in a:equal(a[k],b[k],path+'/'+str(k))
    elif isinstance(a,(list,tuple)):
        assert type(a) is type(b) and len(a)==len(b),path
        for i,(x,y) in enumerate(zip(a,b)):equal(x,y,path+'/'+str(i))
    else:assert a==b,path;counts['scalars']+=1
calls=Counter();teachers=Counter();updates=backwards=0;results={}
for mode in ['sft','don']:
    for phase in ['continuous','split2','resume4']:assert json.loads((D/(mode+'-'+phase+'-v1.status.json')).read_text('utf8'))['exit_code']==0
    a=torch.load(L/'runs/run-v1'/(mode+'-continuous')/'checkpoint.pt',weights_only=True)
    b=torch.load(L/'runs/run-v1'/(mode+'-split')/'checkpoint.pt',weights_only=True)
    before=counts.copy();equal(a,b)
    for c in [a,b]:
        calls.update(c['model_calls']);teachers.update(c['teacher_calls']);updates+=c['step'];backwards+=sum(x['backward_calls'] for x in c['history'])
    results[mode]={'all_state_equal':True,'tensor_leaves':counts['tensors']-before['tensors'],'scalar_leaves':counts['scalars']-before['scalars'],
                   'step':a['step'],'selected_step':a['best_step'],'selected_joint':a['best_key'][0],'validation_batch_size':a['config']['validation_batch_size'],
                   'validation_steps':[v['step'] for v in a['validations']]}
old=L/'runs/core-v2/sft-continuous';names=['checkpoint.pt','history.json','validation.json','config.json','model.pt']
hashes={name:hashlib.sha256((old/name).read_bytes()).hexdigest() for name in names}
cmd=[sys.executable,'-B','-X','utf8',str(L/'train_cli.py'),'--mode','sft','--data',str(L/'data-v2/diagnostic'),'--vocabulary',str(L/'prepared-v2/diagnostic/vocabulary.json'),
     '--out',str(old),'--steps','12','--until','12','--resume']
proc=subprocess.run(cmd,cwd=R,capture_output=True);(D/'old-source-resume-rejection.log').write_bytes(proc.stdout+proc.stderr)
assert proc.returncode!=0 and b'configuration/source/data/runtime mismatch' in proc.stderr
assert hashes=={name:hashlib.sha256((old/name).read_bytes()).hexdigest() for name in names}
assert updates==24 and backwards==48
result={'passed':True,'recovery':results,'old_source_checkpoint_rejected_without_mutation':True,
        'updates_actual_repeated':updates,'neural_backward_calls':backwards,'longest_current_run':6,
        'completed_model_calls':dict(calls),'completed_frozen_teacher_calls':dict(teachers),
        'scope':'two new six-step trajectories and separate-process2+4 restores; previous12-step evidence preserved'}
(D/'recovery-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(result))
