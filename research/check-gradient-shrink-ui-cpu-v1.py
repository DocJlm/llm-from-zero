"""Independent PyTorch CPU reference for every discrete website control state."""
from pathlib import Path
import hashlib,json,platform
import torch
R=Path(__file__).resolve().parents[1];O=R/'research/glm130b-formal-v1';target=O/'ui-cpu-reference-v1.json'
assert not target.exists();torch.set_num_threads(1)
c=json.loads((R/'labs/127-glm130b-gradient-shrink/case-v1.json').read_bytes())
ops={'backward_calls':0,'scalar_optimizer_steps':0,'models_constructed':0,'gpu_runs':0}
scalar=lambda x:torch.tensor(float(x),dtype=torch.float64,device='cpu',requires_grad=True)
value=lambda x:float(x.detach())
def objective(e,w,alpha,mode):
    h=alpha*e+(1-alpha)*e.detach() if mode=='egs' else alpha*e if mode=='forward_scale' else e
    y=w*h;return y,.5*(y-c['target'])**2
def backward(loss):loss.backward();ops['backward_calls']+=1
gradients=[];updates=[]
for alpha in [1,.5,.1,0]:
    for shared in [False,True]:
        for mode in ['baseline','egs','forward_scale']:
            e=scalar(c['embedding']);w=e if shared else scalar(c['projection'])
            y,loss=objective(e,w,alpha,mode);backward(loss)
            gradients.append({'alpha':alpha,'shared':shared,'mode':mode,'output':value(y),'loss':value(loss),'embedding':value(e.grad),'projection':None if shared else value(w.grad)})
    for optimizer,history in [('SGD',False),('AdamW',False),('AdamW',True)]:
        for clipping in [False,True]:
            rows=[]
            for mode in ['baseline','egs','input-lr']:
                e,w=scalar(c['embedding']),scalar(c['projection'])
                groups=[{'params':[e],'lr':c['learning_rate']},{'params':[w],'lr':c['learning_rate']}]
                opt=torch.optim.SGD(groups,lr=c['learning_rate'],momentum=0,weight_decay=0,foreach=False) if optimizer=='SGD' else torch.optim.AdamW(groups,lr=c['learning_rate'],betas=(.9,.95),eps=c['adam_epsilon'],weight_decay=0,foreach=False)
                if history:
                    _,loss=objective(e,w,1,'baseline');backward(loss);opt.step();ops['scalar_optimizer_steps']+=1;opt.zero_grad(set_to_none=True)
                before=[value(e),value(w)];opt.param_groups[0]['lr']*=alpha if mode=='input-lr' else 1
                y,loss=objective(e,w,alpha,'egs' if mode=='egs' else 'baseline');backward(loss)
                raw=[value(e.grad),value(w.grad)]
                if clipping:
                    norm=torch.nn.utils.clip_grad_norm_([e,w],c['clip_norm'],error_if_nonfinite=True,foreach=False)
                    coefficient=min(1,c['clip_norm']/(value(norm)+1e-6))
                else:coefficient=1
                used=[value(e.grad),value(w.grad)]
                opt.step();ops['scalar_optimizer_steps']+=1
                after=[value(e),value(w)]
                rows.append({'mode':mode,'output':value(y),'loss':value(loss),'raw':raw,'used':used,'coefficient':coefficient,'rates':[g['lr'] for g in opt.param_groups],'after':after,'delta':[a-b for a,b in zip(before,after)]})
            updates.append({'alpha':alpha,'optimizer':optimizer,'history':history,'clip':clipping,'before':before,'rows':rows})
assert len(gradients)==24 and len(updates)==24 and ops['backward_calls']==120 and ops['scalar_optimizer_steps']==96
result={'scope':'actual independent scalar CPU autograd/optimizer reference for discrete UI controls, not language-model training','environment':{'python':platform.python_version(),'torch':torch.__version__,'dtype':'float64','device':'cpu'},'case':c,'gradients':gradients,'updates':updates,'operations':ops,'reference_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
target.write_bytes((json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))
print(json.dumps({'passed':True,'gradient_rows':len(gradients),'update_configurations':len(updates),'update_rows':sum(len(x['rows']) for x in updates),'operations':ops}))
