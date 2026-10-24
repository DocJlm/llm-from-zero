"""Per-request CPU uniform stream and target inverse-CDF choice."""
import hashlib,math
import torch
from common import require,canonical
from codec import ALLOWED

class Stream:
    def __init__(self,seed,request_id):
        require(type(seed) is int and 0<=seed<2**31 and type(request_id) is str,'sampling identity')
        self.seed=seed;self.request_id=request_id;self.derived=int.from_bytes(hashlib.sha256(canonical([seed,request_id]).encode()).digest()[:8],'big');self.generator=torch.Generator().manual_seed(self.derived);self.values=[]
    def at(self,index):
        require(type(index) is int and index>=0,'uniform position')
        while len(self.values)<=index:self.values.append(float(torch.rand(1,dtype=torch.float64,generator=self.generator)))
        return self.values[index]
    def state(self,length):
        require(type(length) is int and 0<=length<=257,'canonical sampling length');fresh=Stream(self.seed,self.request_id)
        if length:fresh.at(length-1)
        return {'seed':self.seed,'request_id':self.request_id,'derived':self.derived,'uniforms':fresh.values,'generator':fresh.generator.get_state()}
    @classmethod
    def restore(cls,x):
        require(type(x) is dict and set(x)=={'seed','request_id','derived','uniforms','generator'},'stream fields');s=cls(x['seed'],x['request_id']);require(type(x['uniforms']) is list and len(x['uniforms'])<=257,'uniform list')
        expected=s.state(len(x['uniforms']));require(expected['derived']==x['derived'] and expected['uniforms']==x['uniforms'] and isinstance(x['generator'],torch.Tensor) and torch.equal(expected['generator'],x['generator']),'stream identity')
        s.values=x['uniforms'][:];s.generator.set_state(x['generator']);return s

def choose(logits,mode,temperature,uniform):
    require(logits.ndim==1 and logits.numel()==136 and bool(torch.isfinite(logits).all()),'finite logits')
    require(mode in ['greedy','sample'] and type(temperature) in [int,float] and math.isfinite(temperature) and 0<temperature<=10,'sampling settings')
    allowed=torch.tensor(sorted(ALLOWED),device=logits.device);values=logits[allowed].to(torch.float64)
    if mode=='greedy':return int(allowed[values.argmax()])
    require(type(uniform) is float and 0<=uniform<1,'uniform')
    probabilities=torch.softmax(values/temperature,0);cdf=probabilities.cumsum(0);index=int(torch.searchsorted(cdf,torch.tensor(uniform,dtype=cdf.dtype),right=True).clamp_max(len(allowed)-1))
    return int(allowed[index])
