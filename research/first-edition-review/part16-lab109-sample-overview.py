"""Tabulate paired slot transitions without pooling sample seeds or dropping misses."""
import json
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
REC=HERE/"part16-conditional-diffusion"


def read(path):
    return json.loads(path.read_bytes())


def summarize():
    outcomes={}
    pairs=[]
    counts=Counter()
    starts={}
    for route in ("PIX","AE","KL","VQ"):
        jobs=[f"S-{route}-101-n16-s{g}-r{r}" for r in (11,22) for g in (1,3)]
        jobs += [f"S-{route}-101-n64-s1-r11","Z-"+route]
        cases={}
        for name in jobs:
            folder=REC/"samples"/name
            report=read(folder/"report.json")
            plan=read(folder/"plan.json")
            checked=read(REC/"sample-checks"/(name+".json"))
            assert checked["slots"]==report["completed"]==report["planned"]==3072
            rows=[json.loads(line) for f in sorted(folder.glob("c*/slots.jsonl")) for line in f.read_bytes().splitlines()]
            assert [r["slot"] for r in rows]==list(range(3072))
            actual=[bool(r["matched"]) for r in rows]
            nearest=[bool(r["nearest"]) and not r["tied"] and r["nearest"].split("/")[1]==r["requested"] for r in rows]
            assert sum(actual)==checked["matched"]
            grouped={}
            for split in ("seen","holdout"):
                conditions=[r for r in report["condition_results"] if r["split"]==split]
                grouped[split]={k:sum(r[k] for r in conditions) for k in ("planned","completed","accepted","matched")}
                grouped[split]["passed_conditions"]=sum(r["passed"] for r in conditions)
            outcomes[name]=dict(planned=3072,accepted=report["accepted"],matched=report["matched"],nearest_match=sum(nearest),
                                passed_conditions=checked["passed_conditions"],split=grouped)
            cases[name]=(plan["initial_sha256"],actual,nearest)
            key=plan["start_family"]+"-"+str(plan["job"]["sampling_seed"])
            assert starts.setdefault(key,plan["initial_sha256"])==plan["initial_sha256"]
            for k in ("completed","finite","bounded","accepted","matched","completed_forward_calls","completed_branch_example_evals","completed_decoder_examples"):
                counts[k]+=report[k]
        comparisons=[(f"S-{route}-101-n16-s1-r{n}",f"S-{route}-101-n16-s3-r{n}") for n in (11,22)]
        comparisons.extend([(f"S-{route}-101-n16-s1-r11",f"S-{route}-101-n64-s1-r11"),("Z-"+route,f"S-{route}-101-n64-s1-r11")])
        for left,right in comparisons:
            a,b=cases[left],cases[right]
            assert a[0]==b[0]
            pair=dict(left=left,right=right,initial_sha256=a[0])
            for key,x,y in (("strict_match",a[1],b[1]),("nearest_match",a[2],b[2])):
                cells=Counter((i,j) for i,j in zip(x,y,strict=True))
                pair[key]=dict(neither=cells[False,False],lost=cells[True,False],gained=cells[False,True],
                               both=cells[True,True],net_count=sum(y)-sum(x))
                assert pair[key]["net_count"]==cells[False,True]-cells[True,False]
            pairs.append(pair)
    assert len(set(starts.values()))==len(starts)==4
    return dict(training_seed=101,trained_jobs=20,control_jobs=4,totals=dict(counts),start_hashes=starts,
                jobs=outcomes,paired_comparisons=pairs,
                scope="16 steps and guidance 1/3 at seeds 11/22; trained versus initial at 64 steps and guidance 1, seed 11")


if __name__=="__main__":
    results=summarize()
    (REC/"sample-summary.json").write_bytes((json.dumps(results,indent=2)+"\n").encode())
    print(results["totals"])
