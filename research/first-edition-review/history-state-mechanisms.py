"""Compare the book's small exercises with the pinned upstream CPU functions."""
from importlib import import_module
import json
from pathlib import Path
import runpy
import sys

import torch
from part17_reader_zip import ROOT, HERE, read, write

sys.path.insert(0,str(ROOT/"research/reading"))


def block_cases():
    ds=import_module("deepseek-cache-20261211")
    upstream=read(ROOT/"research/manifests/deepseek-cache-20261211.json")["models"][-1]
    select=ds.functions(upstream,["select_candidate_blocks"])["select_candidate_blocks"]
    lab=runpy.run_path(str(ROOT/"labs/14-deepseek-mechanisms/shared_history.py"))
    rows=[]
    for n in range(1,8):
        for budget in range(1,4):
            logits=torch.tensor([float(v) if i<n else -torch.inf for i,v in enumerate(lab["FIRST"])]).view(1,1,-1)
            mask=select(logits,n,budget,2)[0,0].tolist()
            actual=lab["trace"](n,budget)
            positions=[i for i,keep in enumerate(mask) if keep]
            assert actual["mask_slots"]==positions
            assert actual["reachable"]==[i for i in positions if i<n]
            unpinned=lab["trace"](n,budget,False)
            blocks={i//2 for i in range(n)}
            ranked=sorted(blocks,key=lambda b:max(logits[0,0,2*b:2*b+2]).item(),reverse=True)
            assert unpinned["blocks"]==sorted(ranked[:budget])
            rows.append(dict(visible=n,budget=budget,pinned=actual,unpin=unpinned))
    prior=read(ROOT/"research/reading/deepseek-cache-20261211.json")
    for length,data in prior["global_storage_arithmetic"].items():
        assert lab["global_bytes"](int(length))==data["packed_bytes"]
    return rows


def gate_cases():
    import ast
    qwen=import_module("qwen-hybrid-20261211")
    lab=runpy.run_path(str(ROOT/"labs/24-qwen3/carry_state.py"))
    manifest=read(qwen.SOURCE)
    research_weights,_=qwen.read_gates(manifest["models"][0])
    reader_weights=lab["checkpoint"](ROOT/".references/qwen-reader-gates-20261211")
    source=qwen.verified(qwen.CACHE/"modeling_qwen3_5.py",manifest["reference_code"])
    node,=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=="torch_recurrent_gated_delta_rule"]
    node.decorator_list=[]
    scope=dict(torch=torch)
    exec(compile(ast.Module(body=[node],type_ignores=[]),manifest["reference_code"]["url"],"exec"),scope)
    x=torch.zeros(1,5,1024)
    x[0,:,0]=torch.tensor(lab["INPUT"])
    a=x@research_weights["in_proj_a.weight"].T
    b=x@research_weights["in_proj_b.weight"].T
    g=-research_weights["A_log"].exp()*torch.nn.functional.softplus(a+research_weights["dt_bias"])
    keys=[[1.,0.] if axis==0 else [0.,1.] for axis,_,_ in lab["STEPS"]]
    values=[v for _,v,_ in lab["STEPS"]]
    queries=[q for _,_,q in lab["STEPS"]]
    q,k,v=[torch.tensor(rows,dtype=torch.float32).reshape(1,5,1,2).expand(1,5,16,2).contiguous() for rows in (queries,keys,values)]
    out,state=scope[node.name](q,k,v,g,b.sigmoid(),None,True)
    head_results=[lab["run_head"](h,reader_weights,0,5) for h in range(16)]
    ys=torch.tensor([r[0] for r in head_results],dtype=torch.float64).transpose(0,1)
    ss=torch.tensor([r[1] for r in head_results],dtype=torch.float64)
    errors=[(ys-out[0]).abs().max().item(),(ss-state[0]).abs().max().item()]
    assert max(errors)<3e-6
    return dict(output_coordinates=ys.numel(),final_coordinates=ss.numel(),max_errors=errors,
                continuation=lab["trained"](reader_weights),torch=torch.__version__,scope="Trained gates only; synthetic keys, values and queries.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    torch.set_num_threads(1)
    report=dict(block_cases=block_cases(),gate_cases=gate_cases())
    write(HERE/"history-state-mechanisms.json",report)
    print(len(report["block_cases"]),report["gate_cases"],flush=True)
