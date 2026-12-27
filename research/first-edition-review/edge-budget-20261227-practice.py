"""Run the six existing lab commands and the separate edge-budget exercise."""
from collections import Counter
from itertools import permutations, combinations
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from part17_reader_zip import ROOT, digest, write, read

SELF = Path(__file__).resolve()
LAB = "labs/202-graph-paths"
PAGE = ROOT / "docs/zh-cn/labs/graph-paths.md"
ARCHIVE = ROOT / "docs/public/labs/graph-paths/graph-paths.zip"


def sql_checks():
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE clubs(id INTEGER PRIMARY KEY, name TEXT)")
        db.executemany("INSERT INTO clubs VALUES (?,?)", enumerate("ABC"))
        # Source, directed cycle before reverse cycle, or the two directions together.
        order = {
            "source": "a.id, b.id",
            "rounds": "(b.id-a.id+3)%3, a.id",
            "pairs": "((a.id+b.id)*2+1)%3, (b.id-a.id+3)%3"
        }
        rows = []
        for mode, clause in order.items():
            sql = "SELECT a.name||b.name FROM clubs a CROSS JOIN clubs b WHERE a.id<>b.id ORDER BY "+clause
            all_edges = [r[0] for r in db.execute(sql)]
            for budget in range(1,7):
                limit = budget//2*2 if mode == "pairs" else budget
                kept = [r[0] for r in db.execute(sql+" LIMIT ?", (limit,))]
                assert kept == all_edges[:limit]
                dest = [[s[1] for s in kept if s[0]==club] for club in "ABC"]
                singles = sum(s[::-1] not in kept for s in kept)
                assert (limit-singles)%2==0
                rows.append(dict(mode=mode, budget=budget, order=all_edges, destinations=dest, used=limit,
                                 covered=sum(map(bool,dest)), oneWay=singles, twoWay=(limit-singles)//2))
        return rows
    finally:
        db.close()


def sample():
    choices = ["".join(p) for p in permutations("ABC", 2)]
    hist = Counter()
    for group in combinations(choices, 4):
        covered = len(set(edge[0] for edge in group))
        paired = sum(edge[::-1] in group for edge in group)//2
        hist[f"{covered}/{paired}"] += 1
    assert hist == {"2/1":3,"3/2":3,"3/1":9}
    return hist


def run():
    page = PAGE.read_text("utf8")
    trial = page.split("{#four-of-six}",1)[1].split("~~~python\n",1)[1].split("~~~",1)[0]
    commands = re.findall(r"^python -B -X utf8 (.*)$", page, re.M)
    assert len(commands)==6
    code = LAB+"/graph_paths.py"
    assert commands == [code+s for s in ("", " --join id --hops 3", " --join id --hops 3 --require",
                           " --require --missing", " --check")] + ["-m unittest discover -s "+LAB]
    full = digest(ARCHIVE)
    assert full+"  labs/graph-paths/graph-paths.zip" in (ROOT/"docs/public/labs/archive-checksums.txt").read_text("utf8").splitlines()
    with TemporaryDirectory(prefix="book-edges-") as tmp:
        folder = Path(tmp)
        def python(*args):
            p = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=folder, capture_output=True,
                               check=True, timeout=60)
            return p.stdout.decode().splitlines(), p.stderr.decode().splitlines()
        inline, err = python("-c", trial)
        assert not err and inline == ["3","('AB', 'AC', 'BA', 'BC')"]
        expected = [LAB+"/"+s for s in ("README.md","cards.json","graph_paths.py","observed.json","test_graph_paths.py")]
        with ZipFile(ARCHIVE) as z:
            assert sorted(z.namelist()) == sorted(expected + ["LICENSE.md","THIRD_PARTY_NOTICES.md"])
            for name in expected:
                assert z.read(name) == (ROOT/name).read_bytes()
            z.extractall(folder)
        outputs = []
        for line in commands[:-1]:
            out, err = python(*line.split())
            assert not err
            outputs.append(out)
        assert outputs[-1] == ["16 组结果一致"]
        out, err = python(*commands[-1].split())
        assert not out and err[-1]=="OK" and any(s.startswith("Ran 5 tests") for s in err)
    assert not folder.exists()
    return dict(driver=digest(SELF), source=digest(PAGE), zip=full, trials=sql_checks(), four=sample(),
                inline=inline, outputs=outputs, packageTests=5, temporaryRemoved=True, sqlite=sqlite3.sqlite_version)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=run()
    path=SELF.with_suffix(".json")
    if path.exists():
        assert read(path)==report
    else:
        write(path,report)
    print(report["four"], [x["order"] for x in report["trials"][::6]], report["outputs"])
