"""Actual neural Euler sampling and portable state; no reference targets read."""
from dataclasses import asdict
import json,math
import numpy as np
import torch
from spec import canonical,digest,image_digest
from model import Config,time_grid,condition_at
from runtime_data import require
import checkpoint as ck
import training
DEFAULTS={'algorithm':'cached','steps':16,'seed':151,'limit':0,'selection':'single','time_shift':1.0,'threads':1}
def validate_settings(s,arm):
    require(type(s) is dict and set(s)==set(DEFAULTS),'generation settings')
    require(s['algorithm'] in ['full','cached'] and not(arm=='noisy' and s['algorithm']=='cached'),'noisy requires changing-condition full computation')
    require(s['selection'] in ['single','oracle_chain','rollout_chain'],'request selection')
    for key,lo,hi in [('steps',1,1000),('seed',0,2**31-1),('limit',0,10000),('threads',1,32)]:require(training.integer(s[key],lo,hi),key)
    require(type(s['time_shift']) in [int,float] and math.isfinite(s['time_shift']) and s['time_shift']>0,'finite time shift')
def select(data,s):
    pub={r['id']:r for r in data.public('generate')};chosen=[]
    if s['selection'] in ['rollout_chain','oracle_chain']:
        raw=data._bytes(data.views,data.view_files,'public/chains-test.jsonl','generate');chains=[json.loads(x) for x in raw.splitlines()]
        require(s['limit']<=len(chains),'chain limit');chains=chains[:s['limit'] or len(chains)]
        for chain in chains:
            a,b=pub[chain['first']],pub[chain['second']];require(a['role']=='single' and b['role']=='chain_second' and chain['split']=='test','chain entries')
            if s['selection']=='rollout_chain':chosen.extend([{'id':a['id'],'source_kind':'dataset','previous_id':None,'chain_id':chain['id']},{'id':b['id'],'source_kind':'generated_previous','previous_id':a['id'],'chain_id':chain['id']}])
            else:chosen.append({'id':b['id'],'source_kind':'dataset','previous_id':None,'chain_id':None})
    else:
        rows=[r for r in pub.values() if r['role']=='single'];require(s['limit']<=len(rows),'request limit')
        chosen=[{'id':r['id'],'source_kind':'dataset','previous_id':None,'chain_id':None} for r in rows[:s['limit'] or len(rows)]]
    require(chosen and len({r['id'] for r in chosen})==len(chosen),'unique nonempty selected requests');return chosen,pub
def pixels(raw):
    require(isinstance(raw,torch.Tensor) and raw.dtype==torch.float32 and raw.shape==(1,3,64,64) and bool(torch.isfinite(raw).all()),'finite RGB raw output')
    return torch.round((raw[0].detach().cpu().clamp(-1,1)+1)*127.5).to(torch.uint8).permute(1,2,0).contiguous().numpy()
def normalized(a):return torch.from_numpy(a.copy()).permute(2,0,1).float().unsqueeze(0)/127.5-1
def noise_seed(s,rid):return int(digest(canonical(['Lab151-noise',s['seed'],rid]))[:16],16)%(2**63-1)
def noises(s,rid):
    seed=noise_seed(s,rid);eg=torch.Generator().manual_seed(seed);ng=torch.Generator().manual_seed((seed+1)%(2**63-1));eps=torch.randn(1,3,64,64,generator=eg);eta=torch.randn(1,3,64,64,generator=ng)
    return eps,eta,{'epsilon':eg.get_state(),'eta':ng.get_state()}
def source(data,binding,pub,completed):
    row=pub[binding['id']]
    if binding['source_kind']=='dataset':return data.source_array(row,'generate')
    prior={r['id']:r for r in completed};require(binding['previous_id'] in prior,'previous generated result needed');return pixels(prior[binding['previous_id']]['raw'])
