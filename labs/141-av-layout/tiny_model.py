"""Original tiny joint-flow model on RGB grids and stereo event features, not H3."""
import copy,hashlib,math
import torch
from torch import nn
from common import encoded,integer,require,sha_string
from worlds import MODES

CONFIG={'hidden':64,'heads':4,'layers':2,'ffn':128,'dropout':.1,'vocab':32}
COUNTERS={'forward':0,'backward':0,'optimizer_updates':0}

def prepare(world,request,seed):
    """Same world/seed gives the same target noise across condition modes."""
    values=[];tags=[];positions=[];tokens=[];video=[];audio=[]
    def add(value,tag,position,token=0,target=False):
        values.append(list(value)+[0.]*(3-len(value)));tags.append(tag);positions.append(position);tokens.append(token);video.append(target and tag==0);audio.append(target and tag==2)
    for i,token in enumerate(request['tokens']):add([0.,0.,0.],1,[i/32,0.,0.],token)
    assets={x['id']:x for x in world['assets']};clock=4
    def media(item,origin,target=False):
        shape=item['shape'];v=item['values']
        if item['kind']=='audio':
            for ch in range(2):
                for t in range(8):add([v[ch*8+t]],2,[(origin+t)/32,0.,float(ch)],target=target)
            return 8
        frames=shape[0]
        for t in range(frames):
            for y in range(4):
                for x in range(4):add(v[(t*16+y*4+x)*3:(t*16+y*4+x)*3+3],0,[(origin+t)/32,y/4,x/4],target=target)
        return frames
    for ref in request['references']:clock+=media(assets[ref['asset_id']],clock)
    media({'kind':'audio','shape':[2,8,1],'values':world['target']['audio']},clock,True)
    media({'kind':'video','shape':[8,4,4,3],'values':world['target']['video']},clock,True)
    clean=torch.tensor(values,dtype=torch.float64);vm=torch.tensor(video);am=torch.tensor(audio)
    rng=torch.Generator().manual_seed(seed);tv,ta=torch.rand(2,generator=rng,dtype=torch.float64)
    epsv=torch.randn((128,3),generator=rng,dtype=torch.float64);epsa=torch.randn((16,1),generator=rng,dtype=torch.float64)
    x=clean.clone();velocity=torch.zeros_like(x);t=torch.ones(len(x),dtype=torch.float64)
    x[vm]=tv*clean[vm]+(1-tv)*epsv;velocity[vm]=clean[vm]-epsv;t[vm]=tv
    x[am,:1]=ta*clean[am,:1]+(1-ta)*epsa;velocity[am,:1]=clean[am,:1]-epsa;t[am]=ta;t[torch.tensor(tags)==1]=tv
    return {'x':x,'clean':clean,'velocity':velocity,'tags':torch.tensor(tags),'positions':torch.tensor(positions,dtype=torch.float64),'tokens':torch.tensor(tokens),'t':t,'video':vm,'audio':am,'valid':torch.ones(len(x),dtype=torch.bool),'mode':MODES.index(request['mode']),'id':request['id']}

def collate(examples,pad_extra=0):
    length=max(len(x['x']) for x in examples)+pad_extra;batch={}
    for key in ['x','clean','velocity','tags','positions','tokens','t','video','audio','valid']:
        sample=examples[0][key];out=torch.zeros((len(examples),length,*sample.shape[1:]),dtype=sample.dtype)
        for i,e in enumerate(examples):out[i,:len(e[key])]=e[key]
        batch[key]=out
    batch['mode']=torch.tensor([x['mode'] for x in examples]);return batch

class Block(nn.Module):
    def __init__(self):
        super().__init__();d=CONFIG['hidden'];self.norm1=nn.LayerNorm(d);self.norm2=nn.LayerNorm(d);self.attn=nn.MultiheadAttention(d,CONFIG['heads'],dropout=CONFIG['dropout'],batch_first=True);self.ff=nn.Sequential(nn.Linear(d,CONFIG['ffn']),nn.GELU(),nn.Linear(CONFIG['ffn'],d));self.drop=nn.Dropout(CONFIG['dropout'])
    def forward(self,x,valid):
        y=self.norm1(x);x=x+self.drop(self.attn(y,y,y,key_padding_mask=~valid,need_weights=False)[0]);return x+self.drop(self.ff(self.norm2(x)))

