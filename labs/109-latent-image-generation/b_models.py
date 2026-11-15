"""Native networks for Lab109's frozen first-stage and conditional denoising layouts."""
from collections import OrderedDict
import hashlib
import math

import torch
from torch import nn
from torch.nn import functional as F


def seeded(*parts):
    text="|".join(("Lab109/v1",*map(str,parts)))
    return torch.Generator().manual_seed(int.from_bytes(hashlib.sha256(text.encode()).digest()[:8],"big")%(2**63))


def conv(cin,cout,stride=1):
    return nn.Conv2d(cin,cout,3,stride=stride,padding=1)


def norm(channels):
    return nn.GroupNorm(8,channels,eps=1e-5)


def stack(*items):
    return nn.Sequential(OrderedDict(items))


class Residual(nn.Module):
    def __init__(self,cin,cout,timed=False):
        super().__init__()
        self.norm1=norm(cin)
        self.conv1=conv(cin,cout)
        self.time=nn.Linear(64,cout) if timed else None
        self.norm2=norm(cout)
        self.conv2=conv(cout,cout)
        self.shortcut=nn.Conv2d(cin,cout,1) if cin!=cout else nn.Identity()

    def forward(self,x,time=None):
        h=self.conv1(F.silu(self.norm1(x)))
        if self.time is not None:
            h=h+self.time(F.silu(time))[:,:,None,None]
        return self.shortcut(x)+self.conv2(F.silu(self.norm2(h)))


class FirstStage(nn.Module):
    def __init__(self,route):
        super().__init__()
        if route not in {"AE","KL","VQ"}:raise ValueError(route)
        self.route=route
        self.encoder=stack(("stem",conv(3,32)),("block0",Residual(32,32)),
            ("down0",conv(32,64,2)),("block1",Residual(64,64)),("down1",conv(64,64,2)),
            ("block2",Residual(64,64)),("norm",norm(64)),("activation",nn.SiLU()),("head",nn.Conv2d(64,8 if route=="KL" else 4,1)))
        self.decoder=stack(("stem",conv(4,64)),("block0",Residual(64,64)),("expand0",nn.Upsample(scale_factor=2,mode="nearest")),
            ("up0",conv(64,64)),("block1",Residual(64,64)),("expand1",nn.Upsample(scale_factor=2,mode="nearest")),
            ("up1",conv(64,32)),("block2",Residual(32,32)),("norm",norm(32)),("activation",nn.SiLU()),
            ("out",conv(32,3)),("range",nn.Tanh()))
        self.codebook=nn.Embedding(64,4) if route=="VQ" else None

    def encode(self,x,posterior_noise=None):
        h=self.encoder(x)
        if self.route=="KL":
            mean,raw_logvar=h.chunk(2,dim=1)
            logvar=raw_logvar.clamp(-12,4)
            if posterior_noise is None or posterior_noise.shape!=mean.shape:
                raise ValueError("Supply one posterior noise per latent coordinate")
            return dict(latent=mean+(logvar*.5).exp()*posterior_noise,mean=mean,logvar=logvar)
        if self.route=="VQ":
            tokens=h.permute(0,2,3,1)
            indices=(tokens.unsqueeze(-2)-self.codebook.weight).square().sum(-1).argmin(-1)
            chosen=self.codebook(indices).permute(0,3,1,2)
            return dict(latent=h+(chosen-h).detach(),encoded=h,chosen=chosen,indices=indices)
        return dict(latent=h)

    def forward(self,x,posterior_noise=None):
        values=self.encode(x,posterior_noise)
        recon=self.decoder(values["latent"])
        terms={"reconstruction":F.mse_loss(recon,x)}
        if self.route=="KL":
            mean,logvar=values["mean"],values["logvar"]
            terms["kl"]=.5*(logvar.exp()+mean.square()-1-logvar).flatten(1).sum(1).mean()
            loss=terms["reconstruction"]+1e-5*terms["kl"]
        elif self.route=="VQ":
            h,chosen=values["encoded"],values["chosen"]
            terms["codebook"]=F.mse_loss(h.detach(),chosen)
            terms["commitment"]=F.mse_loss(h,chosen.detach())
            loss=terms["reconstruction"]+terms["codebook"]+.25*terms["commitment"]
        else:
            loss=terms["reconstruction"]
        return recon,loss,terms,values


