"""Deterministic document-pair microbatches and complete CPU optimizer recovery."""
import math,random
import torch
from common import require
from model import Model,Draft,supervised_loss,draft_loss
from runtime_data import Sampler
import checkpoint,generation,scoring

DEFAULTS={'stage':'target','arm':'counterfactual','seed':150,'updates':1000,'documents':16,'lr':3e-4,'min_lr':3e-5,'warmup':50,'validate_every':100,'validation_documents':0,'validation_budget':256,'anchor_count':8,'threads':1,'schedule':'warmup-cosine150-v1'}
def integer(x,lo,hi):return type(x) is int and lo<=x<=hi
def validate_settings(s):
    require(type(s) is dict and set(s)==set(DEFAULTS),'training setting fields')
    require(s['stage'] in ['target','draft'] and s['arm'] in ['ordinary','counterfactual'],'stage/arm')
    for key,lo,hi in [('seed',0,2**31-1),('updates',1,100000),('documents',1,64),('warmup',0,s['updates']-1),('validate_every',1,100000),('validation_documents',0,388),('validation_budget',1,256),('anchor_count',1,8),('threads',1,32)]:require(integer(s[key],lo,hi),key)
    require(all(type(s[k]) in [int,float] and math.isfinite(s[k]) for k in ['lr','min_lr']) and 0<s['min_lr']<=s['lr']<=1 and s['schedule']=='warmup-cosine150-v1','learning schedule')
def lr_at(s,step):
    if s['warmup'] and step<=s['warmup']:return s['lr']*step/s['warmup']
    progress=(step-s['warmup'])/(s['updates']-s['warmup']);return s['min_lr']+(s['lr']-s['min_lr'])*.5*(1+math.cos(math.pi*progress))
def optimizer(module,s,step=0):
    groups=[{'params':[p for p in module.parameters() if p.ndim>=2],'weight_decay':.01},{'params':[p for p in module.parameters() if p.ndim<2],'weight_decay':0.}]
    return torch.optim.AdamW(groups,lr=lr_at(s,max(1,step)),betas=(.9,.95),eps=1e-8,foreach=False)
def count():return {'target_calls':0,'draft_calls':0,'nested_vision_calls':0,'backward_calls':0,'optimizer_updates':0,'validation_generated_requests':0}
def target_call(target,batch,c):
    c['target_calls']+=1;c['nested_vision_calls']+=1;return target(batch['ids'],valid=batch['valid'],pixels=batch['pixels'])
def anchors_for(batch,k,generator):
    rows=[]
    for mask in batch['supervised']:
        candidates=torch.where(mask)[0][:-1];require(len(candidates)>=k,'enough nonfinal supervised anchors');rows.append(candidates[torch.randperm(len(candidates),generator=generator)[:k]])
    return torch.stack(rows)
def draft_denominator(batch,anchors):
    idx=anchors[:,:,None]+torch.arange(4);safe=idx.clamp_max(batch['ids'].shape[1]-1)
    mask=batch['supervised'][:,None,:].expand(-1,anchors.shape[1],-1).gather(2,safe)&(idx<batch['ids'].shape[1]);mask[:,:,0]=False
    weight=mask*torch.exp(-torch.clamp(torch.arange(4,dtype=torch.float32)-1,min=0)/2);return float(weight.sum())

