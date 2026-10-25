"""Actual 32-step generation with verified latent and file-level recovery."""
from pathlib import Path
import numpy as np
import torch
from protocol import *
from runtime_data import contract
from sampling import GRID,request_generator
from scene import render_wav
import checkpoint as ck
import training

KIND='sample153-v1'
def config(arm,seed,key,ids,threads=2):
    ck.require(arm in ('timed','pooled') and key in ('smokeG','smokeE','testG','testE'),'sampling arm/view')
    integer(seed,0,2**31-1,'sample seed');integer(threads,1,32,'threads');spec=contract()['views'][key]
    ck.require(type(ids) is list and ids and all(type(i) is int for i in ids) and ids==sorted(set(ids)) and set(ids)<=set(spec['request_ids']),'ordered unique IDs inside frozen inference view')
    return {'arm':arm,'sample_seed':seed,'view_key':key,'ids':ids,'threads':threads,'euler_steps':32,'condition_transform':'native'}
def restored_model(train_state,arm):
    c=contract();s=train_state['settings'];ck.require(s['arm']==arm,'training arm binding')
    train_ids={f:c['views']['train'+f]['request_ids'] for f in ('G','E')};worlds=[rid//8 for rid in train_ids['G']]
    dev_worlds=[rid//8 for rid in c['views']['devG']['request_ids']];chosen=[min(w for w in dev_worlds if w//24==t) for t in sorted({w//24 for w in dev_worlds})];dev_ids=[w*8+v for w in chosen for v in range(8)]
    m,_=training.validate_state(train_state,{f:c['views']['train'+f]['identity'] for f in ('G','E')},{f:c['views']['dev'+f]['identity'] for f in ('G','E')},s,worlds,train_ids,dev_ids)
    return m.eval()
def empty_counts():return {'encode_calls':0,'velocity_calls':0,'validation_encode_calls':0,'validation_velocity_calls':0,'rendered_requests':0,'copied_requests':0}
def base_state(s,inputs,train_state):
    return {'kind':KIND,'source_sha256':ck.source_identity(KIND),'runtime':ck.runtime(),'config':s,'view_identity':inputs.identity,'training_payload_sha256':ck.identity(train_state),'model_sha256':train_state['model_sha256'],'grid':GRID,'phase':'between','cursor':0,'next_step':0,'x':None,'conditions':None,'condition_sha256':None,'encoded':None,'generator_state':None,'initial_noise_sha256':None,'completed':[],'evaluations':0,'encoded_requests':0,'global_rng':ck.rng()}

@torch.no_grad()
def prepare_request(state,model,inputs,physical):
    rid=state['config']['ids'][state['cursor']];conditions=inputs.conditions([rid]);encoded=model.encode_conditions(conditions);physical['encode_calls']+=1
    generator=request_generator(state['config']['sample_seed'],rid);x=torch.randn(1,200,4,generator=generator)
    state.update(phase='integrating',next_step=0,x=x,conditions=conditions,condition_sha256=ck.identity(conditions),encoded=encoded,generator_state=generator.get_state(),initial_noise_sha256=ck.identity(x),encoded_requests=state['encoded_requests']+1)

def expected_paths(rid):return {'wav':f'r{rid:06d}/audio.wav','raw':f'r{rid:06d}/raw.npy'}
def validate_completed(state,previous,gate):
    files=[]
    for index,entry in enumerate(state['completed']):
        rid=state['config']['ids'][index];paths=expected_paths(rid)
        ck.require(type(entry) is dict and set(entry)=={'request_id','status','wav','raw','wav_sha256','raw_sha256','projection_fraction','peak_before_pcm'},'completed entry fields')
        ck.require(type(entry['request_id']) is int and entry['request_id']==rid and entry['status']=='ok' and all(entry[k]==v for k,v in paths.items()),'completed request order/paths')
        ck.require(previous is not None,'previous output needed for committed files')
        resolved=[path_in(previous,entry[k]) for k in ('wav','raw')]
        if gate:gate.permit(resolved)
        wav,raw=[p.read_bytes() for p in resolved];ck.require(sha(wav)==entry['wav_sha256'] and sha(raw)==entry['raw_sha256'],'committed file digest')
        control=controls_read(raw);samples,_=wav_read(wav);expected,projection=render_wav(control,project=True)
        ck.require(wav==expected and projection['projection_fraction']==entry['projection_fraction'] and projection['peak_before_pcm']==entry['peak_before_pcm'],'committed waveform/projection')
        files.extend([(entry['wav'],wav),(entry['raw'],raw)])
    return files

@torch.no_grad()
def validate_state(state,s,inputs,train_state,model,previous,gate,physical):
    expected=base_state(s,inputs,train_state);ck.require(type(state) is dict and set(state)==set(expected),'sampling state fields')
    for k in ('kind','source_sha256','runtime','config','view_identity','training_payload_sha256','model_sha256','grid'):ck.require(ck.identity(state[k])==ck.identity(expected[k]),'sampling binding '+k)
    n=len(s['ids']);cursor=integer(state['cursor'],0,n,'request cursor');step=integer(state['next_step'],0,32,'next Euler step')
    ck.require(state['phase'] in ('between','integrating','done') and type(state['completed']) is list and len(state['completed'])==cursor,'sampling phase/committed count')
    phase=state['phase'];ck.require((phase!='integrating' or cursor<n) and (phase!='done' or cursor==n) and (phase!='between' or cursor<n),'sampling cursor/phase')
    ck.require(type(state['evaluations']) is int and state['evaluations']==cursor*32+(step if phase=='integrating' else 0),'evaluation cursor')
    ck.require(type(state['encoded_requests']) is int and state['encoded_requests']==cursor+(1 if phase=='integrating' else 0),'encoded request cursor')
    ck.validate_rng(state['global_rng']);ck.require(ck.identity(state['global_rng'])==ck.identity(training.initial_global_rng(s['sample_seed'])),'sampling global RNG trajectory')
    if phase=='integrating':
        rid=s['ids'][cursor];conditions=inputs.conditions([rid]);ck.require(ck.identity(state['conditions'])==ck.identity(conditions)==state['condition_sha256'],'live input/condition identity')
        encoded=model.encode_conditions(conditions);physical['validation_encode_calls']+=1
        ck.require(ck.identity(encoded)==ck.identity(state['encoded']),'live model/condition cache identity')
        generator=request_generator(s['sample_seed'],rid);x=torch.randn(1,200,4,generator=generator)
        ck.validate_generator(state['generator_state']);ck.require(torch.equal(generator.get_state(),state['generator_state']) and state['initial_noise_sha256']==ck.identity(x),'request noise/generator identity')
        ck.require(isinstance(state['x'],torch.Tensor) and state['x'].dtype==torch.float32 and state['x'].shape==(1,200,4) and bool(torch.isfinite(state['x']).all()),'latent shape/dtype/finite')
        # Small CPU lab: verify the current partial path, with these calls counted.
        for i in range(step):
            x=x+model.velocity(x,torch.tensor([GRID[i]]),encoded)*(GRID[i+1]-GRID[i]);physical['validation_velocity_calls']+=1
        ck.require(torch.equal(x,state['x']),'latent differs from the declared deterministic Euler path')
    else:
        ck.require(step==0 and all(state[k] is None for k in ('x','conditions','condition_sha256','encoded','generator_state','initial_noise_sha256')),'no pending state between requests')
    return validate_completed(state,previous,gate)

@torch.no_grad()
def run(model,inputs,train_state,s,out,resume=None,previous=None,gate=None,stop_evals=None,stop_requests=None,on_boundary=None):
    physical=empty_counts();out=Path(out);ck.require(not out.exists(),'new generation output directory')
    if stop_evals is not None:integer(stop_evals,0,len(s['ids'])*32,'stop evaluations')
    if stop_requests is not None:integer(stop_requests,1,len(s['ids']),'stop requests')
    if resume is not None:
        files=validate_state(resume,s,inputs,train_state,model,previous,gate,physical);state=ck.clone(resume)
        ck.require(stop_evals is None or stop_evals>=state['evaluations'],'cannot rewind evaluations');ck.require(stop_requests is None or stop_requests>=state['cursor'],'cannot rewind requests')
    else:state=base_state(s,inputs,train_state);files=[]
    new_dir(out)
    for name,raw in files:ck.atomic_bytes(out/name,raw)
    physical['copied_requests']=len(state['completed']);ck.restore_rng(state['global_rng'])
    while state['phase']!='done':
        if state['phase']=='between':
            if stop_requests is not None and state['cursor']>=stop_requests:break
            prepare_request(state,model,inputs,physical)
            if on_boundary:on_boundary(ck.clone(state),'prepared')
        if stop_evals is not None and state['evaluations']>=stop_evals:break
        if state['next_step']<32:
            i=state['next_step'];state['x']=state['x']+model.velocity(state['x'],torch.tensor([GRID[i]]),state['encoded'])*(GRID[i+1]-GRID[i]);physical['velocity_calls']+=1
            ck.require(bool(torch.isfinite(state['x']).all()),'finite Euler state');state['next_step']+=1;state['evaluations']+=1
            if on_boundary and state['next_step'] in (1,7,32):on_boundary(ck.clone(state),'Euler')
            continue
        rid=s['ids'][state['cursor']];raw=controls_bytes((state['x'][0]*model.scales).numpy());wav,projection=render_wav(controls_read(raw),project=True);paths=expected_paths(rid)
        ck.atomic_bytes(out/paths['raw'],raw);ck.atomic_bytes(out/paths['wav'],wav)
        state['completed'].append({'request_id':rid,'status':'ok',**paths,'raw_sha256':sha(raw),'wav_sha256':sha(wav),**projection});physical['rendered_requests']+=1
        cursor=state['cursor']+1;state.update(cursor=cursor,phase='done' if cursor==len(s['ids']) else 'between',next_step=0,x=None,conditions=None,condition_sha256=None,encoded=None,generator_state=None,initial_noise_sha256=None)
        if on_boundary:on_boundary(ck.clone(state),'committed')
    state['global_rng']=ck.rng();ck.atomic_bytes(out/'outputs.jsonl',jsonl_bytes(state['completed']));return state,physical
