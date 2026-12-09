"""Produce reader data from all test prompts, with no cherry-picking or new inference."""
import json
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

LAB = ROOT/"labs/29-gpt-early/mod7"
sys.path.insert(0,str(LAB))
import review


if __name__ == "__main__":
    assert __debug__
    plan = read(LAB/"frozen/plan.json")
    ref = LAB/"reference"
    report = review.review(ref)
    rows = {}
    tasks = plan["test"]
    for seed in report["seeds"]:
        for mode,k,split,a,b,q,ids,y,logits in read(ref/str(seed)/"scores.json"):
            if split!="test":
                continue
            i = tasks.index([a,b])*7 + q
            by_mode = rows.setdefault(i,dict(a=a,b=b,q=q,answer=y,cases={}))["cases"]
            item = by_mode.setdefault(mode+str(k),dict(ids=ids,answers=[]))
            assert item["ids"]==ids and rows[i]["answer"]==y
            item["answers"].append(logits.index(max(logits)))
    assert set(rows)==set(range(42))
    for m in report["split_metrics"]:
        if m["split"]!="test":
            continue
        key = m["mode"]+str(m["k"])
        for i,s in enumerate(m["by_seed"]):
            assert sum(r["cases"][key]["answers"][i]==r["answer"] for r in rows.values())==s["hits"]
    dataset = ROOT/"docs/.vitepress/theme/data/mod7-test.json"
    dataset.write_bytes((json.dumps(dict(seeds=report["seeds"],questions=[rows[i] for i in range(42)]),
                                   separators=(",",":"))+"\n").encode())
    details = dict(dataset_sha256=digest(dataset),runs=[read(ref/str(s)/"receipt.json") for s in report["seeds"]],
                   baselines=report["baselines"],metrics=report["split_metrics"],
                   tasks=[r for r in report["task_metrics"] if r["split"]=="test"])
    write(HERE/"gpt-protocols-results.json",details)
    clean = [r for r in details["tasks"] if r["mode"]=="clean" and r["k"]==4]
    print("K4 hits per task across five seeds",[(a,b,sum(r["hits"] for r in clean if [r["a"],r["b"]]==[a,b]))
                                                for a,b in tasks])
    for key in ("clean2","clean4","reverse4","rotate_y4"):
        print(key,rows[0]["cases"][key])
