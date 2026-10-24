"""Own tensor/primitive checkpoints. Hashes detect corruption, not authentication."""
from pathlib import Path
from dataclasses import asdict
import hashlib,json,math,random,sys
import torch
from common import require,digest
from model import Model,Draft,Config
import codec

def tree(x):
    if isinstance(x,torch.Tensor):return {'dtype':str(x.dtype),'shape':list(x.shape),'sha256':hashlib.sha256(x.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()).hexdigest()}
    if isinstance(x,dict):
        require(all(type(k) in [str,int] for k in x),'payload key');return {'dict':[[tree(k),tree(v)] for k,v in sorted(x.items(),key=lambda kv:(type(kv[0]).__name__,repr(kv[0]))) ]}
    if isinstance(x,(tuple,list)):return {'tuple' if isinstance(x,tuple) else 'list':[tree(v) for v in x]}
    require(x is None or type(x) in [str,int,float,bool],'payload type');require(type(x) is not float or math.isfinite(x),'finite metadata');return x
def identity(x):return digest(tree(x))
def clone(x):
    if isinstance(x,torch.Tensor):return x.detach().cpu().clone()
    if isinstance(x,dict):return {k:clone(v) for k,v in x.items()}
    if isinstance(x,list):return [clone(v) for v in x]
    if isinstance(x,tuple):return tuple(clone(v) for v in x)
    return x
def source_identity(kind):
    require(kind in ['training150-v1','generation150-v1'],'kind')
    names=['common.py','codec.py','model.py','runtime_data.py','checkpoint.py','sampling.py','generation.py','audit.py']
    names+=['training.py','train.py','scoring.py','generate.py','evaluate.py']
    return digest({n:hashlib.sha256((Path(__file__).parent/n).read_bytes()).hexdigest() for n in names})
def runtime():return {'python':sys.version.split()[0],'torch':str(torch.__version__),'dtype':'torch.float32','device':'cpu','threads':torch.get_num_threads(),'deterministic':torch.are_deterministic_algorithms_enabled()}
def codec_identity():return digest({'vocab':codec.VOCAB,'allowed':codec.ALLOWED,'instruction':codec.INSTRUCTION,'structure':{n:getattr(codec,n) for n in ['PAD','BOS','USER','ASSISTANT','IMAGE','EOS','READ','CELLS']}})
def generator_state(x):
    require(isinstance(x,torch.Tensor) and x.dtype==torch.uint8 and x.shape==torch.Generator().get_state().shape,'generator state');torch.Generator().set_state(x)
def rng():return {'python':random.getstate(),'torch':torch.get_rng_state()}
def validate_rng(x):
    require(type(x) is dict and set(x)=={'python','torch'},'RNG fields');random.Random().setstate(x['python']);generator_state(x['torch'])
def restore_rng(x):validate_rng(x);random.setstate(x['python']);torch.set_rng_state(x['torch'])
def save(path,payload):
    path=Path(path);require(not path.exists(),'checkpoint exists');tmp=path.with_name('.'+path.name+'.tmp');require(not tmp.exists(),'partial checkpoint exists');x=clone(payload);require('payload_sha256' not in x,'already signed');x['payload_sha256']=identity(x);torch.save(x,tmp);tmp.replace(path);return x['payload_sha256']
def load(path,kind):
    x=torch.load(path,map_location='cpu',weights_only=True);require(type(x) is dict and x.get('kind')==kind and 'payload_sha256' in x,'checkpoint kind')
    require(identity({k:v for k,v in x.items() if k!='payload_sha256'})==x['payload_sha256'],'payload checksum')
    require(x.get('source_sha256')==source_identity(kind) and x.get('codec_sha256')==codec_identity() and x.get('runtime')==runtime(),'source/codec/runtime');return x
def check_state(module,state):
    expected=module.state_dict();require(type(state) is dict and set(state)==set(expected),'model keys')
    for k,v in state.items():require(isinstance(v,torch.Tensor) and v.dtype==expected[k].dtype and v.shape==expected[k].shape and bool(torch.isfinite(v).all()),'model tensor '+k)
    module.load_state_dict(state,strict=True)
def restore_models(x):
    require(type(x['model_config']) is dict and set(x['model_config'])=={'merge','spatial','max_length'},'model config');config=Config(**x['model_config']);config.validate()
    with torch.random.fork_rng(devices=[]):target=Model(config)
    check_state(target,x['target']);require(identity(target.state_dict())==x['target_sha256'],'target hash');draft=None
    if x['draft'] is not None:
        target.requires_grad_(False)
        with torch.random.fork_rng(devices=[]):draft=Draft(target)
        check_state(draft,x['draft']);require(identity(draft.state_dict())==x['draft_sha256'],'draft hash')
    else:require(x['draft_sha256'] is None,'absent draft hash')
    return target,draft
def base_payload(kind,target,draft,data_id):
    return {'kind':kind,'source_sha256':source_identity(kind),'codec_sha256':codec_identity(),'runtime':runtime(),'dataset_sha256':data_id,'model_config':asdict(target.config),'target':target.state_dict(),'target_sha256':identity(target.state_dict()),'draft':None if draft is None else draft.state_dict(),'draft_sha256':None if draft is None else identity(draft.state_dict())}
