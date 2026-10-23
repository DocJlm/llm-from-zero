"""Shared training/inference contracts; all checkpoints are local original models."""
from pathlib import Path
import torch
import tiny_model as tm
import checkpointing as cp
from common import require,file_sha,encoded

def code_identity():return {n:file_sha(Path(__file__).with_name(n)) for n in ['tiny_model.py','checkpointing.py','worlds.py','common.py','runner.py']}
def load_model(path,data_id,kind):
    obj=torch.load(path,map_location='cpu',weights_only=True);require(obj['context'].get('stage')==kind and obj['context'].get('code_sha256')==code_identity(),'Parent stage/code mismatch');cfg=obj['config']
    if kind=='AR':model=tm.ReferenceAR(cfg.get('mode'))
    elif kind=='Latent':model=tm.LatentModel(cfg.get('mode'))
    elif kind=='Encoder':model=tm.Classifier()
    elif kind=='Flow':model=tm.LatentFlow()
    else:raise ValueError('Unsupported parent stage')
    model=model.float();opt=tm.optimizer(model);cp.restore(obj,model,opt,data_id,obj['context']);model.eval().requires_grad_(False);return model,obj
def construct(stage,mode,seed,data_id,examples,encoder_path=None,ar_path=None,latent_path=None,voice=14):
    fixed={};dependencies={}
    if stage in ['Flow','PVC']:
        require(ar_path is not None,'AR checkpoint required');fixed['AR'],_=load_model(ar_path,data_id,'AR');dependencies['AR']=file_sha(ar_path)
    if stage=='Flow':
        require(latent_path is not None,'Latent checkpoint required');fixed['Latent'],_=load_model(latent_path,data_id,'Latent');dependencies['Latent']=file_sha(latent_path)
    enc=None
    if stage=='AR' and mode=='frozen':
        require(encoder_path is not None,'Frozen AR requires classifier pretraining');enc,_=load_model(encoder_path,data_id,'Encoder');dependencies['Encoder']=file_sha(encoder_path)
    torch.manual_seed(seed)
    if stage=='Encoder':model=tm.Classifier()
    elif stage=='AR':
        model=tm.ReferenceAR(mode)
        if enc is not None:model.encoder.load_state_dict(enc.encoder.state_dict())
    elif stage=='Latent':model=tm.LatentModel(mode)
    elif stage=='Flow':model=tm.LatentFlow()
    elif stage=='PVC':
        require(fixed['AR'].mode!='prompt' and voice in [14,15],'PVC requires conditional AR andheldout voice14/15');example=next(e for e in examples if e['voice']==voice);b=tm.collate([example],dtype=torch.float32)
        with torch.no_grad():initial=fixed['AR'].encoder(b['reference'],b['reference_valid'])
        model=tm.Adaptation(fixed['AR'],initial,voice)
    else:raise ValueError('Unknown stage')
    return model.float(),fixed,dependencies
def objective(model,b,stage,fixed,seed):
    if stage=='Encoder':return torch.nn.functional.cross_entropy(model(b),b['voice'])
    if stage=='AR':return tm.mse(model(b)[0],b['features'],b['valid'])
    if stage=='PVC':return tm.mse(model(b),b['features'],b['valid'])
    if stage=='Latent':return tm.latent_loss(model(b['features'],tm.random_like(b,seed,True)),b)
    with torch.no_grad():clean,_=fixed['Latent'].encode(b['features']);_,condition=fixed['AR'](b)
    x,t,v=tm.flow_example(clean,seed);return tm.mse(model(x,t,condition),v,b['valid'])