class Condition(nn.Module):
    def __init__(self):
        super().__init__()
        self.color=nn.Embedding(4,32)
        self.shape=nn.Embedding(3,32)
        self.position=nn.Embedding(5,32)
        self.type=nn.Embedding(3,32)

    def forward(self,attributes,drop):
        null=attributes.new_tensor([3,2,4])
        indices=torch.where(drop[:,None],null,attributes)
        tokens=torch.stack((self.color(indices[:,0]),self.shape(indices[:,1]),self.position(indices[:,2])),1)
        # The frozen parameter is named type.weight; nn.Module also has a method named type().
        return tokens+self._modules["type"].weight


class CrossAttention(nn.Module):
    def __init__(self):
        super().__init__()
        self.norm=norm(64)
        self.q=nn.Linear(64,64)
        self.k=nn.Linear(32,64)
        self.v=nn.Linear(32,64)
        self.out=nn.Linear(64,64)

    def forward(self,x,tokens):
        batch,channels,height,width=x.shape
        image=self.norm(x).flatten(2).transpose(1,2)
        def heads(v):
            return v.reshape(batch,-1,4,16).transpose(1,2)
        q,k,v=heads(self.q(image)),heads(self.k(tokens)),heads(self.v(tokens))
        scores=torch.softmax(q@k.transpose(-1,-2)/4,dim=-1)
        mix=(scores@v).transpose(1,2).reshape(batch,height*width,channels)
        return x+self.out(mix).transpose(1,2).reshape_as(x)


class Denoiser(nn.Module):
    def __init__(self,channels):
        super().__init__()
        if channels not in (3,4):raise ValueError(channels)
        self.time=stack(("fc1",nn.Linear(32,64)),("silu",nn.SiLU()),("fc2",nn.Linear(64,64)))
        self.condition=Condition()
        self.stem=conv(channels,32)
        self.down=Residual(32,32,True)
        self.downsample=conv(32,64,2)
        self.mid1=Residual(64,64,True)
        self.attention=CrossAttention()
        self.mid2=Residual(64,64,True)
        self.upsample=conv(64,32)
        self.up=Residual(64,32,True)
        self.out=stack(("norm",norm(32)),("activation",nn.SiLU()),("conv",conv(32,channels)))

    def forward(self,x,k,attributes,drop):
        frequencies=torch.exp(-math.log(10000)*torch.arange(16,device=x.device,dtype=torch.float32)/15)
        angles=k[:,None]*frequencies
        time=self.time(torch.cat((angles.sin(),angles.cos()),dim=1))
        skip=self.down(self.stem(x),time)
        h=self.mid1(self.downsample(skip),time)
        h=self.mid2(self.attention(h,self.condition(attributes,drop)),time)
        h=self.upsample(F.interpolate(h,scale_factor=2,mode="nearest"))
        return self.out(self.up(torch.cat((h,skip),1),time))


def construct(route,seed,layout):
    first=route in {"AE","KL","VQ"}
    if not first and route not in {"PIX-denoiser","LAT-denoiser"}:raise ValueError(route)
    with torch.random.fork_rng(devices=[]):
        model=FirstStage(route) if first else Denoiser(3 if route=="PIX-denoiser" else 4)
    params=dict(model.named_parameters())
    variables=layout[route]["variables"]
    if params.keys()!={r["name"] for r in variables}:raise ValueError("Parameter names differ from layout")
    with torch.no_grad():
        for row in variables:
            name=row["name"]
            p=params[name]
            assert list(p.shape)==row["shape"]
            generator=seeded("first_stage" if first else "denoiser",seed,name)
            init=row["initialization"]
            if init=="zeros":p.zero_()
            elif init=="ones":p.fill_(1)
            elif init=="normal_std_0.02":p.normal_(0,.02,generator=generator)
            elif init in ("uniform_plusminus_1_over_64","uniform_plusminus_inverse_sqrt_fan_in"):
                bound=1/64 if init=="uniform_plusminus_1_over_64" else 1/math.sqrt(row["fan_in"])
                p.uniform_(-bound,bound,generator=generator)
            else:raise ValueError(init)
    return model
