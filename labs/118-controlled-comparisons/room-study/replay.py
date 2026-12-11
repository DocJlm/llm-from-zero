"""Offline replay for the classroom lookup experiment. Reads only the fixed archives."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import sys

import collect as c
import protocol as p
import confirm

ROOT = p.HERE.parents[2]
DATA = ROOT/"research/reading/room-study-20261211"
PREFLIGHT = "64f9a0a8d223f9809daa7117f79c2ce14bc0a6c0388973590ca2514197692885"
SIGNS = {"00": 1, "10": -1, "01": -1, "11": 1}
FIELDS = ("success", "valid_code", "full", "mentions")


def counts(rows):
    return {code: dict(n=len(rows),
        delivered=sum(row[code]["delivered"] for row in rows),
        **{k:sum(row[code][k] for row in rows) for k in FIELDS}) for code in p.CODES}


def summarize(rows, weights):
    def average(field):
        return str(sum(w*r[field] for r, w in zip(rows, weights, strict=True)))
    assert sum(weights) == 1
    return {name:average(name) for name in ("at_B0","at_B1","contrast","lower","upper","A1_X0","A1_X1")}


def interval(row):
    observed = sum(sign*row[k]["success"] for k, sign in SIGNS.items())
    missing = [sign for k, sign in SIGNS.items() if not row[k]["delivered"]]
    return dict(contrast=observed, lower=observed+sum(min(0,s) for s in missing),
                upper=observed+sum(max(0,s) for s in missing))


def resources(r):
    attempts = sum(a["seconds"] for a in r["runs"])
    assert 0 < r["server_ready_seconds"] <= r["seconds"] - attempts
    return {k: round(v,6) for k,v in dict(window=r["seconds"],ready=r["server_ready_seconds"],
            attempts=attempts,other=r["seconds"]-attempts-r["server_ready_seconds"]).items()}


def check_controls(plan):
    index = {r["id"]:r for r in plan["cases"]}
    pairs = []
    assert len(index) == 84
    for r in index.values():
        assert r["input_tokens"] == len(r["ids"]) <= c.LIMIT["input_tokens"]
        if r["cell"][0] != "X":
            continue
        base = index[r["question"]+"-1"+r["cell"][1]]
        diff = [j for j,(a,b) in enumerate(zip(r["ids"],base["ids"],strict=True)) if a!=b]
        assert len(diff) == 2
        pairs.append(dict(control=r["id"],base=base["id"],different_ids=diff))
    assert len(pairs) == 28 and pairs == plan["length_controls"]
    for name, expected in plan["runtime"]["inputs"].items():
        assert c.sha(p.HERE/name) == expected


CONFIRMATION = "f6141ce8a4cfb46955abecd2bb4ed4d55de0875672f249b201fb023a5af122bf"


def replay():
    assert c.sha(DATA/"freeze.json") == confirm.PLAN
    assert c.sha(DATA/"development.json") == confirm.DEVELOPMENT
    assert c.sha(DATA/"confirmation.json") == CONFIRMATION
    assert c.sha(DATA/"preflight.json") == PREFLIGHT
    plan = p.read(DATA/"freeze.json")
    check_controls(plan)
    assert p.read(DATA/"preflight.json") == confirm.audit(DATA, plan)
    report = p.read(DATA/"confirmation.json")
    assert report["phase"] == "confirmation" and report["plan"] == confirm.PLAN
    assert report["development"] == confirm.DEVELOPMENT and report["preflight"] == PREFLIGHT
    assert report["collector"] == c.sha(Path(confirm.__file__))
    cases = [r for r in plan["cases"] if r["split"] == "confirmation"]
    runs = report["runs"]
    assert len(cases) == len(runs) == 72 and report["identity_ok"]
    assert list(confirm.copies(cases[0],runs[0]).values()) == report["identity_grades"] == [runs[0]["grade"]]*2
    assert report["passed"] is all(a["state"] == "delivered" for a in runs)
    table = {}
    for row, a in zip(cases, runs, strict=True):
        stop = confirm.check_response(row, a)
        group = table.setdefault(row["question"], {k:row[k] for k in ("question","parent","target","cite")})
        code = row["cell"]
        assert code not in group
        group[code] = dict(**a["grade"], position=row["position"], stop=stop, delivered=a["state"]=="delivered")
    rows = list(table.values())
    sizes = Counter(row["parent"] for row in rows)
    assert len(rows)==12 and sorted(sizes.values())==[1,1,2,2,3,3]
    for row in rows:
        for b in "01":
            row["at_B"+b] = row["1"+b]["success"] - row["0"+b]["success"]
            row["A1_X"+b] = row["1"+b]["success"] - row["X"+b]["success"]
        row.update(interval(row))
        assert row["contrast"] == row["at_B1"]-row["at_B0"]
    return dict(cells=counts(rows), sizes=dict(sizes), rows=rows,
        signs={str(k):sum(r["contrast"]==k for r in rows) for k in range(-2,3)},
        by_question=summarize(rows,[Fraction(1,len(rows))]*len(rows)),
        by_parent=summarize(rows,[Fraction(1,len(sizes)*sizes[r["parent"]]) for r in rows]),
        undelivered=[a["id"] for a in runs if a["state"]!="delivered"],
        resources={phase:resources(p.read(DATA/(phase+".json"))) for phase in p.SPLITS})


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions. Do not use -O.")
    result = replay()
    if len(sys.argv) == 2 and sys.argv[1] == "--json":
        sys.stdout.buffer.write(p.encoded(result))
        return
    if len(sys.argv) != 1:
        raise SystemExit("Usage: python replay.py [--json]")
    print("question parent target cite", *p.CODES, "diff low high   (* = undelivered, scored 0)")
    for r in result["rows"]:
        print(r["question"], r["parent"], r["target"], r["cite"],
              *(str(r[k]["success"])+("" if r[k]["delivered"] else "*") for k in p.CODES),
              r["contrast"],r["lower"],r["upper"])
    for key, data in result.items():
        if key != "rows":
            print(key, json.dumps(data,ensure_ascii=False))


if __name__ == "__main__":
    main()
