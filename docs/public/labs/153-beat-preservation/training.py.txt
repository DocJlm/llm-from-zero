"""Full 2000-update schedule with independently stoppable CPU execution."""
import math,random
import numpy as np
import torch
from model import BeatFlow
from protocol import integer,SCALES,sha,canonical
from runtime_data import Sampler
from scene import render_wav
from sampling import batch_sample
import checkpoint as ck

KIND='train153-v1'
def settings(arm,seed=153,threads=2):
    ck.require(arm in ('timed','pooled'),'training arm');integer(seed,0,2**31-1,'seed');integer(threads,1,32,'threads')
    return {'arm':arm,'seed':seed,'threads':threads,'updates':2000,'batch':8,'G_per_batch':4,'E_per_batch':4,'warmup':100,'lr':3e-4,'min_lr':1e-5,'betas':(.9,.95),'eps':1e-8,'weight_decay':.01,'clip':1.,'teacher_every':100,'generation_every':500,'checkpoint_selection':'last_2000','loss_denominator':6400}
def lr_at(step,s):
    if step<100:return s['lr']*(step+1)/100
    progress=min(1.,(step+1-100)/(s['updates']-100))
    return s['min_lr']+.5*(s['lr']-s['min_lr'])*(1+math.cos(math.pi*progress))
def schedule(step,s):return {'completed':step,'next_lr':lr_at(step,s),'total_updates':2000,'warmup_updates':100,'name':'linear_warmup_then_cosine'}
def optimizer(model,s):return torch.optim.AdamW(model.parameters(),lr=lr_at(0,s),betas=s['betas'],eps=s['eps'],weight_decay=s['weight_decay'],foreach=False)
def fresh(s):
    before=ck.rng()
    try:
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(s['seed']);model=BeatFlow(s['arm'])
        opt=optimizer(model,s)
    finally:ck.restore_rng(before)
    return model,opt
def streams(seed):return {'time':torch.Generator().manual_seed(seed+11),'noise':torch.Generator().manual_seed(seed+21)}
def counters():return {'training_forwards':0,'backwards':0,'optimizer_updates':0,'validation_forwards':0,'validation_encode_calls':0,'validation_velocity_calls':0}
def initial_global_rng(seed):
    n=np.random.RandomState(seed).get_state()
    return {'python':random.Random(seed).getstate(),'torch':torch.Generator().manual_seed(seed).get_state(),'numpy':{'algorithm':n[0],'keys':torch.from_numpy(n[1].astype(np.int64)),'position':int(n[2]),'has_gauss':int(n[3]),'cached_gaussian':float(n[4])}}

@torch.no_grad()
def validation(model,data,step,generate=False):
    ck.require(data.split=='dev','validation reads development views only');ids=data.validation_ids();counts={'forward_calls':0,'encode_calls':0,'velocity_calls':0}
    was_training=model.training;model.eval();timegen=torch.Generator().manual_seed(915301);noisegen=torch.Generator().manual_seed(915302);losses=[];control_errors=[];wave_errors=[]
    try:
        for j in range(0,len(ids),8):
            group=ids[j:j+8];conditions,target=data.batch(group);clean=target/model.scales;noise=torch.randn(clean.shape,generator=noisegen);t=torch.rand(len(group),generator=timegen)
            x=(1-t[:,None,None])*noise+t[:,None,None]*clean;prediction=model(x,t,conditions);counts['forward_calls']+=1
            losses.append(float((prediction-(clean-noise)).square().mean()))
            if generate:
                physical=batch_sample(model,conditions,group,915303,counts)
                from protocol import wav_read
                for raw,truth in zip(physical.numpy(),target.numpy()):
                    got=wav_read(render_wav(raw,project=True)[0])[0];wanted=wav_read(render_wav(truth)[0])[0]
                    control_errors.append(float(np.sqrt(np.mean((np.clip(raw,0,SCALES)-truth)**2))));wave_errors.append(float(np.sqrt(np.mean((got-wanted)**2))))
    finally:model.train(was_training)
    return {'step':step,'request_ids':ids,'teacher_loss':sum(losses)/len(losses),'generated_requests':len(control_errors),'generated_control_RMSE':sum(control_errors)/len(control_errors) if control_errors else None,'generated_wave_RMSE':sum(wave_errors)/len(wave_errors) if wave_errors else None,'metrics_are_full_test_joint_success':False,'counts':counts}

