"""Prepare the lesson 210 download and exercise the files actually present in its archive."""
import argparse
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from part17_reader_zip import HERE, ROOT, write

PUBLIC = ROOT / "docs/public/labs/notebook-state/notebook-state.zip"
FOLDERS = ("labs/04-practice-audit", "labs/06-notebook-state")
START = """# 练习报告与 Notebook

解压后请在能看到 `labs` 的这一层打开终端。此包包含练习记录检查器、虚构样本、教学 Notebook 与配套脚本。

1. 用自己的 Python 3.11 或更新的虚拟环境解释器运行 `python -X utf8 labs/04-practice-audit/audit.py`。四条样本合计答对 28/40。
2. 在同一环境运行 `python -X utf8 -m pip install -r labs/06-notebook-state/requirements.txt`，安装需要联网。
3. 运行 `python -X utf8 -m jupyterlab`，打开 `labs/06-notebook-state/practice-notebook.ipynb`，先另存一份副本，再从新内核顺序运行。
4. 在终端运行 `python -X utf8 labs/06-notebook-state/report_from_script.py`，将五个汇总字段与 Notebook 对照。

完整的操作和两种门槛示例见[实验说明](labs/06-notebook-state/README.md)。说明末尾的维护者重建命令使用完整教材仓库，读者可以直接使用包内的 Notebook。项目许可及来源见 [LICENSE.md](LICENSE.md)。
"""


def contents():
    files = subprocess.check_output(["git", "ls-files", "--", *FOLDERS], cwd=ROOT, encoding="utf8").splitlines()
    includes = {name:(ROOT/name).read_bytes() for name in ["LICENSE.md", "THIRD_PARTY_NOTICES.md", *files]}
    includes["README.md"] = START.encode()
    return includes


def encode(files):
    stream = BytesIO()
    with ZipFile(stream, "w") as bundle:
        for name, raw in sorted(files.items()):
            entry = ZipInfo("notebook-state/" + name, (2026, 12, 10, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry, raw, compress_type=ZIP_DEFLATED)
    return stream.getvalue()


def check(path):
    expected = contents()
    with ZipFile(path) as bundle:
        assert bundle.testzip() is None
        assert sorted(bundle.namelist()) == sorted("notebook-state/" + n for n in expected)
        for name, raw in expected.items():
            assert bundle.read("notebook-state/" + name) == raw
    assert path.read_bytes() == encode(expected)
    result = import_module("part02-labs").run(path)
    return dict(bytes=path.stat().st_size, sha256=sha256(path.read_bytes()).hexdigest(),
                members={n:sha256(raw).hexdigest() for n,raw in expected.items()}, replay=result)


if __name__ == "__main__":
    assert __debug__
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=PUBLIC)
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    if args.build:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        args.output.write_bytes(encode(contents()))
    result = check(args.output)
    write(HERE/"notebook-state-pack.json", result)
    print(result["bytes"], len(result["members"]), len(result["replay"]["kernels"]))
