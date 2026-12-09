"""Package only the six third-part CPU labs. Verify the actual extracted files."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from io import BytesIO
import json
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REL="docs/public/labs/math-ml/math-ml-v1.zip"
NAME="math-ml-v1/"
LABS={"05-array-shapes":"array_shapes","07-probability":"probability_examples",
      "08-gradient-regression":"gradient_regression","09-classification":"classification",
      "10-evaluation":"evaluation","11-regularization":"regularization"}
DIGEST=lambda b:sha256(b).hexdigest()
INTRO="""# 第三编的六个 CPU 实验

先确认当前目录能看到 labs。解压包的这一层就是各实验说明中提到的项目根目录。每个子目录都有 README.md，可按下面的次序练习。Lab06 是第二编的 Notebook 练习，所以这里从 05 跳到 07。

| 正文 | 文件夹 | 先查一项 |
| --- | --- | --- |
| 301 至 303 | [05](labs/05-array-shapes/README.md) | 两个形状不同的列相减，结果有几个数 |
| 304 至 306 | [07](labs/07-probability/README.md) | 调换条件概率的方向，分母怎么变 |
| 307 至 309 | [08](labs/08-gradient-regression/README.md) | 参数只动一点，损失的变化和梯度是否相符 |
| 310 至 311 | [09](labs/09-classification/README.md) | 同一句话在二分类和三分类里各有几列输出 |
| 312 至 313 | [10](labs/10-evaluation/README.md) | 哪些文档的段落出现在两侧 |
| 314 | [11](labs/11-regularization/README.md) | 最低验证误差在哪一步 |

## 先跑不用安装依赖的 Lab10

用 Python 3.10 或更新版本，在本目录打开终端。系统中若用 python3 启动 Python，下面命令开头也换成 python3。

```bash
python -X utf8 labs/10-evaluation/evaluation.py
python -X utf8 labs/10-evaluation/split_grid.py --case 2
python -X utf8 labs/10-evaluation/check_examples.py
python -X utf8 labs/10-evaluation/test_split_grid.py
```

第一个命令会打印两种划分的准确率 1.0 和 0.5。第二个命令列出四个验证段落。最后两个命令各自报告 OK。如果程序说找不到文件，先确认终端所在位置和 labs 目录的相对关系。

## 其余五个实验共用一个环境

使用 64 位 Python 3.12 或更新的兼容版本。已有合适环境时激活即可。首次安装依赖需要联网，运行这些例子无需模型或 GPU。以下两组命令选一组，从本目录开始。

Windows PowerShell（按实际版本调整第一行）

```powershell
py -3.13 -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -r labs/05-array-shapes/requirements.txt
.\\.venv\\Scripts\\python.exe -X utf8 labs/05-array-shapes/check_examples.py
```

