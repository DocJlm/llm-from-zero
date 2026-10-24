from pathlib import Path
import argparse,copy
import torch
from common import new_dir,read_rows,write_json
from runtime_data import Data
import checkpoint,generation
from generate import validate_saved
p=argparse.ArgumentParser();p.add_argument('--lab',required=True);p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();lab=Path(a.lab);out=new_dir(a.out);torch.set_num_threads(1);torch.use_deterministic_algorithms(True);data=Data(a.data);public=data.public('test');checks=[]
def load(name):return checkpoint.load(lab/name/'checkpoint.pt','generation150-v1')
def check(name,ok,**extra):assert ok,(name,extra);checks.append({'name':name,**extra})
ga=load('greedy-ar-v1');gd=load('greedy-draft-v1');check('greedy_AR_draft_outputs_exact',ga['completed']==gd['completed'] and len(ga['completed'])==24,total_tokens=ga['total_committed'])
full=load('random-full-v1');ar=load('random-ar-v1');reverse=load('random-reverse-v1')
check('random_AR_draft_outputs_exact',full['completed']==ar['completed'])
check('request_order_independence',sorted(full['completed'],key=lambda r:r['request_id'])==sorted(reverse['completed'],key=lambda r:r['request_id']))
for stop in [0,1,7,13]:
    paused=load('random-pause'+str(stop)+'-v1');resumed=load('random-resume'+str(stop)+'-v1')
    check('pause_position_'+str(stop),paused['total_committed']==stop)
    left={k:v for k,v in full.items() if k not in ['counters','payload_sha256']};right={k:v for k,v in resumed.items() if k not in ['counters','payload_sha256']}
    check('resume_complete_semantics_'+str(stop),checkpoint.identity(left)==checkpoint.identity(right),execution_counters_excluded=True)
reference=load('random-prefix9-v1');resumed=load('random-resume7-to9-v1');errors=[]
def compare(x,y,path=''):
    assert type(x)==type(y),path
    if isinstance(x,torch.Tensor):
        assert x.dtype==y.dtype and x.shape==y.shape,path
        if x.is_floating_point():
            error=float((x-y).abs().max()) if x.numel() else 0.;errors.append(error);assert torch.allclose(x,y,atol=5e-6,rtol=5e-6),(path,error)
        else:assert torch.equal(x,y),path
    elif isinstance(x,dict):
        assert set(x)==set(y),path
        for key in x:compare(x[key],y[key],path+'/'+str(key))
    elif isinstance(x,(list,tuple)):
        assert len(x)==len(y),path
        for i,(v,w) in enumerate(zip(x,y)):compare(v,w,path+'/'+str(i))
    else:assert x==y,(path,x,y)
compare({k:v for k,v in reference.items() if k not in ['counters','payload_sha256']},{k:v for k,v in resumed.items() if k not in ['counters','payload_sha256']})
check('active_prefix_KV_context_and_sampling_after_resume',True,max_float_abs_error=max(errors),tolerance=5e-6,bitwise_float_claim=False)
paused=load('random-pause7-v1');replay_calls=0;rejections=[]
valid=checkpoint.clone(paused);before=valid['counters']['target_completed'];validate_saved(valid,data,public);replay_calls+=valid['counters']['target_completed']-before
def reject(name,fn):
    global replay_calls
    state=checkpoint.clone(paused);fn(state);before=state['counters']['target_completed']
    try:validate_saved(state,data,public)
    except (ValueError,TypeError,KeyError,IndexError,RuntimeError,AttributeError):rejections.append(name)
    else:raise AssertionError('accepted '+name)
    finally:replay_calls+=state['counters']['target_completed']-before
reject('wrong_cursor',lambda x:x.update(cursor=1))
reject('duplicate_selection',lambda x:x['selection'].__setitem__(1,x['selection'][0]))
reject('wrong_dataset',lambda x:x.update(dataset_sha256='0'*64))
reject('changed_request_image',lambda x:x['active']['row'].update(pixel_sha256='0'*64))
reject('wrong_prompt',lambda x:x['active']['prompt'].__setitem__(0,0))
reject('illegal_pending',lambda x:x['active'].update(pending=0))
reject('finished_active',lambda x:x['active'].update(finished=True))
reject('bad_stream_uniform',lambda x:x['active']['stream']['uniforms'].__setitem__(0,.12345))
reject('bad_stream_generator',lambda x:x['active']['stream'].update(generator=torch.zeros(2,dtype=torch.uint8)))
reject('wrong_stream_seed',lambda x:x['active']['stream'].update(seed=999))
reject('wrong_cache_mask',lambda x:x['active']['cache'].update(valid=x['active']['cache']['valid'][:,:-1]))
reject('masked_committed_cache',lambda x:x['active']['cache']['valid'].__setitem__((0,0),False))
reject('wrong_KV_length',lambda x:x['active']['cache']['layers'].__setitem__(0,(x['active']['cache']['layers'][0][0][:,:,:-1],x['active']['cache']['layers'][0][1])))
reject('rejected_KV_forged_as_committed',lambda x:x['active']['cache']['layers'][0][0].flatten().__setitem__(0,1.))
reject('wrong_context',lambda x:x['active']['states'][0].flatten().__setitem__(0,100.))
reject('wrong_image_features',lambda x:x['active']['features'].flatten().__setitem__(0,100.))
reject('wrong_logits',lambda x:x['active']['last_logits'].__setitem__(0,100.))
reject('nonfinite_KV',lambda x:x['active']['cache']['layers'][0][0].flatten().__setitem__(0,float('nan')))
reject('wrong_target_hash',lambda x:x.update(target_sha256='0'*64))
reject('missing_draft',lambda x:x.update(draft=None,draft_sha256=None))
reject('unknown_algorithm',lambda x:x['settings'].update(algorithm='unknown'))
reject('budget_less_than_committed',lambda x:x['settings'].update(max_tokens=3))
reject('wrong_total',lambda x:x.update(total_committed=0))
reject('counter_inconsistent',lambda x:x['counters'].update(discarded_verified_tokens=0))
check('bad_generation_states_rejected',len(rejections)==24,rejections=rejections)
write_json(out/'result.json',{'passed':True,'checks':checks,'checks_count':len(checks),'semantic_rejections':len(rejections),'restore_validation_target_calls':replay_calls,'restore_validation_vision_calls':replay_calls,'optimizer_updates':0,'cache_float_tolerance':5e-6,'max_active_float_difference':max(errors),'completed_outputs_and_sampling_exact':True,'greedy_requests':24,'greedy_tokens':ga['total_committed'],'random_requests':len(full['completed']),'random_tokens':full['total_committed'],'timing_counters_excluded_from_semantic_comparison':True});print({'passed':True,'checks':len(checks),'rejections':len(rejections),'replay_target_calls':replay_calls,'active_max_error':max(errors)})
