"""Build or verify the optional third-part experiments, then replay from the ZIP alone."""
import argparse
from hashlib import sha256
from importlib import import_module
from io import BytesIO
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from part17_reader_zip import HERE, ROOT, digest, write

NAME = "math-deeper-v1"
ZIP = ROOT / "docs/public/labs/math-deeper" / (NAME + ".zip")
PCA = "labs/05-array-shapes/pca_projection.py"
EM = "labs/07-probability/mixture_em.py"
BETA = "labs/07-probability/posterior_counts.py"
NOTE = "labs/07-probability/posterior-prediction.md"
REQ = "labs/05-array-shapes/requirements.txt"
INTRO = """# 第三编深入练习

解压后，在能同时看到 README.md 和 labs 的这一层打开终端。以下三项可独立运行，全部输入是教材为手算构造的记录。

| 在哪一节读到 | 运行什么 | 先核对什么 |
| --- | --- | --- |
| 303 点积与矩阵乘法 | `python labs/05-array-shapes/pca_projection.py` | 两个特征方差为 4 和 1，平均平方恢复距离为 1。加 `--case rescaled` 或 `--case collinear` 观察单位和秩。 |
| 305 随机变量与分布 | `python labs/07-probability/posterior_counts.py` | 观察序列 1101，对照 MLE 3/4、MAP 4/7、预测 5/9。可另读[手算与积分](labs/07-probability/posterior-prediction.md)。 |
| 314 正则化与早停 | `python labs/07-probability/mixture_em.py` | 检查六张卡各自的两个责任度之和。加 `--case free`、`--case together` 或 `--steps 1` 分别改变一个条件。 |

使用前面课程配置的 64 位 Python 3.12 或更新的兼容环境，把命令开头的 python 替换为自己的解释器。后两项只使用标准库。第一项需要 NumPy；在该环境运行 `python -m pip install -r labs/05-array-shapes/requirements.txt`，安装后无需联网计算。

原创教学材料的许可及网站来源说明随包保留。这里的脚本只计算给定数据，不训练语言模型，不需要 GPU。
"""


def materials():
    paths = ["LICENSE.md", "THIRD_PARTY_NOTICES.md", PCA, REQ, BETA, NOTE, EM]
    return {"README.md":INTRO.encode(), **{p:(ROOT/p).read_bytes() for p in paths}}


