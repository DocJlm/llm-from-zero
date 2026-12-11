"""Exercise only reviewed lines from Datawhale Happy-LLM chapter 5 and its paired code."""
from hashlib import sha1, sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import dedent
from types import SimpleNamespace

import numpy as np
import torch
from torch.nn import functional as F

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/".references/datawhalechina/happy-llm"
PLAN=ROOT/"research/manifests/datawhalechina--happy-llm.json"
CH5="docs/chapter5/"
LESSON=CH5+"第五章 动手搭建大模型.md"


def run():
    torch.set_num_threads(1)
    manifest=json.loads(PLAN.read_bytes())
    assert manifest["commit"]=="1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96"
    paths={r["path"]:r for r in manifest["files"]}
    files={}
    def fragment(path,a,b):
        file=path if path in (LESSON,"LICENSE.txt") else CH5+"code/"+path
        raw=(BASE/file).read_bytes()
        blob=sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
        assert paths[file]["blob_sha"]==blob
        start=files.setdefault(file,dict(blob=blob,sha256=sha256(raw).hexdigest(),lines=[]))
        start["lines"].append([a,b])
        lines=raw.decode("utf-8-sig").splitlines()
        assert 0<a<=b<=len(lines)
        return dedent("\n".join(lines[a-1:b]))
    license_line=fragment("LICENSE.txt",1,1)
    env=dict(json=json,torch=torch,np=np,Dataset=torch.utils.data.Dataset)
    exec(fragment("dataset.py",10,119),env)
    code=compile(fragment("k_model.py",437,445),"loss head","exec")
    text=compile(fragment(LESSON,597,597),"chapter loss head","exec")
    reductions={}
    boundaries={}
    for title,path,start,end,test in [
        ("chapter_pretrain",LESSON,1572,1576,1582),("chapter_sft",LESSON,1866,1868,1874),
        ("pretrain","ddp_pretrain.py",103,107,113),("sft","ddp_sft_full.py",67,69,75)]:
        reductions[title]=compile(fragment(path,start,end),title,"exec")
        line=fragment(path,test,test).strip()
        assert line.startswith("if ") and line.endswith(":")
        boundaries[title]=compile(line[3:-1],title,"eval")

    # Tokenizer test double. Only the assistant delimiter, padding and end IDs matter.
    class Tokens:
        bos_token="^"
        pad_token_id=0
        eos_token_id=4
        def apply_chat_template(self,sample,tokenize,add_generation_prompt):
            assert not tokenize and not add_generation_prompt
            return sample["text"]
        def __call__(self,s):
            if s=="<|im_start|>assistant\n":
                return {"input_ids":[8,9]}
            return SimpleNamespace(data={"input_ids":{"^": [1],"^short":[1,2],"^long":[1,2,3,4],
                "whole":[1,8,9,5,6,4],"two":[1,8,9,5,4,8,9,6,4]}[s]})
    masks={}
    with TemporaryDirectory() as temp:
        for kind,examples in [("PretrainDataset",[("",5),("short",5),("long",5)]),
                              ("SFTDataset",[("whole",6),("whole",5),("two",9),("two",8)])]:
            for key,n in examples:
                f=Path(temp)/"row.jsonl"
                f.write_text(json.dumps({"text":key})+"\n",encoding="utf8")
                data=env[kind](str(f),Tokens(),max_length=n)
                x,y,mask=data[0]
                masks[f"{kind}.{key}.{n}"]=dict(x=x.tolist(),y=y.tolist(),mask=mask.tolist(),valid=mask.sum().item())
    assert [r["valid"] for r in masks.values()]==[0,1,3,3,0,4,2]

    def reduce(which,losses,mask,k=2):
        scope=dict(torch=torch,out=SimpleNamespace(last_loss=losses),
                   args=SimpleNamespace(accumulation_steps=k),loss_mask=mask)
        exec(reductions[which],scope)
        return scope["loss"]

    heads={}
    for key,block in [("chapter",text),("script",code)]:
        record=[]
        for targets in [[1,0,2],[1,3,2]]:
            owner=SimpleNamespace(args=SimpleNamespace(pad_token_id=3))
            scope=dict(torch=torch,F=F,self=owner,logits=torch.zeros((3,4),dtype=torch.float64),
                       targets=torch.tensor(targets))
            exec(block,scope)
            record.append(owner.last_loss.tolist())
        heads[key]=record
    assert heads["chapter"][0][1]==heads["script"][1][1]==0
    assert heads["chapter"][1][1]==heads["script"][0][1]>0
    reports={}
    for title in reductions:
        values=torch.tensor([[1.,3.,5.],[7.,9.,11.]],dtype=torch.float64,requires_grad=True)
        flags=torch.tensor([[1,1,1],[1,0,0]])
        objective=sum(reduce(title,v,m) for v,m in zip(values,flags))
        objective.backward()
        pooled=(values*flags).sum()/flags.sum()
        zero=reduce(title,values[1],torch.zeros(3,dtype=torch.int64))
        steps=[i+1 for i in range(5) if eval(boundaries[title],dict(step=i,args=SimpleNamespace(accumulation_steps=2)))]
        assert steps==[2,4] and not torch.isfinite(zero)
        assert objective.item()==5 and pooled.item()==4 and values.grad.tolist()==[[1/6]*3,[1/2,0,0]]
        reports[title]=dict(two_batches=objective.item(),all_positions=pooled.item(),coefficients=values.grad.tolist(),
                            empty_finite=bool(torch.isfinite(zero)),update_boundaries_in_five=steps)
    return dict(commit=manifest["commit"],license_heading=license_line,files=files,torch=str(torch.__version__),
                masks=masks,pad_probe=heads,formulas=reports,
                scope="Isolated snippets on local synthetic data, not a full training run. Token IDs and loss vectors are fixtures.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    result=run()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(result["formulas"]["sft"])