def capture(model,opt,s,step,data,dev,sampler,randoms,history,validations,counts):
    ck.require(all(p.grad is None for p in model.parameters()),'checkpoint only at complete optimizer boundary')
    preview=Sampler(data.worlds,s['seed']+31);preview.restore(sampler.state(),step);next_batch=preview.next()
    return ck.clone({'kind':KIND,'source_sha256':ck.source_identity(KIND),'runtime':ck.runtime(),'settings':s,'model_spec':model.specification(),'model':model.state_dict(),'model_sha256':ck.identity(model.state_dict()),'optimizer':opt.state_dict(),'step':step,'scheduler':schedule(step,s),'train_views':data.identity,'dev_views':dev.identity,'train_request_ids':{'G':data.G.ids,'E':data.E.ids},'dev_request_ids':dev.validation_ids(),'sampler':sampler.state(),'next_batch':next_batch,'generators':{k:g.get_state() for k,g in randoms.items()},'global_rng':ck.rng(),'history':history,'validation':validations,'counts':counts,'accumulation':{'pending_examples':0,'gradients_empty':True}})

def validate_state(state,data_identity,dev_identity,expected_settings,worlds,train_ids,dev_ids):
    fields={'kind','source_sha256','runtime','settings','model_spec','model','model_sha256','optimizer','step','scheduler','train_views','dev_views','train_request_ids','dev_request_ids','sampler','next_batch','generators','global_rng','history','validation','counts','accumulation'}
    ck.require(type(state) is dict and set(state)==fields,'training state fields');s=state['settings']
    ck.require(type(s) is dict and all(k in s for k in ('arm','seed','threads')),'training settings fields')
    ck.require(ck.identity(s)==ck.identity(settings(s['arm'],s['seed'],s['threads']))==ck.identity(expected_settings),'training settings/plan')
    ck.require(state['kind']==KIND and state['source_sha256']==ck.source_identity(KIND) and state['runtime']==ck.runtime(),'training provenance')
    step=integer(state['step'],0,2000,'completed update')
    ck.require(state['train_views']==data_identity and state['dev_views']==dev_identity and state['train_request_ids']==train_ids and state['dev_request_ids']==dev_ids,'training/development view binding')
    ck.require(ck.identity(state['scheduler'])==ck.identity(schedule(step,s)) and ck.identity(state['accumulation'])==ck.identity({'pending_examples':0,'gradients_empty':True}),'scheduler/accumulation cursor')
    model,opt=fresh(s);ck.require(state['model_spec']==model.specification(),'model architecture');ck.check_tensors(state['model'],model.state_dict(),'model')
    for name,value in model.named_buffers():ck.require(torch.equal(state['model'][name],value),'fixed model buffer '+name)
    ck.require(state['model_sha256']==ck.identity(state['model']),'model tensor digest')
    expected_opt=opt.state_dict();expected_opt['param_groups'][0]['lr']=lr_at(step,s);saved_opt=state['optimizer']
    ck.require(type(saved_opt) is dict and set(saved_opt)=={'state','param_groups'} and saved_opt['param_groups']==expected_opt['param_groups'],'optimizer groups/hyperparameters')
    pids=expected_opt['param_groups'][0]['params'];ck.require(type(saved_opt['state']) is dict and set(saved_opt['state'])==(set(pids) if step else set()),'optimizer tensor coverage')
    for pid,param in zip(pids,model.parameters()):
        if not step:break
        slot=saved_opt['state'][pid];ck.require(type(slot) is dict and set(slot)=={'step','exp_avg','exp_avg_sq'},'Adam fields')
        ck.check_tensors(slot,{'step':torch.zeros(()),'exp_avg':torch.empty_like(param),'exp_avg_sq':torch.empty_like(param)},'Adam')
        ck.require(float(slot['step'])==step and bool((slot['exp_avg_sq']>=0).all()),'Adam update count/variance')
    sampler=Sampler(worlds,s['seed']+31);sampler.restore(state['sampler'],step);ck.require(sampler.next()==state['next_batch'],'next batch')
    ck.require(type(state['generators']) is dict and set(state['generators'])=={'time','noise'},'random stream fields')
    for value in state['generators'].values():ck.validate_generator(value)
    randoms=streams(s['seed']);replay=Sampler(worlds,s['seed']+31);history=state['history'];ck.require(type(history) is list and len(history)==step,'history length')
    for i,row in enumerate(history,1):
        ids=replay.next();noise=torch.randn(8,200,4,generator=randoms['noise']);t=torch.rand(8,generator=randoms['time'])
        ck.require(type(row) is dict and set(row)=={'step','ids','loss','gradient_norm','learning_rate','noise_sha256','time_sha256','model_sha256'},'history schema')
        ck.require(type(row['step']) is int and row['step']==i and row['ids']==ids and row['learning_rate']==lr_at(i-1,s) and row['noise_sha256']==ck.identity(noise) and row['time_sha256']==ck.identity(t),'history IDs/randomness/schedule')
        ck.require(all(type(row[k]) is float and math.isfinite(row[k]) and row[k]>=0 for k in ('loss','gradient_norm')),'finite training scalars')
    ck.require(all(torch.equal(state['generators'][k],g.get_state()) for k,g in randoms.items()),'stream trajectory')
    if step:ck.require(history[-1]['model_sha256']==state['model_sha256'],'last history/model binding')
    ck.validate_rng(state['global_rng']);ck.require(ck.identity(state['global_rng'])==ck.identity(initial_global_rng(s['seed'])),'global RNG trajectory; all stochastic work uses explicit streams')
    validations=state['validation'];ck.require(type(validations) is list and [v['step'] for v in validations]==list(range(100,step+1,100)),'validation cadence')
    expected_counts=counters();expected_counts.update(training_forwards=step,backwards=step,optimizer_updates=step)
    for v in validations:
        ck.require(v['request_ids']==dev_ids and type(v['teacher_loss']) is float and math.isfinite(v['teacher_loss']) and v['teacher_loss']>=0,'validation IDs/loss')
        generating=v['step']%500==0;ck.require(v['generated_requests']==(32 if generating else 0),'validation generation cadence')
        ck.require(v['counts']=={'forward_calls':4,'encode_calls':4 if generating else 0,'velocity_calls':128 if generating else 0},'validation calls')
        expected_counts['validation_forwards']+=4;expected_counts['validation_encode_calls']+=4 if generating else 0;expected_counts['validation_velocity_calls']+=128 if generating else 0
    ck.require(ck.identity(state['counts'])==ck.identity(expected_counts),'logical training counters')
    # No caller model or output has been changed. Loading occurs after validation.
    model.load_state_dict(state['model']);opt.load_state_dict(state['optimizer']);return model,opt

