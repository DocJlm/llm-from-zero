"""Recount saved CPU probes and test their evidence bindings using only the standard library."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

LAB = Path(__file__).resolve().parent
ROOT = LAB.parents[1]
DEFAULT = ROOT/"research/first-edition-review/part16-lab110/probe-v1"
BASE = "D64-L4-P2"
PATTERNS = {"":[2,14,54],"-random-mod":[2,54,54],"-random-head":[14,54,54],"-random-both":[54,54,54]}


def read(path):
    return json.loads(path.read_bytes())


def match(path,checksum):
    if sha256(path.read_bytes()).hexdigest()!=checksum:
        raise ValueError(f"Hash mismatch: {path.name}")


def verify(path):
    if not __debug__:
        raise RuntimeError("Run without -O")
    record = read(path/"manifest.json")
    assert record["status"]=="complete" and not record["runtime_gate_satisfied"] and record["registered_jobs"]==0
    assert set(record["files"])=={"controls.json","environment.json","gradients.json","layouts.json"}
    for name,h in record["files"].items():
        match(path/name,h)
    for name,h in record["source_hashes"].items():
        match(LAB/name,h)
    source = read(LAB/"b-artifact-contract-v1.json")
    assert {r["path"]:r["sha256"] for r in source["sources"]}==record["contract_inputs"]
    for name,h in record["contract_inputs"].items():
        match(ROOT/name,h)
    for row in read(LAB/"results/materials-first-v1/report.json")["artifacts"]:
        if Path(row["path"]).name in ("train.npy","train.jsonl"):
            match(ROOT/row["path"],row["sha256"])
    layout = read(LAB/"b-layout-v1.json")
    planned = {"AE":layout["first_stage"],**{r["id"]:r["layout"] for r in layout["models"]}}
    actual = read(path/"layouts.json")
    assert len(actual)==record["models"]==16 and set(actual)==set(planned)
    gradients = 0
    for name,model in actual.items():
        variables = model["variables"]
        specs = {r["name"]:r for r in planned[name]["variables"]}
        assert variables.keys()==specs.keys() and model["reload_identical"]
        assert all(v["shape"]==specs[k]["shape"] and v["init"]==specs[k]["init"] for k,v in variables.items())
        for flag,label in ((True,"parameters"),(False,"fixed_values")):
            assert sum(math.prod(v["shape"]) for k,v in variables.items() if specs[k]["trainable"]==flag)==model[label]
        assert sum(model["operations"].values())==model["per_image_macs"]==planned[name]["principal_forward_macs_per_sample"]
        grad = {k:v["gradient_l2"] for k,v in variables.items() if "gradient_l2" in v}
        assert set(grad)=={k for k,v in specs.items() if v["trainable"]}
        assert all(math.isfinite(n) and n>=0 for n in grad.values())
        assert math.isclose(math.hypot(*grad.values()),model["preclip_l2"],rel_tol=2e-6)
        assert len(grad)==model["gradients"] and model["nonzero_gradients"]==sum(n>0 for n in grad.values())
        gradients += len(grad)
    assert gradients==record["gradients"]==930
    base_trainable = {v["name"] for v in planned[BASE]["variables"] if v["trainable"]}
    head = {"final.head.weight","final.head.bias"}
    opened = {k for k in base_trainable if k.startswith(("final.","patch.")) or ".modulation." in k}
    sets = {2:head,14:opened,54:base_trainable}
    assert all(n==len(items) for n,items in sets.items())
    report = read(path/"gradients.json")
    groups = {(g["seed"],g["model"]):g for g in report["records"]}
    assert len(groups)==len(report["records"])==12 and report["training_jobs"]==0
    checks = 0
    for seed in (101,202,303):
        for suffix,pattern in PATTERNS.items():
            run = groups[seed,BASE+suffix]
            assert run["updates"]==2 and len(run["steps"])==3
            for i,(step,n) in enumerate(zip(run["steps"],pattern,strict=True)):
                assert step["backward"]==i+1 and step["updates_before"]==i
                assert step["nonzero"]==len(step["nonzero_names"])==n
                assert set(step["nonzero_names"])==sets[n]
                assert 0<=step["manual_head_max_error"]<1e-6
                g = step["gradients"]
                assert all(math.isfinite(v) and v>=0 for v in g.values())
                assert g["head"]>0 and (g["attn_gate"]>0)==(n>2)
                assert (g["qkv"]>0)==(n==54) and (g["mlp"]>0)==(n==54)
                checks += 1
    assert report["backward_passes"]==checks and report["optimizer_updates"]==record["diagnostic_updates"]==24
    controls = read(path/"controls.json")
    assert controls["guided_channel_probe"]=={"LAT":[5,10,15,20],"PIX":[5,10,15]}
    assert controls["clipped_epsilon_recomputed"] and len(set(controls["rejected"]))==11
    for length in (16,64):
        assert controls["ddim_times"][str(length)]==[1+255*i//(length-1) for i in range(length-1,-1,-1)]+[0]
    return {"mode":"read_saved_evidence","models_checked":len(actual),"gradient_tensors":gradients,
            "backward_records":checks,"patterns":{BASE+k:v for k,v in PATTERNS.items()},"new_updates":0}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report",type=Path,default=DEFAULT)
    print(json.dumps(verify(parser.parse_args().report),indent=2))
