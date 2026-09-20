"""Root review on new inputs, separate from the author's immutable Lab53 packet."""
import copy
import hashlib
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/53-low-rank-adaptation"))
import adaptation as lab
import quantization as q
import torch


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def check_freeze(name, keys):
    path = ROOT / "research/reading" / name
    packet = json.loads(path.read_text(encoding="utf-8"))
    counts = {}
    for key in keys:
        for entry in packet[key]:
            actual = identity(ROOT / entry["path"])
            assert actual == {k: entry[k] for k in actual}, entry["path"]
        counts[key] = len(packet[key])
    return {"manifest": identity(path), "verified": counts}


def scalar_loss(st, labels, scale, masks):
    # Independent loops, no author's scalar forward or backward.
    total = []
    logits = []
    for row, x in enumerate(st["X"]):
        z = []
        for j in range(4):
            base = math.fsum(st["W1"][j][k] * x[k] for k in range(4))
            delta = math.fsum(st["A1"][0][k] * x[k] * masks[0][row][k] for k in range(4))
            z.append(max(0., base + st["b1"][j] + scale[0] * st["B1"][j][0] * delta))
        scores = []
        for j in range(3):
            base = math.fsum(st["W2"][j][k] * z[k] for k in range(4))
            delta = math.fsum(st["B2"][j][a] * math.fsum(
                st["A2"][a][k] * z[k] * masks[1][row][k] for k in range(4)) for a in range(2))
            scores.append(base + st["b2"][j] + scale[1] * delta)
        logits.append(scores)
        if labels[row] != -100:
            mx = max(scores)
            total.append(mx + math.log(math.fsum(math.exp(v-mx) for v in scores)) - scores[labels[row]])
    return math.fsum(total)/len(total), logits


def map_values(values, fn):
    return [map_values(v, fn) for v in values] if isinstance(values, list) else fn(values)


def flatten(v):
    return [x for child in v for x in flatten(child)] if isinstance(v, list) else [v]


def shifted(values, direction, factor):
    if isinstance(values, list):
        return [shifted(v,d,factor) for v,d in zip(values,direction,strict=True)]
    return values+factor*direction


def main():
    torch.set_num_threads(1)
    freezes = [check_freeze("adaptation-lab-freeze.json", ["files"]),
               check_freeze("domain-adaptation-primary-freeze.json", ["artifacts", "sources"])]
    rng = random.Random(530920)
    f = lab.fixture()
    checks = []
    for trial in range(2):
        state = {k: map_values(v, lambda _: rng.uniform(-.8,.8))
                 for k,v in lab.values(f,"diagnostic").items()}
        labels = [2,-100,0,1,-100,2] if trial == 0 else [-100,0,2,-100,1,0]
        scale = [.7,2.3] if trial == 0 else [1.9,.4]
        for mode in ("float", "dropout", "nf4", "nf4_dq"):
            st = copy.deepcopy(state)
            masks = [[[1.]*4 for _ in range(6)] for _ in range(2)]
            keys = list(lab.ALL)
            if mode == "dropout":
                masks = [[[0. if rng.random()<.4 else 1/.6 for _ in range(4)] for _ in range(6)] for _ in range(2)]
            if mode.startswith("nf4"):
                for key in ("W1","W2"):
                    st[key] = q.dequantize(q.quantize(st[key],f["nf4"]["codes"],4,mode=="nf4_dq",3)).tolist()
                keys = ["X", *lab.ADAPTER]
            actual = lab.grad_run(st,labels,scale,keys,masks)
            expected, scores = scalar_loss(st,labels,scale,masks)
            assert abs(actual["loss"]-expected)<2e-13
            assert max(abs(a-b) for a,b in zip(flatten(scores),flatten(actual["logits"]),strict=True))<2e-13
            margin = min(abs(v) for v in flatten(actual["preactivation"]))
            assert margin>1e-4, (trial,mode,margin)
            errs = []
            for key in keys:
                direction = map_values(st[key],lambda _:rng.uniform(-1,1))
                plus,minus = copy.deepcopy(st),copy.deepcopy(st)
                plus[key],minus[key] = shifted(st[key],direction,1e-6),shifted(st[key],direction,-1e-6)
                fd = (scalar_loss(plus,labels,scale,masks)[0]-scalar_loss(minus,labels,scale,masks)[0])/2e-6
                dot = math.fsum(a*b for a,b in zip(flatten(actual["gradients"][key]),flatten(direction),strict=True))
                errs.append(abs(fd-dot))
                assert abs(fd-dot)<2e-8,(trial,mode,key,fd,dot)
            for row,label in enumerate(labels):
                if label == -100:
                    assert actual["gradients"]["X"][row] == [0.]*4
            checks.append({"trial":trial,"mode":mode,"directions":len(keys),"max_fd_error":max(errs),
                           "relu_margin":margin,"valid_labels":sum(v!=-100 for v in labels)})
    # A new odd-length grouped quantization input; zero blocks and both tail levels.
    values = [0. if i//17 in (0,3) else rng.uniform(-3.,3.) for i in range(131)]
    table = f["nf4"]["codes"]
    codes,scales = [],[]
    for start in range(0,len(values),17):
        block = values[start:start+17]
        a=max(map(abs,block));scales.append(a)
        codes.extend(min(range(16),key=lambda j:(abs((v/a if a else 0.)-table[j]),j)) for v in block)
    plain=q.quantize(values,table,17)
    dq=q.quantize(values,table,17,True,3)
    assert q.unpack(plain["packed"],131)==codes==q.unpack(dq["packed"],131)
    assert plain["scales"]==scales
    assert len(dq["scale_state"]["codes"])==8 and len(dq["scale_state"]["scales"])==3
    plain_values=[scales[i//17]*table[c] for i,c in enumerate(codes)]
    assert q.dequantize(plain).tolist()==plain_values
    z=dq["scale_state"]
    secondary=[z["offset"]+z["scales"][i//3]*z["codebook"][c] for i,c in enumerate(z["codes"])]
    double_values=[secondary[i//17]*table[c] for i,c in enumerate(codes)]
    assert q.dequantize(dq).tolist()==double_values
    e1=[b-a for a,b in zip(values,plain_values,strict=True)]
    e2=[b-a for a,b in zip(plain_values,double_values,strict=True)]
    residual=math.fsum((a+b)**2-a*a-b*b-2*a*b for a,b in zip(e1,e2,strict=True))/131
    assert abs(residual)<1e-15
    result={"date":"2026-09-20","status":"passed","seed":530920,"freezes":freezes,
            "new_gradient_cases":checks,"direction_count":sum(c["directions"] for c in checks),
            "max_fd_error":max(c["max_fd_error"] for c in checks),
            "new_quantization":{"elements":131,"first_block":17,"second_block":3,
                                "first_scales":8,"second_scales":3,"zero_blocks":[0,3],
                                "odd_tail":True,"error_identity_residual":residual},
            "scope":"New scalar forward/directional derivatives, different labels/scales/dropout and NF4 grouping; no training quality or memory benchmark."}
    out=ROOT/"research/reading/adaptation-root-check.json"
    with out.open("x",encoding="utf-8",newline="\n") as h:
        json.dump(result,h,ensure_ascii=False,indent=2);h.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("freezes","new_gradient_cases")},ensure_ascii=False,indent=2))


if __name__=="__main__":main()
