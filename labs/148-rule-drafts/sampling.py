"""Target/draft distributions share one explicit vocabulary: PAD is forbidden.
No grammar or answer constraints; malformed model outputs remain scoreable.
"""
import hashlib,math
import torch
import codec
from common import require,integer
def validate_settings(s):
 fields={'split','limit','modes','max_new','depth','seed','temperature','threads'};require(isinstance(s,dict) and set(s)==fields,'Generation settings');require(s['split'] in ['validation','test','heldout_wrapper'] and s['modes'] in ['all',*codec.MODES],'Generation split/modes');require(integer(s['limit'],1,384) and integer(s['max_new'],1,1024) and integer(s['depth'],0,2) and integer(s['seed'],0,2**31-1) and integer(s['threads'],1,32),'Generation limits');require(type(s['temperature']) in (int,float) and math.isfinite(s['temperature']) and 0<=s['temperature']<=5,'Temperature')
def generator(request_id,seed):
 value=int.from_bytes(hashlib.sha256(f'{seed}:{request_id}'.encode()).digest()[:8],'little')%(2**63-1);return torch.Generator().manual_seed(value)
def probabilities(logits,temperature):
 require(logits.shape==(codec.VOCAB,) and torch.isfinite(logits).all().item(),'Finite logits');x=logits.detach().cpu().double().clone();x[codec.PAD]=float('-inf');p=torch.softmax(x/(temperature if temperature else 1.),-1);require(torch.isfinite(p).all().item() and p[0]==0 and abs(float(p.sum())-1)<1e-12,'Probability normalization');return p
def draw(p,g,temperature):return int(p.argmax()) if temperature==0 else int(torch.multinomial(p,1,generator=g))
def acceptance(p,q,token,u):
 require(integer(token,1,codec.VOCAB-1) and float(q[token])>0 and 0<=u<1,'Reachable candidate/uniform');return u<min(1.,float(p[token]/q[token]))
def residual(p,q):
 r=(p-q).clamp_min(0);require(torch.isfinite(r).all().item() and r.sum()>0,'Unreachable zero residual');return r/r.sum()
def display(ids):
 names={257:'BOS',258:'USER',259:'ASSISTANT',260:'CERT',261:'ANSWER',262:'EOS',263:'DIRECT',264:'BRIEF',265:'AUDIT'};parts=[];buffer=[]
 def flush():
  if buffer:parts.append(bytes(buffer).decode('utf8',errors='replace'));buffer.clear()
 for token in ids:
  if 1<=token<=256:buffer.append(token-1)
  else:flush();parts.append('<'+names.get(token,'INVALID')+'>')
 flush();return ''.join(parts)
