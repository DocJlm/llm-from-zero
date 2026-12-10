"""Compare seven hybrid layouts and replay a fixed Qwen3.5 reference recurrence with four trained gate tensors."""
import ast
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
import math
from pathlib import Path
from urllib.request import urlopen

import torch

ROOT=Path(__file__).resolve().parents[2]
CACHE=ROOT/".references/qwen-hybrid-20261211"
SOURCE=ROOT/"research/manifests/qwen-hybrid-20261211.json"
headers=import_module("nemotron-releases-20261211")


def verified(path,item):
    if not path.exists():
        path.parent.mkdir(exist_ok=True,parents=True)
        with urlopen(item["url"],timeout=50) as r:
            raw=r.read()
        assert sha256(raw).hexdigest()==item["sha256"]
        path.write_bytes(raw)
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==item["sha256"]
    return raw


def architecture(model):
    folder=CACHE/model["repo"].split("/")[-1]
    files={r["path"]:r for r in model["files"]}
    c=json.loads(verified(folder/"config.json",files["config.json"]))
    idx=json.loads(verified(folder/"model.safetensors.index.json",files["model.safetensors.index.json"]))["weight_map"]
    t=c.get("text_config",c)
    layers=t["layer_types"]
    p="model.language_model.layers." if "text_config" in c else "model.layers."
    for i,kind in enumerate(layers):
        start=p+str(i)+"."
        assert (start+"linear_attn.A_log" in idx)==(kind=="linear_attention")
        assert (start+"self_attn.q_proj.weight" in idx)==(kind=="full_attention")
    assert len(layers)==t["num_hidden_layers"]
    assert all(v==("full_attention" if (i+1)%4==0 else "linear_attention") for i,v in enumerate(layers))
    ordinary_slots=[i for i,k in enumerate(layers) if k=="full_attention"]
    sparse_slots=[i for i in range(len(layers)) if p+str(i)+".self_attn.indexer.index_qk_proj.weight" in idx]
    assert sparse_slots==(ordinary_slots if "indexer_budget" in t else [])
    return dict(repo=model["repo"],revision=model["revision"],model_type=c["model_type"],vision_config="vision_config" in c,
                vision_weights=any(k.startswith("model.visual.") for k in idx),counts=dict(Counter(layers)),
                configured_full_at=ordinary_slots,indexer_weights_at=sparse_slots,indexer_budget=t.get("indexer_budget"),
                indexer_compress_ratio=t.get("indexer_compress_ratio"),linear_v_heads=t["linear_num_value_heads"],
                linear_key_head_dim=t["linear_key_head_dim"],linear_value_head_dim=t["linear_value_head_dim"],
                kv_heads=t["num_key_value_heads"],head_dim=t["head_dim"],context_config=t["max_position_embeddings"],
                experts=t.get("num_experts"),experts_selected=t.get("num_experts_per_tok"),shards=len(set(idx.values())))


def read_gates(model):
    box=CACHE/model["repo"].split("/")[-1]
    idx=json.loads((box/"model.safetensors.index.json").read_bytes())["weight_map"]
    names=("A_log","dt_bias","in_proj_a.weight","in_proj_b.weight")
    prefix="model.language_model.layers.0.linear_attn."
    shard,={idx[prefix+n] for n in names}
    base=f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}/"
    _,(meta,header)=headers.read_header((base,shard,box))
    tensors,receipts={},{}
    for name in names:
        row=meta[prefix+name]
        start,end=row["data_offsets"]
        assert 0<end-start<=131072
        file=box/(name+".data")
        if not file.exists():
            file.write_bytes(headers.fetch_range(base+shard,header["bytes"]+start,header["bytes"]+end-1))
        raw=file.read_bytes()
        assert len(raw)==end-start
        dtype={"BF16":torch.bfloat16,"F32":torch.float32}[row["dtype"]]
        tensors[name]=torch.frombuffer(bytearray(raw),dtype=dtype).reshape(row["shape"]).float()
        receipts[name]=dict(**row,bytes=len(raw),sha256=sha256(raw).hexdigest())
    return tensors,dict(shard_header=header,tensors=receipts)


