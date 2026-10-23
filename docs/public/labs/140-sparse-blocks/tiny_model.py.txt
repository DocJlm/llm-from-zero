"""Original small decoder for sparse-selector gradient diagnostics, not MiniMax weights."""
import torch
from torch import nn
from torch.nn import functional as F
from worlds import validate_request

COUNTS={'model_forwards':0,'backward_calls':0,'optimizer_steps':0}
CONFIG={'vocab':128,'width':64,'heads':4,'kv_heads':2,'head_dim':16,'layers':2,'ffn':128,'block_size':16,'topk':4,'dropout':0.1}

def selection_mask(index_logits,valid_keys,block_size,topk,mode,warmup):
    b,g,t,_=index_logits.shape;device=index_logits.device
    causal=torch.arange(t,device=device)[None,:]<=torch.arange(t,device=device)[:,None]
    allowed=causal[None,None]&valid_keys[:,None,None,:]
    if mode=='dense' or warmup:return allowed.expand(b,g,t,t)
    blocks=(t+block_size-1)//block_size;cur=(torch.arange(t,device=device)//block_size).view(1,1,t,1)
    if mode=='local':
        ids=torch.arange(blocks,device=device).view(1,1,1,blocks)
        chosen=((ids==0)|(ids>=cur-(topk-2)))&(ids<=cur) if topk>1 else ids==cur
        chosen=chosen.expand(b,g,t,blocks)
    elif mode=='sparse':
        masked=index_logits.detach().masked_fill(~allowed,-torch.inf)
        if blocks*block_size!=t:masked=F.pad(masked,(0,blocks*block_size-t),value=-torch.inf)
        scores=masked.reshape(b,g,t,blocks,block_size).amax(-1)
        scores.scatter_(-1,cur.expand(b,g,t,1),torch.inf)
        ids=torch.argsort(scores,dim=-1,descending=True,stable=True)[...,:min(topk,blocks)]
        chosen=torch.zeros_like(scores,dtype=torch.bool).scatter_(-1,ids,True)
    else:raise ValueError('unknown attention mode')
    keyblock=(torch.arange(t,device=device)//block_size).view(1,1,1,t).expand(b,g,t,t)
    return chosen.gather(-1,keyblock)&allowed

class Attention(nn.Module):
    def __init__(self):
        super().__init__();c=CONFIG;w=c['width'];d=c['head_dim'];h=c['heads'];g=c['kv_heads']
        self.q=nn.Linear(w,h*d,bias=False);self.k=nn.Linear(w,g*d,bias=False);self.v=nn.Linear(w,g*d,bias=False);self.out=nn.Linear(h*d,w,bias=False)
        self.index_q=nn.Linear(w,g*d,bias=False);self.index_k=nn.Linear(w,d,bias=False)
    def forward(self,x,valid,mode,warmup,detach_index,topk):
        b,t,_=x.shape;h=CONFIG['heads'];g=CONFIG['kv_heads'];d=CONFIG['head_dim'];per=h//g
        q=self.q(x).view(b,t,h,d).transpose(1,2);k=self.k(x).view(b,t,g,d).transpose(1,2);v=self.v(x).view(b,t,g,d).transpose(1,2)
        ix=x.detach() if detach_index else x
        iq=self.index_q(ix).view(b,t,g,d).transpose(1,2);ik=self.index_k(ix).view(b,t,1,d).transpose(1,2)
        index_logits=iq@ik.transpose(-1,-2)/(d**.5)
        mask=selection_mask(index_logits,valid,CONFIG['block_size'],topk,mode,warmup)
        main_logits=q@k.repeat_interleave(per,dim=1).transpose(-1,-2)/(d**.5)
        main_mask=mask.repeat_interleave(per,dim=1)
        probs=torch.softmax(main_logits.masked_fill(~main_mask,-1e30),dim=-1)
        output=(probs@v.repeat_interleave(per,dim=1)).transpose(1,2).reshape(b,t,h*d)
        # Normalize separately within each head's selected support, then average probabilities.
        teacher=probs.detach().reshape(b,g,per,t,t).mean(2)
        log_student=torch.log_softmax(index_logits.masked_fill(~mask,-1e30),dim=-1)
        kl_terms=teacher*(teacher.clamp_min(torch.finfo(teacher.dtype).tiny).log()-log_student)
        kl=(kl_terms.sum(-1)*valid[:,None,:]).sum()
        return self.out(output),kl,mask

class Block(nn.Module):
    def __init__(self):
        super().__init__();w=CONFIG['width'];self.norm1=nn.LayerNorm(w);self.attn=Attention();self.norm2=nn.LayerNorm(w)
        self.ffn=nn.Sequential(nn.Linear(w,CONFIG['ffn']),nn.GELU(),nn.Linear(CONFIG['ffn'],w));self.drop=nn.Dropout(CONFIG['dropout'])
    def forward(self,x,valid,mode,warmup,detach_index,topk):
        y,kl,mask=self.attn(self.norm1(x),valid,mode,warmup,detach_index,topk)
        x=x+self.drop(y);x=x+self.drop(self.ffn(self.norm2(x)))
        return x,kl,mask

class Decoder(nn.Module):
    def __init__(self):
        super().__init__();w=CONFIG['width'];self.emb=nn.Embedding(CONFIG['vocab'],w);self.pos=nn.Embedding(256,w)
        self.blocks=nn.ModuleList([Block() for _ in range(CONFIG['layers'])]);self.norm=nn.LayerNorm(w);self.head=nn.Linear(w,CONFIG['vocab'],bias=False)
    def forward(self,ids,lengths=None,mode='sparse',warmup=False,detach_index=True,topk=None):
        COUNTS['model_forwards']+=1
        if ids.ndim!=2 or ids.shape[1]>256:raise ValueError('input geometry')
        if topk is None:topk=CONFIG['topk']
        if type(topk) is not int or topk<1:raise ValueError('topk')
        b,t=ids.shape;lengths=torch.full((b,),t,dtype=torch.long,device=ids.device) if lengths is None else lengths
        valid=torch.arange(t,device=ids.device)[None,:]<lengths[:,None]
        if not bool((lengths>0).all() and (lengths<=t).all()):raise ValueError('lengths')
        x=self.emb(ids)+self.pos(torch.arange(t,device=ids.device))[None,:,:];kl=x.new_zeros(());masks=[]
        for block in self.blocks:
            x,local,mask=block(x,valid,mode,warmup,detach_index,topk);kl=kl+local;masks.append(mask)
        return self.head(self.norm(x)),kl,int(valid.sum())*CONFIG['kv_heads'],masks

def loss_batch(model,records,**kw):
    padding=kw.pop('padding',0)
    for r in records:validate_request(r)
    sequences=[r['prompt_ids']+r['target_ids'] for r in records]
    n=max(len(s)-1 for s in sequences)+padding
    ids=torch.zeros(len(sequences),n,dtype=torch.long);labels=torch.full_like(ids,-100);lengths=[]
    for i,(s,r) in enumerate(zip(sequences,records)):
        l=len(s)-1;lengths.append(l);ids[i,:l]=torch.tensor(s[:-1]);start=len(r['prompt_ids'])-1
        labels[i,start:l]=torch.tensor(r['target_ids'])
    logits,kl,kl_den,masks=model(ids,torch.tensor(lengths),**kw)
    lm=F.cross_entropy(logits.reshape(-1,CONFIG['vocab']),labels.reshape(-1),ignore_index=-100,reduction='sum')
    return lm,int((labels!=-100).sum()),kl,kl_den,masks
def backward(loss):COUNTS['backward_calls']+=1;loss.backward()
def update(opt):COUNTS['optimizer_steps']+=1;opt.step()
