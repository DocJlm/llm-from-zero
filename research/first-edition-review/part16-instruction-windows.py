"""Replay the 20 frozen Lab102 windows on its small random Qwen2-VL graph."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import torch
from transformers import Qwen2VLConfig, Qwen2VLForConditionalGeneration

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT/"labs/102-multimodal-instruction"
sys.path.insert(0,str(LAB))
from check_tiny_model import model_digest, model_inputs
from training_math import per_token_logps


def read(path):
    return json.loads(path.read_bytes())


def write(path,obj):
    path.write_bytes((json.dumps(obj,indent=2,allow_nan=False)+"\n").encode())


def prepare():
    plan=read(LAB/"training-plan-v1.json")
    base=LAB/"results/model-inputs-v3"
    fixed=read(LAB/"tiny-spec-v1.json")
    assert hashlib.sha256((base/"manifest.json").read_bytes()).hexdigest()==fixed["prepared_manifest_sha256"]
    hashes={r["path"]:r["sha256"] for r in read(base/"manifest.json")["files"]}
    groups=read(LAB/"inputs-v1/splits.json")
    tiny=LAB/"results/tiny-model-v1"
    for entry in read(tiny/"manifest.json")["files"]:
        if Path(entry["path"]).name in {"token-map.json","config.json","random-reference.pt"}:
            assert hashlib.sha256((ROOT/entry["path"]).read_bytes()).hexdigest()==entry["sha256"]
    original={int(k):v for k,v in read(tiny/"token-map.json").items()}
    rows={}
    for p in sorted((base/"solo").glob("*/arrays.npz")):
        assert hashlib.sha256(p.read_bytes()).hexdigest()==hashes[p.relative_to(ROOT).as_posix()]
        with np.load(p,allow_pickle=False) as z:
            rows[p.parent.name]={k:z[k].copy() for k in z.files}
    train={k for k in rows if groups[k.split("-")[0]]=="train"}
    assert train==set(plan["training_ids"])
    seen={int(v) for k in train for v in rows[k]["input_ids"].ravel()}
    for token in sorted(seen-original.keys()):
        original[token]=len(original)
    assert len(original)<=fixed["vocab_size"] and len(set(original.values()))==len(original)
    for row in rows.values():
        for k in ("input_ids","labels_last_assistant","labels_all_assistant"):
            a=row[k]
            row[k]=np.array([original[int(x)] if x!=-100 else -100 for x in a.ravel()],dtype="int64").reshape(a.shape)
    return plan,rows,groups,original


def run(out):
    plan,rows,groups,mapping=prepare()
    out.mkdir(parents=True,exist_ok=False)
    torch.set_num_threads(1)
    torch.manual_seed(1606)
    tiny=LAB/"results/tiny-model-v1"
    cfg=Qwen2VLConfig.from_pretrained(tiny,local_files_only=True)
    for c in (cfg,cfg.vision_config,cfg.text_config):c._attn_implementation="eager"
    initial=Qwen2VLForConditionalGeneration(cfg).float().eval()
    initial.load_state_dict(torch.load(tiny/"random-reference.pt",map_location="cpu",weights_only=True),strict=True)
    initial.requires_grad_(False)
    initial.model.visual.merger.requires_grad_(True)
    write(out/"token-map.json",mapping)
    def optimizer(model):
        return torch.optim.AdamW(model.model.visual.merger.parameters(),lr=1e-4,weight_decay=0)
    def loss(model,key,mode):
        row=rows[key]
        labels=torch.from_numpy(row["labels_"+mode])
        logits=model(**model_inputs(row),use_cache=False).logits
        return -per_token_logps(logits,labels).sum(),int(labels[:,1:].ne(-100).sum())
    @torch.no_grad()
    def evaluate(model):
        result={}
        for key in rows:
            # Both training arms are evaluated on an identical last-turn target.
            nll,n=loss(model,key,"last_assistant")
            result[key]=dict(split=groups[key.split("-")[0]],tokens=n,nll=nll.item())
        return result
    before=evaluate(initial)
    report=dict(initial=model_digest(initial),torch=torch.__version__,optimizer="AdamW",lr=1e-4,
                original_ids=len(mapping),total_parameters=sum(p.numel() for p in initial.parameters()),
                trainable=sum(p.numel() for p in initial.parameters() if p.requires_grad),
                device="CPU FP32, eager, 1 thread",pretrained=False,before=before,arms={})
    for mode in ("last_assistant","all_assistant"):
        model=deepcopy(initial)
        opt=optimizer(model)
        def step(window):
            opt.zero_grad(set_to_none=True)
            denom=window["targets"][mode]
            sums=[]
            for key in window["draw_order"]:
                nll,n=loss(model,key,mode)
                if nll.requires_grad:(nll/denom).backward()
                sums.append(dict(id=key,tokens=n,nll=nll.item()))
            assert sum(r["tokens"] for r in sums)==denom
            norm=torch.nn.utils.clip_grad_norm_(model.model.visual.merger.parameters(),1.0,error_if_nonfinite=True)
            opt.step()
            return dict(update=window["update"],targets=denom,mean_nll=sum(r["nll"] for r in sums)/denom,
                        gradient_norm=float(norm),microbatches=sums)
        windows=[]
        checkpoint=out/(mode+"-step10.pt")
        for w in plan["windows"]:
            windows.append(step(w))
            if w["update"]==10:
                torch.save(dict(merger=model.model.visual.merger.state_dict(),optimizer=opt.state_dict(),cursor=10),checkpoint)
        final=model_digest(model)
        after=evaluate(model)
        assert all(torch.equal(p,dict(initial.named_parameters())[k]) for k,p in model.named_parameters() if not p.requires_grad)
        state=torch.load(checkpoint,map_location="cpu",weights_only=True)
        model=deepcopy(initial)
        model.model.visual.merger.load_state_dict(state["merger"])
        opt=optimizer(model)
        opt.load_state_dict(state["optimizer"])
        replay=[step(w) for w in plan["windows"][state["cursor"]:]]
        assert replay==windows[10:] and model_digest(model)==final and final!=report["initial"]
        report["arms"][mode]=dict(windows=windows,after=after,final=final,resumed_steps=len(replay),
                                  checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest())
    write(out/"training.json",report)
    print("20 updates in each arm and both resumed tails verified")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