def update(target,draft,opt,data,groups,indexes,s,anchor_rng,c):
    batches=[data.batch(groups[i],target.config.merge,draft=s['stage']=='draft') for i in indexes]
    anchors=[anchors_for(b,s['anchor_count'],anchor_rng) for b in batches] if draft is not None else [None]*len(batches)
    denominators=[draft_denominator(b,a) if a is not None else int(b['labels'].ne(-100).sum()) for b,a in zip(batches,anchors)];denom=sum(denominators)
    opt.zero_grad(set_to_none=True)
    if denom==0:return {'loss':None,'denominator':0,'gradient_norm':None,'skipped':True,'reason':'no_valid_target_slots'}
    total=0.;module=target if draft is None else draft
    for batch,a,weight in zip(batches,anchors,denominators):
        if draft is None:result=target_call(target,batch,c);loss,n=supervised_loss(result['logits'],batch['labels']);require(n==weight,'target denominator')
        else:
            with torch.no_grad():result=target_call(target,batch,c)
            c['draft_calls']+=1;logits=draft(target,batch['ids'],result['states'],batch['valid'],a);loss,meta=draft_loss(logits,batch['ids'],batch['supervised'],a);require(abs(meta['weight_sum']-weight)<1e-6,'draft denominator')
        if loss is not None:(loss*(weight/denom)).backward();c['backward_calls']+=1;total+=float(loss.detach())*weight/denom
    norm=torch.nn.utils.clip_grad_norm_(module.parameters(),1.,error_if_nonfinite=True);opt.step();c['optimizer_updates']+=1
    return {'loss':total,'denominator':denom,'gradient_norm':float(norm),'skipped':False,'reason':None}

@torch.no_grad()
def validation(target,draft,data,groups,s,c,step):
    selected=groups[:s['validation_documents'] or len(groups)];loss_sum=0.;denom=0.;correct=0;slots=0;char_sum=0.;request_count=0;anchor_rng=torch.Generator().manual_seed(1500150)
    for group in selected:
        batch=data.batch(group,target.config.merge,draft=draft is not None);teacher=target_call(target,batch,c)
        if draft is not None:
            anchors=anchors_for(batch,s['anchor_count'],anchor_rng);c['draft_calls']+=1;logits=draft(target,batch['ids'],teacher['states'],batch['valid'],anchors);loss,meta=draft_loss(logits,batch['ids'],batch['supervised'],anchors)
            loss_sum+=float(loss)*meta['weight_sum'];denom+=meta['weight_sum'];correct+=meta['accuracy']*meta['valid_slots'];slots+=meta['valid_slots'];request_count+=2
        else:
            loss,n=supervised_loss(teacher['logits'],batch['labels']);loss_sum+=float(loss)*n;denom+=n
            for row in group['public']:
                gs={'algorithm':'ar','sampling':'greedy','temperature':1.,'seed':s['seed'],'max_tokens':s['validation_budget']};gc=generation.counters();pred=generation.complete(target,None,data,row,gs,gc)
                c['target_calls']+=gc['target_completed'];c['nested_vision_calls']+=gc['vision_calls'];c['validation_generated_requests']+=1
                ref={'cells':group['cells'],'answer':__import__('codec').answer(group['cells'],row['mode']),'variant':'validation','operation':None};m=scoring.one(pred['tokens'],row['mode'],ref)
                correct+=m['cell_correct'];slots+=6;char_sum+=m['normalized_character_score'];request_count+=1
    average=loss_sum/denom;accuracy=correct/slots;criterion=[-average,accuracy] if draft is not None else [accuracy,char_sum/request_count]
    return {'step':step,'split':'validation','stage':s['stage'],'documents':len(selected),'requests':request_count,'loss':average,'loss_denominator':denom,'correct':correct,'count':slots,'criterion':criterion,'generation_budget':s['validation_budget'] if draft is None else None}

def payload(target,draft,opt,s,data_id,step,sampler,anchor_rng,history,logs,best,teacher_sha,c):
    x=checkpoint.base_payload('training150-v1',target,draft,data_id)
    x.update(settings=s,optimizer=opt.state_dict(),step=step,sampler=sampler.state(),anchor_rng=anchor_rng.get_state(),rng=checkpoint.rng(),validation_history=history,training_log=logs,best=best,teacher_sha256=teacher_sha,counters=c,schedule={'completed_attempts':step,'next_lr':lr_at(s,step+1) if step<s['updates'] else None},world_size=1)
    return x