macOS 或 Linux

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r labs/05-array-shapes/requirements.txt
./.venv/bin/python -X utf8 labs/05-array-shapes/check_examples.py
```

五个实验使用同一版 NumPy。继续运行时保留上面最后一行的解释器路径，换掉其后的脚本路径即可。例如运行第 09 号实验时可以用 labs/09-classification/classification.py --mode binary。子目录里另建环境的命令适用于单独安装，已经在这里安装过就不用重复创建。

## 来源

来自《零基础入门大模型》的原创练习。包内保留项目许可及来源说明，第三方依赖按其各自许可获取。代码和依赖清单保持原字节。各章链接改为配套网站地址，离线运行无需打开它们。脚本和说明的 SHA-256 可在 SHA256SUMS 中逐一查到。
"""


def materials():
    files={"README.md":INTRO.encode(),"LICENSE.md":(ROOT/"LICENSE.md").read_bytes(),
           "THIRD_PARTY_NOTICES.md":(ROOT/"THIRD_PARTY_NOTICES.md").read_bytes()}
    # Preserve the source notices without introducing missing local license hyperlinks.
    for lab,entry in LABS.items():
        prefix=f"labs/{lab}/"
        names=["README.md","requirements.txt",entry+".py","check_examples.py"]
        if lab=="10-evaluation":
            names+=["split_grid.py","test_split_grid.py"]
        for name in names:
            path=prefix+name
            raw=(ROOT/path).read_bytes()
            if name=="README.md":
                raw=re.sub(rb"\]\(\.\./\.\./docs/zh-cn/course/03-math-ml/([a-z0-9-]+)\.md\)",
                           rb"](https://docjlm.github.io/llm-from-zero/zh-cn/course/03-math-ml/\1)",raw)
                assert b"../../docs/" not in raw
            if name=="requirements.txt" and lab!="10-evaluation":
                assert raw.strip()==b"numpy==2.5.2"
            files[path]=raw
    files["SHA256SUMS"]="".join(f"{DIGEST(b)}  {f}\n" for f,b in sorted(files.items())).encode()
    return files


def pack(files):
    buf=BytesIO()
    with ZipFile(buf,"w") as z:
        for path,b in sorted(files.items()):
            entry=ZipInfo(NAME+path,(2026,12,10,0,0,0))
            entry.external_attr=0o100644<<16
            entry.create_system=3
            z.writestr(entry,b,compress_type=ZIP_DEFLATED,compresslevel=9)
    return buf.getvalue()


def execute(base,args,expected=0):
    run=subprocess.run([sys.executable,"-B","-X","utf8",*args],cwd=base,encoding="utf8",
                       capture_output=True,timeout=180)
    assert run.returncode==expected,(args,run.stdout[-440:],run.stderr[-600:])
    return run


def main():
    files=materials()
    output=pack(files)
    assert output==pack(files)
    dest=ROOT/REL
    dest.parent.mkdir(exist_ok=True,parents=True)
    if not dest.exists():
        with dest.open("xb") as f:
            f.write(output)
    assert dest.read_bytes()==output,"existing archive differs, issue a new version"
    report=dict(file=REL,sha256=DIGEST(output),bytes=len(output),members={p:DIGEST(b) for p,b in files.items()},
                python=sys.version.split()[0],commands=[])
    with TemporaryDirectory(prefix="第三编 读者 ") as root:
        work=Path(root)/NAME
        with ZipFile(dest) as z:
            assert z.testzip() is None and z.namelist()==[NAME+k for k in sorted(files)]
            z.extractall(root)
        assert all((work/k).read_bytes()==v for k,v in files.items())
        report["numpy"]=execute(work,["-c","import numpy;print(numpy.__version__)"]).stdout.strip()
        assert report["numpy"]=="2.5.2"
        for lab,entry in LABS.items():
            prefix="labs/"+lab+"/"
            commands=[[prefix+"check_examples.py"]]
            if lab=="09-classification":
                commands+=[[prefix+entry+".py","--mode",mode] for mode in ("binary","multiclass")]
            else:
                commands+=[[prefix+entry+".py"]]
            if lab=="10-evaluation":
                commands+=[[prefix+"test_split_grid.py"],[prefix+"split_grid.py"]]
                commands+=[[prefix+"split_grid.py","--case",str(i)] for i in [1,2,4,15,49]]
                report["cases"]=json.loads(execute(work,[prefix+"split_grid.py","--json"]).stdout)
                assert len(report["cases"])==70
                for n in ("0","71","1.5"):
                    fail=execute(work,[prefix+"split_grid.py","--case",n],2)
                    assert not fail.stdout and "error:" in fail.stderr
                report["invalid_cli"]=["0","71","1.5"]
            for args in commands:
                proc=execute(work,args)
                row=dict(args=args,stdout=proc.stdout,exit=proc.returncode)
                if "test_split" in args[0] or "check_examples" in args[0]:
                    row["tests"]=int(re.search(r"Ran (\d+) tests?",proc.stderr)[1])
                    assert proc.stderr.strip().endswith("OK")
                else:
                    assert proc.stdout
                report["commands"].append(row)
        assert all((work/k).read_bytes()==v for k,v in files.items())
    report["tests"]=sum(row.get("tests",0) for row in report["commands"])
    report["runner"]=DIGEST(Path(__file__).read_bytes())
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2,ensure_ascii=False)+"\n").encode())
    print(report["sha256"],len(files),len(report["commands"]),report["tests"])


if __name__=="__main__":
    assert __debug__
    main()
