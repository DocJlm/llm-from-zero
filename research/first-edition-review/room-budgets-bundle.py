"""Make the page data and offline reader archive from the verified HTTP records."""
import json
from pathlib import Path
import sys

from part16_reader_archive import pack
from part17_reader_zip import ROOT, HERE, read, write, digest

LAB = ROOT/"labs/119-failure-evidence/output-budget"
EVIDENCE = ROOT/"research/reading/room-budget-20261212"
PUBLIC = ROOT/"docs/public/labs/room-budgets"
sys.path.insert(0, str(LAB))
from inspect_pairs import inspect

START = """查号实验的两档输出预算
解压后在能看见 labs 和 research 的这一层打开终端。
Python 3.11 或更新版本，离线核对不需要第三方库或模型。
python -B -X utf8 labs/119-failure-evidence/output-budget/inspect_pairs.py
python -B -X utf8 labs/119-failure-evidence/output-budget/inspect_pairs.py --question N02
python -B -X utf8 labs/119-failure-evidence/output-budget/inspect_pairs.py --question N09

每次将 N02 换成 N01 至 N24 中的一个，先根据四行原表核对三位编号和依据段号。
原始请求的提示、实际输入词元、两档预算与执行顺序在 research/reading/room-budget-20261212/freeze.json。
逐次原始响应在同目录的 attempts，body 是可按 UTF-8 读回的服务器响应体。
采集程序的离线评分入口需要 Python 3.11 或更新版本：
python -B -X utf8 labs/119-failure-evidence/output-budget/study.py replay

前一轮题表、程序、记录及许可也随包提供。前一轮使用 12 道确认题，本次配对计算只用 24 道新题。
本包只提供本书材料、代码及结果。另行生成所用的模型与引擎版本、许可出处见两轮记录。
"""


def build():
    rows, summary = inspect()
    assert len(rows) == 24 and summary["prefix"] == 24
    target = ROOT/"docs/.vitepress/theme/data/room-budgets.json"
    write(target, rows)
    previous = read(HERE/"room-study-bundle.json")["members"]
    sources = [ROOT/k for k in previous if k != "START.txt"]
    for path in sources:
        assert digest(path) == previous[path.relative_to(ROOT).as_posix()]
    sources.extend(LAB/p for p in ("cards.json","plan.md","study.py","inspect_pairs.py"))
    sources.extend(EVIDENCE/p for p in ("README.md","run.json","freeze.json","scores.json"))
    sources.extend(sorted((EVIDENCE/"attempts").glob("*.json")))
    assert len(sources) == len(set(sources)) == 74
    archive = PUBLIC/"room-budgets.zip"
    pack("room-budgets", archive, sources, START, HERE/"room-budgets-bundle.json")
    (PUBLIC/"SHA256SUMS.txt").write_bytes((digest(archive)+"  "+archive.name+"\n").encode())


if __name__ == "__main__":
    if not __debug__:
        sys.exit("run the archive verifier with assertions enabled")
    build()
