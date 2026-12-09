"""Lab110 B. Original CPU reference networks for the frozen educational layouts."""
from hashlib import sha256
import json
import math
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F


LAB = Path(__file__).resolve().parent
LAYOUT = json.loads((LAB / "b-layout-v1.json").read_bytes())
MODELS = {m["id"]: m for m in LAYOUT["models"]}
FACTORS = ("orientation", "shape", "color", "connection")
NULL = (4, 2, 2, 2)


def generator(*parts):
    key = "|".join(["Lab110/B/v1", *map(str, parts)])
    seed = int.from_bytes(sha256(key.encode("utf-8")).digest()[:8], "big") % (2**63)
    return torch.Generator(device="cpu").manual_seed(seed)


def condition_ids(ids, drop):
    if ids.ndim != 2 or ids.shape[1] != 4 or ids.dtype != torch.long:
        raise ValueError("Expected four int64 factors per example")
    if drop.dtype != torch.bool or drop.shape != ids.shape[:1]:
        raise ValueError("Use a single Boolean drop decision per example")
    null = ids.new_tensor(NULL)
    if (ids < 0).any() or (ids >= null).any():
        raise ValueError("Invalid original condition")
    return torch.where(drop[:, None], null, ids)


def time_features(indices):
    if indices.dtype != torch.long or indices.ndim != 1 or (indices < 0).any() or (indices > 255).any():
        raise ValueError("Use one network index k in 0..255 per image")
    freqs = 10000.0 ** (-torch.arange(128, dtype=torch.float64) / 128)
    phase = indices.cpu()[:, None] * freqs
    return torch.cat((phase.cos(),phase.sin()),dim=-1).to(device=indices.device,dtype=torch.float32)


def position_table(grid, width):
    axis = torch.arange(grid,dtype=torch.float64)
    y,x = torch.meshgrid(axis,axis,indexing="ij")
    q = width // 4
    frequencies = 10000.0 ** (-torch.arange(q,dtype=torch.float64) / q)
    u,v = [a.reshape(-1,1)*frequencies for a in (x,y)]
    return torch.cat((u.sin(),u.cos(),v.sin(),v.cos()),dim=1).float().unsqueeze(0)


