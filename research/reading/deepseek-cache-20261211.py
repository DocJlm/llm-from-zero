"""Check pinned attention layouts and run three published index helpers against small CPU examples."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".references/deepseek-cache-20261211"


def verified(model, name):
    item, = [r for r in model["files"] if r["path"]==name]
    file = CACHE / model["repo"].split("/")[-1] / name
    if not file.is_file():
        with urlopen(item["url"],timeout=60) as response:
            raw = response.read()
        assert sha256(raw).hexdigest() == item["sha256"]
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_bytes(raw)
    raw = file.read_bytes()
    assert sha256(raw).hexdigest() == item["sha256"]
    return raw


def functions(model, names):
    raw = verified(model,"inference/model.py")
    nodes = [n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert set(names)=={n.name for n in nodes}
    for n in nodes:
        n.decorator_list=[]  # The optional result cache is immaterial to the integer indices.
    scope={"torch":torch,"F":F}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),model["repo"],"exec"),scope)
    return {n.name:scope[n.name] for n in nodes}


def layout(model):
    c=json.loads(verified(model,"inference/config.json"))
    release=json.loads(verified(model,"config.json"))
    release=release.get("text_config",release)
    n=c["n_layers"]
    assert release["num_hidden_layers"]==n
    ratios=c["compress_ratios"][:n]
    index=json.loads(verified(model,"model.safetensors.index.json"))["weight_map"]
    kv=[]
    idx=[]
    for i in range(n):
        prefix=f"layers.{i}.attn."
        assert prefix+"wkv.weight" in index
        if prefix+"compressor.wkv.weight" in index:
            kv.append(i)
        if prefix+"indexer.wq_b.weight" in index:
            idx.append(i)
    if "kv_source_layers" in c:
        assert kv==c["kv_source_layers"]==release["kv_source_layer_ids"]
        assert idx==c["index_source_layers"]==release["index_source_layer_ids"]
        assert all(("layers.%d.attn.indexer.wk.weight"%i in index)==(i in kv) for i in range(n))
    else:
        assert kv==[i for i,r in enumerate(ratios) if r] and idx==[i for i,r in enumerate(ratios) if r==4]
    owners={}
    last_k=last_i=None
    for i,r in enumerate(ratios):
        if i in kv:
            last_k=i
        if i in idx:
            last_i=i
        if "kv_source_layers" in c and r:
            owners[str(i)]=[last_k,last_i]
            assert ratios[last_k]==r
    return dict(repo=model["repo"],revision=model["revision"],main_layers=n,main_ratios=dict(Counter(ratios)),
                remaining_ratios=c["compress_ratios"][n:],kv_writers=kv,index_writers=idx,
                local_window=c["window_size"],index_topk=c["index_topk"],owners=owners)


def replay():
    torch.set_num_threads(1)
    models=json.loads((ROOT/"research/manifests/deepseek-cache-20261211.json").read_bytes())["models"]
    by_name={r["repo"].split("/")[-1]:r for r in models}
    main=[by_name[n] for n in ("DeepSeek-V4-Pro","DeepSeek-V4-Flash","DeepSeek-V4.1-Flash")]
    results=[layout(m) for m in main]
    for m in main[:2]:
        base=by_name[m["repo"].split("/")[-1]+"-Base"]
        c,b=[json.loads(verified(row,"config.json")) for row in (m,base)]
        for field in ("num_hidden_layers","compress_ratios","index_topk","head_dim"):
            assert c[field]==b[field]
    v4=functions(main[0],["get_compress_topk_idxs"])
    v41=functions(main[-1],["get_window_topk_idxs","select_candidate_blocks"])
    comparisons=0
    for length in (1,3,4,5,8,9):
        pre=v4["get_compress_topk_idxs"](4,2,length,0,12)
        for i in range(length):
            row=pre[0,i].tolist()
            assert [v for v in row if v>=0]==list(range(12,12+(i+1)//4))
        if length>1:
            decode=v4["get_compress_topk_idxs"](4,2,1,length-1,12)
            assert decode[0,0].tolist()==[v for v in pre[0,-1].tolist() if v>=0]
        for width in (1,3,4):
            slots=v41["get_window_topk_idxs"](width,2,length,0)
            for i in range(length):
                assert [s for s in slots[0,i].tolist() if s>=0]==list(range(max(0,i-width+1),i+1))
                comparisons+=1
            if length>1:
                ring=v41["get_window_topk_idxs"](width,2,1,length-1)
                valid=[s for s in ring[0,0].tolist() if s>=0]
                assert valid==[i%width for i in range(max(0,length-width),length)]
    scores=torch.tensor([10.,9.,8.,7.,1.,-torch.inf,-torch.inf]).view(1,1,-1)
    cand=v41["select_candidate_blocks"](scores,5,2,2)[0,0].tolist()
    assert cand==[True,True,False,False,True,True,False]
    visible=[i for i,v in enumerate(cand) if v and i<5]
    fresh=torch.tensor([2.,6.,12.,11.,9.])
    chosen=sorted(visible,key=lambda i:float(fresh[i]),reverse=True)[:2]
    assert chosen==[4,1] and fresh.topk(2).indices.tolist()==[2,3]
    assert results[-1]["owners"]["23"]==[20,20] and results[-1]["owners"]["25"]==[20,24]
    later=json.loads(verified(main[-1],"inference/config.json"))
    main_width,index_width=later["head_dim"],later["index_head_dim"]
    entry_bytes=main_width//2+main_width//16+index_width//2+index_width//32
    ratios=[later["compress_ratios"][i] for i in later["kv_source_layers"]]
    assert (main_width,index_width,entry_bytes,ratios)==(512,128,356,[2,2,2,1])
    byte_cases={}
    for length in (1,2,3,128,1048576):
        entries=sum(length//ratio for ratio in ratios)
        byte_cases[length]=dict(entries=entries,packed_bytes=entries*entry_bytes,
                                bf16_values_only=entries*2*(main_width+index_width))
    assert byte_cases[1048576]["packed_bytes"]==890*1048576
    return dict(torch=torch.__version__,device="cpu",releases=results,window_rows_compared=comparisons,
                packed_entry_bytes=entry_bytes,global_storage_arithmetic=byte_cases,
                candidate_example=dict(block_size=2,budget_blocks=2,visible_length=5,selected_mask=cand,
                                       reachable=visible,within_pool=chosen,without_pool=[2,3]),
                scope="Fixed configs, names in the released indexes, two V4 base config comparisons and published CPU index helpers. No attention kernel, quantized cache allocation, checkpoint inference or latency.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    report=replay()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(report["window_rows_compared"],report["candidate_example"])
