"""Package original scripts, data locators and derived counts. No third-party source or logs."""
import json
from pathlib import Path
from runpy import run_path

from part16_reader_archive import ROOT, pack

if __name__ == "__main__":
    code = ROOT / "labs/165-repair-submissions/score_logs.py"
    records = run_path(str(code))["view"]()
    code.with_name("score-view.json").write_bytes((json.dumps(records, indent=2)+"\n").encode())
    files = [code, ROOT/"LICENSE.md", ROOT/"THIRD_PARTY_NOTICES.md"]
    for name in ("claude-swe", "swe-grading", "swe-output", "swe-omissions"):
        files.append(ROOT/f"research/manifests/{name}-20261211.json")
        files.append(ROOT/f"research/reading/{name}-20261211.py")
        if name != "claude-swe":
            files.append(ROOT/f"research/reading/{name}-20261211.json")
    guide = """解压后在含 labs 与 research 两个目录的位置打开终端。使用 Python 3.10 或更新版本。

第一步，读本书的汇总并核算。只用标准库，无需联网。
python -X utf8 labs/165-repair-submissions/score_logs.py
python -X utf8 labs/165-repair-submissions/score_logs.py --case MISSING
python -X utf8 labs/165-repair-submissions/score_logs.py --case SKIPPED

archive 是 Pylint 实际提交的汇总。其余七种是本书构造的测试状态，观察评分函数行为。
logged 是十个指定测试名中有记录的个数。passed、failed 为评分器计入两组的数量。
omitted 是没进入分母的数量。denominator 为 passed 加 failed。resolved 是评分器给出的判定。
all_skipped 演示分母为零的特殊分支，不意味着有任何一项显式通过。
line_numbers 给出四份提交的输出行号。eleven_by_four 给出 11 道题和 4 份提交的 44 个组合如何分类。

第二步，取回评分所需的 79 份文件。先在一个独立的 Python 环境里安装读取题集的依赖。
python -m pip install pyarrow==22.0.0
python -B -X utf8 labs/165-repair-submissions/score_logs.py --fetch

按 research/manifests 的四张清单下载题集和提交文件、评分源码及许可、历史输出和报告。
缓存位于本目录的 .references 下。79 份不含当时返回 404 的两项，后者只保留当时的观测。
同名文件校验不合时程序停止。可把包重新解压到空目录，再从那里运行。

第三步，断开网络也可运行。此步会从已核对的 SWE-bench 源码中载入选定的解析和评分定义。
python -B -X utf8 labs/165-repair-submissions/score_logs.py --replay

固定评分代码来自 SWE-bench/SWE-bench 的 1f99135f，MIT 许可在下载目录 swe-grading-20261211/LICENSE。
四份旧日志没有开始与结束标记，单独调用相同的解析器核对名字。版本和方法范围见 Lab165。
只解析文本并核对判定，不运行日志中的命令、待修项目的代码或测试，也不调用模型。
包内为本书代码、汇总和索引，原件及各项目权利归各自作者。
"""
    pack("scoring-evidence", ROOT/"docs/public/labs/scoring-evidence/scoring-evidence.zip", files, guide,
         Path(__file__).with_suffix(".json"))
