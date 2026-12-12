"""Verify each transition with all rows and the pinned original notebook's cleaner."""
from importlib import import_module
import json
from pathlib import Path
from random import Random
import re

source = import_module("leedl-hw5-split-20261213")
version = source.ROOT / "research/manifests/leedl-hw5-overlap-20261213.json"


def check():
    local, _ = source.versions()
    env = {"re": re, "Path": Path}
    exec(source.text(local[13]), env)
    clean, narrow = env["clean_s"], env["strQ2B"]
    ref = json.loads(version.read_bytes())
    data = source.load_version(source.EXT / "brantjao-ted2020.tgz")
    pairs = zip(*(data["raw."+lang].decode("utf8").split("\n")[:-1] for lang in ("en","zh")), strict=True)
    rows = []
    for i, (x, y) in enumerate(pairs, 1):
        x, y = x.strip(), y.strip()
        a, b = clean(x,"en"), clean(y,"zh")
        u, v = len(a.split()), len(b)
        if min(u,v) and max(u,v) <= 1000 and u/v <= 9 and v/u <= 9:
            rows.append((i, x, y, a, b))
    order = list(range(len(rows)))
    Random(73).shuffle(order)
    valid = {z[0]: z for z,k in zip(rows, order, strict=True) if k >= .99*len(rows)}
    train = {z[0]: z for z in rows if z[0] not in valid}
    assert len(valid) == ref["valid"] and len(train) == 390041
    sets = []
    for k, key in [(0, lambda z:z[1:3]), (1, lambda z:(z[1],narrow(z[2]))), (-1, lambda z:z[3:5])]:
        seen = set(map(key, train.values()))
        hit = {i:key(z) for i,z in valid.items() if key(z) in seen}
        assert (len(hit), len(set(hit.values()))) == (ref["steps"][k]["rows"], ref["steps"][k]["keys"])
        sets.append(hit)
    a, b, c = sets
    single, = ref["added"]
    extra = single["valid_line"]
    assert set(b) - set(a) == {extra} and set(a) <= set(b) == set(c)
    assert sorted(i for i,z in train.items() if z[3:] == c[extra]) == [r["train_line"] for r in single["compared"]]
    merges, = ref["transitions"]
    folded, = merges["merges"]
    x, y = folded["valid_examples"]
    assert a[x] != a[y] and b[x] == b[y] and c[x] == c[y]
    def diff(left, right):
        assert left[1] == right[1]
        return [[j, f"U+{ord(s):04X}", f"U+{ord(t):04X}"]
                for j,(s,t) in enumerate(zip(left[2],right[2],strict=True),1) if s!=t]
    assert diff(valid[x],valid[y]) == [[3, "U+0021", "U+FF01"]]
    for r in single["compared"]:
        assert diff(valid[extra],train[r["train_line"]]) == r["zh_changes"] == [[4, "U+003F", "U+FF1F"]]
    en, zh = {z[3] for z in train.values()}, {z[4] for z in train.values()}
    independent = {i for i,z in valid.items() if z[3] in en and z[4] in zh}
    assert set(c) <= independent and len(independent-set(c)) == ref["categories"]["separate_only"] == 7
    print(len(valid), len(train), len(a), len(b), len(c), len(independent), x, y, extra)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check()
