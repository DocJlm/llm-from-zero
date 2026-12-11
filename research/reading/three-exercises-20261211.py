"""Recheck the release labels, two card criteria, analytic reward signs and KV counts."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from itertools import product
import json
from math import exp, log, sqrt
from pathlib import Path
from runpy import run_path

import torch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def policy():
    manifest=ROOT/"research/manifests/tulu3-ifeval-20261210.json"
    index=read(manifest)
    folder=ROOT/index["root"]
    original="Llama-3.1-Tulu-3-8B"
    update="Llama-3.1-Tulu-3.1-8B/README.md"
    used={}
    for k,v in index["sources"].items():
        if k.startswith("olmes/") or k==update or k.split("/")[0] in (original,original+"-RM"):
            file=folder/k
            assert digest(file)==v["sha256"]
            used[k]=v["sha256"]
    assert "from PPO to GRPO" in (folder/update).read_text("utf8")
    sizes=[]
    for name in (original,original+"-RM"):
        cfg=read(folder/name/"config.json")
        assert cfg["vocab_size"]==128264 and cfg["hidden_size"]==4096
        sizes.append(read(folder/name/"model.safetensors.index.json")["metadata"]["total_size"])
    assert sizes[0]-sizes[1]==(128264-1)*4096*2
    raw=import_module("tulu3-ifeval-20261210").record()
    assert json.loads(json.dumps(raw))==read(HERE/"tulu3-ifeval-20261210.json")
    pair=raw["rows"][1::-1]
    assert [r["answer"] for r in pair]==["receipt FIN","FIN\nreceipt"]
    assert pair[0]["doc"]["instruction_id_list"]==pair[1]["doc"]["instruction_id_list"]
    groups={}
    for mode in ("strict","loose"):
        rewards=[int(row["scores"]["prompt_level_"+mode+"_acc"]) for row in pair]
        groups[mode]=dict(rewards=rewards,centered=[r-sum(rewards)/2 for r in rewards])
    assert groups["strict"]["centered"]==[.5,-.5] and groups["loose"]["centered"]==[0.,0.]
    return dict(files=used,manifest=digest(manifest),sizes=sizes,difference=sizes[0]-sizes[1],
                answer_pair=groups)


def signs():
    folder=ROOT/"labs/129-glm45-reward-gradients"
    app=run_path(str(folder/"run.py"))
    data=app["load_case"](folder/"case-v1.json")
    source=next(r for r in data["cases"] if r["id"]=="length_conflict")
    boundary=log(1+sqrt(2))
    steps=sorted(set([k/16 for k in range(-128,129)]+[.4,.8,boundary]))
    errors=[]
    examples=[]
    for theta in steps:
        z=exp(theta)
        exact=[(2/(1+z*z)-1/(1+z))/4,(2/(1+z*z)-3/(1+z))/8]
        assert exact[1]<0
        if theta!=boundary:
            assert (exact[0]>0)==(theta<boundary)
        measured=[app["evaluate"](torch,source,k,theta,.1)["autograd_gradient"] for k in ("sequence","token")]
        errors.extend(abs(a-b) for a,b in zip(measured,exact))
        if theta in (0,.4,.8,boundary,1.):
            examples.append(dict(theta=theta,gradients=measured))
    checks=[]
    for case in data["cases"]:
        for rule in ("sequence","token"):
            a=app["evaluate"](torch,case,rule,0.,.1)
            assert a["objective_after"]>=a["objective_before"]-1e-15
            checks.append([case["id"],rule,a["autograd_gradient"]])
    assert max(errors)<1e-14
    return dict(source=digest(folder/"run.py"),case=digest(folder/"case-v1.json"),samples=len(steps),
                first=checks,examples=examples,zero=boundary,max_abs_error=max(errors))


def pages():
    manifest=ROOT/"research/manifests/minimax-m4-storage-20261211.json"
    archive=ROOT/".references/minimax-m4-storage-20261211"
    originals={r["path"]:r["sha256"] for r in read(manifest)["files"] if r["path"].endswith(".pdf")}
    for k,v in originals.items():
        assert digest(archive/k)==v
    m=import_module("minimax-m4-pages-20261211")
    result=m.run()
    assert json.loads(json.dumps(result))==read(HERE/"minimax-m4-pages-20261211.json")
    bytes_per=result["main_bytes_per_block"]
    assert bytes_per==4096 and result["index_bytes_per_block"]==288
    misses=[]
    for hits in range(129):
        chosen=set(range(128))
        cached=set(range(hits))
        needs=len(chosen-cached)
        assert needs==128-hits
        misses.append(needs*bytes_per)
    segmented=[]
    for switches in product([0,1],repeat=5):
        ends=[0]+[i+1 for i,s in enumerate(switches) if s]+[6]
        ns=[j-i for i,j in zip(ends,ends[1:])]
        pairs=sum((n+1)//2 for n in ns)
        assert pairs*2==6+sum(n%2 for n in ns)
        values=pairs*(56//28)*(84//28)
        assert values==sum(((k+1)//2)*((56//14)*(84//14)//4) for k in ns)
        segmented.append([ns,values])
    return dict(manifest=digest(manifest),sources=originals,reads=[r["reads"] for r in result["runs"]],
                hit_settings=len(misses),miss_bytes_at_96=misses[96],index_bytes_for_128=128*result["index_bytes_per_block"],
                segment_cases=segmented,histogram=Counter(v for _,v in segmented))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    torch.set_num_threads(1)
    report=dict(torch=str(torch.__version__),tulu=policy(),glm=signs(),m4=pages(),
                scope="Pinned sources and synthetic exercises only. No full model inference or training, GPU timing or score reproduction.")
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(report["tulu"]["answer_pair"],report["glm"]["examples"],report["m4"]["histogram"])
