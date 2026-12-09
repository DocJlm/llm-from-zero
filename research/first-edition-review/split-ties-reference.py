"""Run the published exercise from a verified reader ZIP and enumerate an independent reference."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT, HERE, read, write, digest

DOC = ROOT/"docs/zh-cn/labs/document-splits.md"
PACK = read(HERE/"math-reader-bundle.json")


def reference(tie):
    labels = {f"{letter}{i}": k for letter,k in zip("ABCD",[0,1,1,0]) for i in (1,2)}
    rows = []
    for j,train in enumerate(combinations(labels,4),1):
        counts = Counter(labels[x] for x in train)
        # Sort by descending support, then prefer the chosen label.
        fallback = min((0,1),key=lambda k:(-counts[k], k != tie))
        checks = []
        for name,truth in labels.items():
            if name in train:
                continue
            mate = name[0] + ("2" if name[1]=="1" else "1")
            lookup = mate in train
            guess = labels[mate] if lookup else fallback
            checks.append(dict(id=name,truth=truth,guess=guess,lookup=lookup,correct=truth==guess))
        rows.append(dict(case=j,train=list(train),shared=[r["id"][0] for r in checks if r["lookup"]],
                         fallback=fallback,checks=checks,correct=sum(r["correct"] for r in checks)))
    return rows


def probe(package):
    assert digest(package) == PACK["sha256"]
    listing, = re.findall(r"^```python\n(.*?)^```",DOC.read_text("utf8"),re.S|re.M)
    root = "math-ml-v1/"
    a,b = reference(0),reference(1)
    assert a == PACK["cases"] and len(a)==len(b)==70
    with TemporaryDirectory(prefix="平票复算 ") as parent:
        with ZipFile(package) as z:
            assert z.testzip() is None
            assert z.namelist()==[root+k for k in sorted(PACK["members"])]
            z.extractall(parent)
        work = Path(parent)/root
        for name,checksum in PACK["members"].items():
            assert digest(work/name) == checksum
        script = work/"labs/10-evaluation/compare_ties.py"
        with script.open("xb") as out:
            out.write(listing.encode("utf8"))
        def call(*args):
            return subprocess.check_output([sys.executable,"-B","-S","-X","utf8",*args],cwd=work).decode("utf8")
        assert json.loads(call("labs/10-evaluation/split_grid.py","--json")) == a
        stdout = call("labs/10-evaluation/compare_ties.py").splitlines()
    groups = Counter((u["correct"]==4,v["correct"]==4) for u,v in zip(a,b,strict=True))
    flips = []
    changed_scores = []
    for u,v in zip(a,b,strict=True):
        if u["correct"] != v["correct"]:
            changed_scores.append(u["case"])
        for s,t in zip(u["checks"],v["checks"],strict=True):
            assert s["id"]==t["id"]
            if s["guess"] != t["guess"]:
                flips.append([u["case"],s["id"]])
    counts = [[groups[x,y] for y in (True,False)] for x in (True,False)]
    totals = [sum(r["correct"] for r in rows) for rows in (a,b)]
    assert counts == [[16,8],[8,38]] and totals == [184,184]
    assert len(flips)==48 and len(changed_scores)==16 and len({j for j,_ in flips})==20
    assert stdout == ["16 8","8 38","预测改变 48 两套规则各答对 184 184"]
    return dict(python=sys.version.split()[0],zip_sha256=digest(package),doc_sha256=digest(DOC),
                listing_sha256=sha256(listing.encode()).hexdigest(),runner=digest(Path(__file__)),
                stdout=stdout,counts=counts,totals=totals,flips=flips,changed_scores=changed_scores,
                scope="核对正文代码与解压后原包，默认规则另对照包内全部 70 行。独立枚举用同伴编号是否在训练中及票数排序计算两套规则。未运行包内其他实验。")


if __name__=="__main__":
    assert __debug__
    result = probe(ROOT/PACK["file"])
    write(Path(__file__).with_suffix(".json"),result)
    print(result["stdout"],len(result["changed_scores"]))
