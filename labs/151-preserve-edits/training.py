"""Actual linear-flow training, globally weighted microbatches and full CPU recovery."""
from dataclasses import asdict
import math
import torch
from model import Editor,Config,condition_at,flow_target,loss_parts
from runtime_data import require,Sampler
from spec import canonical,digest
import checkpoint as ck
DEFAULTS={'arm':'clean','seed':151,'updates':3000,'batch':16,'micro':4,'lr':3e-4,'min_lr':3e-5,'warmup':100,'val_every':100,'val_limit':0,'threads':1,'schedule':'warmup_cosine151-v1'}
def integer(x,lo,hi):return type(x) is int and lo<=x<=hi
def validate_settings(s):
    require(type(s) is dict and set(s)==set(DEFAULTS),'training settings fields');require(s['arm'] in ['text','clean','noisy'] and s['schedule']=='warmup_cosine151-v1','arm/schedule')
    for k,lo,hi in [('seed',0,2**31-1),('updates',1,100000),('batch',1,64),('micro',1,s['batch']),('warmup',0,s['updates']-1),('val_every',1,100000),('val_limit',0,318),('threads',1,32)]:require(integer(s[k],lo,hi),k)
    require(s['batch']%s['micro']==0,'whole microbatches')
    require(all(type(s[k]) in [int,float] and math.isfinite(s[k]) for k in ['lr','min_lr']) and 0<s['min_lr']<=s['lr']<=1,'learning rates')
def lr_at(s,step):
    if s['warmup'] and step<=s['warmup']:return s['lr']*step/s['warmup']
    q=(step-s['warmup'])/(s['updates']-s['warmup']);return s['min_lr']+(s['lr']-s['min_lr'])*.5*(1+math.cos(math.pi*q))
def inactive(arm):return ['condition_proj.weight','condition_proj.bias'] if arm=='text' else ['null']
def optimizer(model,s,step=0):
    decay=[];no_decay=[]
    for name,p in model.named_parameters():(decay if p.ndim>=2 and not name.startswith('types.') else no_decay).append(p)
    return torch.optim.AdamW([{'params':decay,'weight_decay':.01},{'params':no_decay,'weight_decay':0.}],lr=lr_at(s,max(step,1)),betas=(.9,.95),eps=1e-8,foreach=False)
def generators(seed):return {name:torch.Generator().manual_seed(seed+offset) for name,offset in [('epsilon',2),('time',3),('eta',4)]}
def draw(batch,g):
    eps=torch.randn(batch['target'].shape,generator=g['epsilon']);t=.001+.998*torch.rand(len(batch['ids']),generator=g['time']);eta=torch.randn(batch['source'].shape,generator=g['eta']);return eps,t,eta
def frozen_draw(batch):
    eps=[];times=[];eta=[]
    for rid in batch['ids']:
        seed=int(digest(('validation151:'+rid).encode())[:16],16)%(2**63-1);g=torch.Generator().manual_seed(seed)
        eps.append(torch.randn(3,64,64,generator=g));times.append(.001+.998*torch.rand((),generator=g));eta.append(torch.randn(3,64,64,generator=g))
    return torch.stack(eps),torch.stack(times),torch.stack(eta)
def count():return {'train_forwards':0,'validation_forwards':0,'backwards':0,'optimizer_updates':0}
def update(model,opt,data,rows,s,g,c):
    b=data.batch(rows,'train');eps,t,eta=draw(b,g);x,v=flow_target(b['target'],eps,t)
    weight=1+3*((b['source']<1).any(1,keepdim=True)|(b['target']<1).any(1,keepdim=True)).float();den=float(weight.sum()*3)
    opt.zero_grad(set_to_none=True);total=0.;unweighted=0.
    for start in range(0,s['batch'],s['micro']):
        j=slice(start,start+s['micro']);cond=condition_at(b['source'][j],t[j],eta[j],s['arm']);pred=model(x[j],t[j],b['tokens'][j],cond,s['arm']);c['train_forwards']+=1
        num,d=loss_parts(pred,v[j],b['source'][j],b['target'][j]);(num/den).backward();c['backwards']+=1;total+=float(num.detach())/den;unweighted+=float((pred-v[j]).detach().square().sum())/v.numel()
    absent=[n for n,p in model.named_parameters() if p.grad is None];require(set(absent)==set(inactive(s['arm'])),'arm-specific unused parameters')
    norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);opt.step();opt.zero_grad(set_to_none=True);c['optimizer_updates']+=1
    return {'request_ids':b['ids'],'weighted_loss':total,'unweighted_MSE':unweighted,'denominator':den,'gradient_norm':float(norm),'draw_hashes':{k:ck.identity(a) for k,a in [('epsilon',eps),('time',t),('eta',eta)]},'inactive_parameters':absent}