def serial_cache(cache):return None if cache is None else ck.clone({'layers':cache['layers'],'valid':cache['valid']})
def get_cache(model,tokens,source_tensor,arm):return model.prefill(tokens,None if arm=='text' else source_tensor,arm)
@torch.no_grad()
def begin(model,data,binding,pub,completed,s,arm,c):
    a=source(data,binding,pub,completed);eps,eta,g=noises(s,binding['id']);src=normalized(a);tokens=torch.tensor([pub[binding['id']]['tokens']],dtype=torch.long);cache=None
    if s['algorithm']=='cached':cache=get_cache(model,tokens,src,arm);c['prefills']+=1
    active={**binding,'step':0,'x':eps.clone(),'x_sha256':ck.identity(eps),'source':src,'source_pixel_sha256':image_digest(a.tobytes()),'epsilon':eps,'eta':eta,'noise_generators':g,'cache':serial_cache(cache)}
    active['cache_sha256']=ck.identity(active['cache']);return active,cache
def complete(active,s):
    raw=active['x'].clone();require(bool(torch.isfinite(raw).all()),'nonfinite generated output')
    return {'id':active['id'],'raw':raw,'raw_sha256':ck.identity(raw),'raw_finite':True,'source_kind':active['source_kind'],'source_pixel_sha256':active['source_pixel_sha256'],'previous_id':active['previous_id'],'noise_seed':noise_seed(s,active['id']),'clip_fraction':float((raw.abs()>1).float().mean())}
@torch.no_grad()
def validate_state(x,data,teacher,s=None,stats=None):
    keys={'kind','source_sha256','plan_sha256','runtime','dataset_sha256','settings','arm','teacher_payload_sha256','teacher_best_metrics','config','model','model_sha256','requests','request_index','completed','active','time_grid','total_steps','counters','rng'}
    require(type(x) is dict and set(x)-{'payload_sha256'}==keys,'generation state fields')
    require(x['kind']=='generation151-v1' and x['source_sha256']==ck.source_identity('generation151-v1') and x['plan_sha256']==ck.plan_identity() and x['runtime']==ck.runtime() and x['dataset_sha256']==data.identity,'generation identity')
    arm=teacher['settings']['arm'];validate_settings(x['settings'],arm);require(s is None or s==x['settings'],'generation resume settings');s=x['settings']
    require(x['arm']==arm and x['teacher_payload_sha256']==teacher['payload_sha256'] and x['teacher_best_metrics']==teacher['best']['metrics'],'teacher binding')
    require(x['model_sha256']==teacher['best']['model_sha256'] and ck.identity(x['model'])==x['model_sha256'],'selected model binding');model=ck.restore_model(x['config'],x['model']);model.eval()
    requests,pub=select(data,s);require(x['requests']==requests,'frozen request list');grid=time_grid(s['steps'],s['time_shift']);require(isinstance(x['time_grid'],torch.Tensor) and x['time_grid'].dtype==grid.dtype and torch.equal(x['time_grid'],grid),'sampling grid')
    index=x['request_index'];require(training.integer(index,0,len(requests)) and type(x['completed']) is list and len(x['completed'])==index,'completed cursor');done=[]
    for binding,row in zip(requests[:index],x['completed']):
        require(set(row)=={'id','raw','raw_sha256','raw_finite','source_kind','source_pixel_sha256','previous_id','noise_seed','clip_fraction'} and row['id']==binding['id'],'completed fields/order')
        pixels(row['raw']);require(row['raw_finite'] is True and ck.identity(row['raw'])==row['raw_sha256'] and row['noise_seed']==noise_seed(s,row['id']),'completed raw identity')
        require(row['source_kind']==binding['source_kind'] and row['previous_id']==binding['previous_id'],'completed condition kind')
        a=source(data,binding,pub,done);require(row['source_pixel_sha256']==image_digest(a.tobytes()),'completed source identity')
        require(row['clip_fraction']==float((row['raw'].abs()>1).float().mean()),'clip accounting');done.append(row)
    a=x['active'];cache=None;substep=0
    if index==len(requests):require(a is None,'completed run has no active image')
    else:
        require(type(a) is dict and set(a)=={'id','source_kind','previous_id','chain_id','step','x','x_sha256','source','source_pixel_sha256','epsilon','eta','noise_generators','cache','cache_sha256'},'active fields')
        binding=requests[index];require(all(a[k]==binding[k] for k in binding),'active request binding');substep=a['step'];require(training.integer(substep,0,s['steps']-1),'active step')
        for name in ['x','source','epsilon','eta']:pixels(a[name])
        expected=source(data,binding,pub,done);require(a['source_pixel_sha256']==image_digest(expected.tobytes()) and torch.equal(a['source'],normalized(expected)),'active source')
        eps,eta,g=noises(s,a['id']);require(torch.equal(a['epsilon'],eps) and torch.equal(a['eta'],eta) and ck.identity(a['noise_generators'])==ck.identity(g),'request noise state')
        require(ck.identity(a['x'])==a['x_sha256'] and (substep!=0 or torch.equal(a['x'],eps)),'current image identity')
        require(ck.identity(a['cache'])==a['cache_sha256'],'cache checksum')
        if s['algorithm']=='full':require(a['cache'] is None,'no cache on full path')
        else:
            tokens=torch.tensor([pub[a['id']]['tokens']],dtype=torch.long);cache=get_cache(model,tokens,a['source'],arm);expected_cache=serial_cache(cache)
            if stats is not None:stats['replay_prefills']+=1
            require(ck.identity(a['cache'])==ck.identity(expected_cache),'reconstructed prefix cache differs')
    total=index*s['steps']+substep;require(x['total_steps']==total,'total denoising steps')
    started=index+(a is not None);expected_counts={'full_forwards':total if s['algorithm']=='full' else 0,'cached_forwards':total if s['algorithm']=='cached' else 0,'prefills':started if s['algorithm']=='cached' else 0}
    require(x['counters']==expected_counts,'generation counts');ck.validate_rng(x['rng']);return model,cache,pub
