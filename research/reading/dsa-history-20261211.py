"""Check the published indexer rotation correction and a small conditional training objective."""
import ast
from hashlib import sha256
import json
import math
from pathlib import Path
from types import SimpleNamespace
from urllib.request import urlopen

import torch

ROOT=Path(__file__).resolve().parents[2]
CACHE=ROOT/".references/dsa-history-20261211"
MANIFEST=ROOT/"research/manifests/dsa-history-20261211.json"


def fixed(file,item):
    if not file.is_file():
        file.parent.mkdir(exist_ok=True,parents=True)
        with urlopen(item["url"],timeout=45) as r:
            data=r.read()
        assert sha256(data).hexdigest()==item["sha256"]
        file.write_bytes(data)
    raw=file.read_bytes()
    assert sha256(raw).hexdigest()==item["sha256"]
    return raw


def inspect_code(raw):
    tree=ast.parse(raw)
    calls={}
    for cls in [n for n in tree.body if isinstance(n,ast.ClassDef) and n.name in ("Indexer","MLA")]:
        calls[cls.name]=[ast.unparse(n) for n in ast.walk(cls) if isinstance(n,ast.Call)
                         and isinstance(n.func,ast.Name) and n.func.id=="apply_rotary_emb"]
        assert len(calls[cls.name])==2
    fn,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="apply_rotary_emb"]
    scope=dict(torch=torch)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),"pinned rotary helper","exec"),scope)
    return calls,scope[fn.name]


def rotations():
    # At position p, the first coordinate pair rotates by p quarter turns; the second pair stays put.
    return torch.tensor([[1+0j,1+0j],[0+1j,1+0j],[-1+0j,1+0j]],dtype=torch.complex64)


def source_case(fn,paired_halves):
    freq=rotations()
    q=torch.tensor([0.,1.,0.,0.])
    keys=torch.tensor([[1.,-1.,0.,0.],[0.,1.,0.,0.]])
    def rotate(x,time):
        args=(x.reshape(1,1,1,4),freq[time:time+1])
        return (fn(*args,False) if paired_halves else fn(*args)).flatten()
    actual_q=rotate(q,2)
    actual_k=[rotate(k,i) for i,k in enumerate(keys)]
    scores=[float(torch.dot(actual_q,k).relu()) for k in actual_k]
    same=[float(torch.dot(rotate(q,2),rotate(k,2))) for k in keys]
    assert same==[float(torch.dot(q,k)) for k in keys]
    for v in [q,*keys]:
        assert torch.equal(rotate(v,0),v)
        for pos in range(3):
            a=v.tolist()
            j=2 if paired_halves else 1
            for _ in range(pos):
                a[0],a[j]=-a[j],a[0]
            assert rotate(v,pos).tolist()==a
    return dict(query=actual_q.tolist(),keys=[k.tolist() for k in actual_k],scores=scores,chosen=scores.index(max(scores)),same_position=same)


def loss_case():
    p=torch.tensor([[.8,.1,.1],[.4,.4,.2]],dtype=torch.float64).sum(0)
    p=p/p.sum()
    q=torch.tensor([.5,.1,.4],dtype=torch.float64)
    logits=q.log().requires_grad_()
    chosen=logits.detach().topk(2).indices
    def compute(ids):
        target=p[ids]/p[ids].sum()
        logprob=logits[ids].log_softmax(0)
        loss=(target*(target.log()-logprob)).sum()
        grad,=torch.autograd.grad(loss,logits)
        expected=torch.zeros_like(q)
        expected[ids]=q[ids]/q[ids].sum()-target
        assert torch.allclose(grad,expected,atol=1e-14,rtol=0)
        return dict(ids=ids.tolist(),target=target.tolist(),kl=loss.item(),gradient=grad.tolist())
    return dict(dense=compute(torch.arange(3)),sparse=compute(chosen))


def mask_statements(raw):
    """Extract just the selection and masking statements from the pinned reference."""
    tree = ast.parse(raw)
    def section(first, last, indent):
        nodes = [node for node in ast.walk(tree) if isinstance(node, ast.stmt)
                 and node.col_offset == indent and first <= node.lineno <= last]
        nodes.sort(key=lambda node: node.lineno)
        assert nodes[0].lineno == first and nodes[-1].end_lineno == last
        return compile(ast.Module(body=nodes, type_ignores=[]), "pinned DSA masking", "exec")

    return section(481, 483, 8), section(584, 588, 12), section(601, 604, 12)


