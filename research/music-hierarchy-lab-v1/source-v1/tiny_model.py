"""Original causal global/local AR and noncausal feature Flow; no Music3 weights."""
import copy,hashlib,math
import torch
from torch import nn
from common import encoded,integer,require,sha_string

SIZES=(16,8,8,8,8,8,8,8)
BASE={'hidden':64,'heads':4,'ffn':128,'dropout':.1,'global_layers':2,'local_layers':1,'flow_layers':2,'vocab':40,'max_positions':512}
CALLS={'AR_forward':0,'global_forward':0,'local_forward':0,'Flow_forward':0,'backward':0,'optimizer_updates':0}
def collate(examples,pad=0,dtype=torch.float64):
    n=max(len(e['codes']) for e in examples)+pad;b=len(examples)
    codes=torch.zeros(b,n,8,dtype=torch.long);features=torch.zeros(b,n,8,dtype=dtype);valid=torch.zeros(b,n,dtype=torch.bool)
    for i,e in enumerate(examples):
        t=len(e['codes']);codes[i,:t]=torch.tensor(e['codes'],dtype=torch.long);features[i,:t]=torch.tensor(e['features'],dtype=dtype);valid[i,:t]=True
    return {'tokens':torch.tensor([e['tokens'] for e in examples]),'codes':codes,'features':features,'valid':valid}
class Block(nn.Module):
    def __init__(self):
        super().__init__();d=64;self.n1=nn.LayerNorm(d);self.n2=nn.LayerNorm(d);self.attn=nn.MultiheadAttention(d,4,dropout=.1,batch_first=True);self.ff=nn.Sequential(nn.Linear(d,128),nn.GELU(),nn.Linear(128,d));self.drop=nn.Dropout(.1)
    def forward(self,x,valid=None,causal=False):
        y=self.n1(x);mask=torch.triu(torch.ones(x.shape[1],x.shape[1],dtype=torch.bool,device=x.device),1) if causal else None
        x=x+self.drop(self.attn(y,y,y,attn_mask=mask,key_padding_mask=None if valid is None else ~valid,need_weights=False)[0]);return x+self.drop(self.ff(self.n2(x)))
class HierarchicalAR(nn.Module):
    def __init__(self):
        super().__init__();self.config={**BASE,'kind':'AR'};self.text=nn.Embedding(40,64);self.code_embeddings=nn.ModuleList([nn.Embedding(n,64) for n in SIZES]);self.start=nn.Parameter(torch.zeros(64));self.position=nn.Embedding(512,64);self.depth_position=nn.Embedding(8,64);self.global_blocks=nn.ModuleList([Block() for _ in range(2)]);self.local_blocks=nn.ModuleList([Block()]);self.gnorm=nn.LayerNorm(64);self.lnorm=nn.LayerNorm(64);self.heads=nn.ModuleList([nn.Linear(64,n) for n in SIZES])
    def embeddings(self,codes):return torch.stack([emb(codes[...,j]) for j,emb in enumerate(self.code_embeddings)],dim=-2)
    def global_states(self,batch):
        CALLS['global_forward']+=1;codes=batch['codes'];b,t,_=codes.shape;require(t+5<=512,'Global sequence exceeds512positions')
        feedback=self.embeddings(codes).sum(dim=-2)/math.sqrt(8);shifted=torch.cat([self.start.expand(b,1,64),feedback[:,:-1]],dim=1)
        x=torch.cat([self.text(batch['tokens']),shifted],dim=1);x=x+self.position(torch.arange(t+5,device=x.device))[None]
        valid=torch.cat([torch.ones(b,5,dtype=torch.bool,device=x.device),batch['valid']],dim=1)
        for block in self.global_blocks:x=block(x,valid,True)
        return self.gnorm(x[:,5:])
    def local_states(self,sequence):
        CALLS['local_forward']+=1;x=sequence+self.depth_position(torch.arange(sequence.shape[1],device=sequence.device))[None]
        for block in self.local_blocks:x=block(x,causal=True)
        return self.lnorm(x)
    def forward(self,batch):
        CALLS['AR_forward']+=1;h=self.global_states(batch);b,t,_=h.shape;emb=self.embeddings(batch['codes'])
        sequence=torch.cat([h[:,:,None],emb[:,:,:7]],dim=2).reshape(b*t,8,64);local=self.local_states(sequence).reshape(b,t,8,64)
        logits=[self.heads[0](h)]+[self.heads[j](local[:,:,j]) for j in range(1,8)]
        return logits,torch.cat([h[:,:,None],local[:,:,1:]],dim=2)
    @torch.no_grad()
    def sample(self,tokens,frames,generator):
        require(integer(frames,1,400),'Sample frames must be1..400');codes=[];states=[];device=self.start.device
        for t in range(frames):
            current=torch.tensor([codes+[[0]*8]],dtype=torch.long,device=device);batch={'tokens':torch.tensor([tokens],device=device),'codes':current,'valid':torch.ones(1,t+1,dtype=torch.bool,device=device)};h=self.global_states(batch)[:,-1]
            def draw(logits):return int(torch.multinomial(torch.softmax(logits.float(),-1).cpu(),1,generator=generator).item())
            frame=[draw(self.heads[0](h))];hidden=[h[0]];seq=[h,self.code_embeddings[0](torch.tensor([frame[0]],device=device))]
            for j in range(1,8):
                last=self.local_states(torch.stack(seq,dim=1))[:,-1];hidden.append(last[0]);frame.append(draw(self.heads[j](last)))
                if j<7:seq.append(self.code_embeddings[j](torch.tensor([frame[j]],device=device)))
            codes.append(frame);states.append(torch.stack(hidden))
        return codes,torch.stack(states)[None]