@torch.no_grad()
def run(data,teacher,s,stop_after=None,resume=None):
    arm=teacher['settings']['arm'];validate_settings(s,arm);requests,pub=select(data,s);maximum=len(requests)*s['steps'];end=maximum if stop_after is None else stop_after
    require(training.integer(end,0,maximum),'absolute stop steps');stats={'full_forwards':0,'cached_forwards':0,'prefills':0,'replay_prefills':0}
    if resume is None:
        model=training.selected_model(teacher,data.identity);grid=time_grid(s['steps'],s['time_shift']);index=0;done=[];active=None;cache=None;total=0;c={'full_forwards':0,'cached_forwards':0,'prefills':0}
    else:
        model,cache,pub=validate_state(resume,data,teacher,s,stats);index=resume['request_index'];done=ck.clone(resume['completed']);active=ck.clone(resume['active']);grid=resume['time_grid'].clone();total=resume['total_steps'];require(end>=total,'generation cannot rewind');c=dict(resume['counters']);ck.restore_rng(resume['rng'])
    while index<len(requests):
        if active is None:
            active,cache=begin(model,data,requests[index],pub,done,s,arm,c)
            if cache is not None:stats['prefills']+=1
        if total==end:break
        k=active['step'];t=grid[k:k+1];tokens=torch.tensor([pub[active['id']]['tokens']],dtype=torch.long)
        if s['algorithm']=='cached':velocity=model.forward_cached(active['x'],t,cache);c['cached_forwards']+=1;stats['cached_forwards']+=1
        else:velocity=model(active['x'],t,tokens,condition_at(active['source'],t,active['eta'],arm),arm);c['full_forwards']+=1;stats['full_forwards']+=1
        active['x']=active['x']+(grid[k+1]-grid[k])*velocity;require(bool(torch.isfinite(active['x']).all()),'nonfinite sampling: incomplete requests remain failures, no repaired image')
        active['step']+=1;active['x_sha256']=ck.identity(active['x']);total+=1
        if active['step']==s['steps']:done.append(complete(active,s));index+=1;active=None;cache=None
    payload={'kind':'generation151-v1','source_sha256':ck.source_identity('generation151-v1'),'plan_sha256':ck.plan_identity(),'runtime':ck.runtime(),'dataset_sha256':data.identity,'settings':s,'arm':arm,'teacher_payload_sha256':teacher['payload_sha256'],'teacher_best_metrics':teacher['best']['metrics'],'config':asdict(model.config),'model':model.state_dict(),'model_sha256':ck.identity(model.state_dict()),'requests':requests,'request_index':index,'completed':done,'active':active,'time_grid':grid,'total_steps':total,'counters':c,'rng':ck.rng()}
    return ck.clone(payload),stats
