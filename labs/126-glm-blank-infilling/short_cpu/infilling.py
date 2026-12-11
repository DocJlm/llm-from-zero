"""Four pre-LN blocks, two position tables, and a causal suffix. CPU fixtures only."""
from hashlib import sha256
from pathlib import Path
import json
import math
import torch
from torch import nn
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
RAW = (HERE/"plan.json").read_bytes()
PLAN_ID = sha256(RAW).hexdigest()
if PLAN_ID != "3f09ea9f1ae911fc47125e29a0f1698eb541352f10737f1e4c8e42c854b9eab4":
    raise ValueError("plan identity changed")
PLAN = json.loads(RAW)
ENC, EOD, PAD, MASK, SOP, EOP = range(256, 262)
WIDTH = 128


def setup():
    if not __debug__:
        raise ValueError("Enable assertions")
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)


def example(i, left=False):
    row = PLAN["rows"][i]
    data = list(PLAN["texts"][row["text"]].encode("utf8"))
    spans = row["spans"]
    order = sorted(row["shuffle"]) if left else row["shuffle"]
    assert sorted(order) == list(range(len(spans)))
    source, anchors, offset = [ENC], [], 0
    hidden = 0
    for a, b in spans:
        assert 0 <= a < b <= len(data) and b-a <= 32
        assert a > offset or (not anchors and a == 0)
        source.extend(data[offset:a])
        anchors.append(len(source))
        source.append(MASK)
        hidden += b-a
        offset = b
    source.extend(data[offset:]+[EOD])
    assert hidden == (15*len(data)+99)//100
    x, y = source.copy(), [-100]*len(source)
    first, second = list(range(len(source))), [0]*len(source)
    for j in order:
        a, b = spans[j]
        x.extend([SOP]+data[a:b])
        y.extend(data[a:b]+[EOP])
        first.extend([anchors[j]]*(b-a+1))
        second.extend(range(1, b-a+2))
    assert len(x) == len(data)+2+2*len(spans) <= 320
    assert max(first) < 256 and max(second) <= 33
    assert len(x)-len(source) == row["D"] and y.count(EOP) == len(spans)
    assert [j for j,k in enumerate(y) if k == -100] == list(range(len(source)))
    # Read the targets back by their anchor in A, not by their concatenation order.
    filled = {}
    for token, target, p, q in zip(x, y, first, second, strict=True):
        if not q:
            continue
        if q == 1:
            assert token == SOP and source[p] == MASK and p not in filled
            filled[p] = []
        else:
            assert token == filled[p][-1] and q == len(filled[p])+1
        filled[p].append(target)
    restored = []
    for j,t in enumerate(source):
        if j in filled:
            assert filled[j][-1] == EOP
            restored.extend(filled[j][:-1])
        else:
            restored.append(t)
    assert restored == [ENC]+data+[EOD]
    return x, y, first, second, len(source)


def batch(ids, left=False):
    records = [example(i, left) for i in ids]
    n = max(len(r[0]) for r in records)
    def padded(column, pad=0):
        return torch.tensor([r[column]+[pad]*(n-len(r[column])) for r in records])
    x, y, p1, p2 = padded(0,PAD), padded(1,-100), padded(2), padded(3)
    prefix = torch.tensor([r[-1] for r in records])[:,None,None]
    length = torch.tensor([len(r[0]) for r in records])[:,None,None]
    q = torch.arange(n)[None,:,None]
    k = torch.arange(n)[None,None,:]
    keep = (k < prefix) | ((q < length) & (k <= q))
    assert not (keep & (k >= length)).any()
    # Every row sees itself except for PAD. A second hop cannot add a future key.
    twice = keep.float() @ keep.float() > 0
    assert torch.equal(twice, keep)
    for i, r in enumerate(records):
        a = r[-1]
        for j in range(n):
            limit = a if j < a or j >= len(r[0]) else j+1
            assert torch.equal(keep[i,j], torch.arange(n) < limit)
    assert (y != -100).sum().item() == sum(PLAN["rows"][i]["D"] for i in ids)
    return x, y, p1, p2, keep[:,None,:,:]


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.pre = nn.LayerNorm(WIDTH)
        self.qkv = nn.Linear(WIDTH,3*WIDTH)
        self.out = nn.Linear(WIDTH,WIDTH)
        self.norm = nn.LayerNorm(WIDTH)
        self.mlp = nn.Sequential(nn.Linear(WIDTH,512),nn.GELU(),nn.Linear(512,WIDTH))

    def forward(self, x, keep):
        b,t,d = x.shape
        q,k,v = self.qkv(self.pre(x)).reshape(b,t,3,4,32).permute(2,0,3,1,4).unbind()
        scores = (q @ k.transpose(-2,-1)) / math.sqrt(32)
        mix = scores.masked_fill(~keep, -torch.inf).softmax(-1) @ v
        x = x + self.out(mix.transpose(1,2).reshape(b,t,d))
        return x + self.mlp(self.norm(x))


