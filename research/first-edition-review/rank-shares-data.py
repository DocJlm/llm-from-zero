"""Only publish the measured rows used by the two interactive readers."""
from pathlib import Path
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

LAB=ROOT/"labs/193-microbatch-reduction"
sys.path.insert(0,str(LAB))
import rank_shares as rank

DATA=ROOT/"docs/.vitepress/theme/data"
PROBE=ROOT/"research/reading/probe-types-20261211.json"


def build():
    evidence=rank.verify(rank.SAVED)
    all_runs=read(rank.SAVED)
    presets=["11110000","11100001","11100011","01011101","11001100","11111111","00000000"]
    rows=[]
    for bits in presets:
        local,counts,ds=rank.coefficients(bits)
        row=dict(bits=bits,counts=local,rows=[])
        if ds:
            expected=rank.calculate(bits,rank.basis())
            for rule in rank.RULES:
                measured=all_runs["cases"][bits]["rules"][rule]
                row["rows"].append(dict(divisors=ds[rule],shares=expected["rules"][rule]["shares"],
                    early=[v[0] for v in measured["no_sync"]],first=measured["grad"][0]))
        else:
            assert bits in all_runs["skipped"]
        rows.append(row)
    cases=DATA/"rank-shares.json"
    write(cases,rows)
    stats=read(PROBE)
    outs={}
    for name in ("dev","test"):
        outs[name]={}
        for group,truth in stats["truth"][name].items():
            controls=stats["control"]
            scores=[truth]+[controls[str(seed)][name][group] for seed in (17,29)]
            assert all((s["positions"],s["types"])==(truth["positions"],truth["types"]) for s in scores)
            outs[name][group]=dict(positions=truth["positions"],types=truth["types"],
                by_type=[r["type_acc"] for r in scores],hits=[r["hits"] for r in scores])
    table=DATA/"probe-types.json"
    write(table,outs)
    return dict(measurement=digest(rank.SAVED),probe=digest(PROBE),views={p.name:digest(p) for p in (cases,table)},
                ddp=evidence,cases=len(rows),probe_groups=sum(len(t) for t in outs.values()))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=build()
    write(Path(__file__).with_suffix(".json"),report)
    print(report)