class FeatureFlow(nn.Module):
    def __init__(self,mode='hidden'):
        super().__init__();require(mode in ['hidden','mean','codes'],'Unknown fusion mode');self.config={**BASE,'kind':'Flow','mode':mode}
        if mode=='mean':self.register_parameter('layer_logits',None)
        else:self.layer_logits=nn.Parameter(torch.zeros(8))
        self.scale=nn.Parameter(torch.ones(1));self.condition=nn.Linear(64,32);self.input=nn.Linear(40,64);self.time=nn.Sequential(nn.Linear(2,64),nn.SiLU(),nn.Linear(64,64));self.position=nn.Linear(1,64);self.blocks=nn.ModuleList([Block() for _ in range(2)]);self.norm=nn.LayerNorm(64);self.output=nn.Linear(64,8)
    def forward(self,noisy,t,states,valid):
        CALLS['Flow_forward']+=1;weights=torch.full((8,),1/8,dtype=states.dtype,device=states.device) if self.layer_logits is None else torch.softmax(self.layer_logits,0);mixed=(states*weights[None,None,:,None]).sum(-2)*self.scale
        condition=self.condition(mixed);x=self.input(torch.cat([noisy,condition],dim=-1))+self.time(torch.stack([t,t*t],dim=-1))[:,None]+self.position((torch.arange(noisy.shape[1],device=noisy.device,dtype=noisy.dtype)/400)[None,:,None])
        for block in self.blocks:x=block(x,valid)
        return self.output(self.norm(x))
def ar_loss(logits,batch,denominators=None):
    frames=int(batch['valid'].sum());d0,d1=denominators or (frames,frames*7);require(d0>0 and d1>0,'Positive denominators required')
    terms=[torch.nn.functional.cross_entropy(z.transpose(1,2),batch['codes'][...,j],reduction='none')[batch['valid']].sum() for j,z in enumerate(logits)]
    return terms[0]/d0+sum(terms[1:])/d1
def flow_example(batch,seed):
    rng=torch.Generator().manual_seed(seed);clean=batch['features'];t=torch.rand(clean.shape[0],generator=rng,dtype=clean.dtype);noise=torch.randn(clean.shape,generator=rng,dtype=clean.dtype);return (1-t[:,None,None])*noise+t[:,None,None]*clean,t,clean-noise
