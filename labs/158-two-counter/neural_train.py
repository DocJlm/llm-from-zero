"""CPU diagnostic SFT with frozen conditioning, global token reduction and complete resumption."""
from pathlib import Path
import copy,hashlib,json,math,os,platform,random
import torch
from counter_io import TOKENS,digest,policy,write_json
from neural_model import DEFAULT_ARCH,CounterDecoder,token_loss_sum,validate_arch
from neural_data import CONDITIONING_VERSION,CONDITIONS,dataset,collate
from neural_infer import infer
from neural_state import save_state,load_state,atomic_json,tree_hash
from independent_score import score

HERE=Path(__file__).resolve().parent
SOURCES=['counter_io.py','budget_controller.py','independent_score.py','neural_model.py','neural_data.py','neural_infer.py','neural_state.py','neural_train.py','neural_train_cli.py']
DEFAULT_CONFIG={'seed':17,'profile':'diagnostic','total_steps':12,'batch_size':4,'microbatch':1,'learning_rate':.0003,'warmup_steps':2,
 'weight_decay':.01,'grad_clip':1.0,'eval_every':4,'eval_batch_size':8,'eval_max_new_tokens':128,'architecture':DEFAULT_ARCH,'conditioning':CONDITIONING_VERSION}

def validate_config(c):
    if not isinstance(c,dict) or set(c)!=set(DEFAULT_CONFIG) or c['profile'] not in ('diagnostic','full') or c['conditioning']!=CONDITIONING_VERSION:raise ValueError('training config')
    for key in ['seed','total_steps','batch_size','microbatch','warmup_steps','eval_every','eval_batch_size','eval_max_new_tokens']:
        if type(c[key]) is not int or c[key]<(0 if key in ('seed','warmup_steps') else 1):raise ValueError(key)
    if c['batch_size']%c['microbatch'] or c['warmup_steps']>=c['total_steps'] or c['eval_max_new_tokens']>256:raise ValueError('training bounds')
    for key in ['learning_rate','weight_decay','grad_clip']:
        if type(c[key]) not in (int,float) or not math.isfinite(c[key]) or c[key]<(0 if key=='weight_decay' else 1e-20):raise ValueError(key)
    validate_arch(c['architecture'])
    if c['architecture']['max_context']<512:raise ValueError('joint input/output context capacity')
    return c

def lr_at(step,total,warmup,peak):
    if step<warmup:return peak*(step+1)/max(1,warmup)
    return peak*.5*(1+math.cos(math.pi*(step-warmup)/max(1,total-warmup)))

class Sampler:
    def __init__(self,n,seed):
        self.n=n;self.rng=torch.Generator().manual_seed(seed);self.order=[];self.cursor=0;self.epoch=0;self.draws=0
    def take(self,count):
        out=[]
        while len(out)<count:
            if self.cursor==len(self.order):self.order=torch.randperm(self.n,generator=self.rng).tolist();self.cursor=0;self.epoch+=1
            n=min(count-len(out),self.n-self.cursor);out+=self.order[self.cursor:self.cursor+n];self.cursor+=n;self.draws+=n
        return out
    def state(self):return {'n':self.n,'order':self.order[:],'cursor':self.cursor,'epoch':self.epoch,'draws':self.draws,'rng':self.rng.get_state()}
    def restore(self,s):
        if set(s)!={'n','order','cursor','epoch','draws','rng'} or s['n']!=self.n:raise ValueError('sampler schema')
        for k in ['cursor','epoch','draws']:
            if type(s[k]) is not int or s[k]<0:raise ValueError('sampler integer')
        if not s['draws']:
            if s['order'] or s['cursor'] or s['epoch']:raise ValueError('sampler initial state')
        elif sorted(s['order'])!=list(range(self.n)) or any(type(x) is not int for x in s['order']) or s['epoch']!=(s['draws']-1)//self.n+1 or s['cursor']!=(s['draws']-1)%self.n+1:raise ValueError('sampler position')
        self.rng.set_state(s['rng']);self.order=s['order'][:];self.cursor=s['cursor'];self.epoch=s['epoch'];self.draws=s['draws']

