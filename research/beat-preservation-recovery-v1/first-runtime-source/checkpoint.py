"""Primitive/tensor state with byte identities; digests are not authentication."""
from pathlib import Path
import copy,io,math,os,pickle,random,sys
import numpy as np
import torch
from protocol import ProtocolError,canonical,sha

ROOT=Path(__file__).resolve().parent
COMMON=['protocol.py','views.py','read_audit.py','runtime_data.py','checkpoint.py','model.py','runtime-contract.json']
def require(ok,message):
    if not ok:raise ProtocolError(message)
def tree(x):
    if isinstance(x,torch.Tensor):
        raw=x.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()
        return {'tensor':{'dtype':str(x.dtype),'shape':list(x.shape),'sha256':sha(raw)}}
    if isinstance(x,dict):
        require(all(type(k) in (str,int) for k in x),'state dictionary keys')
        return {'dict':[[tree(k),tree(v)] for k,v in sorted(x.items(),key=lambda z:(type(z[0]).__name__,repr(z[0]))) ]}
    if isinstance(x,(list,tuple)):return {'tuple' if isinstance(x,tuple) else 'list':[tree(v) for v in x]}
    require(x is None or type(x) in (str,int,float,bool),'primitive state type')
    require(type(x) is not float or math.isfinite(x),'finite state metadata');return x
def identity(x):return sha(canonical(tree(x)))
def clone(x):
    if isinstance(x,torch.Tensor):return x.detach().cpu().clone()
    if isinstance(x,dict):return {k:clone(v) for k,v in x.items()}
    if isinstance(x,list):return [clone(v) for v in x]
    if isinstance(x,tuple):return tuple(clone(v) for v in x)
    return copy.deepcopy(x)
def sources(kind):
    extra={'train153-v1':['training.py','train.py','sampling.py','scene.py'],
           'sample153-v1':['training.py','train.py','sampling.py','scene.py','generation.py','sample.py']}
    require(kind in extra,'checkpoint kind');return [ROOT/n for n in COMMON+extra[kind]]
def source_identity(kind):return sha(canonical({p.name:sha(p.read_bytes()) for p in sources(kind)}))
def runtime():return {'python':sys.version.split()[0],'torch':str(torch.__version__),'numpy':np.__version__,'device':'cpu','dtype':'float32','threads':torch.get_num_threads(),'deterministic':torch.are_deterministic_algorithms_enabled()}
def setup(seed,threads=2):
    torch.set_num_threads(threads);torch.set_default_dtype(torch.float32);torch.use_deterministic_algorithms(True)
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
def rng():
    n=np.random.get_state()
    return {'python':random.getstate(),'torch':torch.get_rng_state(),'numpy':{'algorithm':n[0],'keys':torch.from_numpy(n[1].astype(np.int64)),'position':int(n[2]),'has_gauss':int(n[3]),'cached_gaussian':float(n[4])}}
def validate_generator(x):
    require(isinstance(x,torch.Tensor) and x.dtype==torch.uint8 and x.shape==torch.Generator().get_state().shape,'generator shape/dtype')
    try:torch.Generator().set_state(x)
    except (RuntimeError,ValueError) as exc:raise ProtocolError('invalid generator bytes') from exc
def validate_rng(x):
    require(type(x) is dict and set(x)=={'python','torch','numpy'},'global RNG fields')
    try:random.Random().setstate(x['python'])
    except (TypeError,ValueError) as exc:raise ProtocolError('Python RNG') from exc
    validate_generator(x['torch']);n=x['numpy']
    require(type(n) is dict and set(n)=={'algorithm','keys','position','has_gauss','cached_gaussian'} and n['algorithm']=='MT19937','NumPy RNG fields')
    require(isinstance(n['keys'],torch.Tensor) and n['keys'].dtype==torch.int64 and n['keys'].shape==(624,) and bool(((n['keys']>=0)&(n['keys']<2**32)).all()),'NumPy RNG keys')
    require(type(n['position']) is int and 0<=n['position']<=624 and type(n['has_gauss']) is int and n['has_gauss'] in (0,1) and type(n['cached_gaussian']) is float and math.isfinite(n['cached_gaussian']),'NumPy RNG cursor')
def restore_rng(x):
    validate_rng(x);random.setstate(x['python']);torch.set_rng_state(x['torch']);n=x['numpy']
    np.random.set_state((n['algorithm'],n['keys'].numpy().astype(np.uint32),n['position'],n['has_gauss'],n['cached_gaussian']))
def atomic_bytes(path,data):
    p=Path(path);require(not p.exists(),'output already exists');p.parent.mkdir(parents=True,exist_ok=True);temp=p.with_name('.'+p.name+'.tmp')
    with temp.open('xb') as f:f.write(data);f.flush()
    # Hard-link creation is exclusive on both NTFS and ordinary POSIX filesystems.
    os.link(temp,p);temp.unlink()
def save(path,payload):
    require('payload_sha256' not in payload,'cannot reseal an already sealed payload')
    value=clone(payload);value['payload_sha256']=identity(value);buffer=io.BytesIO();torch.save(value,buffer);atomic_bytes(path,buffer.getvalue());return value['payload_sha256']
def load(path,kind):
    try:value=torch.load(path,map_location='cpu',weights_only=True)
    except (pickle.UnpicklingError,EOFError,IndexError,RuntimeError,ValueError,TypeError,OSError) as exc:raise ProtocolError('invalid checkpoint container: '+type(exc).__name__) from exc
    require(type(value) is dict and value.get('kind')==kind and 'payload_sha256' in value,'checkpoint envelope')
    payload={k:v for k,v in value.items() if k!='payload_sha256'}
    require(identity(payload)==value['payload_sha256'],'checkpoint payload digest')
    require(value.get('source_sha256')==source_identity(kind) and value.get('runtime')==runtime(),'checkpoint source/runtime')
    return payload
def check_tensors(actual,expected,label):
    require(type(actual) is dict and set(actual)==set(expected),label+' keys')
    for name,value in actual.items():
        template=expected[name]
        require(isinstance(value,torch.Tensor) and value.dtype==template.dtype and value.shape==template.shape and bool(torch.isfinite(value).all()),label+' tensor '+str(name))
