"""Validate before mutation; snapshots own their tensors, including optimizer slots."""
import copy,hashlib
import torch
from common import encoded,integer,require,sha_string
from tiny_model import trainable
def state_sha(model):
    h=hashlib.sha256()
    for k,v in model.state_dict().items():h.update(encoded([k,str(v.dtype),list(v.shape)]));h.update(v.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()
def checkpoint(model,opt,step,data_id,context):
    rng=torch.get_rng_state().clone();return {'schema':1,'config':copy.deepcopy(model.config),'context':copy.deepcopy(context),'data_id':data_id,'step':step,'training':model.training,'weights':copy.deepcopy(model.state_dict()),'optimizer':copy.deepcopy(opt.state_dict()),'rng':rng,'rng_sha256':hashlib.sha256(rng.numpy().tobytes()).hexdigest()}
def validate(obj,model,opt,data_id,context):
    require(type(obj) is dict and set(obj)=={'schema','config','context','data_id','step','training','weights','optimizer','rng','rng_sha256'},'Checkpoint fields mismatch')
    require(type(obj['schema']) is int and obj['schema']==1 and integer(obj['step'],1) and type(obj['training']) is bool,'Invalid checkpoint scalar')
    require(encoded(obj['config'])==encoded(model.config) and sha_string(obj['data_id']) and obj['data_id']==data_id and encoded(obj['context'])==encoded(context),'Checkpoint identity/context mismatch')
    expect=model.state_dict();require(set(obj['weights'])==set(expect),'Weight keys mismatch')
    for k,v in obj['weights'].items():require(type(v) is torch.Tensor and v.shape==expect[k].shape and v.dtype==expect[k].dtype and torch.isfinite(v).all().item(),'Weight tensor mismatch')
    rng=obj['rng'];require(type(rng) is torch.Tensor and rng.dtype==torch.uint8 and rng.shape==torch.get_rng_state().shape and sha_string(obj['rng_sha256']) and hashlib.sha256(rng.numpy().tobytes()).hexdigest()==obj['rng_sha256'],'RNG mismatch')
    try:torch.Generator().set_state(rng)
    except RuntimeError as exc:raise ValueError('Invalid RNG bytes') from exc
    state=obj['optimizer'];require(type(state) is dict and set(state)=={'state','param_groups'} and len(state['param_groups'])==1,'Optimizer schema mismatch');g=state['param_groups'][0];expected=opt.state_dict()['param_groups'][0];ps=trainable(model)
    require(all(type(k) is int for k in g['params']) and g['params']==list(range(len(ps))),'Optimizer parameter IDs mismatch')
    require(set(g)==set(expected) and all(encoded(g[k])==encoded(expected[k]) for k in g if k!='params'),'Optimizer settings mismatch')
    require(all(type(k) is int for k in state['state']) and set(state['state'])==set(range(len(ps))),'Optimizer slots missing')
    for i,s in state['state'].items():
        require(set(s)=={'step','exp_avg','exp_avg_sq'},'Optimizer slot fields mismatch')
        for k in ['exp_avg','exp_avg_sq']:require(type(s[k]) is torch.Tensor and s[k].shape==ps[i].shape and s[k].dtype==ps[i].dtype and torch.isfinite(s[k]).all().item(),'Optimizer tensor mismatch')
        require(type(s['step']) is torch.Tensor and s['step'].numel()==1 and s['step'].item()==obj['step'],'Optimizer step mismatch')
def restore(obj,model,opt,data_id,context):
    validate(obj,model,opt,data_id,context);model.load_state_dict(obj['weights']);opt.load_state_dict(copy.deepcopy(obj['optimizer']));torch.set_rng_state(obj['rng']);model.train(obj['training']);return obj['step']