def validate_training(x,data_id=None):
    base={'kind','source_sha256','codec_sha256','runtime','dataset_sha256','model_config','target','target_sha256','draft','draft_sha256'}
    extra={'settings','optimizer','step','sampler','anchor_rng','rng','validation_history','training_log','best','teacher_sha256','counters','schedule','world_size','payload_sha256'}
    require(type(x) is dict and set(x)==base|extra and x['kind']=='training150-v1','training fields');s=x['settings'];validate_settings(s);step=x['step'];require(integer(step,0,s['updates']) and x['world_size']==1 and type(x['world_size']) is int,'training step/world')
    require(type(x['dataset_sha256']) is str and len(x['dataset_sha256'])==64 and (data_id is None or x['dataset_sha256']==data_id),'data identity')
    require(x['schedule']=={'completed_attempts':step,'next_lr':lr_at(s,step+1) if step<s['updates'] else None},'scheduler')
    require(type(x['sampler']) is dict and set(x['sampler'])=={'arm','cursor','rng'} and x['sampler']['arm']==s['arm'] and type(x['sampler']['cursor']) is int and x['sampler']['cursor']==step*s['documents'],'sampler cursor');random.Random().setstate(x['sampler']['rng']);checkpoint.generator_state(x['anchor_rng']);checkpoint.validate_rng(x['rng'])
    target,draft=checkpoint.restore_models(x);require((draft is not None)==(s['stage']=='draft'),'stage/model consistency')
    if draft is not None:require(x['teacher_sha256']==x['target_sha256'],'frozen teacher identity')
    else:require(x['teacher_sha256'] is None,'target teacher metadata')
    logs=x['training_log'];require(type(logs) is list and len(logs)==step and [r['step'] for r in logs]==list(range(1,step+1)),'training log steps')
    for r in logs:
        require(set(r)=={'step','lr','sample_indexes','request_ids','loss','denominator','gradient_norm','skipped','reason'},'training log fields');require(r['lr']==lr_at(s,r['step']) and len(r['sample_indexes'])==s['documents'] and len(r['request_ids'])==2*s['documents'],'training log plan')
        require(all(integer(i,0,1927) for i in r['sample_indexes']) and all(type(v) is str and len(v)==64 for v in r['request_ids']),'training log samples');require(type(r['skipped']) is bool,'skip flag')
        if r['skipped']:require(r['loss'] is None and r['denominator']==0 and r['reason']=='no_valid_target_slots','skip record')
        else:require(r['reason'] is None and all(type(r[k]) in [int,float] and math.isfinite(r[k]) and r[k]>=0 for k in ['loss','denominator','gradient_norm']) and r['denominator']>0,'training metrics')
    updates=sum(not r['skipped'] for r in logs);c=x['counters'];require(type(c) is dict and set(c)==set(count()) and all(integer(v,0,10**10) for v in c.values()) and c['optimizer_updates']==updates,'execution counters')
    module=target if draft is None else draft;opt=optimizer(module,s,step);actual=x['optimizer'];expected=opt.state_dict()
    require(type(actual) is dict and set(actual)=={'state','param_groups'} and checkpoint.identity(actual['param_groups'])==checkpoint.identity(expected['param_groups']),'optimizer groups')
    params=[p for g in opt.param_groups for p in g['params']];require(set(actual['state'])==(set(range(len(params))) if updates else set()),'Adam coverage')
    for i,state in actual['state'].items():
        require(set(state)=={'step','exp_avg','exp_avg_sq'},'Adam fields');n=state['step'];require(isinstance(n,torch.Tensor) and n.dtype==torch.float32 and n.ndim==0 and float(n)==updates,'Adam step')
        for k in ['exp_avg','exp_avg_sq']:
            value=state[k];require(isinstance(value,torch.Tensor) and value.shape==params[i].shape and value.dtype==params[i].dtype and bool(torch.isfinite(value).all()),'Adam moment');require(k!='exp_avg_sq' or bool((value>=0).all()),'Adam negative variance')
    history=x['validation_history'];require(type(history) is list and [h['step'] for h in history]==list(range(s['validate_every'],step+1,s['validate_every'])),'validation steps')
    for row in history:
        require(set(row)=={'step','split','stage','documents','requests','loss','loss_denominator','correct','count','criterion','generation_budget'} and row['split']=='validation' and row['stage']==s['stage'] and row['documents']==(s['validation_documents'] or 388) and row['requests']==2*row['documents'],'validation fields')
        require(all(type(row[k]) in [int,float] and math.isfinite(row[k]) and row[k]>=0 for k in ['loss','loss_denominator','correct','count']) and row['count']>0 and row['correct']<=row['count']+1e-4,'validation metrics');require(type(row['criterion']) is list and len(row['criterion'])==2 and all(type(v) in [int,float] and math.isfinite(v) for v in row['criterion']),'selection criterion')
    best=x['best']
    if history:
        chosen=max(history,key=lambda h:tuple(h['criterion']));require(type(best) is dict and set(best)=={'step','metrics','model','model_sha256'} and best['step']==chosen['step'] and best['metrics']==chosen,'best selection')
        expected=module.state_dict();require(set(best['model'])==set(expected) and checkpoint.identity(best['model'])==best['model_sha256'],'best model keys/hash')
        for key,value in best['model'].items():require(isinstance(value,torch.Tensor) and value.dtype==expected[key].dtype and value.shape==expected[key].shape and bool(torch.isfinite(value).all()),'best tensor')
    else:require(best is None,'best before validation')
    opt.load_state_dict(actual);return target,draft,opt

