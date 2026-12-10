"""Revisit four fixed Notebook diagrams and test the numbers behind the depicted storage and work estimates."""
import ast
from hashlib import sha1,sha256
import json
from pathlib import Path
from typing import Dict

import numpy as np
import torch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
UP=ROOT/".references/datawhalechina/llm-algo-leetcode"
MANIFEST=ROOT/"research/manifests/datawhalechina--llm-algo-leetcode.json"
TOPICS={
    "tensor":("00_Prerequisites/05_PyTorch_Tensor_Fundamentals.ipynb","05_tensor_fundamentals_map"),
    "flops":("01_Hardware_Math_and_Systems/02_LLM_Params_and_FLOPs.ipynb","02_params_flops_chain"),
    "gpu":("01_Hardware_Math_and_Systems/03_GPU_Architecture_and_Memory.ipynb","03_gpu_architecture_memory_map"),
    "kv":("01_Hardware_Math_and_Systems/04_Attention_Memory_Optimization.ipynb","04_attention_kv_cache_map"),
}


def definitions(cells,positions,names):
    nodes=[n for i in positions for n in ast.parse("".join(cells[i]["source"])).body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes}==set(names)
    space=dict(Dict=Dict,torch=torch,np=np)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"fixed teaching functions","exec"),space)
    return space


def run():
    manifest=json.loads(MANIFEST.read_bytes())
    entries={x["path"]:x for x in manifest["files"]}
    figs=json.loads((ROOT/".references/algo-tensor-figures-20261211/rendered.json").read_bytes())
    cells,origins={},{}
    for name,(path,figure) in TOPICS.items():
        raw=(UP/path).read_bytes()
        blob=sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        assert entries[path]["blob_sha"]==blob
        cells[name]=json.loads(raw)["cells"]
        entry,=[r for r in figs if r["name"]==figure]
        href="../"+entry["path"]
        assert href in "".join(cells[name][0]["source"])
        origins[name]=dict(notebook=path,blob=blob,notebook_sha256=sha256(raw).hexdigest(),figure=entry)
    a=np.arange(24,dtype=np.float32).reshape(2,3,4)
    shared=torch.from_numpy(a)
    tensors=[shared,torch.as_tensor(a),torch.tensor(a),shared.transpose(1,2),shared.transpose(1,2).reshape(-1)]
    describe=definitions(cells["tensor"],[2],["describe_tensor"])["describe_tensor"]
    a[0,0,0]=99
    first=[v.flatten()[0].item() for v in tensors]
    logical=sum(t.numel()*t.element_size() for t in tensors)
    unique=sum({t.untyped_storage().data_ptr():t.untyped_storage().nbytes() for t in tensors}.values())
    assert (logical,unique,first)==(480,288,[99,99,0,99,0])
    p=definitions(cells["flops"],[3,9,15],["calculate_transformer_params","calculate_forward_flops","calculate_training_flops"])
    counts=[p["calculate_transformer_params"](13,4,2,9,tie,ffn) for tie,ffn in ((False,"dense"),(True,"dense"),(True,"swiglu"))]
    # Two layers with Q,K,V,O, two or three feed-forward matrices, and two length-4 norm weights each.
    assert counts==[2*13*4+2*(4*4*4+2*4*9+2*4),13*4+2*(4*4*4+2*4*9+2*4),13*4+2*(4*4*4+3*4*9+2*4)]
    fwd=p["calculate_forward_flops"](1,100)
    train=p["calculate_training_flops"](1,100)
    assert fwd==2e11 and train==6e11
    roof=definitions(cells["gpu"],[10],["estimate_arithmetic_intensity","roofline_estimate"])["roofline_estimate"]
    roof_cases=[roof(2e9,n,300,1500) for n in (100_000_000,10_000_000,1_000_000)]
    assert [r["attainable_tflops"] for r in roof_cases]==[30.,300.,300.]
    kv=definitions(cells["kv"],[4,13],["kv_cache_bytes","contiguous_reserved_tokens","paged_reserved_tokens"])
    kv_bytes=[kv["kv_cache_bytes"](4096,32,h,128,2) for h in (32,8,1)]
    assert kv_bytes==[2**31,2**29,2**26]
    slots=[]
    for lengths,block in [([64,96,128,320,512],128),([17,17],16)]:
        slots.append(dict(lengths=lengths,block=block,valid=sum(lengths),contiguous=kv["contiguous_reserved_tokens"](lengths,max(lengths)),
                          paged=kv["paged_reserved_tokens"](lengths,block)))
    assert [(r["contiguous"],r["paged"]) for r in slots]==[(2560,1280),(34,64)]
    return dict(commit=manifest["commit"],origins=origins,torch=str(torch.__version__),numpy=np.__version__,
                tensors=[describe(t) for t in tensors],logical_bytes=logical,unique_storage_bytes=unique,
                first_after_numpy_change=first,parameter_counts=counts,forward_estimate=fwd,training_estimate=train,
                roofline=roof_cases,kv_bytes=kv_bytes,slots=slots,scope="CPU tensors and source-defined arithmetic. No hardware throughput or KV allocation measured here.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    data=run()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+"\n").encode())
    print(data["parameter_counts"],data["unique_storage_bytes"],data["slots"])
