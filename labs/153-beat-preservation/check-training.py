"""Compare complete states and reject altered optimizer/RNG/plan checkpoints."""
from pathlib import Path
import argparse,json,math
import torch
from protocol import *
from runtime_data import TrainData,Inputs
import checkpoint as ck
import training
from importlib import import_module

def tensor_count(x):
    if isinstance(x,torch.Tensor):return 1
    if isinstance(x,dict):return sum(tensor_count(v) for v in x.values())
    if isinstance(x,(list,tuple)):return sum(map(tensor_count,x))
    return 0
def check(views,runs,output):
    out=new_dir(output);runs=Path(runs);ck.setup(153,2);data=TrainData(views,'train');dev=TrainData(views,'dev');comparisons=[];states={};physical={'forward_calls':0,'encode_calls':0,'velocity_calls':0,'autograd_calls':0,'optimizer_updates':0};cases=[]
    def validate(value):
        return training.validate_state(value,data.identity,dev.identity,training.settings('timed'),data.worlds,{'G':data.G.ids,'E':data.E.ids},dev.validation_ids())
    for arm in ('timed','pooled'):
        full=ck.load(runs/(arm+'-cont-v2')/'state.pt',training.KIND);continued=ck.load(runs/(arm+'-resume-v2')/'state.pt',training.KIND);part_path=runs/(arm+'-part-v2')/'state.pt';part=ck.load(part_path,training.KIND)
        assert ck.identity(full)==ck.identity(continued)
        # Previous implementation used the same first 100 learning rates.
        historical_path=runs/(arm+'-cont')/'state.pt';historical_match=None
        if historical_path.exists():
            historical=torch.load(historical_path,map_location='cpu',weights_only=True)
            assert ck.identity(full['model'])==ck.identity(historical['model']);historical_match=True
        comparisons.append({'arm':arm,'all_payload_fields_exact':True,'tensor_leaves':tensor_count(full),'steps':6,'part_steps':2,'full_plan_updates':full['settings']['updates'],'payload_sha256':ck.identity(full),'first_six_weights_unchanged_from_v1':historical_match,'historical_checkpoint_available':historical_path.exists(),'part_file_sha256':sha(part_path.read_bytes())});states[arm]=full
    rates=[training.lr_at(i,training.settings('timed')) for i in range(2000)]
    assert rates[0]==3e-4/100 and rates[99]==3e-4 and rates[-1]==1e-5 and all(a<b for a,b in zip(rates[:99],rates[1:100])) and all(a>b for a,b in zip(rates[99:-1],rates[100:]))
    base=ck.load(runs/'timed-part-v2/state.pt',training.KIND);pid=next(iter(base['optimizer']['state']));parameter=next(iter(base['model']))
    def reject(name,change,raw=False):
        changed=ck.clone(base);change(changed);path=out/(name+'.pt');ck.save(path,changed)
        try:validate(ck.load(path,training.KIND))
        except (ProtocolError,ValueError,TypeError,KeyError,IndexError,RuntimeError) as exc:
            cases.append({'name':name,'rejected':True,'error':type(exc).__name__+': '+str(exc),'checkpoint_payload_sha256':ck.identity(changed)});print(name+' rejected',flush=True)
        else:raise AssertionError('not rejected: '+name)
    reject('wrong-kind',lambda s:s.update(kind='sample153-v1'))
    reject('wrong-source',lambda s:s.update(source_sha256='0'*64))
    reject('shortened-total-budget',lambda s:s['settings'].update(updates=6))
    reject('other-arm',lambda s:s['settings'].update(arm='pooled'))
    reject('other-threads',lambda s:s['settings'].update(threads=4))
    reject('development-as-training',lambda s:s.update(train_views=s['dev_views']))
    reject('missing-training-ID',lambda s:s['train_request_ids']['E'].pop())
    reject('test-ID-in-development',lambda s:s['dev_request_ids'].__setitem__(0,3648))
    reject('boolean-update-cursor',lambda s:s.update(step=True))
    reject('wrong-update-cursor',lambda s:s.update(step=3))
    reject('missing-model-tensor',lambda s:s['model'].pop(parameter))
    reject('model-NaN',lambda s:s['model'][parameter].reshape(-1).__setitem__(0,float('nan')))
    reject('fixed-buffer-changed',lambda s:s['model']['scales'].__setitem__(0,.3))
    reject('wrong-model-digest',lambda s:s.update(model_sha256='1'*64))
    reject('missing-optimizer-slot',lambda s:s['optimizer']['state'].pop(pid))
    reject('wrong-moment-shape',lambda s:s['optimizer']['state'][pid].update(exp_avg=torch.zeros(1)))
    reject('negative-second-moment',lambda s:s['optimizer']['state'][pid]['exp_avg_sq'].reshape(-1).__setitem__(0,-1.))
    reject('optimizer-step-changed',lambda s:s['optimizer']['state'][pid]['step'].fill_(3.))
    reject('optimizer-lr-changed',lambda s:s['optimizer']['param_groups'][0].update(lr=.5))
    reject('optimizer-parameter-order',lambda s:s['optimizer']['param_groups'][0]['params'].reverse())
    reject('scheduler-cursor-changed',lambda s:s['scheduler'].update(completed=1))
    reject('boolean-empty-accumulation',lambda s:s['accumulation'].update(pending_examples=False))
    reject('partial-gradient-accumulation',lambda s:s['accumulation'].update(pending_examples=4))
    reject('boolean-zero-counter',lambda s:s['counts'].update(validation_forwards=False))
    reject('sampler-batch-cursor',lambda s:s['sampler'].update(batch_cursor=True))
    reject('sampler-valid-but-wrong-RNG',lambda s:s['sampler'].update(python_rng=__import__('random').Random(0).getstate()))
    reject('next-batch-changed',lambda s:s['next_batch'].__setitem__(0,s['next_batch'][0]+8))
    reject('noise-valid-but-wrong-RNG',lambda s:s['generators'].update(noise=torch.Generator().manual_seed(1).get_state()))
    reject('python-global-RNG',lambda s:s['global_rng'].update(python=__import__('random').Random(1).getstate()))
    reject('numpy-RNG-position',lambda s:s['global_rng']['numpy'].update(position=625))
    reject('history-ID-changed',lambda s:s['history'][0]['ids'].__setitem__(0,3648))
    reject('history-negative-loss',lambda s:s['history'][0].update(loss=-1.))
    reject('history-noise-digest',lambda s:s['history'][0].update(noise_sha256='0'*64))
    reject('unscheduled-validation',lambda s:s['validation'].append({'step':100}))
    reject('extra-state-field',lambda s:s.update(unknown=1))
    reject('missing-state-field',lambda s:s.pop('next_batch'))
    corrupt=out/'corrupt.pt';corrupt.write_bytes(b'not a torch checkpoint')
    try:ck.load(corrupt,training.KIND)
    except ProtocolError as exc:cases.append({'name':'corrupt-container','rejected':True,'error':str(exc)})
    else:raise AssertionError('corrupt container accepted')
    # Exercise the public CLI function: it must reject before creating an output.
    bad_output=out/'must-not-exist';before=sha((runs/'timed-part-v2/state.pt').read_bytes())
    try:import_module('train').execute(views,bad_output,'timed',resume=out/'noise-valid-but-wrong-RNG.pt',stop_after=6)
    except ProtocolError:assert not bad_output.exists()
    else:raise AssertionError('bad resume created output')
    assert before==sha((runs/'timed-part-v2/state.pt').read_bytes())
    dev_results=[];condition_results=[]
    for arm,state in states.items():
        ck.setup(153,2);m,_=training.validate_state(state,data.identity,dev.identity,training.settings(arm),data.worlds,{'G':data.G.ids,'E':data.E.ids},dev.validation_ids());before_model=ck.identity(m.state_dict())
        result=training.validation(m,dev,6,generate=True);assert ck.identity(m.state_dict())==before_model;dev_results.append({'arm':arm,'scheduled_training_history_modified':False,**result})
        for key in ('forward_calls','encode_calls','velocity_calls'):physical[key]+=result['counts'][key]
        conditions,_=data.batch([data.G.ids[0],data.E.ids[0]]);changed={k:v.clone() for k,v in conditions.items()};changed['frames']=changed['frames'].flip(1);changed['audio']=changed['audio'].flip(1)
        x=torch.zeros(2,200,4);t=torch.full((2,),.5)
        with torch.no_grad():a=m(x,t,conditions);physical['forward_calls']+=1;b=m(x,t,changed);physical['forward_calls']+=1
        error=float((a-b).abs().max());assert error<1e-6 if arm=='pooled' else error>1e-10
        condition_results.append({'arm':arm,'time_permutation_max_abs_response':error,'same_noise_time_tokens_and_weights':True,'quality_claim':False})
    report={'passed':True,'state_comparisons':comparisons,'bad_checkpoints':cases,'bad_checkpoint_count':len(cases),'public_bad_resume_rejected_before_output':True,'schedule':{'applied_updates':2000,'first':rates[0],'update100':rates[99],'last':rates[-1],'pure_calculation_not_training':True},'standalone_development_probe':dev_results,'condition_diagnostics':condition_results,'physical_counts':physical,'maximum_actual_training_steps':6,'full_learning_completed':False}
    write_json(out/'results.json',report);print(json.dumps({'passed':True,'comparisons':2,'bad_checkpoints':len(cases),'physical_counts':physical}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--views',required=True);p.add_argument('--runs',required=True);p.add_argument('--output',required=True);a=p.parse_args();check(a.views,a.runs,a.output)