def select_best(x,target,draft):
    require(x['best'] is not None,'no validated best checkpoint');module=target if draft is None else draft;checkpoint.check_state(module,x['best']['model']);return target,draft

def train(data,groups,validation_groups,s,config,stop_after=None,resume=None,teacher=None):
    validate_settings(s);end=s['updates'] if stop_after is None else stop_after;require(integer(end,0,s['updates']),'stop step')
    sampler=Sampler(groups,s['arm'],s['seed']+150);anchor_rng=torch.Generator().manual_seed(s['seed']+15000)
    if resume is not None:
        require(resume['settings']==s,'settings cannot change on resume');target,draft,opt=validate_training(resume,data.identity);step=resume['step'];require(end>=step,'resume cannot rewind');sampler.restore(resume['sampler']);anchor_rng.set_state(resume['anchor_rng']);checkpoint.restore_rng(resume['rng']);history=resume['validation_history'];logs=resume['training_log'];best=resume['best'];teacher_sha=resume['teacher_sha256'];c=resume['counters']
    else:
        random.seed(s['seed']);torch.manual_seed(s['seed']);target=Model(config);draft=None;teacher_sha=None
        if s['stage']=='draft':
            require(teacher is not None and teacher['settings']['stage']=='target','target checkpoint required');target,_,_=validate_training(teacher,data.identity);select_best(teacher,target,None);target.requires_grad_(False);teacher_sha=checkpoint.identity(target.state_dict());draft=Draft(target)
        else:require(teacher is None,'target run has no teacher checkpoint')
        opt=optimizer(target if draft is None else draft,s);step=0;history=[];logs=[];best=None;c=count()
    if draft is not None:target.requires_grad_(False)
    while step<end:
        indexes=sampler.next(s['documents']);step+=1
        for group in opt.param_groups:group['lr']=lr_at(s,step)
        metrics=update(target,draft,opt,data,groups,indexes,s,anchor_rng,c);logs.append({'step':step,'lr':lr_at(s,step),'sample_indexes':indexes,'request_ids':[r['request_id'] for i in indexes for r in groups[i]['public']],**metrics})
        if step%s['validate_every']==0:
            result=validation(target,draft,data,validation_groups,s,c,step);history.append(result)
            if best is None or tuple(result['criterion'])>tuple(best['metrics']['criterion']):
                weights=checkpoint.clone((target if draft is None else draft).state_dict());best={'step':step,'metrics':result,'model':weights,'model_sha256':checkpoint.identity(weights)}
    return payload(target,draft,opt,s,data.identity,step,sampler,anchor_rng,history,logs,best,teacher_sha,c)
