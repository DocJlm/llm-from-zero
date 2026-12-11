"""Second calculation from the cards and HTTP bodies. No study module or saved score used as input."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import product
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CODE = ROOT/"labs/118-controlled-comparisons/room-study"
DATA = ROOT/"research/reading/room-study-20261211"


def read(file):
    return json.loads(file.read_bytes())


def run():
    assert __debug__
    cards = read(CODE/"cards.json")
    plan = read(DATA/"freeze.json")
    result = json.loads(subprocess.check_output([sys.executable,"-B",CODE/"replay.py","--json"]))
    questions, by_table = {}, defaultdict(list)
    for source in cards["confirmation"]:
        for q, idx, field in source["questions"]:
            by_table[source["parent"]].append(q)
            questions[q] = (source["parent"],idx,source["records"][idx-1][3+(field=="材料柜号")])
    table, stops, recorded, unknown = {}, Counter(), [], []
    for a in read(DATA/"confirmation.json")["runs"]:
        q, cell = key = tuple(a["id"].split("-"))
        parent, idx, answer = questions[q]
        row = plan["cases"][a["position"]-1]
        d = json.loads(a["body"])
        assert row["id"] == a["id"] and key not in table
        assert (row["parent"],row["cite"],row["target"]) == questions[q]
        assert d["tokens_evaluated"] == row["input_tokens"] and d["prompt"] == row["prompt"]
        assert a["http"] == 200 and d["truncated"] is False
        assert d["stop_type"] in ("eos","limit") and d["content"].strip()
        done = d["stop_type"] == "eos"
        stops[d["stop_type"]] += 1
        assert done or len(d["tokens"]) == 48
        lines = [s.strip() for s in d["content"].strip().split("\n")]
        first = lines[0]
        hit = int(done and first == answer)
        exact = int(done and lines == ([answer] if cell[1] == "0" else [answer,str(idx)]))
        fmt = int(done and first.isascii() and first.isdecimal() and len(first)==3)
        tokens = "".join(ch if ch in "0123456789" else " " for ch in d["content"]).split()
        anywhere = int(done and answer in tokens)
        assert (hit,exact,fmt,anywhere) == tuple(a["grade"][f] for f in ("success","full","valid_code","mentions"))
        assert (a["state"]=="delivered") == done
        table[key] = hit
        if done:
            recorded.append(key)
        elif cell[0]!="X":
            unknown.append(key)
    assert len(table)==72 and len(recorded)==54 and len(unknown)==11

    def summary(t):
        v = {q:(t[q,"11"]-t[q,"10"])-(t[q,"01"]-t[q,"00"]) for q in questions}
        per_question = F(sum(v.values()),len(v))
        per_table = sum(F(sum(v[q] for q in qs),len(qs)) for qs in by_table.values())/len(by_table)
        return per_question, per_table

    actual = summary(table)
    trials = Counter(summary({**table, **dict(zip(unknown, bits, strict=True))})
                     for bits in product((0,1),repeat=len(unknown)))
    out = {}
    for i, field in enumerate(["by_question","by_parent"]):
        values = [t[i] for t in trials]
        keys = ("contrast","lower","upper")
        calc = dict(zip(keys,map(str,(actual[i],min(values),max(values))),strict=True))
        assert all(result[field][k]==v for k,v in calc.items())
        out[field] = calc
    out.update(stops=dict(stops),unknown=unknown,completions=sum(trials.values()),checker=sha256(Path(__file__).read_bytes()).hexdigest(),
               archive=sha256((DATA/"confirmation.json").read_bytes()).hexdigest())
    (DATA/"crosscheck.json").write_bytes((json.dumps(out,indent=2)+"\n").encode())
    print(out)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run()
