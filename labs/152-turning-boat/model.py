"""Original small joint-video flow model; no upstream model or pretrained weights."""
from pathlib import Path
import copy,math
import torch
from torch import nn
from protocol import ROOT,read_json
DEFAULT_CONFIG=read_json(ROOT/'model-spec-v1.json')
def sincos(values,dim):
    if dim%2:raise ValueError('sincos width must be even')
    freq=torch.exp(-math.log(10000)*torch.arange(dim//2,device=values.device,dtype=values.dtype)/(dim//2))
    angles=values[...,None]*freq
    return torch.cat([angles.sin(),angles.cos()],dim=-1)
def patchify(x,patch):
    b,c,f,h,w=x.shape
    if h%patch or w%patch:raise ValueError('spatial dimensions must divide patch')
    return x.reshape(b,c,f,h//patch,patch,w//patch,patch).permute(0,2,3,5,1,4,6).reshape(b,f*(h//patch)*(w//patch),c*patch*patch)
def unpatchify(tokens,frames,height,width,patch,channels=3):
    b,n,d=tokens.shape;gh,gw=height//patch,width//patch
    if n!=frames*gh*gw or d!=channels*patch*patch:raise ValueError('token layout mismatch')
    return tokens.reshape(b,frames,gh,gw,channels,patch,patch).permute(0,4,1,2,5,3,6).reshape(b,channels,frames,height,width)
def flow_input(target,noise,time):
    if target.shape!=noise.shape or target.ndim!=5 or time.shape!=(target.shape[0],):raise ValueError('flow input shape mismatch')
    if not torch.isfinite(time).all() or (time<0).any() or (time>1).any():raise ValueError('noise time outside [0,1]')
    a=time.reshape(-1,1,1,1,1);x=(1-a)*target+a*noise
    # No clean first-frame leakage through the text/concat placeholder.
    x=x.clone();x[:,:,0]=noise[:,:,0]
    return x,noise-target
def condition_inputs(noisy,source,time,arm):
    if arm not in ['text','replace','concat']:raise ValueError('unknown arm')
    base=noisy.clone();b,_,f,h,w=base.shape;extra=torch.zeros_like(base);mask=torch.zeros((b,1,f,h,w),dtype=base.dtype,device=base.device)
    token_time=time[:,None].expand(b,f).clone()
    if arm=='replace':base[:,:,0]=source;token_time[:,0]=0
    else:token_time[:,0]=1
    if arm=='concat':extra[:,:,0]=source;mask[:,:,0]=1
    return torch.cat([base,extra,mask],dim=1),token_time
class Block(nn.Module):
    def __init__(self,width,heads,ff):
        super().__init__();self.heads=heads;self.n1=nn.LayerNorm(width);self.qkv=nn.Linear(width,3*width);self.proj=nn.Linear(width,width);self.n2=nn.LayerNorm(width);self.ff=nn.Sequential(nn.Linear(width,ff),nn.GELU(approximate='tanh'),nn.Linear(ff,width))
    def forward(self,x,allowed):
        b,n,w=x.shape;d=w//self.heads;q,k,v=self.qkv(self.n1(x)).reshape(b,n,3,self.heads,d).permute(2,0,3,1,4).unbind(0)
        q=q*(q.square().mean(-1,keepdim=True)+1e-6).rsqrt();k=k*(k.square().mean(-1,keepdim=True)+1e-6).rsqrt()
        scores=(q@k.transpose(-2,-1))/math.sqrt(d);scores=scores.masked_fill(~allowed[:,None],float('-inf'))
        values=(scores.softmax(-1)@v).transpose(1,2).reshape(b,n,w);x=x+self.proj(values)
        return x+self.ff(self.n2(x))
class BoatFlow(nn.Module):
    def __init__(self,config=None):
        super().__init__();self.config=copy.deepcopy(DEFAULT_CONFIG if config is None else config);c=self.config
        h,w,f,p,dim=c['height'],c['width'],c['frames'],c['patch'],c['width_dim']
        if h%p or w%p or f<2 or dim%c['heads'] or dim%6:raise ValueError('invalid model geometry')
        self.patch=p;self.input_proj=nn.Linear(7*p*p,dim);self.text=nn.Embedding(c['vocab_size'],dim)
        self.noise_embed=nn.Sequential(nn.Linear(dim,dim),nn.SiLU(),nn.Linear(dim,dim))
        self.blocks=nn.ModuleList([Block(dim,c['heads'],c['ff_dim']) for _ in range(c['layers'])]);self.norm=nn.LayerNorm(dim);self.output=nn.Linear(dim,3*p*p)
        pos=torch.cartesian_prod(torch.arange(f),torch.arange(h//p),torch.arange(w//p)).float()
        video_pos=torch.cat([sincos(pos[:,axis],dim//3) for axis in range(3)],-1)
        text_pos=sincos(torch.arange(c['text_tokens']).float(),dim)
        self.register_buffer('video_pos',video_pos,persistent=False);self.register_buffer('text_pos',text_pos,persistent=False)
        n=c['text_tokens']+f*(h//p)*(w//p);allowed=torch.ones(n,n,dtype=torch.bool);allowed[:c['text_tokens'],c['text_tokens']:]=False
        self.register_buffer('base_allowed',allowed,persistent=False)
        for m in self.modules():
            if isinstance(m,nn.Linear):nn.init.xavier_uniform_(m.weight);nn.init.zeros_(m.bias)
        nn.init.normal_(self.text.weight,std=.02);nn.init.normal_(self.output.weight,std=.02)
    def _validate(self,x,source,tokens,time):
        c=self.config
        if x.ndim!=5 or tuple(x.shape[1:])!=(3,c['frames'],c['height'],c['width']):raise ValueError('noisy video shape mismatch')
        b=x.shape[0]
        if b<1 or not all(z.is_floating_point() for z in [x,source,time]):raise ValueError('nonempty floating-point video/source/time required')
        if tuple(source.shape)!=(b,3,c['height'],c['width']) or tuple(tokens.shape)!=(b,c['text_tokens']) or tuple(time.shape)!=(b,):raise ValueError('condition batch shape mismatch')
        if tokens.dtype!=torch.long or tokens.min()<0 or tokens.max()>=c['vocab_size'] or not (tokens[:,0]==1).all() or not (tokens==2).any(1).all():raise ValueError('invalid instruction token sequence')
        if not all(torch.isfinite(z).all() for z in [x,source,time]):raise ValueError('nonfinite model input')
        if (source < -1).any() or (source > 1).any():raise ValueError('source must be normalized to [-1,1]')
        if (time<0).any() or (time>1).any():raise ValueError('noise time outside [0,1]')
        if x.device!=source.device or x.device!=time.device or x.device!=tokens.device:raise ValueError('input device mismatch')
    def forward(self,noisy,source,tokens,noise_time,arm,return_features=False):
        self._validate(noisy,source,tokens,noise_time);c=self.config;b=noisy.shape[0];dim=c['width_dim'];text_len=c['text_tokens']
        prepared,times=condition_inputs(noisy,source,noise_time,arm)
        video=self.input_proj(patchify(prepared,self.patch));repeats=(c['height']//self.patch)*(c['width']//self.patch)
        time_features=self.noise_embed(sincos(times*1000,dim)).repeat_interleave(repeats,dim=1)
        video=video+self.video_pos.to(video)+time_features
        text=self.text(tokens)+self.text_pos.to(video);joint=torch.cat([text,video],1)
        allowed=self.base_allowed[None].expand(b,-1,-1).clone();allowed[:,:,:text_len]&=(tokens!=0)[:,None,:]
        for block in self.blocks:joint=block(joint,allowed)
        joint=self.norm(joint);velocity=unpatchify(self.output(joint[:,text_len:]),c['frames'],c['height'],c['width'],self.patch)
        if return_features:return {'velocity':velocity,'text_hidden':joint[:,:text_len],'video_hidden':joint[:,text_len:]}
        return velocity
def loss_parts(prediction,target_velocity,boat_mask):
    if prediction.shape!=target_velocity.shape or prediction.ndim!=5:raise ValueError('velocity shapes differ')
    b,_,f,h,w=prediction.shape
    if tuple(boat_mask.shape)!=(b,f,h,w) or boat_mask.dtype!=torch.bool:raise ValueError('loss mask shape/type mismatch')
    weight=1+31*boat_mask[:,None,1:].to(prediction.dtype)
    numerator=((prediction[:,:,1:]-target_velocity[:,:,1:]).square()*weight).sum();denominator=weight.sum()*3
    return numerator,denominator
