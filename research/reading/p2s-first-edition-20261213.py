"""Match variant notebook sources before running selected first-edition exercises."""
from base64 import b64decode
from contextlib import redirect_stdout
from difflib import SequenceMatcher
from fractions import Fraction
from hashlib import sha1, sha256
from io import BytesIO, StringIO
from itertools import product, combinations, combinations_with_replacement
import json
import math
from pathlib import Path
import platform
import re
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, __version__ as pillow_version

ROOT = Path(__file__).resolve().parents[2]
M = ROOT / "research/manifests"
EXT = ROOT / ".references/p2s-lesson-20261213"
OUT = M / "p2s-first-edition-20261213.json"
UP = ROOT / ".references/datawhalechina/learn-python-the-smart-way"
PIN = ["e0aa82a5e8d6a25c612e16c7acd0c690be8c7c67", "25862bb5d1f6137c8923c5b0a7a4a7a37d2c377a",
       "147966bd2a296ad5d8c0a81cfd7356d6479d835b", "19427aa4f079785e0407db03c3aaa3011f91c84c",
       "e00815feb6d9799257091e595349b869eb8f6391", "e15b10c7ef52deff9bd06a57ca3fbfcc5cc00732"]
REF = ["e0aa82a5e8d6a25c612e16c7acd0c690be8c7c67", "b1e46c19e1a261576a3a2c39ac10b1b5cdaf5187",
       "8d373a8dff8b8a56be48d0d408e8b1ddafc299ab", "15474c51249de65cabd5ca23bd8bdd8d4ed3efb4",
       "c2f10a8af318017ffa1d4a0706b518523da37b55", "34e12cc33d04fa5658faa8b819b99dade8b252a4"]


def checked(p, oid):
    data = p.read_bytes()
    assert sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == oid, p
    return data


def picture(raw):
    image = Image.open(BytesIO(raw))
    return dict(size=image.size, sha256=sha256(raw).hexdigest(),
                rgba=sha256(image.convert("RGBA").tobytes()).hexdigest())


def match():
    editions = json.loads((M / "datawhalechina--learn-python-the-smart-way.json").read_bytes())
    frozen = {r["path"]: r["blob_sha"] for r in editions["files"]}
    schedule = (ROOT / ".references/datawhalechina/learn-python-the-smart-way-v2/docs/Schedule/schedule.md").read_text("utf8")
    homework = re.findall(r"hydro.ac/d/datawhale_p2s/homework/([a-f0-9]{24})", schedule)
    assert len(set(homework)) == 6
    log, sets, figures, curves = [], [], [], []
    for name in ["p2s-book", "learn-python-the-smart-way"]:
        repo = json.loads((EXT / (name + ".json")).read_bytes())
        assert not repo["truncated"]
        for r in repo["tree"]:
            if not r["path"].endswith(".ipynb"):
                continue
            j = len(log)
            assert r["sha"] == PIN[j]
            other = json.loads(checked(EXT / (r["sha"] + ".ipynb"), PIN[j]))["cells"]
            filename = Path(r["path"]).name
            if name == "p2s-book":
                base = ROOT / ".references/python-v2-textbook-20261211/source/notebook" / filename
            else:
                base = UP / filename
                assert frozen[filename] == REF[j]
            base_cells = json.loads(checked(base, REF[j]))["cells"]
            def sources(items):
                return [(c["cell_type"], "".join(c["source"])) for c in items]
            left, right = sources(base_cells), sources(other)
            assert not any(h in cell for _, cell in right for h in homework)
            cmp = SequenceMatcher(None, left, right, autojunk=False)
            equal = sum(m.size for m in cmp.get_matching_blocks())
            log.append(dict(repo="anine09/"+name, ref=repo["sha"], path=r["path"], blob=r["sha"],
                            base_blob=REF[j], total_base=len(left), total_author=len(right), equal_sources=equal,
                            changes=[op for op in cmp.get_opcodes() if op[0] != "equal"]))
            sets.append(([s for _, s in left], [s for _, s in right]))
            if j == 3:
                for cells in [base_cells, other]:
                    o, = [o for o in cells[90]["outputs"] if "image/png" in o.get("data", {})]
                    curves.append(picture(b64decode(o["data"]["image/png"])))
            for k, (_, src) in enumerate(left):
                if j < 2:
                    continue
                for f in re.findall(r"src/fig\d+\.png", src):
                    peer, = [e for e in repo["tree"] if e["path"] == f]
                    assert peer["sha"] == frozen[f]
                    raw = checked(EXT / Path(f).name, frozen[f])
                    figures.append(dict(path=f, blob=frozen[f], notebook=filename, index=k, **picture(raw)))
    assert len(log) == 6 and len(figures) == 8
    assert curves[0]["sha256"] != curves[1]["sha256"] and curves[0]["rgba"] == curves[1]["rgba"]
    return sets, dict(notebooks=log, matched_homework_ids=[], sought=homework,
                      figures=figures, saved_complexity_plots=curves, commit=editions["commit"])