def archive(files):
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for name, raw in sorted(files.items()):
            member = ZipInfo(NAME + "/" + name, (2026,12,10,0,0,0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            z.writestr(member, raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    return buf.getvalue()


def run(folder, *args):
    result = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=folder,
                            capture_output=True, encoding="utf8", check=True, timeout=30)
    return json.loads(result.stdout)


def check_pca(folder):
    import numpy as np
    cases = {}
    for case in ("cards", "rescaled", "collinear"):
        row = run(folder,PCA,"--case",case)
        x = np.asarray(row["rows"])
        centered = x - x.mean(axis=0)
        _, s, vh = np.linalg.svd(centered, full_matrices=False)
        proj = np.outer(vh[0],vh[0])
        np.testing.assert_allclose(proj, row["projector"], atol=1e-12)
        np.testing.assert_allclose(s*s/len(x),row["variances_descending"],atol=1e-12)
        np.testing.assert_allclose(x.mean(axis=0) + centered @ proj,row["reconstructed"],atol=1e-12)
        assert math.isclose(row["mean_squared_distance"],sum((s[1:]**2)/len(x)),abs_tol=1e-12)
        cases[case] = row
    np.testing.assert_allclose(cases["cards"]["covariance"],[[2.5,1.5],[1.5,2.5]])
    np.testing.assert_allclose(cases["cards"]["singular_values"],[4,2])
    assert cases["collinear"]["centered_rank"] == 1 and cases["rescaled"]["first_direction"][1] > 0.99
    return cases


def check_em(folder):
    cases = {}
    for case in ("free","capped","together"):
        row = run(folder,EM,"--case",case)
        xs, rs = row["times"], row["responsibilities"]
        assert all(math.isclose(sum(r),1.0,abs_tol=1e-13) for r in rs)
        assert all(b >= a-1e-12 for a,b in zip(row["log_likelihoods"],row["log_likelihoods"][1:]))
        assert row["stop"] == "tolerance" and min(row["variances"]) >= 0.25
        assert math.isclose(sum(row["weights"]),1) and 0 < row["weights"][0] <= row["cap"]
        total = 0
        for x, posterior in zip(xs,rs,strict=True):
            densities = [w * math.exp(-(x-m)**2/(2*v)) / math.sqrt(2*math.pi*v)
                         for w,m,v in zip(row["weights"],row["means"],row["variances"],strict=True)]
            total += math.log(sum(densities))
            assert all(math.isclose(a/sum(densities),b,rel_tol=1e-11,abs_tol=1e-14)
                       for a,b in zip(densities,posterior,strict=True))
        assert math.isclose(total,row["log_likelihoods"][-1],abs_tol=1e-12)
        cases[case] = row
    once = run(folder,EM,"--steps","1")
    assert once["iterations"] == 1 and once["stop"] == "max_steps"
    for k in (0,1):
        r = [p[k] for p in once["initial_responsibilities"]]
        n = sum(r)
        avg = sum(w*x for w,x in zip(r,once["times"]))/n
        v = sum(w*(x-avg)**2 for w,x in zip(r,once["times"]))/n
        assert math.isclose(avg,once["means"][k]) and math.isclose(max(v,0.25),once["variances"][k])
    assert math.isclose(cases["free"]["weights"][0],2/3) and cases["capped"]["weights"][0] == 0.6
    assert all(math.isclose(v,25/6) for v in cases["together"]["means"])
    assert cases["together"]["log_likelihoods"][-1] < cases["capped"]["log_likelihoods"][-1]
    from fractions import Fraction
    w = Fraction(3,5)
    slope = -3/w + 1/(1-w)
    assert slope == Fraction(-5,2) and (w-Fraction(3,5))*(-slope) == 0
    return dict(cases=cases,one_step=once,kkt=dict(weight=str(w),derivative=str(slope),multiplier=str(-slope)))


def check(build):
    import numpy as np
    files = materials()
    assert files[REQ].decode().strip() == "numpy==" + np.__version__
    raw = archive(files)
    if build and not ZIP.exists():
        ZIP.parent.mkdir(parents=True,exist_ok=True)
        with ZIP.open("xb") as dest:
            dest.write(raw)
    assert ZIP.read_bytes() == raw
    with TemporaryDirectory(prefix="第三编深入 数学 ") as tmp, ZipFile(ZIP) as z:
        assert z.testzip() is None and z.namelist() == [NAME+"/"+n for n in sorted(files)]
        z.extractall(tmp)
        folder = Path(tmp) / NAME
        for name,data in files.items():
            assert (folder/name).read_bytes() == data
        beta = import_module("beta-counts")
        beta.SCRIPT = folder / BETA
        beta_result = beta.check()
        pca = check_pca(folder)
        em = check_em(folder)
    return dict(python=sys.version.split()[0],numpy=np.__version__,file=ZIP.relative_to(ROOT).as_posix(),
                bytes=len(raw),sha256=digest(ZIP),members={p:sha256(b).hexdigest() for p,b in files.items()},
                pca=pca,beta=beta_result,mixture=em,runner=digest(Path(__file__)),beta_checker=digest(HERE/"beta-counts.py"))


if __name__ == "__main__":
    assert __debug__
    parser = argparse.ArgumentParser()
    parser.add_argument("--build",action="store_true")
    args = parser.parse_args()
    result = check(args.build)
    write(HERE/"deeper-math-pack.json", result)
    print(result["sha256"], result["bytes"], len(result["members"]), result["beta"]["cases"])
