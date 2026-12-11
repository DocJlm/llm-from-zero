"""Build the offline exercise, then verify from a second unpack location."""
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from math import comb
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part16_reader_archive import pack
from part17_reader_zip import ROOT, HERE, read, write, digest

NAME = "factuality-units"
LAB = Path("labs/197-factuality-units")
ARCHIVE = ROOT / "docs/public/labs" / NAME / (NAME + ".zip")
MANIFEST = HERE / (NAME + "-bundle.json")
PROOF = HERE / (NAME + "-guard.json")
INTRO = """Lab197　同一批回答，两种数法
打开 labs/197-factuality-units/README.md。
从能看到 labs 的目录运行，只需要 Python 3.9 或更新版本的标准库。
python -B -X utf8 labs/197-factuality-units/count.py
练习使用虚构的回答分配，不含模型、上游试题或评测原始记录。
"""


def exhaustive(script):
    api = runpy.run_path(str(script))
    kinds = ["?", "-", (0, 1), (1, 1)] + [(w, 4) for w in range(5)]
    cases = 0
    for rows in product(kinds, repeat=4):
        got = api["tally"](rows)
        valid = [r for r in rows if isinstance(r, tuple)]
        bits = [[1] * w + [0] * (k - w) for w, k in valid]
        flat = sum(bits, [])
        assert got["ungraded"] == rows.count("?") and got["no_claims"] == rows.count("-")
        for key, num, den in (("coverage", len(valid), 4),
                              ("affected", sum(map(any, bits)), len(bits)),
                              ("pooled", sum(flat), len(flat))):
            if den:
                assert got[key]["counts"] == [num, den]
                assert got[key]["fraction"] == str(Fraction(num, den))
            else:
                assert got[key] is None
        assert got["mean_of_rates"] == (str(sum(Fraction(sum(x), len(x)) for x in bits) / len(bits))
                                        if bits else None)
        cases += 1
    # Construct both sets, verify their histograms independently of the analytic test.
    widths = []
    for h, rate, minimum in [(54, 19, 3), (63, 12, 6)]:
        valid = []
        for k in range(1, 21):
            try:
                hist = api["construct"](h, rate, k)["errors_per_answer"]
            except ValueError:
                assert k < minimum
                continue
            assert 0 <= min(hist) <= max(hist) <= k and sum(hist.values()) == 1000
            assert 1000 - hist[0] == h and sum(x * y for x, y in hist.items()) == rate * k
            valid.append(k)
        assert valid == list(range(minimum, 21))
        widths.append(valid)
    pairs = list(product(*widths))
    assert len(pairs) == 270 and api["feasible"]() == dict(longer=sum(b > a for a,b in pairs),
            same=sum(b == a for a,b in pairs), shorter=sum(b < a for a,b in pairs))
    return dict(row_combinations=cases, possible_pairs=len(pairs))


def verify(archive):
    assert __debug__
    expected = read(MANIFEST)
    assert digest(archive) == expected["sha256"] == digest(ARCHIVE)
    with TemporaryDirectory() as tmp:
        target = Path(tmp).resolve() / "核查 空格"
        with ZipFile(archive) as z:
            assert len(z.namelist()) == len(expected["members"]) and z.testzip() is None
            for key, code in expected["members"].items():
                assert target in (target / NAME / key).resolve().parents
                assert sha256(z.read(NAME + "/" + key)).hexdigest() == code
                assert key == "START.txt" or digest(ROOT / key) == code
            z.extractall(target)
        work = target / NAME
        script = LAB / "count.py"
        results = []
        def invoke(*args, ok=True):
            p = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", script, *args],
                               cwd=work, capture_output=True)
            if not ok:
                assert p.returncode == 2 and b"error:" in p.stderr and not p.stdout, args
                return
            assert p.returncode == 0 and not p.stderr, p.stderr
            results.append(dict(args=list(args), stdout=sha256(p.stdout.replace(b"\r\n", b"\n")).hexdigest()))
            return json.loads(p.stdout)

        for args, h, e in [([],1,4), (["--rows","1/4,1/4,1/4,0/4"],3,3),
                           (["--rows","1/4,1/4,1/4,1/4"],4,4)]:
            row = invoke(*args)
            assert row["affected"]["counts"] == [h,4] and row["pooled"]["counts"] == [e,16]
        thin = invoke("--rows","1/1,0/9,-,?")
        assert thin["mean_of_rates"] == thin["coverage"]["fraction"] == "1/2"
        assert thin["pooled"]["fraction"] == "1/10"
        assert invoke("--rows=-,?")["affected"] is None
        for k in ("3","6","20"):
            pair = invoke("--widths", k, "6")
            assert pair["A"]["counts"]["pooled"]["fraction"] == "19/1000"
            assert pair["B"]["counts"]["affected"]["counts"] == [63,1000]
            if k == "6":
                assert pair["A"]["errors_per_answer"] == {"0":946, "2":48, "3":6}
                assert pair["B"]["errors_per_answer"] == {"0":937, "1":54, "2":9}
        judges = invoke("--judges")
        assert judges["by_overlap"] == {str(i):comb(8,3)*comb(3,i)*comb(5,2-i) for i in range(3)}
        assert judges["pairs"] == comb(8,3)*comb(8,2)
        bad = [["--rows", r] for r in ("0/0", "4/3", "0/2,", "0.2/1", "0/1000000")]
        bad += [["--widths","6","5"], ["--widths","2","20"], ["--widths","21","6"],
                ["--judges","--rows","1/1"]]
        for args in bad:
            invoke(*args, ok=False)
        return dict(archive=digest(archive), members=len(expected["members"]), examples=results,
                    rejected=bad, checker=digest(Path(__file__)), **exhaustive(work / script))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    files = [ROOT / p for p in ("LICENSE.md","THIRD_PARTY_NOTICES.md", LAB/"README.md", LAB/"count.py")]
    if sys.argv[1:] == ["--verify"]:
        assert verify(ARCHIVE) == read(PROOF)
    else:
        assert not sys.argv[1:]
        pack(NAME, ARCHIVE, files, INTRO, MANIFEST)
        (ARCHIVE.parent / "SHA256SUMS.txt").write_bytes((digest(ARCHIVE)+"  "+ARCHIVE.name+"\n").encode())
        write(PROOF, verify(ARCHIVE))
    print(sys.version, len(read(PROOF)["examples"]), len(read(PROOF)["rejected"]), digest(PROOF))
