"""Lab138's original attention decoder adapted to this lab's 512-word/256-position contract."""
import math
import torch
from torch import nn
from common import VOCAB,digest

COUNTS={'forwards':0,'backwards':0,'optimizer_steps':0}
class RMSNorm(nn.Module):
    def __init__(self,width):super().__init__();self.weight=nn.Parameter(torch.ones(width))
    def forward(self,x):return x*torch.rsqrt(x.square().mean(-1,keepdim=True)+1e-5)*self.weight
class Block(nn.Module):
    def __init__(self,width=128,heads=4,ffn=512):
        super().__init__();self.heads=heads;self.dim=width//heads
        self.norm1=RMSNorm(width);self.norm2=RMSNorm(width)
        self.q=nn.Linear(width,width,bias=False);self.k=nn.Linear(width,width,bias=False);self.v=nn.Linear(width,width,bias=False);self.o=nn.Linear(width,width,bias=False)
        self.up=nn.Linear(width,ffn,bias=False);self.down=nn.Linear(ffn,width,bias=False)
        self.register_buffer('inv_freq',1/(10000**(torch.arange(0,self.dim,2).float()/self.dim)),persistent=False)
    def rope(self,x,positions):
        angle=positions.to(x.dtype)[...,None]*self.inv_freq.to(x.dtype)[None,None,:];cos=angle.cos()[:,None];sin=angle.sin()[:,None];a,b=x[...,0::2],x[...,1::2]
        return torch.stack((a*cos-b*sin,a*sin+b*cos),dim=-1).flatten(-2)
    def forward(self,x,positions,allowed):
        b,n,w=x.shape;y=self.norm1(x)
        q,k,v=[layer(y).reshape(b,n,self.heads,self.dim).transpose(1,2) for layer in [self.q,self.k,self.v]]
        q,k=self.rope(q,positions),self.rope(k,positions)
        scores=(q@k.transpose(-1,-2))/math.sqrt(self.dim);weights=scores.masked_fill(~allowed[:,None],float('-inf')).softmax(-1)
        x=x+self.o((weights@v).transpose(1,2).reshape(b,n,w));return x+self.down(torch.relu(self.up(self.norm2(x))))
class Decoder(nn.Module):
    def __init__(self):
        super().__init__();self.embed=nn.Embedding(len(VOCAB),128);self.blocks=nn.ModuleList([Block(),Block()]);self.norm=RMSNorm(128);self.head=nn.Linear(128,len(VOCAB),bias=False)
    def forward(self,ids):
        if ids.dtype!=torch.long or ids.ndim!=2 or not 1<=ids.shape[1]<=256 or torch.any(ids<0) or torch.any(ids>=512):raise ValueError('Model input contract')
        COUNTS['forwards']+=1;b,n=ids.shape;positions=torch.arange(n,device=ids.device)[None].expand(b,n);allowed=torch.ones(n,n,dtype=torch.bool,device=ids.device).tril()[None]
        x=self.embed(ids)
        for block in self.blocks:x=block(x,positions,allowed)
        return self.head(self.norm(x))
def validate_record(r):
    ids=r['input_ids'];mask=r['response_mask'];n=r['prompt_length'];t=r['target_length']
    if len(ids)!=len(mask) or len(ids)>256 or n+t!=len(ids) or not 1<=t<=64 or n<1:raise ValueError('Training record dimensions')
    if any(type(x) is not int or not 0<=x<512 for x in ids) or any(type(v) is not bool for v in mask) or mask!=[False]*n+[True]*t:raise ValueError('Training record mask/IDs')
    if r['input_sha256']!=digest(ids):raise ValueError('Training record SHA')
def numerator(model,records,padding=0):
    for r in records:validate_record(r)
    length=max(len(r['input_ids'])-1 for r in records)+padding
    ids=torch.zeros(len(records),length,dtype=torch.long);labels=torch.full_like(ids,-100)
    for i,r in enumerate(records):
        n=len(r['input_ids'])-1;ids[i,:n]=torch.tensor(r['input_ids'][:-1]);target=torch.tensor(r['input_ids'][1:]);mask=torch.tensor(r['response_mask'][1:]);labels[i,:n]=torch.where(mask,target,-100)
    logits=model(ids);loss=torch.nn.functional.cross_entropy(logits.reshape(-1,512),labels.reshape(-1),ignore_index=-100,reduction='sum')
    return loss,int((labels!=-100).sum())
def backward(loss):COUNTS['backwards']+=1;loss.backward()
def step(optimizer):COUNTS['optimizer_steps']+=1;optimizer.step()
