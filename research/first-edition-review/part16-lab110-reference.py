"""Audit otherwise-hidden paths with diagnostic copies and independent double-precision algebra."""
import json
import math
from pathlib import Path
import sys

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"labs/110-diffusion-transformer"))
import b_models as models
from b_inputs import digest
from b_probe import setup, save, probe_data


class Reference:
    def __init__(self, state):
        self.state = {k:v.double() for k,v in state.items()}

    def affine(self,x,name):
        w,b = (self.state[name+"."+s] for s in ("weight","bias"))
        return (x@w.T)+b

    def conv(self,x,name,stride=1):
        # Reconstruct each neighbourhood as a vector, independent of nn.Conv2d.
        w = self.state[name+".weight"]
        size = w.shape[-1]
        edge = size//2
        u = F.pad(x,(edge,edge,edge,edge)).unfold(2,size,stride).unfold(3,size,stride)
        return torch.einsum("bihwjk,oijk->bohw",u,w) + self.state[name+".bias"][None,:,None,None]

    def group(self,x,name):
        y = x.reshape(len(x),8,-1)
        z = y-y.mean(-1,keepdim=True)
        y = (z/(z.square().mean(-1,keepdim=True)+1e-5).sqrt()).reshape_as(x)
        return y*self.state[name+".weight"][None,:,None,None]+self.state[name+".bias"][None,:,None,None]

    def residual(self,x,name,time=None):
        a = self.conv(F.silu(self.group(x,name+".norm1")),name+".conv1")
        if time is not None:
            a = a+self.affine(F.silu(time),name+".time")[:,:,None,None]
        b = self.conv(F.silu(self.group(a,name+".norm2")),name+".conv2")
        skip = x if b.shape==x.shape else self.conv(x,name+".skip")
        return skip+b

    def ae(self,x):
        h = self.conv(x,"encoder.in")
        for i in range(3):
            h = self.residual(h,f"encoder.r{i}")
            if i<2:
                h = self.conv(h,f"encoder.down{i}",2)
        u = self.conv(F.silu(self.group(h,"encoder.norm")),"encoder.out")
        h = self.conv(u,"decoder.in")
        for i in range(3):
            h = self.residual(h,f"decoder.r{i}")
            if i<2:
                h = self.conv(F.interpolate(h,scale_factor=2,mode="nearest"),f"decoder.up{i}")
        return self.conv(F.silu(self.group(h,"decoder.norm")),"decoder.out").tanh()

    def conditions(self,k,ids):
        features = []
        for v in k.tolist():
            angles = [v / math.pow(10000,j/128) for j in range(128)]
            features.append([fn(a) for fn in (math.cos,math.sin) for a in angles])
        t = torch.tensor(features,dtype=torch.float64)
        t = self.affine(F.silu(self.affine(t,"time.fc1")),"time.fc2")
        columns = [self.state["condition."+n+".weight"][ids[:,j]] for j,n in
                   enumerate(("orientation","shape","color","connection"))]
        return torch.stack([t,*columns],1)

    def attend(self,x,prefix,cond=None):
        if cond is None:
            q,k,v = self.affine(x,prefix+".qkv").split(x.shape[-1],dim=-1)
        else:
            q = self.affine(x,prefix+".q")
            k,v = self.affine(cond,prefix+".kv").split(x.shape[-1],dim=-1)
        heads = []
        for a,b,c in zip(q.chunk(4,-1),k.chunk(4,-1),v.chunk(4,-1),strict=True):
            scores = torch.einsum("bqd,bkd->bqk",a,b)/math.sqrt(a.shape[-1])
            e = (scores-scores.amax(-1,keepdim=True)).exp()
            heads.append(torch.einsum("bqk,bkd->bqd",e/e.sum(-1,keepdim=True),c))
        return self.affine(torch.cat(heads,dim=-1),prefix+".out")

    def unet(self,x,ctx):
        t = ctx[:,0]
        saved = self.residual(self.conv(x,"stem"),"high",t)
        h = self.residual(self.conv(saved,"down",2),"low",t)
        q = self.group(h,"cross.norm").movedim(1,-1).flatten(1,2)
        extra = self.attend(q,"cross.attention",ctx[:,1:])
        h = self.residual(h+extra.movedim(-1,1).reshape_as(h),"middle",t)
        up = self.conv(F.interpolate(h,scale_factor=2,mode="nearest"),"up")
        h = self.residual(torch.cat([up,saved],1),"decode",t)
        return self.conv(F.silu(self.group(h,"final.norm")),"final.head")

    @staticmethod
    def ln(x):
        centered = x-x.mean(-1,keepdim=True)
        return centered/(centered.square().mean(-1,keepdim=True)+1e-6).sqrt()

    def dit(self,x,ctx,config):
        p,d = config["patch"],config["d"]
        n = x.shape[-1]//p
        patches = torch.stack([x[:,:,i:i+p,j:j+p].flatten(1) for i in range(0,x.shape[2],p)
                               for j in range(0,x.shape[3],p)],dim=1)
        h = patches@self.state["patch.weight"].flatten(1).T+self.state["patch.bias"]
        positions = torch.tensor([[fn(idx/(10000**(k/(d//4)))) for idx in (c,r)
                                   for fn in (math.sin,math.cos) for k in range(d//4)]
                                   for r in range(n) for c in range(n)],dtype=torch.float64).unsqueeze(0)
        torch.testing.assert_close(positions,self.state["position"],rtol=0,atol=4e-8)
        h = h+positions
        kind = config["block"]
        cond = F.silu(ctx.sum(1,keepdim=True))
        if kind=="in_context":
            h = torch.cat([h,ctx],1)
        for i in range(config["depth"]):
            block = f"blocks.{i}."
            a,b,ga,u,v,gm = 0,0,1,0,0,1
            if kind=="adaln_zero":
                a,b,ga,u,v,gm = self.affine(cond,block+"modulation").split(d,-1)
            if kind=="adaln":
                a,b,u,v = self.affine(cond,block+"modulation").split(d,-1)
            h = h+ga*self.attend(self.ln(h)*(1+b)+a,block+"self_attention")
            if kind=="cross_attention":
                h = h+self.attend(self.ln(h),block+"cross_attention",ctx)
            r = self.affine(self.ln(h)*(1+v)+u,block+"mlp.fc1")
            r = .5*r*(1+torch.tanh(math.sqrt(2/math.pi)*(r+.044715*r**3)))
            h = h+gm*self.affine(r,block+"mlp.fc2")
        h = self.ln(h[:,:n*n])
        if kind in ("adaln","adaln_zero"):
            shift,scale = self.affine(cond,"final.modulation").split(d,-1)
            h = h*(1+scale)+shift
        tiles = self.affine(h,"final.head")
        image = torch.empty_like(x)
        for r in range(n):
            for c in range(n):
                tile = tiles[:,r*n+c].reshape(len(x),p,p,-1).movedim(-1,1)
                image[:,:,r*p:(r+1)*p,c*p:(c+1)*p] = tile
        return image


@torch.no_grad()
def audit():
    setup()
    batches,_ = probe_data()
    report = {}
    for name in ("AE",*models.MODELS):
        net = models.construct(name,101).eval()
        opened = []
        for key,w in net.named_parameters():
            if key.endswith(".weight") and not w.count_nonzero():
                values = torch.arange(w.numel(),dtype=torch.float64)
                w.copy_((torch.sin(.173*values+1)*.35/math.sqrt(w[0].numel())).reshape_as(w))
                opened.append(key)
        args,_ = batches["AE" if name=="AE" else models.MODELS[name]["representation"]]
        x = args[0]
        ref = Reference(net.state_dict())
        if name=="AE":
            expected = ref.ae(x.double())
        else:
            spec = models.MODELS[name]
            labels = args[2].clone()
            labels[1] = torch.tensor(models.NULL)
            args = (x,args[1],labels)
            ctx = ref.conditions(args[1],labels)
            expected = (ref.unet(x.double(),ctx) if spec["family"]=="U-Net"
                        else ref.dit(x.double(),ctx,spec["config"]))
        actual = net(*args).double()
        assert actual.shape == expected.shape and actual.abs().max()>0
        torch.testing.assert_close(actual,expected,rtol=0,atol=3e-5)
        delta = (actual-expected).abs().max().item()
        report[name] = dict(diagnostic_nonzero_replacements=opened,coordinates=actual.numel(),max_abs_error=delta)
        print(name,delta,flush=True)
    return dict(scope="Alternative FP64 path vs FP32 with temporary replacements for all-zero weight matrices. "
                      "Two inputs per model. One null condition for each denoiser. No training or model quality check.",
                source_sha256=digest(__file__),network_sha256=digest(models.__file__),atol=3e-5,rtol=0,
                coordinates=sum(v["coordinates"] for v in report.values()),models=report)


if __name__=="__main__":
    result = audit()
    save(HERE/"part16-lab110-reference.json",result)
