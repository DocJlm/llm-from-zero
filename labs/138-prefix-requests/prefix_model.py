"""Original Lab137 decoder adapted to explicit positions and ancestor masks.

No MiniMax implementation, weights, FP8, MTP, generation or GPU kernels.
"""
import math
import torch
from torch import nn
from task_data import VOCAB
from request_data import validate_requests

class RMSNorm(nn.Module):
    def __init__(self,width):
        super().__init__();self.weight=nn.Parameter(torch.ones(width))
    def forward(self,x):return x*torch.rsqrt(x.square().mean(-1,keepdim=True)+1e-5)*self.weight

class Block(nn.Module):
    def __init__(self,width=128,heads=4,ffn=512):
        super().__init__();self.heads=heads;self.dim=width//heads
        self.norm1=RMSNorm(width);self.norm2=RMSNorm(width)
        self.q=nn.Linear(width,width,bias=False);self.k=nn.Linear(width,width,bias=False)
        self.v=nn.Linear(width,width,bias=False);self.o=nn.Linear(width,width,bias=False)
        self.up=nn.Linear(width,ffn,bias=False);self.down=nn.Linear(ffn,width,bias=False)
        self.register_buffer('inv_freq',1/(10000**(torch.arange(0,self.dim,2).float()/self.dim)),persistent=False)
    def rope(self,x,positions):
        angle=positions.to(x.dtype)[...,None]*self.inv_freq.to(x.dtype)[None,None,:]
        cos=angle.cos()[:,None];sin=angle.sin()[:,None];a,b=x[...,0::2],x[...,1::2]
        return torch.stack((a*cos-b*sin,a*sin+b*cos),dim=-1).flatten(-2)
    def forward(self,x,positions,allowed):
        batch,n,width=x.shape;y=self.norm1(x)
        q,k,v=[layer(y).reshape(batch,n,self.heads,self.dim).transpose(1,2) for layer in [self.q,self.k,self.v]]
        q,k=self.rope(q,positions),self.rope(k,positions)
        scores=(q@k.transpose(-1,-2))/math.sqrt(self.dim)
        weights=scores.masked_fill(~allowed[:,None],float('-inf')).softmax(-1)
        x=x+self.o((weights@v).transpose(1,2).reshape(batch,n,width))
        return x+self.down(torch.relu(self.up(self.norm2(x))))

class PrefixDecoder(nn.Module):
    def __init__(self):
        super().__init__();self.embed=nn.Embedding(len(VOCAB),128)
        self.blocks=nn.ModuleList([Block(),Block()]);self.norm=RMSNorm(128)
        self.head=nn.Linear(128,len(VOCAB),bias=False)
    def forward(self,ids,positions,allowed):
        if ids.ndim!=2 or ids.dtype!=torch.long or positions.shape!=ids.shape or positions.dtype!=torch.long:
            raise ValueError('invalid IDs or positions')
        b,n=ids.shape
        if allowed.shape!=(b,n,n) or allowed.dtype!=torch.bool or not allowed.any(-1).all():
            raise ValueError('invalid/empty attention row')
        if torch.any(ids<0) or torch.any(ids>=len(VOCAB)) or torch.any(positions<0) or torch.any(positions>=64):
            raise ValueError('token/position outside contract')
        x=self.embed(ids)
        for block in self.blocks:x=block(x,positions,allowed)
        return self.head(self.norm(x))

def forest(records):
    """Share only states with the same full prefix/positions/attention/version.

    Response masks and sample weights are loss metadata, not attention identity.
    They are never deduplicated. All construction is deterministic/topological.
    """
    nodes=[];cache={};maps=[]
    for r in records:
        mapping=[]
        root=tuple(r[k] for k in ['world_id','context_epoch','model_version','template_sha256','tokenizer_revision','conversion_version'])
        for i,(token,pos) in enumerate(zip(r['input_ids'][:-1],r['position_ids'][:-1])):
            ancestors=tuple(mapping[j] for j in r['ancestor_indices'][i] if j!=i)
            parent=mapping[-1] if mapping else -1
            key=(root,parent,token,pos,ancestors)
            if key not in cache:
                node=len(nodes);cache[key]=node
                nodes.append({'token':token,'position':pos,'allowed':[*ancestors,node]})
            mapping.append(cache[key])
        maps.append(mapping)
    return nodes,maps

