"""Two-layer, width96 causal transformer; outputs are actual sampled token IDs."""
import math
import torch
from torch import nn
from runtime import require,integer
import codec
CONFIG={'layers':2,'width':96,'heads':4,'ffn':384,'context':256,'dropout':.1,'vocab':codec.VOCAB,'tied_embeddings':True}
class Block(nn.Module):
 def __init__(self):
  super().__init__();self.n1=nn.LayerNorm(96);self.qkv=nn.Linear(96,288);self.proj=nn.Linear(96,96);self.n2=nn.LayerNorm(96);self.ff=nn.Sequential(nn.Linear(96,384),nn.GELU(),nn.Linear(384,96));self.drop=nn.Dropout(.1)
 def forward(self,x):
  b,t,c=x.shape;q,k,v=self.qkv(self.n1(x)).view(b,t,3,4,24).unbind(2);q,k,v=(a.transpose(1,2) for a in (q,k,v))
  y=torch.nn.functional.scaled_dot_product_attention(q,k,v,is_causal=True,dropout_p=.1 if self.training else 0.)
  x=x+self.drop(self.proj(y.transpose(1,2).contiguous().view(b,t,c)));return x+self.drop(self.ff(self.n2(x)))
class Transformer(nn.Module):
 def __init__(self):
  super().__init__();self.config=dict(CONFIG);self.token=nn.Embedding(codec.VOCAB,96);self.position=nn.Embedding(256,96);self.blocks=nn.ModuleList([Block(),Block()]);self.norm=nn.LayerNorm(96);self.head=nn.Linear(96,codec.VOCAB,bias=False);self.head.weight=self.token.weight
  self.apply(self.initialize)
 @staticmethod
 def initialize(module):
  if isinstance(module,(nn.Linear,nn.Embedding)):nn.init.normal_(module.weight,std=.02)
  if isinstance(module,nn.Linear) and module.bias is not None:nn.init.zeros_(module.bias)
 def forward(self,tokens):
  require(tokens.ndim==2 and 1<=tokens.shape[1]<=256,'Input context outside 1..256');x=self.token(tokens)+self.position(torch.arange(tokens.shape[1],device=tokens.device))[None]
  for block in self.blocks:x=block(x)
  return self.head(self.norm(x))
def collate(rows,device):
 require(rows,'Empty supervised batch');n=max(len(r['x']) for r in rows);x=torch.zeros(len(rows),n,dtype=torch.long,device=device);y=torch.full_like(x,-100);groups=torch.full_like(x,-1)
 for i,row in enumerate(rows):
  t=len(row['x']);x[i,:t]=torch.tensor(row['x'],device=device);y[i,:t]=torch.tensor(row['y'],device=device);groups[i,:t]=torch.tensor(row['groups'],device=device)
 return x,y,groups
def loss_parts(logits,y,groups):
 ce=torch.nn.functional.cross_entropy(logits.float().reshape(-1,codec.VOCAB),y.reshape(-1),ignore_index=-100,reduction='none').view_as(y)
 return torch.stack([(ce*(groups==g)).sum() for g in range(3)]),torch.stack([(groups==g).sum() for g in range(3)])
def normalized_loss(sums,global_counts,world_size,stage):
 weights=[0.,.3,.7] if stage=='V' else [1.,0.,0.]
 return sum(sums[g]*world_size*weights[g]/global_counts[g].clamp_min(1) for g in range(3))
@torch.no_grad()
def sample(model,prefix,max_tokens=512,temperature=1.,generator=None):
 require(integer(max_tokens,1,4096) and math.isfinite(temperature) and temperature>0,'Invalid sampling budget/temperature')
 was_training=model.training;model.eval();device=next(model.parameters()).device;history=list(prefix);out=[];logprobs=[];processed=0
 try:
  for _ in range(max_tokens):
   context=history[-256:];processed+=len(context);logits=model(torch.tensor([context],device=device))[0,-1].float()/temperature
   logits[[codec.PAD,codec.BOS,codec.ANSWER]]=-float('inf');probs=logits.softmax(-1);token=int(torch.multinomial(probs,1,generator=generator));out.append(token);logprobs.append(float(probs[token].log()));history.append(token)
   if token==codec.EOS:break
 finally:model.train(was_training)
 return {'tokens':out,'old_logprobs':logprobs,'input_tokens':len(prefix),'output_tokens':len(out),'transformer_input_tokens':processed,'terminated':out[-1]==codec.EOS,'tokenizer_sha256':codec.IDENTITY,'context_policy':'last256tokens; full output retained'}