@torch.no_grad()
def validation(model,data,s,c,step):
    rows=data.public('val');rows=rows[:s['val_limit'] or len(rows)];num=0.;den=0.
    for start in range(0,len(rows),s['micro']):
        b=data.batch(rows[start:start+s['micro']],'val');eps,t,eta=frozen_draw(b);x,v=flow_target(b['target'],eps,t)
        pred=model(x,t,b['tokens'],condition_at(b['source'],t,eta,s['arm']),s['arm']);c['validation_forwards']+=1;n,d=loss_parts(pred,v,b['source'],b['target']);num+=float(n);den+=float(d)
    return {'step':step,'split':'val','requests':len(rows),'request_ids':[r['id'] for r in rows],'weighted_MSE':num/den,'denominator':den}
def payload(model,opt,data,s,step,sampler,g,history,logs,best,c,train_ids):
    return ck.clone({'kind':'training151-v1','source_sha256':ck.source_identity('training151-v1'),'plan_sha256':ck.plan_identity(),'runtime':ck.runtime(),'dataset_sha256':data.identity,'config':asdict(model.config),'settings':s,'step':step,'model':model.state_dict(),'model_sha256':ck.identity(model.state_dict()),'optimizer':opt.state_dict(),'scheduler':{'name':s['schedule'],'last_step':step,'lr':lr_at(s,max(step,1))},'train_ids':train_ids,'train_ids_sha256':digest(canonical(train_ids)),'sampler':sampler.state(),'generators':{k:v.get_state() for k,v in g.items()},'rng':ck.rng(),'validation_history':history,'training_log':logs,'best':best,'counters':c})
