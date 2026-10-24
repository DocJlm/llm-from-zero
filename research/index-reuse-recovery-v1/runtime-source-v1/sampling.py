"""Per-request RNG; PAD is excluded because it is not an autoregressive input token."""
import hashlib,math
import torch
import codec
from common import require
def seed_for(seed,request):return int.from_bytes(hashlib.sha256((str(seed)+'\0'+request).encode()).digest()[:8],'big')%(2**63)
def generator(seed,request):return torch.Generator(device='cpu').manual_seed(seed_for(seed,request))
def choose(logits,temperature,generator):
 require(isinstance(logits,torch.Tensor) and logits.shape==(codec.VOCAB,) and logits.device.type=='cpu' and torch.isfinite(logits).all().item(),'Sampling logits');require(type(temperature) in (int,float) and math.isfinite(temperature) and temperature>=0,'Temperature');scores=logits.float().clone();scores[codec.PAD]=float('-inf')
 if temperature==0:return int(scores.argmax())
 probs=(scores/temperature).softmax(-1);require(torch.isfinite(probs).all().item() and float(probs.sum())>0,'Sampling probabilities');return int(torch.multinomial(probs,1,generator=generator))
def render(ids):
 names={getattr(codec,k):'<'+k+'>' for k in ['PAD','BOS','USER','ASSIST','DIRECT','EVIDENCE','PATH','ANSWER','END_FIELD','EOS']};parts=[];buffer=[]
 for token in ids:
  if token<256:buffer.append(token)
  else:parts.append(bytes(buffer).decode('utf8','replace'));buffer=[];parts.append(names[token])
 parts.append(bytes(buffer).decode('utf8','replace'));return ''.join(parts)
