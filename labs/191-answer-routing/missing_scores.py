"""Count missing outcomes on ten constructed requests and two saved Lab32 predictions per target."""
import argparse
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import route

QUESTIONS = "ABCDEFGHIJ"


def ten(long_ids):
    chosen = set(long_ids)
    if len(chosen)!=3 or len(long_ids)!=3 or not chosen <= set(QUESTIONS):
        raise ValueError("choose three different letters from A through J")
    correct = set("ABCDEFG")
    def count(group):
        return len(correct.intersection(group))
    long = count(chosen)
    short = len(correct)-long
    table = Counter(count(g) for g in combinations(QUESTIONS,3))
    possible = {(short+sum(bits[:3]),long+sum(bits[3:])) for bits in product((0,1),repeat=10)}
    if len(possible)!=32 or sum(table.values())!=120:
        raise ValueError("incomplete enumeration")
    return dict(long_ids="".join(sorted(chosen)),short_hits=short,long_hits=long,
                all_short=[min(s for s,l in possible),max(s for s,l in possible)],
                all_long=[min(l for s,l in possible),max(l for s,l in possible)],
                pairs=len(possible),histogram=[table[i] for i in range(4)])


def saved():
    rows, unk = route.load(Path(__file__).with_name("rows.json"))
    routes = route.assignments(rows.keys())
    result = {}
    for name in ("first","second"):
        choice = routes[name]
        report = {}
        for limit in (8,32):
            shown = [k for k in rows if (k in choice)==(limit==32)]
            def hits(keys):
                return sum(rows[k][str(limit)]["prediction"]==rows[k]["target"] for k in keys)
            got, actual = hits(shown), hits(rows)
            missing = len(rows)-len(shown)
            if not got <= actual <= got+missing:
                raise ValueError("outside feasible range")
            report[str(limit)] = dict(seen=len(shown),hits=got,bounds=[got,got+missing],
                                     held_back_hits=actual-got,full=actual)
        if sum(r["hits"] for r in report.values())!=route.summarize(rows,choice,unk)["hits"]:
            raise ValueError("assignment mismatch")
        result[name] = report
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--long", default="ABC")
    parser.add_argument("--saved", action="store_true")
    args = parser.parse_args()
    print(json.dumps(saved() if args.saved else ten(args.long),indent=2))