def mask_cases(raw):
    select, prefill, decode = mask_statements(raw)
    ranks = [[1, 3, 2, 4], [2, 1, 4, 3], [1, 4, 2, 3], [4, 2, 3, 1]]
    logits = [[0., 1., 2., 3.], [2., -1., 0., 1.]]
    main = torch.tensor(logits, dtype=torch.float64)
    length = len(ranks)
    mask = torch.full((length, length), float("-inf")).triu_(1)

    def execute(indices, budget, causal):
        # The statements use x only to select a device. Supply precomputed scores.
        rows, end = indices.shape
        scope = dict(torch=torch, self=SimpleNamespace(index_topk=budget),
                     bsz=1, seqlen=rows, end_pos=end, x=main, mask=causal,
                     index_score=indices.clone().unsqueeze(0),
                     scores=main[:, :end].expand(1, rows, -1, -1).clone())
        exec(select, scope)
        exec(prefill if causal is not None else decode, scope)
        return scope["topk_indices"][0], scope["scores"][0]

    cases = []
    indices = torch.tensor(ranks, dtype=torch.float32)
    for budget in range(1, length + 1):
        slots, probs = execute(indices, budget, mask)
        for time, row in enumerate(ranks):
            visible = sorted(range(time + 1), key=row.__getitem__, reverse=True)[:budget]
            prefix = indices[time:time+1, :time+1]
            decoded, step = execute(prefix, budget, None)
            assert decoded[0].tolist() == visible
            assert torch.allclose(probs[time, :, :time+1], step[0], atol=1e-14, rtol=0)
            assert slots[time, :len(visible)].tolist() == visible
            extra = slots[time, len(visible):].tolist()
            assert all(index > time for index in extra)
            for head, values in enumerate(logits):
                denom = sum(math.exp(values[i]) for i in visible)
                expected = [math.exp(v) / denom if i in visible else 0. for i, v in enumerate(values)]
                observed = probs[time, head].tolist()
                assert all(abs(a-b) < 1e-14 for a,b in zip(observed, expected))
            cases.append(dict(budget=budget, position=time, visible=visible,
                              masked_slots=len(extra), weights=probs[time].tolist()))
    assert sum(c["masked_slots"] for c in cases) == 10
    return dict(index_scores=ranks, main_logits=logits, cases=cases)


def review():
    manifest=json.loads(MANIFEST.read_bytes())
    cases={}
    refs={}
    for item in manifest["fix"]["files"]:
        label=item["label"]
        raw=fixed(CACHE/(label+".py"),item)
        calls,fn=inspect_code(raw)
        assert all(s.endswith(", False)")== (label=="after") for s in calls["Indexer"])
        assert all("False" not in s for s in calls["MLA"])
        cases[label]=source_case(fn,label=="after")
        refs[label]=calls
    assert [cases[k]["scores"] for k in ("before","after")]==[[1.,0.],[0.,1.]]
    stages=[]
    masks=[]
    for m in manifest["models"]:
        d=CACHE/m["repo"].split("/")[-1]
        objects={r["path"]:r for r in m["files"]}
        cfg=json.loads(fixed(d/"config.json",objects["config.json"]))
        row={k:cfg.get(k) for k in ("num_hidden_layers","num_attention_heads","kv_lora_rank","qk_rope_head_dim","index_topk","index_head_dim","index_n_heads")}
        if "3.2" in m["repo"]:
            model=fixed(d/"inference/model.py",objects["inference/model.py"])
            calls,fn=inspect_code(model)
            masks.append(mask_cases(model))
            assert calls==refs["after"] and source_case(fn,True)==cases["after"]
            assert row["index_topk"]==2048 and row["index_n_heads"]==64
        stages.append(dict(repo=m["repo"],revision=m["commit"],config=row))
    assert len(masks) == 2 and masks[0] == masks[1]
    return dict(source_stages=stages,torch=torch.__version__,device="cpu",source_calls=refs,rotary=cases,
                masking=masks[0],
                index_alignment=loss_case(),warmup_tokens=1000*16*131072,sparse_tokens=15000*480*131072,
                scope="Pinned RoPE helper and selection/masking statements on CPU with synthetic inputs. No FP8 operator, full model, benchmark or training run.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    result=review()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print({k:v["scores"] for k,v in result["rotary"].items()},result["index_alignment"])
