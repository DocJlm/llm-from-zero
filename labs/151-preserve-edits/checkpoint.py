"""Tensor/primitive state and explicit provenance. Checksums are not authentication."""
from pathlib import Path
from dataclasses import asdict
import hashlib,json,math,random,sys
import numpy as np
import torch
from model import Editor,Config
from spec import canonical,digest
from runtime_data import require
COMMON=['spec.py','protocol.py','model.py','read_audit.py','runtime_data.py','checkpoint.py']
def tree(x):
    if isinstance(x,torch.Tensor):return {'dtype':str(x.dtype),'shape':list(x.shape),'sha256':digest(x.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes())}
    if isinstance(x,dict):
        require(all(type(k) in [str,int] for k in x),'state keys');return {'dict':[[tree(k),tree(v)] for k,v in sorted(x.items(),key=lambda kv:(type(kv[0]).__name__,repr(kv[0]))) ]}
    if isinstance(x,(list,tuple)):return {'tuple' if isinstance(x,tuple) else 'list':[tree(v) for v in x]}
    require(x is None or type(x) in [str,int,float,bool],'primitive state');require(type(x) is not float or math.isfinite(x),'finite metadata');return x
def identity(x):return digest(canonical(tree(x)))
def clone(x):
    if isinstance(x,torch.Tensor):return x.detach().cpu().clone()
    if isinstance(x,dict):return {k:clone(v) for k,v in x.items()}
    if isinstance(x,list):return [clone(v) for v in x]
    if isinstance(x,tuple):return tuple(clone(v) for v in x)
    return x
def source_identity(kind):
    extra={'training151-v1':['training.py','train.py'],'generation151-v1':['training.py','train.py','generation.py','generate.py'],'evaluation151-v1':['score.py','oracle.py','evaluate.py']}
    require(kind in extra,'state kind');root=Path(__file__).parent
    return digest(canonical({n:digest((root/n).read_bytes()) for n in COMMON+extra[kind]}))
def plan_identity():return digest((Path(__file__).parent/'plan-v1.json').read_bytes())
def runtime():return {'python':sys.version.split()[0],'torch':str(torch.__version__),'numpy':np.__version__,'device':'cpu','dtype':'torch.float32','threads':torch.get_num_threads(),'deterministic':torch.are_deterministic_algorithms_enabled()}
def setup(seed,threads=1):
    torch.set_num_threads(threads);torch.use_deterministic_algorithms(True);random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
def generator_state(value):
    require(isinstance(value,torch.Tensor) and value.dtype==torch.uint8 and value.shape==torch.Generator().get_state().shape,'generator state');torch.Generator().set_state(value)
def rng():
    a=np.random.get_state();return {'python':random.getstate(),'torch':torch.get_rng_state(),'numpy':{'algorithm':a[0],'keys':torch.tensor(a[1].astype(np.int64)),'position':int(a[2]),'has_gauss':int(a[3]),'cached_gaussian':float(a[4])}}
def validate_rng(x):
    require(type(x) is dict and set(x)=={'python','torch','numpy'},'RNG fields');random.Random().setstate(x['python']);generator_state(x['torch']);n=x['numpy']
    require(type(n) is dict and set(n)=={'algorithm','keys','position','has_gauss','cached_gaussian'} and n['algorithm']=='MT19937','NumPy state')
    require(isinstance(n['keys'],torch.Tensor) and n['keys'].dtype==torch.int64 and n['keys'].shape==(624,) and bool(((n['keys']>=0)&(n['keys']<2**32)).all()),'NumPy keys')
    require(type(n['position']) is int and 0<=n['position']<=624 and type(n['has_gauss']) is int and n['has_gauss'] in [0,1] and type(n['cached_gaussian']) in [float,int] and math.isfinite(n['cached_gaussian']),'NumPy cursor')
def restore_rng(x):
    validate_rng(x);random.setstate(x['python']);torch.set_rng_state(x['torch']);n=x['numpy'];np.random.set_state((n['algorithm'],n['keys'].numpy().astype(np.uint32),n['position'],n['has_gauss'],n['cached_gaussian']))
def save(path,payload):
    path=Path(path);require(not path.exists(),'checkpoint already exists');temp=path.with_name('.'+path.name+'.tmp');require(not temp.exists(),'partial checkpoint exists');x=clone(payload);require('payload_sha256' not in x,'already sealed')
    x['payload_sha256']=identity(x);torch.save(x,temp);temp.replace(path);return x['payload_sha256']
def load(path,kind):
    x=torch.load(path,map_location='cpu',weights_only=True);require(type(x) is dict and x.get('kind')==kind and 'payload_sha256' in x,'checkpoint kind')
    require(identity({k:v for k,v in x.items() if k!='payload_sha256'})==x['payload_sha256'],'payload checksum')
    require(x.get('source_sha256')==source_identity(kind) and x.get('plan_sha256')==plan_identity() and x.get('runtime')==runtime(),'source/plan/runtime identity');return x
def check_model(model,state):
    expected=model.state_dict();require(type(state) is dict and set(state)==set(expected),'model fields')
    for k,v in state.items():require(isinstance(v,torch.Tensor) and v.dtype==expected[k].dtype and v.shape==expected[k].shape and bool(torch.isfinite(v).all()),'model tensor '+k)
    model.load_state_dict(state,strict=True)
def restore_model(config,state):
    require(config==asdict(Config()),'default Lab151 model configuration')
    with torch.random.fork_rng(devices=[]):model=Editor(Config())
    check_model(model,state);return model