def manual(keys, values, queries, log_gate, mix):
    heads=log_gate.shape[2]
    states=[[[0.,0.] for _ in range(2)] for _ in range(heads)]
    outputs=[]
    for time in range(len(keys)):
        frame=[]
        for h in range(heads):
            decay=math.exp(log_gate[0,time,h].item())
            beta=mix[0,time,h].item()
            state=[[v*decay for v in row] for row in states[h]]
            k,v,q=keys[time],values[time],queries[time]
            read=[sum(k[j]*state[j][a] for j in range(2)) for a in range(2)]
            delta=[beta*(v[a]-read[a]) for a in range(2)]
            states[h]=[[state[j][a]+k[j]*delta[a] for a in range(2)] for j in range(2)]
            frame.append([sum(q[j]*states[h][j][a] for j in range(2))/math.sqrt(2) for a in range(2)])
        outputs.append(frame)
    return torch.tensor([outputs]),torch.tensor([states])


def replay():
    torch.set_num_threads(1)
    manifest=json.loads(SOURCE.read_bytes())
    layouts=[architecture(m) for m in manifest["models"]]
    gates,receipts=read_gates(manifest["models"][0])
    code=manifest["reference_code"]
    raw=verified(CACHE/"modeling_qwen3_5.py",code)
    node,=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=="torch_recurrent_gated_delta_rule"]
    node.decorator_list=[]
    scope={"torch":torch}
    exec(compile(ast.Module(body=[node],type_ignores=[]),code["url"],"exec"),scope)
    fn=scope[node.name]
    heads,hidden=gates["in_proj_a.weight"].shape
    assert (heads,hidden)==(16,1024)
    x=torch.zeros(1,5,hidden)
    x[0,:,0]=torch.tensor([0.,1.,-1.,1.,0.])
    a=x@gates["in_proj_a.weight"].T
    b=x@gates["in_proj_b.weight"].T
    g=-gates["A_log"].exp()*torch.nn.functional.softplus(a+gates["dt_bias"])
    beta=b.sigmoid()
    keys=[[1.,0.],[0.,1.],[1.,0.],[0.,1.],[1.,0.]]
    values=[[1.,2.],[-2.,1.],[0.,1.],[1.,0.],[-1.,2.]]
    queries=[[1.,0.],[1.,1.],[0.,1.],[1.,0.],[1.,-1.]]
    q,k,v=[torch.tensor(r).reshape(1,5,1,2).expand(1,5,heads,2).contiguous() for r in (queries,keys,values)]
    seq=(q,k,v,g,beta)
    out,state=fn(*seq,None,True)
    ref_out,ref_state=manual(keys,values,queries,g,beta)
    errors=[(out-ref_out).abs().max().item(),(state-ref_state).abs().max().item()]
    assert max(errors)<3e-6
    comparisons=[]
    for split in [1,2,3,4]:
        first,carry=fn(*(t[:,:split] for t in seq),None,True)
        last,final=fn(*(t[:,split:] for t in seq),carry,True)
        restarted,_=fn(*(t[:,split:] for t in seq),None,True)
        assert torch.equal(torch.cat((first,last),dim=1),out) and torch.equal(final,state)
        omitted=(restarted-out[:,split:]).abs().max().item()
        assert omitted>0
        comparisons.append(dict(split=split,exact=True,without_state_max_error=omitted))
    return dict(layouts=layouts,gate_weights=receipts,torch=torch.__version__,device="cpu",
                reference_sha256=code["sha256"],function_lines=[node.lineno,node.end_lineno],
                retained_range=[g.exp().min().item(),g.exp().max().item()],mix_range=[beta.min().item(),beta.max().item()],
                manual_max_error=errors,splits=comparisons,scope="Four trained gate tensors; five synthetic inputs and synthetic 2x2 states, not hidden activations produced by the model. No complete checkpoint inference.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    report=replay()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(report["manual_max_error"],report["splits"],flush=True)