def flow_loss(pred,target,valid,total=None):return ((pred-target)**2)[valid].sum()/(total or (int(valid.sum())*8))
def backward(value):value.backward();CALLS['backward']+=1
def update(opt,model):torch.nn.utils.clip_grad_norm_(model.parameters(),1.);opt.step();CALLS['optimizer_updates']+=1
def optimizer(model):return torch.optim.AdamW(model.parameters(),lr=3e-4,betas=(.9,.95),weight_decay=.01)

def state_sha(model):
    h=hashlib.sha256()
    for name,value in model.state_dict().items():h.update(encoded([name,str(value.dtype),list(value.shape)]));h.update(value.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()

def checkpoint(model,opt,step,data_id,context):
    rng=torch.get_rng_state().clone()
    return {'schema':1,'config':copy.deepcopy(model.config),'data_id':data_id,'step':step,'context':copy.deepcopy(context),'weights':copy.deepcopy(model.state_dict()),'optimizer':copy.deepcopy(opt.state_dict()),'rng':rng,'rng_sha256':hashlib.sha256(rng.numpy().tobytes()).hexdigest(),'training':model.training,'lr_schedule':{'kind':'constant','lr':3e-4}}

def validate_checkpoint(obj,model,data_id,context):
    require(type(obj) is dict and set(obj)=={'schema','config','data_id','step','context','weights','optimizer','rng','rng_sha256','training','lr_schedule'},'Checkpoint fields mismatch')
    require(type(obj['schema']) is int and obj['schema']==1 and integer(obj['step'],1),'Invalid schema/step')
    require(encoded(obj['config'])==encoded(model.config) and sha_string(obj['data_id']) and obj['data_id']==data_id and encoded(obj['context'])==encoded(context),'Checkpoint config/data/context mismatch')
    require(type(obj['training']) is bool and obj['lr_schedule']=={'kind':'constant','lr':3e-4},'Invalid training/schedule state')
    expected=model.state_dict();require(set(obj['weights'])==set(expected),'Weight keys mismatch')
    for k,v in obj['weights'].items():require(isinstance(v,torch.Tensor) and v.shape==expected[k].shape and v.dtype==expected[k].dtype and torch.isfinite(v).all().item(),'Weight tensor mismatch')
    require(isinstance(obj['rng'],torch.Tensor) and obj['rng'].dtype==torch.uint8 and obj['rng'].shape==torch.get_rng_state().shape,'Invalid CPU RNG state')
    require(sha_string(obj['rng_sha256']) and hashlib.sha256(obj['rng'].numpy().tobytes()).hexdigest()==obj['rng_sha256'],'RNG identity mismatch')
    try:torch.Generator().set_state(obj['rng'])
    except RuntimeError as exc:raise ValueError('Invalid CPU generator bytes') from exc
    state=obj['optimizer'];require(type(state) is dict and set(state)=={'state','param_groups'} and len(state['param_groups'])==1,'Optimizer state missing')
    group=state['param_groups'][0];parameters=list(model.parameters());require(all(type(i) is int for i in group['params']) and group['params']==list(range(len(parameters))) and group['lr']==3e-4 and tuple(group['betas'])==(.9,.95) and group['weight_decay']==.01 and not group['amsgrad'],'Optimizer configuration mismatch')
    require(all(type(i) is int for i in state['state']) and set(state['state'])==set(range(len(parameters))),'Optimizer parameter identities mismatch')
    for i,values in state['state'].items():
        require(set(values)=={'step','exp_avg','exp_avg_sq'},'Optimizer slots mismatch')
        for k in ['exp_avg','exp_avg_sq']:require(values[k].shape==parameters[i].shape and values[k].dtype==parameters[i].dtype and torch.isfinite(values[k]).all().item(),'Optimizer tensor mismatch')
        require(values['step'].numel()==1 and torch.isfinite(values['step']).all().item() and values['step'].item()==obj['step'],'Optimizer step mismatch')

def restore(obj,model,opt,data_id,context):
    validate_checkpoint(obj,model,data_id,context);model.load_state_dict(obj['weights']);opt.load_state_dict(copy.deepcopy(obj['optimizer']));torch.set_rng_state(obj['rng']);model.train(obj['training']);return obj['step']