def validate_state(x,dataset_id,expected_settings=None,train_ids=None):
    keys={'kind','source_sha256','plan_sha256','runtime','dataset_sha256','config','settings','step','model','model_sha256','optimizer','scheduler','train_ids','train_ids_sha256','sampler','generators','rng','validation_history','training_log','best','counters'}
    require(type(x) is dict and set(x)-{'payload_sha256'}==keys,'training state fields')
    require(x['kind']=='training151-v1' and x['source_sha256']==ck.source_identity('training151-v1') and x['plan_sha256']==ck.plan_identity() and x['runtime']==ck.runtime() and x['dataset_sha256']==dataset_id,'training identity')
    s=x['settings'];validate_settings(s);require(expected_settings is None or s==expected_settings,'resume settings differ');step=x['step'];require(integer(step,0,s['updates']),'training step')
    ids=x['train_ids'];require(type(ids) is list and len(ids)==2412 and ids==sorted(set(ids)) and all(type(i) is str and len(i)==64 and all(c in '0123456789abcdef' for c in i) for i in ids) and digest(canonical(ids))==x['train_ids_sha256'],'training IDs')
    require(train_ids is None or ids==train_ids,'actual training ID list')
    expected_sampler=Sampler(ids,s['seed']+1);expected_sampler.next(step*s['batch']);require(ck.identity(expected_sampler.state())==ck.identity(x['sampler']),'sampler deterministic state')
    require(set(x['generators'])=={'epsilon','time','eta'},'generator names')
    for value in x['generators'].values():ck.generator_state(value)
    ck.validate_rng(x['rng']);model=ck.restore_model(x['config'],x['model']);require(ck.identity(model.state_dict())==x['model_sha256'],'model checksum')
    opt=optimizer(model,s,step);actual=x['optimizer'];expected=opt.state_dict();require(type(actual) is dict and set(actual)=={'state','param_groups'} and ck.identity(actual['param_groups'])==ck.identity(expected['param_groups']),'optimizer groups')
    names={id(p):n for n,p in model.named_parameters()};params=[p for g in opt.param_groups for p in g['params']];active={i for i,p in enumerate(params) if names[id(p)] not in inactive(s['arm'])}
    require(set(actual['state'])==(active if step else set()),'arm-specific Adam coverage')
    for i,state in actual['state'].items():
        require(set(state)=={'step','exp_avg','exp_avg_sq'},'Adam fields');v=state['step'];require(isinstance(v,torch.Tensor) and v.dtype==torch.float32 and v.ndim==0 and float(v)==step,'Adam step')
        for k in ['exp_avg','exp_avg_sq']:
            v=state[k];require(isinstance(v,torch.Tensor) and v.dtype==params[i].dtype and v.shape==params[i].shape and bool(torch.isfinite(v).all()),'Adam moment');require(k!='exp_avg_sq' or bool((v>=0).all()),'negative Adam variance')
    require(x['scheduler']=={'name':s['schedule'],'last_step':step,'lr':lr_at(s,max(step,1))},'scheduler state')
    logs=x['training_log'];require(type(logs) is list and len(logs)==step,'training log length')
    replay=Sampler(ids,s['seed']+1)
    for i,row in enumerate(logs,1):
        require(set(row)=={'step','lr','request_ids','weighted_loss','unweighted_MSE','denominator','gradient_norm','draw_hashes','inactive_parameters'} and row['step']==i and row['lr']==lr_at(s,i) and row['request_ids']==replay.next(s['batch']),'training history')
        require(all(type(row[k]) in [int,float] and math.isfinite(row[k]) and row[k]>=0 for k in ['weighted_loss','unweighted_MSE','denominator','gradient_norm']) and row['denominator']>0,'finite train metrics')
        require(set(row['inactive_parameters'])==set(inactive(s['arm'])) and set(row['draw_hashes'])=={'epsilon','time','eta'},'training branch/draw records')
    history=x['validation_history'];require(type(history) is list and [r['step'] for r in history]==list(range(s['val_every'],step+1,s['val_every'])),'validation schedule')
    expected_val=s['val_limit'] or 318
    for r in history:
        require(set(r)=={'step','split','requests','request_ids','weighted_MSE','denominator'} and r['split']=='val' and r['requests']==expected_val and len(r['request_ids'])==expected_val and r['request_ids']==sorted(set(r['request_ids'])),'validation fields')
        require(type(r['weighted_MSE']) in [int,float] and math.isfinite(r['weighted_MSE']) and r['weighted_MSE']>=0 and r['denominator']>0,'validation metrics')
    counts={'train_forwards':step*(s['batch']//s['micro']),'validation_forwards':len(history)*math.ceil(expected_val/s['micro']),'backwards':step*(s['batch']//s['micro']),'optimizer_updates':step}
    require(x['counters']==counts,'logical model/update counts')
    if history:
        chosen=min(history,key=lambda r:(r['weighted_MSE'],r['step']));best=x['best'];require(type(best) is dict and set(best)=={'metrics','model','model_sha256'} and best['metrics']==chosen and ck.identity(best['model'])==best['model_sha256'],'best selection')
        with torch.random.fork_rng(devices=[]):probe=Editor(Config())
        ck.check_model(probe,best['model'])
    else:require(x['best'] is None,'no validation best yet')
    opt.load_state_dict(actual);return model,opt
def selected_model(x,dataset_id):
    model,_=validate_state(x,dataset_id);require(x['best'] is not None,'validated checkpoint required');ck.check_model(model,x['best']['model']);model.eval();return model
def train(data,s,stop_after=None,resume=None):
    validate_settings(s);end=s['updates'] if stop_after is None else stop_after;require(integer(end,0,s['updates']),'stop boundary')
    rows=data.public('train');lookup={r['id']:r for r in rows};ids=sorted(lookup);sampler=Sampler(ids,s['seed']+1);g=generators(s['seed'])
    if resume is None:
        ck.setup(s['seed'],s['threads']);model=Editor(Config());opt=optimizer(model,s);step=0;history=[];logs=[];best=None;c=count()
    else:
        model,opt=validate_state(resume,data.identity,s,ids);step=resume['step'];require(end>=step,'resume cannot rewind');sampler.restore(resume['sampler'])
        for k in g:g[k].set_state(resume['generators'][k])
        ck.restore_rng(resume['rng']);history=ck.clone(resume['validation_history']);logs=ck.clone(resume['training_log']);best=ck.clone(resume['best']);c=dict(resume['counters'])
    while step<end:
        chosen=[lookup[i] for i in sampler.next(s['batch'])];step+=1
        for group in opt.param_groups:group['lr']=lr_at(s,step)
        metrics=update(model,opt,data,chosen,s,g,c);logs.append({'step':step,'lr':lr_at(s,step),**metrics})
        if step%s['val_every']==0:
            row=validation(model,data,s,c,step);history.append(row)
            if best is None or (row['weighted_MSE'],step)<(best['metrics']['weighted_MSE'],best['metrics']['step']):
                weights=ck.clone(model.state_dict());best={'metrics':row,'model':weights,'model_sha256':ck.identity(weights)}
    return payload(model,opt,data,s,step,sampler,g,history,logs,best,c,ids)