def run(data,dev,s,stop_after=2000,resume=None,on_boundary=None):
    stop_after=integer(stop_after,0,2000,'stop after');physical=counters();sampler=Sampler(data.worlds,s['seed']+31);randoms=streams(s['seed'])
    if resume is None:
        model,opt=fresh(s);step=0;history=[];validations=[];counts=counters()
    else:
        model,opt=validate_state(resume,data.identity,dev.identity,s,data.worlds,{'G':data.G.ids,'E':data.E.ids},dev.validation_ids());step=resume['step'];ck.require(stop_after>=step,'cannot rewind training')
        sampler.restore(resume['sampler'],step)
        for k,g in randoms.items():g.set_state(resume['generators'][k])
        ck.restore_rng(resume['global_rng']);history=ck.clone(resume['history']);validations=ck.clone(resume['validation']);counts=ck.clone(resume['counts'])
    model.train()
    while step<stop_after:
        ids=sampler.next();conditions,physical_target=data.batch(ids);clean=physical_target/model.scales;noise=torch.randn(8,200,4,generator=randoms['noise']);times=torch.rand(8,generator=randoms['time']);x=(1-times[:,None,None])*noise+times[:,None,None]*clean
        opt.zero_grad(set_to_none=True);predicted=model(x,times,conditions);physical['training_forwards']+=1;counts['training_forwards']+=1
        loss=(predicted-(clean-noise)).square().mean();ck.require(bool(torch.isfinite(loss)),'finite training loss');loss.backward();physical['backwards']+=1;counts['backwards']+=1
        norm=torch.nn.utils.clip_grad_norm_(model.parameters(),s['clip'],error_if_nonfinite=True);used_lr=opt.param_groups[0]['lr'];opt.step();opt.zero_grad(set_to_none=True);step+=1
        physical['optimizer_updates']+=1;counts['optimizer_updates']+=1;opt.param_groups[0]['lr']=lr_at(step,s)
        history.append({'step':step,'ids':ids,'loss':float(loss.detach()),'gradient_norm':float(norm),'learning_rate':used_lr,'noise_sha256':ck.identity(noise),'time_sha256':ck.identity(times),'model_sha256':ck.identity(model.state_dict())})
        if step%100==0:
            v=validation(model,dev,step,generate=step%500==0);validations.append(v)
            for local,remote in [('validation_forwards','forward_calls'),('validation_encode_calls','encode_calls'),('validation_velocity_calls','velocity_calls')]:physical[local]+=v['counts'][remote];counts[local]+=v['counts'][remote]
        if on_boundary and (step in (2,6) or step%100==0):on_boundary(capture(model,opt,s,step,data,dev,sampler,randoms,history,validations,counts))
    return capture(model,opt,s,step,data,dev,sampler,randoms,history,validations,counts),physical