class Lease:
    def __init__(self,path):self.path=Path(path)
    def __enter__(self):
        self.f=self.path.open('a+b');self.f.seek(0,2)
        if self.f.tell()==0:self.f.write(b'0');self.f.flush()
        self.f.seek(0)
        try:
            if os.name=='nt':
                import msvcrt;msvcrt.locking(self.f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl;fcntl.flock(self.f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            self.f.close();raise RuntimeError('training directory is busy')
        return self
    def __exit__(self,*exc):
        self.f.seek(0)
        if os.name=='nt':
            import msvcrt;msvcrt.locking(self.f.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl;fcntl.flock(self.f.fileno(),fcntl.LOCK_UN)
        self.f.close()

def contract(data_root,c):
    root=Path(data_root)/c['profile'];rows={}
    for split in ['train','validation']:
        for name in ['inputs.jsonl','truth.jsonl']:rows[split+'/'+name]=hashlib.sha256((root/split/name).read_bytes()).hexdigest()
    sources={name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in SOURCES}
    return {'data':rows,'sources':sources,'vocabulary':list(TOKENS),'conditioning':CONDITIONING_VERSION,
            'runtime':{'torch':str(torch.__version__),'python':platform.python_version(),'device':'cpu','dtype':'float32','threads':1}}

def shapes(c):
    h=c['hidden_size'];q=c['query_heads']*c['head_dim'];k=c['kv_heads']*c['head_dim'];m=c['intermediate_size'];v=c['vocab_size']
    out={'embedding.weight':(v,h)}
    for i in range(c['layers']):
        p='blocks.'+str(i)+'.';out[p+'norm1.weight']=(h,);out[p+'norm2.weight']=(h,)
        for key,width in [('q',q),('k',k),('v',k)]:out[p+'attention.'+key+'.weight']=(width,h);out[p+'attention.'+key+'.bias']=(width,)
        out[p+'attention.o.weight']=(h,q);out[p+'gate.weight']=(m,h);out[p+'up.weight']=(m,h);out[p+'down.weight']=(h,m)
    out['norm.weight']=(h,);out['output.weight']=(v,h);return out

def check_weights(weights,arch):
    expected=shapes(arch)
    if set(weights)!=set(expected):raise ValueError('model parameter names')
    for name,shape in expected.items():
        t=weights[name]
        if not isinstance(t,torch.Tensor) or tuple(t.shape)!=shape or t.dtype!=torch.float32 or not bool(torch.isfinite(t).all()):raise ValueError('model tensor '+name)

def validate_state(s,c,locked,n,val_n):
    required={'format','config','contract','step','model','optimizer','torch_rng','python_rng','sampler','history','validation','best','schedule','work','backwards','updates','training_target_tokens'}
    if not isinstance(s,dict) or set(s)!=required or s['format']!='two-counter-training-v1' or s['config']!=c or s['contract']!=locked:raise ValueError('checkpoint contract')
    step=s['step']
    if type(step) is not int or not 0<=step<=c['total_steps'] or s['updates']!=step or s['backwards']!=step*(c['batch_size']//c['microbatch']):raise ValueError('checkpoint update counters')
    if len(s['history'])!=step or [x['step'] for x in s['history']]!=list(range(1,step+1)):raise ValueError('training history')
    if s['training_target_tokens']!=sum(x['target_tokens'] for x in s['history']):raise ValueError('training token ledger')
    if s['schedule']!={'next_step':step,'total':c['total_steps'],'warmup':c['warmup_steps'],'peak':c['learning_rate']}:raise ValueError('schedule state')
    sampler=Sampler(n,c['seed']+991);sampler.restore(s['sampler'])
    if sampler.draws!=step*c['batch_size']:raise ValueError('sampler update mismatch')
    if not isinstance(s['torch_rng'],torch.Tensor) or s['torch_rng'].dtype!=torch.uint8 or s['torch_rng'].numel()!=torch.get_rng_state().numel():raise ValueError('torch RNG')
    random.Random().setstate(s['python_rng']);check_weights(s['model'],c['architecture'])
    if set(s['work'])!={'forward_calls','input_token_positions'} or any(type(x) is not int or x<0 for x in s['work'].values()):raise ValueError('work counters')
    opt=s['optimizer'];groups=opt['param_groups'];params=list(s['model'].values())
    if len(groups)!=1 or groups[0]['params']!=list(range(len(params))):raise ValueError('optimizer parameter identities')
    group=groups[0];expected_lr=c['learning_rate'] if step==0 else lr_at(step-1,c['total_steps'],c['warmup_steps'],c['learning_rate'])
    if group['lr']!=expected_lr or group['weight_decay']!=c['weight_decay'] or tuple(group['betas'])!=(.9,.999) or group['eps']!=1e-8:raise ValueError('optimizer hyperparameters')
    if any(group[key] for key in ['amsgrad','maximize','capturable','differentiable']):raise ValueError('optimizer flags')
    if set(opt['state'])!=(set(range(len(params))) if step else set()):raise ValueError('optimizer slots')
    for index,slots in opt['state'].items():
        if set(slots)!={'step','exp_avg','exp_avg_sq'} or float(slots['step'])!=step:raise ValueError('optimizer step')
        for key in ['exp_avg','exp_avg_sq']:
            t=slots[key]
            if t.shape!=params[index].shape or t.dtype!=torch.float32 or not bool(torch.isfinite(t).all()):raise ValueError('optimizer moment')
    evaluations=s['validation'];expected_steps=[0]+[x for x in range(1,step+1) if x%c['eval_every']==0 or x==c['total_steps']]
    if [x['step'] for x in evaluations]!=expected_steps:raise ValueError('validation schedule')
    for row in evaluations:
        if type(row['successes']) is not int or not 0<=row['successes']<=val_n or row['denominator']!=val_n or not math.isfinite(row['loss']):raise ValueError('validation values')
    chosen=min(evaluations,key=lambda x:(-x['successes'],x['loss'],x['step']));best=s['best']
    if best['step']!=chosen['step'] or best['successes']!=chosen['successes'] or best['loss']!=chosen['loss']:raise ValueError('best selection')
    check_weights(best['weights'],c['architecture'])
    if tree_hash(best['weights'])!=chosen['model_hash']:raise ValueError('best weights')
    return s

@torch.no_grad()
def evaluate(model,tasks,records,c):
    model.eval();numerator=0.;denominator=0
    for start in range(0,len(records),c['eval_batch_size']):
        x,y,mask,n=collate(records[start:start+c['eval_batch_size']]);logits,_=model(x,key_mask=mask)
        numerator+=float(token_loss_sum(logits,y));denominator+=n
    p=policy('U',max_new_tokens=c['eval_max_new_tokens']);responses,work=infer(model,tasks,p);graded=score(tasks,responses,p)
    return {'loss':numerator/denominator,'target_tokens':denominator,'successes':graded['successes'],'denominator':graded['denominator'],
            'model_hash':tree_hash(model.state_dict()),'responses':responses,'generation_work':work,'score':graded}

def export(path,s):
    best=s['best'];save_state(path,{'format':'two-counter-inference-v1','arch':s['config']['architecture'],'vocabulary':list(TOKENS),
     'weights':best['weights'],'weights_hash':tree_hash(best['weights']),'trained_step':best['step'],'selection':'validation U success, then mixture token loss, then earliest step'})

def train(c,data_root,out,until=None,resume=False):
    validate_config(c);until=c['total_steps'] if until is None else until
    if type(until) is not int or not 0<=until<=c['total_steps']:raise ValueError('until must stay within original total')
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    root=Path(data_root)/c['profile'];train_tasks,records=dataset(root,'train');val_tasks,val_records=dataset(root,'validation');locked=contract(data_root,c)
    out=Path(out)
    if resume:
        if not out.is_dir():raise ValueError('resume directory missing')
    else:out.mkdir(parents=True,exist_ok=False)
    with Lease(out/'run.lock'):
        if resume:
            s=validate_state(load_state(out/'checkpoint.pt'),c,locked,len(records),len(val_tasks))
            if until<s['step']:raise ValueError('cannot rewind committed training')
            if until==s['step']:
                return {'step':s['step'],'no_op':True,'new_model_calls':0,'new_backwards':0,'new_updates':0,'state_hash':tree_hash(s)}
        random.seed(c['seed']);torch.manual_seed(c['seed']);model=CounterDecoder(c['architecture'])
        optimizer=torch.optim.AdamW(model.parameters(),lr=c['learning_rate'],weight_decay=c['weight_decay'],betas=(.9,.999),eps=1e-8)
        sampler=Sampler(len(records),c['seed']+991)
        if resume:
            model.load_state_dict(s['model']);optimizer.load_state_dict(s['optimizer']);sampler.restore(s['sampler']);model.work=dict(s['work'])
            random.setstate(s['python_rng']);torch.set_rng_state(s['torch_rng'])
            history=s['history'];validations=s['validation'];best=s['best'];step=s['step'];backwards=s['backwards'];training_tokens=s['training_target_tokens']
        else:
            step=0;backwards=0;training_tokens=0;history=[];validations=[];best=None
            atomic_json(out/'config.json',c);atomic_json(out/'contract.json',locked)
        initial_work=dict(model.work);initial_step=step;initial_backwards=backwards
        def run_eval():
            nonlocal best
            result=evaluate(model,val_tasks,val_records,c);atomic_json(out/('validation-%05d.json'%step),result)
            row={k:result[k] for k in ['loss','target_tokens','successes','denominator','model_hash']};row['step']=step;validations.append(row)
            if best is None or (-row['successes'],row['loss'])<(-best['successes'],best['loss']):
                best={'step':step,'successes':row['successes'],'loss':row['loss'],'weights':copy.deepcopy(model.state_dict())}
        def commit():
            state={'format':'two-counter-training-v1','config':c,'contract':locked,'step':step,'model':model.state_dict(),'optimizer':optimizer.state_dict(),
             'torch_rng':torch.get_rng_state(),'python_rng':random.getstate(),'sampler':sampler.state(),'history':history,'validation':validations,'best':best,
             'schedule':{'next_step':step,'total':c['total_steps'],'warmup':c['warmup_steps'],'peak':c['learning_rate']},'work':dict(model.work),
             'backwards':backwards,'updates':step,'training_target_tokens':training_tokens}
            validate_state(state,c,locked,len(records),len(val_tasks));save_state(out/'checkpoint.pt',state);return state
        if not resume:run_eval();s=commit()
        while step<until:
            model.train();indices=sampler.take(c['batch_size']);batch=[records[i] for i in indices];denominator=sum(len(r['target']) for r in batch)
            rate=lr_at(step,c['total_steps'],c['warmup_steps'],c['learning_rate'])
            for group in optimizer.param_groups:group['lr']=rate
            optimizer.zero_grad(set_to_none=True);numerator=0.
            for start in range(0,len(batch),c['microbatch']):
                x,y,mask,n=collate(batch[start:start+c['microbatch']]);logits,_=model(x,key_mask=mask);loss=token_loss_sum(logits,y)
                if not bool(torch.isfinite(loss)):raise ValueError('non-finite training loss')
                (loss/denominator).backward();backwards+=1;numerator+=float(loss.detach())
            grad_norm=float(torch.nn.utils.clip_grad_norm_(model.parameters(),c['grad_clip'],error_if_nonfinite=True));optimizer.step();step+=1;training_tokens+=denominator
            history.append({'step':step,'loss':numerator/denominator,'target_tokens':denominator,'lr':rate,'grad_norm_before_clip':grad_norm,'sample_indices':indices})
            if step%c['eval_every']==0 or step==c['total_steps']:run_eval()
            s=commit()
        export(out/'inference.pt',s)
        report={'step':step,'no_op':False,'new_model_calls':model.work['forward_calls']-initial_work['forward_calls'],
         'new_input_token_positions':model.work['input_token_positions']-initial_work['input_token_positions'],'new_backwards':backwards-initial_backwards,'new_updates':step-initial_step,
         'parameters':sum(p.numel() for p in model.parameters()),'validation':validations,'best_step':best['step'],'state_hash':tree_hash(s)}
        atomic_json(out/'summary.json',report);return report
