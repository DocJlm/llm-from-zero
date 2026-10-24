"""Original 2-layer conditional flow backbone; no pretrained or upstream model code."""
import math
import torch
from torch import nn
from protocol import VOCAB,SCALES,validate_tokens,ProtocolError

MODEL_VERSION='bp-model-v1'
class BeatFlow(nn.Module):
    def __init__(self,mode='timed'):
        super().__init__()
        if mode not in ('timed','pooled'):raise ValueError('mode must be timed or pooled')
        self.mode=mode
        self.video_cnn=nn.Sequential(nn.Conv2d(1,8,3,stride=2,padding=1),nn.ReLU(),nn.Conv2d(8,16,3,stride=2,padding=1),nn.ReLU(),nn.AdaptiveAvgPool2d(1))
        self.video_proj=nn.Linear(16,64);self.audio_proj=nn.Linear(4,64);self.text_embed=nn.Embedding(len(VOCAB),64)
        self.text_pos=nn.Parameter(torch.empty(7,64));nn.init.normal_(self.text_pos,std=.02)
        self.modality=nn.Embedding(4,64);self.position_proj=nn.Linear(16,64)
        self.target_proj=nn.Linear(4,64);self.flow_time=nn.Sequential(nn.Linear(32,64),nn.SiLU(),nn.Linear(64,64))
        self.layers=nn.ModuleList([nn.TransformerEncoderLayer(64,4,128,dropout=0,activation='gelu',batch_first=True,norm_first=True) for _ in range(2)])
        self.out_proj=nn.Linear(64,4);nn.init.zeros_(self.out_proj.weight);nn.init.zeros_(self.out_proj.bias)
        self.register_buffer('scales',torch.tensor(SCALES))
        self.register_buffer('position_omega',2*torch.pi*torch.tensor([.25,.5,1.,2.,3.,4.,6.,8.]))
        self.register_buffer('time_omega',torch.pi*torch.arange(1,17,dtype=torch.float32))
    def time_positions(self,length,rate,device):
        seconds=torch.arange(length,device=device,dtype=torch.float32)/rate;angles=seconds[:,None]*self.position_omega[None,:]
        return self.position_proj(torch.cat([angles.sin(),angles.cos()],dim=-1))
    def _validate(self,c):
        if set(c)!={'tokens','frames','audio','video_mask','audio_mask'}:raise ProtocolError('condition keys, targets forbidden')
        tok=c['tokens']
        if not isinstance(tok,torch.Tensor) or tok.ndim!=2 or tok.shape[0]<1:raise ProtocolError('nonempty token batch required')
        b=tok.shape[0]
        shapes={'tokens':(b,7),'frames':(b,48,1,24,24),'audio':(b,200,4),'video_mask':(b,48),'audio_mask':(b,200)}
        if any(tuple(c[k].shape)!=shape for k,shape in shapes.items()):raise ProtocolError('condition shape')
        if tok.dtype!=torch.int64 or c['video_mask'].dtype!=torch.bool or c['audio_mask'].dtype!=torch.bool:raise ProtocolError('condition dtype')
        if not torch.isfinite(c['frames']).all() or not torch.isfinite(c['audio']).all() or c['frames'].min()<0 or c['frames'].max()>1:raise ProtocolError('condition values')
        if tok.min()<0 or tok.max()>=len(VOCAB):raise ProtocolError('token ID bounds')
        for i,row in enumerate(tok.detach().cpu().tolist()):
            validate_tokens([VOCAB[x] for x in row]);is_g=row[0]==1
            if bool(c['video_mask'][i].all())!=is_g or bool(c['video_mask'][i].any())!=is_g or bool(c['audio_mask'][i].all())==is_g or bool(c['audio_mask'][i].any())==is_g:raise ProtocolError('family modality mask')
        return b
    def encode_conditions(self,c):
        b=self._validate(c);device=c['tokens'].device;vm=c['video_mask'];am=c['audio_mask'];tm=c['tokens']!=0
        frames=c['frames']*vm[:,:,None,None,None]
        vf=self.video_cnn(frames.reshape(b*48,1,24,24)).reshape(b,48,16)
        av=(c['audio']/self.scales)*am[:,:,None]
        if self.mode=='pooled':
            vf=((vf*vm[:,:,None]).sum(1,keepdim=True)/vm.sum(1,keepdim=True).clamp_min(1)[:,:,None]).expand(-1,48,-1)
            av=(av.sum(1,keepdim=True)/am.sum(1,keepdim=True).clamp_min(1)[:,:,None]).expand(-1,200,-1)
        txt=self.text_embed(c['tokens'])+self.text_pos[None]+self.modality.weight[0]
        video=self.video_proj(vf)+self.time_positions(48,12,device)[None]+self.modality.weight[1]
        audio=self.audio_proj(av)+self.time_positions(200,50,device)[None]+self.modality.weight[2]
        valid=torch.cat([tm,vm,am],dim=1);prefix=torch.cat([txt,video,audio],dim=1)*valid[:,:,None]
        return {'prefix':prefix,'valid':valid}
    def velocity(self,x,time,encoded):
        if x.ndim!=3 or tuple(x.shape[1:])!=(200,4) or time.shape!=(x.shape[0],):raise ProtocolError('target/time shape')
        if not torch.isfinite(x).all() or not torch.isfinite(time).all() or (time<0).any() or (time>1).any():raise ProtocolError('target/time values')
        b=x.shape[0];prefix=encoded['prefix'];valid=encoded['valid']
        if tuple(prefix.shape)!=(b,255,64) or tuple(valid.shape)!=(b,255) or valid.dtype!=torch.bool or not torch.isfinite(prefix).all():raise ProtocolError('encoded shape/values')
        phase=time[:,None]*self.time_omega[None,:];te=self.flow_time(torch.cat([phase.sin(),phase.cos()],dim=-1))
        target=self.target_proj(x)+self.time_positions(200,50,x.device)[None]+self.modality.weight[3]+te[:,None,:]
        z=torch.cat([prefix,target],dim=1);mask=~torch.cat([valid,torch.ones(b,200,device=x.device,dtype=torch.bool)],dim=1)
        for layer in self.layers:z=layer(z,src_key_padding_mask=mask)
        return self.out_proj(z[:,255:])
    def forward(self,x,time,conditions):return self.velocity(x,time,self.encode_conditions(conditions))
    def specification(self):
        return {'version':MODEL_VERSION,'mode':self.mode,'width':64,'layers':2,'heads':4,'ff_width':128,'sequence_positions':455,'target_shape':[200,4],'vocabulary':VOCAB,'parameters':sum(p.numel() for p in self.parameters())}

def stack_conditions(rows,device='cpu'):
    return {k:torch.from_numpy(__import__('numpy').stack([row[k] for row in rows])).to(device) for k in rows[0]}