def functions(sets):
    env = {}
    one, two, three = (sets[i][0] for i in [2, 3, 4])
    def call(cells, ids):
        for k in ids:
            exec(compile(cells[k], f"<cell-{k}>", "exec"), env)
    call(one, [82, 83])
    p = [env["p_xk"](i) for i in range(21)]
    reference = [Fraction(math.comb(20, i)*4**(20-i), 5**20) for i in range(21)]
    assert sum(reference) == 1
    worst = max(abs(u-float(v)) for u, v in zip(p, reference))
    assert worst < 1e-14
    call(two, [81, 82, 87])
    nested = env["twosum"]
    call(two, [93])
    lookup = env["twosum"]
    tests = 0
    diffs = []
    for n in range(5):
        for nums in product(range(3), repeat=n):
            for target in range(5):
                possible = {tuple(sorted(pair)) for pair in combinations(nums, 2) if sum(pair) == target}
                def valid(candidate):
                    return not possible if candidate is None else tuple(sorted(candidate)) in possible
                a, b = (fn(list(nums), target) for fn in (nested, lookup))
                assert valid(b)
                if not valid(a):
                    diffs.append((nums, target, a, b))
                tests += 1
    assert tests == 605 and nested([3], 6) == [3, 3] and lookup([3], 6) is None
    lists = [list(x) for n in range(4) for x in combinations_with_replacement(range(3), n)]
    pairs = 0
    for a, b in product(lists, repeat=2):
        if not (a or b):
            continue
        merged = env["merge"](a, b)
        assert merged == sorted(a+b) and env["find_medium"](merged) == median(a+b)
        pairs += 1
    try:
        env["find_medium"]([])
    except IndexError:
        pass
    else:
        raise AssertionError("expected empty list to fail")
    trace = []
    def observe(rows):
        trace.append([key for key, value in rows.items() if key != value.name])
    env["print"] = observe
    call(three, [77, 79])
    assert trace == [["XiaoWei"]] * 4
    return dict(cells=[[82,83],[81,82,87,93],[77,79]], support_points=len(p),
                worst_probability_error=worst, mode=p.index(max(p)), distinct_positions_cases=tests,
                nested_invalid=len(diffs), lookup_invalid=0, first_cases=diffs[:6], nonempty_pairs=pairs,
                empty_median="IndexError", name_mismatch_at_four_prints=trace)


def file_examples(editions):
    results = []
    for i, cells in enumerate(editions):
        with TemporaryDirectory(dir=ROOT / "tmp") as tmp:
            ids = [9, 13, 14, 16, 18, 21, 28, 30, 31, 34] if i else [7, 11, 12, 14, 16, 19, 26, 28, 29, 32]
            if not i:
                (Path(tmp)/"test.txt").write_bytes(b"Hello world\n")
            parts = ["import sys, json, pathlib, contextlib, io", "sys.path.insert(0, '.')",
                     "p = pathlib.Path('test.txt')", "out = {}"]
            if i:
                parts.append(cells[7])
            for k, n in enumerate(ids):
                parts.extend(["buf = io.StringIO()", "with contextlib.redirect_stdout(buf):",
                              "    exec(" + repr(cells[n]) + ")"])
                if k in (1, 2, 3):
                    parts.append(f"out['read{k}'] = [len(content.splitlines()), content.endswith(chr(10))]")
                if k == 3:
                    parts.append("file.close()")
                if k in (4, 5):
                    parts.append(f"out['file{k}'] = [len(p.read_text().splitlines()),p.read_text().endswith(chr(10))]")
                if k in (8, 9):
                    parts.append(f"out['type{k}'] = type(student).__name__")
                    parts.append(f"out['score{k}'] = [xiaohu.Math_score, xiaohu.Chinese_score]")
            parts.append("print(json.dumps(out))")
            row = json.loads(subprocess.check_output(
                [sys.executable, "-B", "-I", "-S", "-X", "utf8", "-c", "\n".join(parts)], cwd=tmp, timeout=12))
            assert row["read1"] == ([3, False] if i else [1, True]) and row["read2"] == [0, False]
            assert row["read3"] == [1, True] and row["file4"] == [2, True] and row["file5"] == [3, False]
            assert row["type8"] == "module" and row["type9"] == "type"
            assert row["score8"] == row["score9"] == [65, 55]
            results.append(dict(author=bool(i), cells=([7] if i else []) + ids, **row))
    return results


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    inputs, report = match()
    report.update(exercises=functions(inputs), files=file_examples(inputs[-1]), python=platform.python_version(),
                  pillow=pillow_version, checker=sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest())
    raw = (json.dumps(report, ensure_ascii=False, indent=2)+"\n").encode()
    if sys.argv[1:] == ["--write"]:
        OUT.write_bytes(raw)
    elif sys.argv[1:] or OUT.read_bytes().replace(b"\r\n", b"\n") != raw:
        raise SystemExit("evidence mismatch")
    print([s["equal_sources"] for s in report["notebooks"]])
    print(report["exercises"], report["files"])