def prepare(records,method,extra_padding=0):
    validate_requests(records)
    if type(extra_padding) is not int or extra_padding<0:raise ValueError('invalid padding')
    maps=[];rows=[]
    if method=='padded':
        for r in records:
            n=len(r['input_ids'])-1
            maps.append((len(rows),list(range(n))))
            rows.append([{'token':r['input_ids'][i],'position':r['position_ids'][i],'allowed':r['ancestor_indices'][i]} for i in range(n)])
    elif method in ['merged','wrong-flat']:
        groups={}
        for i,r in enumerate(records):groups.setdefault(r['world_id'],[]).append((i,r))
        maps=[None]*len(records)
        for group in groups.values():
            nodes,mapping=forest([r for _,r in group]);b=len(rows);rows.append(nodes)
            for (i,_),m in zip(group,mapping):maps[i]=(b,m)
    else:raise ValueError('unknown packing method')
    n=max(map(len,rows))+extra_padding
    ids=torch.zeros(len(rows),n,dtype=torch.long);positions=torch.zeros_like(ids)
    allowed=torch.eye(n,dtype=torch.bool)[None].repeat(len(rows),1,1)
    for b,row in enumerate(rows):
        for i,node in enumerate(row):
            ids[b,i]=node['token'];positions[b,i]=node['position'];allowed[b,i]=False
            allowed[b,i,node['allowed']]=True
        if method=='wrong-flat':allowed[b,:len(row),:len(row)]=torch.ones(len(row),len(row),dtype=torch.bool).tril()
    return {'ids':ids,'positions':positions,'allowed':allowed,'maps':maps,
            'unshared_positions':sum(len(r['input_ids'])-1 for r in records),
            'computed_positions':sum(map(len,rows)),'padded_slots':ids.numel()}

def run_path(model,records,method,extra_padding=0):
    if method=='independent':
        # Each request is evaluated separately; the grouping contract is validated once.
        validate_requests(records);outputs=[]
        for r in records:
            n=len(r['input_ids'])-1+extra_padding
            ids=torch.zeros(1,n,dtype=torch.long);positions=torch.zeros_like(ids)
            allowed=torch.eye(n,dtype=torch.bool)[None]
            length=len(r['input_ids'])-1
            ids[0,:length]=torch.tensor(r['input_ids'][:-1]);positions[0,:length]=torch.tensor(r['position_ids'][:-1])
            for i,anc in enumerate(r['ancestor_indices'][:-1]):allowed[0,i]=False;allowed[0,i,anc]=True
            outputs.append(model(ids,positions,allowed)[0,:length])
        return outputs
    packed=prepare(records,method,extra_padding)
    output=model(packed['ids'],packed['positions'],packed['allowed'])
    return [output[b,mapping] for b,mapping in packed['maps']]

def objective(outputs,records,wrong_dedup=False):
    """Each request mean /4, each world mean; every original loss occurrence retained."""
    world_count=len({r['world_id'] for r in records});terms=[];seen=set()
    for logits,r in zip(outputs,records):
        targets=torch.tensor(r['input_ids'][1:],dtype=torch.long)
        mask=r['response_mask'][1:];den=sum(mask)
        ce=torch.nn.functional.cross_entropy(logits,targets,reduction='none')
        for i,valid in enumerate(mask):
            if not valid:continue
            key=(r['world_id'],r['context_epoch'],r['model_version'],tuple(r['input_ids'][:i+1]),tuple(r['position_ids'][:i+1]),tuple(tuple(a) for a in r['ancestor_indices'][:i+1]),r['input_ids'][i+1])
            if wrong_dedup and key in seen:continue
            seen.add(key);terms.append(ce[i]*(r['sample_weight']/world_count/den))
    return torch.stack(terms).sum()
