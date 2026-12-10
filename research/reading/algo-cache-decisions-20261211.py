"""Reconcile three fixed Notebook calculations with the published Qwen cache dimensions."""
from contextlib import redirect_stdout
from hashlib import sha1,sha256
from io import StringIO
import json
from pathlib import Path

import torch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
UP=ROOT/".references/datawhalechina/llm-algo-leetcode"
FILES={"growth":("01_Hardware_Math_and_Systems/11_KV_Cache_and_Memory_Growth.ipynb",[4,8,11]),
       "quant":("02_PyTorch_Algorithms/41_FP8_and_KV_Cache_Quantization.ipynb",[6,11,8]),
       "mla":("02_PyTorch_Algorithms/71_MLA_KV_Cache_Architecture_Benchmark.ipynb",[4,9,10])}


def check():
    master=json.loads((ROOT/"research/manifests/datawhalechina--llm-algo-leetcode.json").read_bytes())
    blobs={r["path"]:r["blob_sha"] for r in master["files"]}
    figures=json.loads((ROOT/".references/algo-cache-figures-20261211/rendered.json").read_bytes())
    spaces,files={},{}
    for name,(path,positions) in FILES.items():
        raw=(UP/path).read_bytes()
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blobs[path]
        cells=json.loads(raw)["cells"]
        images=[r for r in figures if "../"+r["path"] in "".join(cells[0]["source"])]
        assert all(r["blob"]==blobs[r["path"]] for r in images)
        assert len(images)==(0 if name=="mla" else 1)
        space={}
        for i in positions:
            assert cells[i]["cell_type"]=="code"
            with redirect_stdout(StringIO()):
                exec(compile("".join(cells[i]["source"]),path+f"#cell-{i}","exec"),space)
        spaces[name]=space
        files[name]=dict(path=path,sha256=sha256(raw).hexdigest(),cells=positions,figures=images)

    quant=[]
    sample=torch.tensor([[0.,1.,-1.,.125, 11.,-2.,.01]],dtype=torch.float32)
    for group in [4,7]:
        sim=spaces["quant"]["FP8KVCacheSim"](kv_group_size=group)
        codes,scales=sim.quantize_kv_cache(sample)
        restored=sim.dequantize_kv_cache()
        # numel and element_size refer only to the retained code and scale tensors.
        total=codes.numel()*codes.element_size()+scales.numel()*scales.element_size()
        assert codes.dtype==torch.int8 and scales.dtype==torch.float32
        assert total==(15 if group==4 else 11)
        quant.append(dict(group=group,codes=codes.tolist(),scales=scales.tolist(),restored=restored.tolist(),
                          bytes=total,bf16_input_bytes=sample.numel()*2,mse=sim.mse(sample,restored).item()))
    qwen_dir=ROOT/".references/qwen-hybrid-20261211/Qwen3.5-0.8B"
    config=(qwen_dir/"config.json").read_bytes()
    record=json.loads((ROOT/"research/manifests/qwen-hybrid-20261211.json").read_bytes())["models"][0]
    fixed,=[r for r in record["files"] if r["path"]=="config.json"]
    assert sha256(config).hexdigest()==fixed["sha256"]
    cfg=json.loads(config)["text_config"]
    dims=spaces["mla"]["extract_attention_dimensions"]
    with_head=dims(cfg)["normalized"]["head_dim"]
    stripped=dict(cfg)
    del stripped["head_dim"]
    inferred=dims(stripped)["normalized"]["head_dim"]
    assert (with_head,inferred)==(256,128)
    attention=cfg["layer_types"].count("full_attention")
    calculate=spaces["growth"]["kv_cache_bytes"]
    valid=calculate(1536,attention,cfg["num_key_value_heads"],with_head)
    guessed=calculate(1536,attention,cfg["num_key_value_heads"],inferred)
    all_layers=calculate(1536,len(cfg["layer_types"]),cfg["num_key_value_heads"],with_head)
    assert (valid,guessed,all_layers)==(18<<20,9<<20,72<<20)
    growth=spaces["growth"]["compare_cache_strategies"]
    a=growth(129,128,2,256,64,prefix_len=0,num_layers=6)
    b=growth(129,128,2,256,64,prefix_len=128,num_layers=6)
    assert a["management"]==b["management"]=={"pages":2,"waste_tokens":127}
    assert a["representation"]==b["representation"] and a["reuse"]!=b["reuse"]
    return dict(commit=master["commit"],files=files,torch=torch.__version__,device="cpu",quant=quant,
                cache_bytes=dict(explicit_head_actual_attention=valid,inferred_head_actual_attention=guessed,
                                 explicit_head_all_layers=all_layers),prefix_comparison=[a,b],
                scope="Original Notebook code in the selected cells only. CPU grouped integer proxy and payload arithmetic.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    report=check()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(report["cache_bytes"],[(r["group"],r["bytes"],r["mse"]) for r in report["quant"]])
