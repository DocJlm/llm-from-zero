"""Count live cache positions by decoding with a two-layer toy GQA model on CPU."""
import argparse
import json
import math
from pathlib import Path
import platform
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'126-glm-blank-infilling/short_cpu'))
import torch
from infilling import PLAN, PLAN_ID, setup
from short_train import digest, fingerprint

CFG = PLAN["cache"]
H, D, L = (CFG[k] for k in ("query_heads","dim","layers"))
WIDTH = H*D


class Decoder:
    def __init__(self,groups):
        rng = torch.Generator().manual_seed(CFG["seed"])
        def draw(*shape):
            return torch.randn(*shape, generator=rng, dtype=torch.float64)/math.sqrt(WIDTH)
        self.map = torch.arange(H)//(H//groups)
        self.words = draw(32,WIDTH)
        self.pos = draw(max(CFG["prompt"])+CFG["new"],WIDTH)
        self.layers = [(draw(WIDTH,H*D),draw(WIDTH,groups*D),draw(WIDTH,groups*D),draw(WIDTH,WIDTH))
                       for _ in range(L)]
        self.output = draw(WIDTH,32)
        self.groups = groups

    def forward(self, ids, past=None, wrong=False):
        old = 0 if past is None else past[0][0].size(1)
        t = len(ids)
        h = self.words[ids]+self.pos[old:old+t]
        cache = []
        for layer,(wq,wk,wv,wo) in enumerate(self.layers):
            def project(weight):
                return (h @ weight).reshape(t,-1,D).transpose(0,1).contiguous()
            q,k,v = (project(w) for w in (wq,wk,wv))
            if past is not None:
                pk,pv = past[layer]
                assert pk.shape == pv.shape == (self.groups,old,D)
                k,v = torch.cat((pk,k),1),torch.cat((pv,v),1)
            cache.append((k,v))
            if past is None:
                # From-scratch reference: each head uses its group's keys and values.
                outputs = []
                for j in range(H):
                    g = j//(H//self.groups)
                    scores = q[j] @ k[g].T / math.sqrt(D)
                    visible = torch.ones(t,t,dtype=torch.bool).tril()
                    outputs.append(scores.masked_fill(~visible,-torch.inf).softmax(-1) @ v[g])
                merged = torch.cat(outputs,dim=-1)
            else:
                # The new query at local offset 0 sees old+1 keys, not just key 0.
                start = 0 if wrong else old
                allowed = torch.arange(old+t)[None,:] <= start+torch.arange(t)[:,None]
                scores = (q @ k[self.map].transpose(-1,-2)) / math.sqrt(D)
                weights = scores.masked_fill(~allowed,-torch.inf).softmax(-1)
                merged = (weights @ v[self.map]).transpose(0,1).reshape(t,WIDTH)
            h = h+merged @ wo
        return h[-1] @ self.output,cache


def audit(n,g):
    net = Decoder(g)
    prompt = [(j*7+2)%32 for j in range(n)]
    ids,generated,rows = prompt.copy(),[],[]
    cache = [(torch.empty((g,0,D),dtype=torch.float64),torch.empty((g,0,D),dtype=torch.float64))
             for _ in range(L)]
    for step in range(CFG["new"]):
        part = prompt if step==0 else [generated[-1]]
        full,reference = net.forward(ids)
        logits,updated = net.forward(part,cache)
        assert int(logits.argmax()) == int(full.argmax())
        err = float((full-logits).abs().max())
        discrepancy = None
        if step:
            broken,_ = net.forward(part,cache,wrong=True)
            discrepancy = float((broken-full).abs().max())
            assert discrepancy>1e-10
        kv_error = 0.
        size = 0
        for ref,pair in zip(reference,updated,strict=True):
            for required,stored in zip(ref,pair,strict=True):
                assert required.shape==stored.shape==(g,n+step,D)
                kv_error=max(kv_error,float((required-stored).abs().max()))
                size+=stored.numel()*stored.element_size()
        assert kv_error<1e-10 and err<1e-10 and size==2*L*g*(n+step)*D*8
        output=int(logits.argmax())
        rows.append(dict(input_count=len(part),cached=n+step,output=output,bytes_fp64=size,
                         logit_error=err,cache_error=kv_error,wrong_offset_error=discrepancy,
                         logits=fingerprint(logits),cache=fingerprint(updated)))
        generated.append(output)
        ids.append(output)
        cache=updated
    assert len(ids)==n+CFG["new"] and rows[-1]["cached"]==len(ids)-1
    return dict(prompt=n,groups=g,generated=generated,steps=rows)


def partition(g):
    # One chosen TP mapping, contiguous query heads. Count the distinct group IDs used by each shard.
    labels = torch.arange(g).repeat_interleave(H//g)
    local = [torch.unique(s).tolist() for s in labels.chunk(4)]
    assert len(local)==4 and all(len(s)==1 for s in local)
    assert sorted({v for s in local for v in s})==list(range(g))
    return dict(kv_groups=g,query_to_group=labels.tolist(),per_rank_groups=local,
                copies_per_group=[sum(j in s for s in local) for j in range(g)])


if __name__=="__main__":
    setup()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    if args.out.exists():
        parser.error("Use a new output file")
    result=dict(plan=PLAN_ID,code=digest(Path(__file__)),python=platform.python_version(),torch=str(torch.__version__),
                rows=[audit(n,g) for n in CFG["prompt"] for g in CFG["groups"]],
                layouts=[partition(g) for g in CFG["groups"]],
                scope="Two residual attention layers, random projections, learned-table style positions, CPU FP64. Only K and V tensor payload counted. TP mapping is arithmetic. No real GLM weights or GPUs.")
    with args.out.open("xb") as f:
        f.write((json.dumps(result,allow_nan=False,indent=2)+"\n").encode())
    print([r["generated"] for r in result["rows"]])
