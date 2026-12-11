"""Verify this particular 20-row record from the old PNGs without loading a model."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image

from inspect_views import HERE, READING, read, verify

NAME = "smolvlm-cross-20261211"


def check_tensor(row, name, values):
    expected = row["tensors"][name]
    assert list(values.shape) == expected["shape"], name
    assert "torch."+values.dtype.name == expected["dtype"], name
    assert sha256(values.tobytes()).hexdigest() == expected["sha256"], name


def compare(run=None):
    assert verify()["images"] == 20
    plan_file = READING/(NAME+"-plan.json")
    plan = read(plan_file)
    saved = read(READING/(NAME+".json"))
    data = read(run) if run else saved
    assert data["plan"] == sha256(plan_file.read_bytes()).hexdigest()
    assert data["runner"] == sha256((READING/(NAME+".py")).read_bytes()).hexdigest()
    for key, field in [("base_plan","base_sha256"),("baseline","baseline_sha256")]:
        assert sha256((READING/plan[key]).read_bytes()).hexdigest() == plan[field]
    prior = read(READING/plan["baseline"])
    for field in ("torch","transformers","cpu_threads","model_manifest","prompt"):
        assert prior[field]==data[field]
    assert data["baseline_conflicts"]==[]
    by_id = {(r["case"],r["mode"]):r for r in data["rows"]}
    cases = read(READING/plan["base_plan"])["cases"]
    names = [v["name"] for v in plan["modes"]]
    assert len(cases)==4 and len(names)==5 and len(by_id)==len(data["rows"])==20
    for old in prior["rows"]:
        r = by_id[old["case"],old["mode"]]
        assert all(r[k]==v for k,v in old.items())
    scores = {name:[] for name in names}
    differences = []
    for i,case in enumerate(cases):
        def frame(suffix):
            with Image.open(HERE/"images"/f"case-{i}-{suffix}.png") as im:
                return np.array(im)
        single = frame("global-0")
        left,right,final = [frame(f"tiles-{j}") for j in range(3)]
        views = {"global":[single],"small_split":[single],"large_global":[final],
                 "tiles":[left,right,final],"repeat":[final]*3}
        simple = by_id[i,"global"]["input_ids"]
        extra = [49189,49153]+[49190]*64+[49189,49154]+[49190]*64+[1116]
        assert len(simple)==89 and simple[3:70]==[49189,49152]+[49190]*64+[49189]
        for mode in names:
            row = by_id[i,mode]
            assert row["reference"]==case["reference"] and row["rgb"]==case["rgb_sha256"]
            items = views[mode]
            n = len(items)
            assert row["views"] == [sha256(im.tobytes()).hexdigest() for im in items]
            # Round each rescaled value to float32 before centering and scaling.
            packed = np.stack(items).transpose(0,3,1,2)
            normalized = ((packed / 255).astype("<f4") - 0.5) / 0.5
            check_tensor(row,"pixel_values",normalized[None])
            check_tensor(row,"pixel_attention_mask",np.ones((1,n,512,512),dtype="<i8"))
            ids = simple if n==1 else simple[:3]+extra+simple[3:]
            check_tensor(row,"input_ids",np.array([ids],dtype="<i8"))
            check_tensor(row,"attention_mask",np.ones((1,len(ids)),dtype="<i8"))
            assert row["input_ids"]==ids and row["input_length"]==len(ids)
            assert row["image_tokens"]==64*n and row["connector"]==dict(before=[n,1024,768],after=[n,64,576])
            assert row["pixels"]==[1,n,3,512,512] and row["pixel_mask"]==[1,n,512,512]
            assert row["valid_image_pixels"]==[[512*512]*n]
            assert row["before_intervention"]==by_id[i,"tiles" if mode=="repeat" else mode]["tensors"]["pixel_values"]
            digit = {32:"0",33:"1",36:"4"}[row["new_tokens"][1]]
            assert row["new_tokens"]==[216,32+int(digit),49279] and row["eos"]
            assert row["answer"]==digit and row["raw"]==f" {digit} <end_of_utterance>"
            assert row["exact"]==(digit==str(case["reference"]))
            scores[mode].append(digit)
        for a,b in plan["pairs"]:
            x,y = by_id[i,a],by_id[i,b]
            # Compare the three bytes at each location together, counting a changed pixel once.
            rgb = np.dtype("V3")
            changes = int(np.count_nonzero(views[a][-1].view(rgb) != views[b][-1].view(rgb)))
            differences.append(dict(case=i,pair=[a,b],changed_global_pixels=changes,
                changed_inputs=sorted(k for k in x["tensors"] if x["tensors"][k]!=y["tensors"][k]),
                changed_tokens=x["new_tokens"]!=y["new_tokens"],changed=x["answer"]!=y["answer"],
                gained=not x["exact"] and y["exact"],lost=x["exact"] and not y["exact"]))
    assert data["differences"]==differences
    return dict(answers=scores, matches={k:sum(by_id[i,k]["exact"] for i in range(4)) for k in names},
                global_pixel_changes=[d["changed_global_pixels"] for d in differences if d["pair"]==["global","large_global"]],
                recovered_tensors=len(by_id)*4, same_rows_as_frozen=data["rows"]==saved["rows"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",type=Path,help="Check a new run against the fixed exercise")
    print(json.dumps(compare(parser.parse_args().run),indent=2))