class Model(nn.Module):
    def __init__(self, track):
        super().__init__()
        assert track in PLAN["tracks"]
        self.track = track
        self.tied = track in ("left","shuffle")
        self.word = nn.Embedding(262,WIDTH)
        self.anchor = nn.Embedding(256,WIDTH)
        self.offset = nn.Embedding(64,WIDTH)
        self.layers = nn.ModuleList(Block() for _ in range(4))
        self.norm = nn.LayerNorm(WIDTH)
        if not self.tied:
            self.head = nn.Linear(WIDTH,262,bias=False)
        with torch.no_grad():
            for name, p in self.named_parameters():
                if p.ndim == 2:
                    p.normal_(std=.02)
                elif name.endswith("bias"):
                    p.zero_()
                else:
                    p.fill_(1)
        assert sum(p.numel() for p in self.parameters()) == (867840 if self.tied else 901376)

    def forward(self, x, p1, p2, keep, trace=None, hooks=None):
        raw = self.word(x)
        if self.track == "egs":
            # Exactly equal forward values, with derivative 0.1 only on the word branch.
            word = raw.detach() + .1*(raw-raw.detach())
            if hooks is not None:
                word.register_hook(lambda grad: hooks.update(incoming=grad.detach()))
                raw.register_hook(lambda grad: hooks.update(scaled=grad.detach()))
        else:
            word = raw
        h = word + self.anchor(p1) + self.offset(p2)
        for layer in self.layers:
            h = layer(h, keep)
            if trace is not None:
                trace.append(h.detach())
        return F.linear(self.norm(h), self.word.weight if self.tied else self.head.weight)


def objective(model, tensors, hooks=None):
    x,y,p1,p2,keep = tensors
    logits = model(x,p1,p2,keep,hooks=hooks)
    return F.cross_entropy(logits.flatten(0,1), y.flatten(), ignore_index=-100, reduction="sum")


@torch.no_grad()
def leakage(model):
    x,y,p1,p2,keep = batch([2,3])
    a = int((y[0] != -100).nonzero()[0].item())
    assert x[0,a].item() == SOP and x[0,a+1] == y[0,a]
    other = x.clone()
    other[0,a+1] = (other[0,a+1]+1) % 256
    result = dict(row=2, query=a, changed_key=a+1, old=int(x[0,a+1]), new=int(other[0,a+1]))
    for key, mask in [("valid", keep), ("leaky", keep.clone())]:
        if key == "leaky":
            mask[0,:,:a,:] = True
        trace, perturbed = [], []
        before = model(x,p1,p2,mask,trace)
        after = model(other,p1,p2,mask,perturbed)
        differences = [(u[0,a]-v[0,a]).abs().max().item() for u,v in zip(trace,perturbed)]
        change = (before[0,a]-after[0,a]).abs().max().item()
        assert differences[0] == 0 and torch.equal(before[1],after[1])
        if key == "valid":
            assert not any(differences) and torch.equal(before[0,:a+1],after[0,:a+1])
        else:
            assert differences[1] > 0 and change > 0 and mask[0,0,a,a+1].item() is False
        result[key] = dict(layer_max_abs=differences,logit_max_abs=change)
    moved = x.clone()
    moved[x==PAD] = 42
    assert not torch.equal(moved,x)
    assert torch.equal(model(x,p1,p2,keep)[x!=PAD],model(moved,p1,p2,keep)[x!=PAD])
    result["padding_changed"] = int((x==PAD).sum())
    return result
