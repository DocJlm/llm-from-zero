import argparse,copy
from pathlib import Path
import torch
from common import new_dir,write_json
import checkpoint,training
p=argparse.ArgumentParser();p.add_argument('--full',required=True);p.add_argument('--paused',required=True);p.add_argument('--resumed',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
full=checkpoint.load(a.full,'training150-v1');paused=checkpoint.load(a.paused,'training150-v1');resumed=checkpoint.load(a.resumed,'training150-v1')
for x in [full,paused,resumed]:training.validate_training(x,full['dataset_sha256'])
assert [full['step'],paused['step'],resumed['step']]==[6,2,6]
assert checkpoint.identity(full)==checkpoint.identity(resumed),'full payload differs'
def tensor_count(x):
    if isinstance(x,torch.Tensor):return 1
    if isinstance(x,dict):return sum(map(tensor_count,x.values()))
    if isinstance(x,(list,tuple)):return sum(map(tensor_count,x))
    return 0
tests=[]
def reject(name,fn,expected_data=None):
    x=checkpoint.clone(full);fn(x)
    try:training.validate_training(x,expected_data or full['dataset_sha256'])
    except (ValueError,TypeError,KeyError,RuntimeError,IndexError,AttributeError):tests.append(name)
    else:raise AssertionError('accepted '+name)
first=next(iter(full['optimizer']['state']));model_key=next(iter(full['target']))
reject('negative_step',lambda x:x.update(step=-1))
reject('boolean_step',lambda x:x.update(step=True))
reject('wrong_document_cursor',lambda x:x['sampler'].update(cursor=0))
reject('bad_sampler_rng',lambda x:x['sampler'].update(rng=None))
reject('bad_anchor_rng',lambda x:x.update(anchor_rng=torch.zeros(2,dtype=torch.uint8)))
reject('bad_global_rng',lambda x:x['rng'].update(torch=torch.zeros(2,dtype=torch.uint8)))
reject('nonfinite_target',lambda x:x['target'][model_key].flatten().__setitem__(0,float('nan')))
reject('wrong_target_hash',lambda x:x.update(target_sha256='0'*64))
reject('missing_model_key',lambda x:x['target'].pop(model_key))
reject('wrong_scheduler',lambda x:x['schedule'].update(next_lr=123))
reject('missing_Adam_state',lambda x:x['optimizer']['state'].pop(first))
reject('negative_Adam_variance',lambda x:x['optimizer']['state'][first]['exp_avg_sq'].flatten().__setitem__(0,-1))
reject('wrong_Adam_step',lambda x:x['optimizer']['state'][first].update(step=torch.tensor(99.)))
reject('changed_optimizer_beta',lambda x:x['optimizer']['param_groups'][0].update(betas=(.1,.1)))
reject('wrong_optimizer_count',lambda x:x['counters'].update(optimizer_updates=0))
reject('missing_validation',lambda x:x['validation_history'].pop())
reject('wrong_best_step',lambda x:x['best'].update(step=0))
reject('wrong_best_hash',lambda x:x['best'].update(model_sha256='0'*64))
reject('nonfinite_loss_record',lambda x:x['training_log'][0].update(loss=float('nan')))
reject('wrong_data',lambda x:x.update(dataset_sha256='0'*64))
reject('multiworld_unsupported',lambda x:x.update(world_size=2))
reject('bad_plan',lambda x:x['settings'].update(documents=True))
if full['settings']['stage']=='draft':
    reject('wrong_frozen_teacher',lambda x:x.update(teacher_sha256='0'*64))
    reject('missing_draft',lambda x:x.update(draft=None,draft_sha256=None))
else:reject('spurious_teacher',lambda x:x.update(teacher_sha256='0'*64))
# Envelope checks use actual serialized files with intentionally inconsistent metadata.
envelope=[]
for name,key in [('source','source_sha256'),('codec','codec_sha256')]:
    bad=checkpoint.clone(full);bad.pop('payload_sha256');bad[key]='0'*64;path=out/('bad-'+name+'.pt');checkpoint.save(path,bad)
    try:checkpoint.load(path,'training150-v1')
    except ValueError:envelope.append(name)
    else:raise AssertionError(name)
bad=checkpoint.clone(full);bad['payload_sha256']='0'*64;path=out/'bad-checksum.pt';torch.save(bad,path)
try:checkpoint.load(path,'training150-v1')
except ValueError:envelope.append('checksum')
else:raise AssertionError('checksum')
result={'passed':True,'stage':full['settings']['stage'],'six_vs_two_plus_four_payload_exact':True,'tensor_count':tensor_count(full),'exact_payload_sha256':full['payload_sha256'],'training_log_and_validation_exact':True,'semantic_rejections':tests,'serialized_envelope_rejections':envelope,'rejections_total':len(tests)+len(envelope),'new_neural_forward_calls':0,'new_optimizer_updates':0}
write_json(out/'result.json',result);print({'passed':True,'stage':result['stage'],'tensors':result['tensor_count'],'rejections':result['rejections_total']})
