# 为什么一次收集错误会记成十项失败

2026-12-11。从[四份 Tools 提交的元数据](../manifests/claude-swe-20261211.json)找到各自 `assets.logs` 公开存储路径。用[两道题的编号](swe-test-scope-20261211.md)取得八份 `test_output.txt` 与八份 `report.json`，共 197,982 字节。[上游对存档的说明](https://github.com/SWE-bench/experiments) · [十六份原件定位与散列](../manifests/swe-output-20261211.json)

范围为逐份核查测试启动命令、出错位置、摘要和评分表。没有通读环境初始化输出、取得模型私有轨迹、运行补丁或重新判断提交是否完全满足题意。链接里的行号从 1 起计。Pylint 列给出导入错误所在行，SymPy 列依次给出求根函数检查与评分项内断言所在行。

| 提交 | Pylint 4551 | SymPy 18199 |
| --- | --- | --- |
| 3.5 更新版 | [444 行](https://swe-bench-submissions.s3.amazonaws.com/verified/20241022_tools_claude-3-5-sonnet-updated/logs/pylint-dev__pylint-4551/test_output.txt) · [评分](https://swe-bench-submissions.s3.amazonaws.com/verified/20241022_tools_claude-3-5-sonnet-updated/logs/pylint-dev__pylint-4551/report.json) | [470 与 491 行](https://swe-bench-submissions.s3.amazonaws.com/verified/20241022_tools_claude-3-5-sonnet-updated/logs/sympy__sympy-18199/test_output.txt) · [评分](https://swe-bench-submissions.s3.amazonaws.com/verified/20241022_tools_claude-3-5-sonnet-updated/logs/sympy__sympy-18199/report.json) |
| 3.7 Sonnet | [442 行](https://swe-bench-submissions.s3.amazonaws.com/verified/20250224_tools_claude-3-7-sonnet/logs/pylint-dev__pylint-4551/test_output.txt) · [评分](https://swe-bench-submissions.s3.amazonaws.com/verified/20250224_tools_claude-3-7-sonnet/logs/pylint-dev__pylint-4551/report.json) | [603 与 624 行](https://swe-bench-submissions.s3.amazonaws.com/verified/20250224_tools_claude-3-7-sonnet/logs/sympy__sympy-18199/test_output.txt) · [评分](https://swe-bench-submissions.s3.amazonaws.com/verified/20250224_tools_claude-3-7-sonnet/logs/sympy__sympy-18199/report.json) |
| Opus 4 | [494 行](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-opus/logs/pylint-dev__pylint-4551/test_output.txt) · [评分](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-opus/logs/pylint-dev__pylint-4551/report.json) | [498 与 519 行](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-opus/logs/sympy__sympy-18199/test_output.txt) · [评分](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-opus/logs/sympy__sympy-18199/report.json) |
| Sonnet 4 | [542 行](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-sonnet/logs/pylint-dev__pylint-4551/test_output.txt) · [评分](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-sonnet/logs/pylint-dev__pylint-4551/report.json) | [483 与 504 行](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-sonnet/logs/sympy__sympy-18199/test_output.txt) · [评分](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-sonnet/logs/sympy__sympy-18199/report.json) |

## 一次错误和十项失败是怎样对应的

四份 Pylint 输出都显示仅对 `tests/unittest_pyreverse_writer.py` 运行 pytest。收集时导入 `get_annotation` 失败，随后中断。四份报告却都在 `FAIL_TO_PASS.failure` 写了十个名字。题集要核的是十个修复项，四份输出里没有这十项各自的通过或失败状态。用[固定评分代码](swe-grading-20261211.md)对名单逐个查找，缺失项逐一列为失败，恰好对回报告的十个名字。这里不能写成十条断言都实际运行并发现了十个独立错误。

## 三个失败、一个异常和一个未过的修复项

四份 SymPy 输出的测试命令都明确选择 `test_residue.py` 和 `test_solveset.py`。测试汇总均为通过 113、失败 3、跳过 3、预期失败 12、异常 1。后面的评分报告均为一项需修复的测试未过、113 项原有检查通过。

- 异常位于 `test_residue`。输出指向求解 $x^{31}\equiv29\pmod{74}$ 的断言，函数报尚未实现这种合数模数。题面关注零余数，这里的余数为 29。输出不能证明同一函数中的七个新增断言都跑到了。
- `test_solve_trig` 和 `test_solve_hyperbolic` 的断言失败。它们和 `test_residue` 都不在该题的两张评分清单里。
- 出现在修复清单的 `test_solve_modular` 明确为失败。四份回溯都指向求解 $x^3\equiv1\pmod{8}$ 的断言。这个非零余数的检查已足以使报告落在未解决一侧。不能据此断言同文件内稍后的模 9 断言也失败。

这八份报告让我们把“哪一项影响计分”具体指到测试名。要说“若只按题面判，原补丁都能过”，仍需另查各份实际改动、独立验证题意，并检查是否破坏原有行为。此处没有改动原判。

## 两种格式与复算范围

[检查脚本](swe-output-20261211.py)先检查提交文件的 Git 对象和 SHA-256，再用元数据逐一核对存档地址。每题从固定 Parquet 取得两份测试清单，基于所选版本的 Python 日志解析器及 `pass_and_fail` 规则，比较四类状态、每类中成功和失败的名字及数量，并且把最终解决标记对回各份公开提交的名单。没有根据总数相同就判断两次评测相同。

3.5 更新版、3.7 的报告顶层各有一层题号。四份较早的日志都缺少所选 2026 年代码要求的起止标记，因此该版 `get_logs_eval` 不接受它们。保留这一项差异，单独让解析函数读取未加标记的原文。两份 Claude 4 提交的四份日志则都有一对起止标记，可以由该函数直接解析。八份逐名比较全部相符。这是用一个已知版本解释归档结果，原先具体运行的是哪个提交仍未知。[逐份行号和比对结果](swe-output-20261211.json)

先按[评分函数检查](swe-grading-20261211.md)准备固定题集、四份提交文件和评分源码。再从项目根目录执行。

~~~sh
python -I -B -X utf8 research/reading/swe-output-20261211.py --fetch --dataset .references/claude-swe-20261211/verified-test.parquet --output check.json
~~~

另用临时空目录只取这十六个历史输出与报告，随后去掉 `--fetch` 离线复跑。两份结果与登记结果逐字节一致。破坏临时目录里的一份测试输出后，检查程序拒绝了该输入，先前的结果文件保持原样。各项目文件、输出和报告归各自权利人，原件留在忽略目录。
