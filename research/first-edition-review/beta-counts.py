"""Cross-check the Lab07 predictions by directly integrating finite polynomials."""
from fractions import Fraction
from itertools import product
import json
from math import comb
from pathlib import Path
import runpy
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, write

SCRIPT = ROOT / "labs/07-probability/posterior_counts.py"


def integral(x, y):
    # Integral from 0 to 1 of p**x * (1-p)**y by the binomial theorem.
    return sum(Fraction((-1)**k * comb(y,k), x+k+1) for k in range(y+1))


def check():
    summarize = runpy.run_path(str(SCRIPT))["summarize"]
    cases = 0
    for a, b in [(1,1), (2,3), (3,2)]:
        for n in range(5):
            for seq in product("01", repeat=n):
                data = "".join(seq)
                s = data.count("1")
                f = n-s
                row = summarize(data,a,b)
                assert row["posterior"] == [a+s,b+f]
                assert row["mle"] == (str(Fraction(s,n)) if n else None)
                x, y = a+s-1, b+f-1
                weight = integral(x,y)
                assert Fraction(row["predict_one"]) == integral(x+1,y) / weight
                assert Fraction(row["predict_both"]) == integral(x+2,y) / weight
                if x+y:
                    mode = Fraction(row["map"])
                    assert x*(1-mode) == y*mode and 0 <= mode <= 1
                else:
                    assert row["map"] == "任意 0 到 1 之间的值"
                cases += 1

    def cli(*args, status=0):
        p = subprocess.run([sys.executable,"-B","-X","utf8",str(SCRIPT),*args],capture_output=True,encoding="utf8")
        assert p.returncode == status, p.stderr
        return json.loads(p.stdout) if status == 0 else p.stderr.strip().splitlines()[-1]

    default = cli()
    reordered = cli("1011")
    uniform = cli("1011","--alpha","1","--beta","1")
    assert all(default[k] == reordered[k] for k in ("posterior","mle","map","predict_one","predict_both"))
    assert [default[k] for k in ("mle","map","predict_one","predict_both")] == ["3/4","4/7","5/9","1/3"]
    assert [uniform[k] for k in ("mle","map","predict_one")] == ["3/4","3/4","2/3"]
    sequence_mass = integral(4,3)/integral(1,2)
    assert sequence_mass == Fraction(3,70)
    return dict(python=sys.version.split()[0],source=digest(SCRIPT),cases=cases,default=default,
                different_order=reordered,uniform_prior=uniform,ordered_sequence_mass=str(sequence_mass),
                three_of_four_mass=str(4*sequence_mass),empty_uniform=cli("","--alpha","1","--beta","1"),
                invalid=[cli("0?1",status=2),cli("1","--alpha","0",status=2)],
                scope="手造四次通过记录；正整数先验；93 组短序列与有限多项式精确积分互核。")


if __name__ == "__main__":
    assert __debug__
    result = check()
    write(HERE/"beta-counts.json", result)
    print(result["cases"], result["default"], result["ordered_sequence_mass"])
