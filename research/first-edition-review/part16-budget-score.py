"""Score every completed budget condition against the independently stored Lab101 targets."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/101-image-resolution"
sys.path.insert(0, str(LAB))
from score_predictions import score


def read(path):
    return json.loads(path.read_bytes())


def summarize(folder, partial):
    source = LAB/"model-inputs-v1"
    plan = read(folder/"plan.json")
    spec = read(source/"spec.json")
    requests = read(source/"requests.json")
    targets = read(source/"targets.json")
    budgets = spec["max_pixels"]
    inputs = LAB/"results/model-inputs-v1"
    cases = {(c["id"], c["budget"]):c for c in plan["cases"]}
    assert len(cases) == len(plan["cases"]) == len(requests)*len(budgets) == 48
    totals = {str(b):Counter(planned=0, eos=0, length=0, strict=0, normalized=0) for b in budgets}
    rows = []
    for req in requests:
        uid = req["id"]
        target = targets[uid]
        outputs = []
        for budget in budgets:
            case = cases[(uid,budget)]
            assert hashlib.sha256((inputs/case["path"]).read_bytes()).hexdigest() == case["sha256"]
            prompt = read((inputs/case["path"]).with_suffix(".json"))
            assert prompt["image_order"] == req["image_order"] and not prompt["generation_target_included"]
            out = dict(budget=budget, visual=prompt["visual_tokens"], input=prompt["input_tokens"])
            total = totals[str(budget)]
            total["planned"] += 1
            result = folder/f"{uid}-{budget}.json"
            if partial and not result.exists():
                outputs.append(out)
                continue
            raw = read(result)
            assert all(raw[k] == v for k,v in case.items())
            assert raw["prompt_tokens"] == prompt["input_tokens"]
            reason = raw["finish_reason"]
            assert reason in ("length","eos")
            judged = score(target,raw["answer"],"ok",reason)
            total.update([reason])
            for key in ("strict","normalized"):
                total[key] += int(judged.get(key,False))
            outputs.append(dict(out, answer=raw["answer"], raw=raw["raw_prediction"], finish=reason, score=judged))
        rows.append(dict(id=uid, images=req["image_order"], messages=req["messages"],
                         target=target["answer"], task=target["task"], outputs=outputs))
    return dict(revision=plan["revision"], dtype=plan["dtype"], max_new_tokens=32, totals=totals, rows=rows)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records", type=Path, default=Path(__file__).parent/"part16-connector-record/qwen")
    p.add_argument("--write", action="store_true", help="Create the derived score table next to the records")
    p.add_argument("--partial", action="store_true", help="Include verified input lengths for cases still awaiting output")
    args=p.parse_args()
    result=summarize(args.records,args.partial)
    path=args.records.parent/"budget-answers.json"
    if args.write:
        path.write_bytes((json.dumps(result, ensure_ascii=False, indent=2)+"\n").encode())
    else:
        assert result == read(path)
    print(json.dumps(result["totals"]))