def unpatch(tokens, height, width, patch, channels):
    batch, length, features = tokens.shape
    if (height % patch or width % patch or length != (height//patch)*(width//patch)
            or features != patch*patch*channels):
        raise ValueError("Patch grid does not tile the target")
    tiles = tokens.reshape(batch,height//patch,width//patch,patch,patch,channels)
    return tiles.permute(0,5,1,3,2,4).reshape(batch,channels,height,width)


def norm(d):
    return nn.LayerNorm(d,eps=1e-6,elementwise_affine=False)


def conv(ci, co, stride=1):
    return nn.Conv2d(ci,co,3,stride=stride,padding=1)


def double(x):
    return x.repeat_interleave(2,dim=2).repeat_interleave(2,dim=3)


class Residual(nn.Module):
    def __init__(self, ci, co, timed=False):
        super().__init__()
        self.norm1 = nn.GroupNorm(8,ci)
        self.conv1 = conv(ci,co)
        if timed:
            self.time = nn.Linear(64,co)
        self.norm2 = nn.GroupNorm(8,co)
        self.conv2 = conv(co,co)
        self.skip = nn.Conv2d(ci,co,1) if ci != co else nn.Identity()

    def forward(self, x, time=None):
        h = self.conv1(F.silu(self.norm1(x)))
        if hasattr(self,"time"):
            h = h + self.time(F.silu(time))[:,:,None,None]
        return self.skip(x) + self.conv2(F.silu(self.norm2(h)))


class Encoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.add_module("in",conv(3,32))
        self.r0 = Residual(32,32)
        self.down0 = conv(32,64,2)
        self.r1 = Residual(64,64)
        self.down1 = conv(64,64,2)
        self.r2 = Residual(64,64)
        self.norm = nn.GroupNorm(8,64)
        self.out = nn.Conv2d(64,4,1)

    def forward(self,x):
        h = self.r0(getattr(self,"in")(x))
        h = self.r1(self.down0(h))
        h = self.r2(self.down1(h))
        return self.out(F.silu(self.norm(h)))


class Decoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.add_module("in",conv(4,64))
        self.r0 = Residual(64,64)
        self.up0 = conv(64,64)
        self.r1 = Residual(64,64)
        self.up1 = conv(64,32)
        self.r2 = Residual(32,32)
        self.norm = nn.GroupNorm(8,32)
        self.out = conv(32,3)

    def forward(self,x):
        h = self.r0(getattr(self,"in")(x))
        h = self.r1(self.up0(double(h)))
        h = self.r2(self.up1(double(h)))
        return self.out(F.silu(self.norm(h))).tanh()


class Autoencoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = Encoder()
        self.decoder = Decoder()

    def forward(self,x):
        return self.decoder(self.encoder(x))


class TimeMLP(nn.Module):
    def __init__(self,d):
        super().__init__()
        self.fc1 = nn.Linear(256,d)
        self.fc2 = nn.Linear(d,d)

    def forward(self,k):
        return self.fc2(F.silu(self.fc1(time_features(k))))


class Conditional(nn.Module):
    def __init__(self,d,channels,side):
        super().__init__()
        self.expected = (channels,side,side)
        self.time = TimeMLP(d)
        self.condition = nn.ModuleDict({name:nn.Embedding(n+1,d) for name,n in zip(FACTORS,NULL,strict=True)})

    def embeddings(self,x,k,ids):
        if tuple(x.shape[1:]) != self.expected or x.dtype != torch.float32:
            raise ValueError("Unexpected image shape or dtype")
        if (k.shape != (len(x),) or ids.shape != (len(x),4) or ids.dtype != torch.long
                or k.device != x.device or ids.device != x.device):
            raise ValueError("Wrong batch shape, device or labels")
        null = ids.new_tensor(NULL)
        absent = ids == null
        if (ids < 0).any() or (ids > null).any() or (absent.any(1) != absent.all(1)).any():
            raise ValueError("Out-of-range or partial null condition")
        return self.time(k), [self.condition[name](ids[:,i]) for i,name in enumerate(FACTORS)]


class Attention(nn.Module):
    def __init__(self,d,cross=False):
        super().__init__()
        self.cross = cross
        if cross:
            self.q = nn.Linear(d,d)
            self.kv = nn.Linear(d,2*d)
        else:
            self.qkv = nn.Linear(d,3*d)
        self.out = nn.Linear(d,d)

    def forward(self,x,context=None):
        if self.cross:
            query = self.q(x)
            key,value = self.kv(context).chunk(2,dim=-1)
        else:
            query,key,value = self.qkv(x).chunk(3,dim=-1)
        b,n,d = x.shape
        q,k,v = [a.reshape(b,-1,4,d//4).transpose(1,2) for a in (query,key,value)]
        weights = ((q @ k.transpose(-2,-1)) / math.sqrt(d//4)).softmax(dim=-1)
        return self.out((weights @ v).transpose(1,2).reshape(b,n,d))


class FeedForward(nn.Module):
    def __init__(self,d):
        super().__init__()
        self.fc1 = nn.Linear(d,4*d)
        self.fc2 = nn.Linear(4*d,d)

    def forward(self,h):
        return self.fc2(F.gelu(self.fc1(h),approximate="tanh"))


class Block(nn.Module):
    def __init__(self,d,kind):
        super().__init__()
        self.kind = kind
        self.pre_attention = norm(d)
        self.pre_mlp = norm(d)
        if kind in ("adaln","adaln_zero"):
            self.modulation = nn.Linear(d,(6 if kind=="adaln_zero" else 4)*d)
        elif kind=="cross_attention":
            self.pre_cross = norm(d)
            self.cross_attention = Attention(d,True)
        elif kind!="in_context":
            raise ValueError(kind)
        self.self_attention = Attention(d)
        self.mlp = FeedForward(d)

    def forward(self,h,c):
        if self.kind in ("adaln","adaln_zero"):
            parameters = self.modulation(F.silu(c))[:,None,:]
            if self.kind=="adaln_zero":
                a,b,ga,u,v,gm = parameters.chunk(6,dim=-1)
            else:
                a,b,u,v = parameters.chunk(4,dim=-1)
                ga = gm = 1.0
            h = h + ga*self.self_attention((1+b)*self.pre_attention(h)+a)
            return h + gm*self.mlp((1+v)*self.pre_mlp(h)+u)
        h = h + self.self_attention(self.pre_attention(h))
        if self.kind=="cross_attention":
            h = h + self.cross_attention(self.pre_cross(h),c)
        return h + self.mlp(self.pre_mlp(h))


class DiT(Conditional):
    def __init__(self,d,depth,patch,side,channels,block,**initialization):
        super().__init__(d,channels,side)
        if side%patch or d%4:
            raise ValueError("Incompatible grid or head size")
        self.kind, self.p = block,patch
        self.patch = nn.Conv2d(channels,d,patch,stride=patch)
        self.register_buffer("position",position_table(side//patch,d))
        self.blocks = nn.ModuleList(Block(d,block) for _ in range(depth))
        self.final = nn.Module()
        self.final.norm = norm(d)
        if block in ("adaln","adaln_zero"):
            self.final.modulation = nn.Linear(d,2*d)
        self.final.head = nn.Linear(d,patch*patch*channels)

    def forward(self,x,k,ids):
        time,factors = self.embeddings(x,k,ids)
        h = self.patch(x).flatten(2).transpose(1,2) + self.position
        length = h.shape[1]
        adaptive = self.kind in ("adaln","adaln_zero")
        c = sum(factors,time) if adaptive else torch.stack([time,*factors],dim=1)
        if self.kind=="in_context":
            h = torch.cat((h,c),dim=1)
        for block in self.blocks:
            h = block(h,c)
        h = self.final.norm(h[:,:length])
        if adaptive:
            shift,scale = self.final.modulation(F.silu(c))[:,None,:].chunk(2,dim=-1)
            h = (1+scale)*h + shift
        return unpatch(self.final.head(h),x.shape[2],x.shape[3],self.p,x.shape[1])


class UNet(Conditional):
    def __init__(self,side,channels):
        super().__init__(64,channels,side)
        self.stem = conv(channels,32)
        self.high = Residual(32,32,True)
        self.down = conv(32,64,2)
        self.low = Residual(64,64,True)
        self.cross = nn.Module()
        self.cross.norm = nn.GroupNorm(8,64)
        self.cross.attention = Attention(64,True)
        self.middle = Residual(64,64,True)
        self.up = conv(64,32)
        self.decode = Residual(64,32,True)
        self.final = nn.Module()
        self.final.norm = nn.GroupNorm(8,32)
        self.final.head = conv(32,channels)

    def forward(self,x,k,ids):
        time,factors = self.embeddings(x,k,ids)
        skip = self.high(self.stem(x),time)
        h = self.low(self.down(skip),time)
        q = self.cross.norm(h).flatten(2).transpose(1,2)
        mixed = self.cross.attention(q,torch.stack(factors,dim=1))
        h = self.middle(h + mixed.transpose(1,2).reshape_as(h),time)
        h = self.decode(torch.cat((self.up(double(h)),skip),dim=1),time)
        return self.final.head(F.silu(self.final.norm(h)))


def layout_for(name):
    return LAYOUT["first_stage"] if name=="AE" else MODELS[name]["layout"]


@torch.no_grad()
def construct(name,seed):
    # Parameter names, shapes and initialization instructions come from the fixed manifest.
    with torch.random.fork_rng(devices=[]):
        if name=="AE":
            network = Autoencoder()
        else:
            spec = MODELS[name]
            factory = {"DiT":DiT,"U-Net":UNet}[spec["family"]]
            network = factory(**spec["config"])
    namespace = "first_stage" if name=="AE" else "denoiser"
    state = network.state_dict()
    variables = layout_for(name)["variables"]
    required = {v["name"] for v in variables}
    if set(state)!=required or len(required)!=len(variables):
        raise ValueError(f"State mismatch: {set(state)^required}")
    trainable = dict(network.named_parameters())
    for spec in variables:
        key = spec["name"]
        x = state[key]
        if list(x.shape)!=spec["shape"] or x.dtype!=torch.float32 or (key in trainable)!=spec["trainable"]:
            raise ValueError(f"Wrong shape, precision or trainability for {key}")
        rule = spec["init"]
        gen = generator(namespace,seed,key,",".join(map(str,x.shape)))
        if rule=="xavier_flat":
            bound = math.sqrt(6/(x.shape[0]+math.prod(x.shape[1:])))
            x.uniform_(-bound,bound,generator=gen)
        elif rule=="normal_std_0.02":
            x.normal_(0,0.02,generator=gen)
        elif rule=="zero":
            x.zero_()
        elif rule=="one":
            x.fill_(1)
        elif rule!="fixed_2d_sincos_width_first" or key!="position":
            raise ValueError(rule)
    return network
