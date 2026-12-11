"""Pack the reader scripts, our aggregate counts and checksums, without upstream files."""
from pathlib import Path
from part16_reader_archive import ROOT, pack

if __name__ == "__main__":
    paths = ["labs/165-repair-submissions/compare_verified.py",
             "labs/165-repair-submissions/verified-counts.json",
             "research/manifests/claude-swe-20261211.json",
             "LICENSE.md", "THIRD_PARTY_NOTICES.md"]
    for name in ("claude-swe", "swe-test-scope"):
        paths.extend(f"research/reading/{name}-20261211.{suffix}" for suffix in ("py", "json"))
    instructions = """解压后在含 labs 和 research 两个目录的文件夹打开终端。用 Python 3.10 或更新版本。

用包内的合计数复算，离线、只需标准库
python labs/165-repair-submissions/compare_verified.py
python labs/165-repair-submissions/compare_verified.py --pair sonnet37 sonnet4 --scope omit

--pair 后选两个不同的提交，依次为左和右。可用 sonnet35、sonnet37、opus4、sonnet4。
--scope 可选 all（全部）、omit（去掉同一批 11 题）、fail（把它们统一判为失败）、long（公开难度列的两档长题）。
verified-counts.json 的每一位按 models 的顺序表示题号是否在该次提交的解决列表中，1 表示在。
both、left_only、right_only、neither 分别为两方都有、左方独有、右方独有和双方都没有的题数。
different 为两方不同的题数，gap 为左方减右方的解决数。

从原始题号重做上面的表和两道测试范围练习
在独立 Python 环境安装 python -m pip install pyarrow==22.0.0
python labs/165-repair-submissions/compare_verified.py --fetch
python labs/165-repair-submissions/compare_verified.py --recount

首次按 research/manifests/claude-swe-20261211.json 下载固定版本的题集和四份提交的相关文件，核对散列。
再次用 --recount 从 .references 读取，缺文件或内容不符会报错。若需独立缓存可给两条命令都加 --cache 加目录名。
research/reading/swe-test-scope-20261211.json 记录两道题的字段检查和根列表。
没有调用 Claude、执行仓库补丁或运行上游测试。题集、代码与提交的权利归原作者，包内不含原件。
"""
    pack("claude-repairs", ROOT / "docs/public/labs/claude-repairs/claude-repairs.zip",
         [ROOT / path for path in paths], instructions, Path(__file__).with_suffix(".json"))