class TinyAV(nn.Module):
    def __init__(self):
        super().__init__();d=CONFIG['hidden'];self.video_in=nn.Linear(3,d);self.audio_in=nn.Linear(1,d);self.text=nn.Embedding(CONFIG['vocab'],d);self.modality=nn.Embedding(3,d);self.mode=nn.Embedding(4,d);self.position=nn.Linear(3,d);self.time=nn.Sequential(nn.Linear(2,d),nn.SiLU(),nn.Linear(d,d));self.blocks=nn.ModuleList([Block() for _ in range(CONFIG['layers'])]);self.norm=nn.LayerNorm(d);self.video_out=nn.Linear(d,3);self.audio_out=nn.Linear(d,1)
    def forward(self,batch):
        COUNTERS['forward']+=1;x=batch['x'];tags=batch['tags'];t=batch['t'];hidden=torch.where((tags==0)[...,None],self.video_in(x),torch.where((tags==2)[...,None],self.audio_in(x[...,:1]),self.text(batch['tokens'])))
        hidden=hidden+self.modality(tags)+self.mode(batch['mode'])[:,None]+self.position(batch['positions'])+self.time(torch.stack([t,t*t],dim=-1))
        for block in self.blocks:hidden=block(hidden,batch['valid'])
        hidden=self.norm(hidden);v=self.video_out(hidden);a=self.audio_out(hidden);return torch.where((tags==2)[...,None],torch.cat([a,torch.zeros_like(a).expand(*a.shape[:-1],2)],dim=-1),v)

def denominators(batch):return (int(batch['video'].sum())*3,int(batch['audio'].sum()))
def loss(pred,batch,totals=None):
    dv,da=denominators(batch) if totals is None else totals;require(dv>0 and da>0,'Both target denominators must be positive')
    err=(pred-batch['velocity'])**2
    return err[batch['video']].sum()/dv+err[...,0][batch['audio']].sum()/da
def backward(value):value.backward();COUNTERS['backward']+=1
def update(optimizer,model):
    torch.nn.utils.clip_grad_norm_(model.parameters(),1.);optimizer.step();COUNTERS['optimizer_updates']+=1
def optimizer(model):return torch.optim.AdamW(model.parameters(),lr=3e-4,betas=(.9,.95),weight_decay=.01)
def state_sha(model):
    h=hashlib.sha256()
    for name,value in model.state_dict().items():h.update(encoded([name,str(value.dtype),list(value.shape)]));h.update(value.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()

def checkpoint(model,opt,step,data_id,context):
    rng=torch.get_rng_state().clone()
    return {'schema':1,'config':copy.deepcopy(CONFIG),'data_id':data_id,'step':step,'context':copy.deepcopy(context),'weights':copy.deepcopy(model.state_dict()),'optimizer':copy.deepcopy(opt.state_dict()),'rng':rng,'rng_sha256':hashlib.sha256(rng.numpy().tobytes()).hexdigest(),'training':model.training,'lr_schedule':{'kind':'constant','lr':3e-4}}

def validate_checkpoint(obj,model,data_id,context):
    require(type(obj) is dict and set(obj)=={'schema','config','data_id','step','context','weights','optimizer','rng','rng_sha256','training','lr_schedule'},'Checkpoint fields mismatch')
    require(type(obj['schema']) is int and obj['schema']==1 and integer(obj['step'],1),'Invalid schema/step')
    require(encoded(obj['config'])==encoded(CONFIG) and sha_string(obj['data_id']) and obj['data_id']==data_id and encoded(obj['context'])==encoded(context),'Checkpoint config/data/context mismatch')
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
