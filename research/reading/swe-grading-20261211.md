# 一项测试没记下来，与写着“跳过”有什么差别

2026-12-11 接续[两道题的评分清单](swe-test-scope-20261211.md)和[复查文章带读](../../docs/zh-cn/papers/swe-test-scope.md)。在 SWE-bench 仓库按复查文日期之前的提交固定到 `1f99135f`（2026-02-19 UTC）。这给了一个可查的实现版本。OpenAI 内部运行与四份 Claude 提交所用的实际版本、容器、命令、逐项测试输出仍未确定。

## 从名字读回一次判定

先读[评分代码](https://github.com/SWE-bench/SWE-bench/blob/1f99135f07a7b25122983fd8d3abf9667be2a25e/swebench/harness/grading.py)全文、[枚举和分隔符](https://github.com/SWE-bench/SWE-bench/blob/1f99135f07a7b25122983fd8d3abf9667be2a25e/swebench/harness/constants/__init__.py)及 [TestSpec 字段](https://github.com/SWE-bench/SWE-bench/blob/1f99135f07a7b25122983fd8d3abf9667be2a25e/swebench/types.py#L24-L45)。再读 [Python 解析器的 pytest_options、SymPy 两段与仓库名映射](https://github.com/SWE-bench/SWE-bench/blob/1f99135f07a7b25122983fd8d3abf9667be2a25e/swebench/harness/log_parsers/python.py)。上游 MIT，五份文件保留在忽略目录，散列与版本见[固定清单](../manifests/swe-grading-20261211.json)。

`get_eval_report` 要先通过补丁存在性及日志检查。`get_logs_eval` 发现超时等终止标记会返回空表与否定标志。通过日志检查后才截取开始、结束标记之间的文字，交给相应的解析器。解析结果按测试名查找。同名记录写入字典，后一个值能替换前一个值。`get_eval_tests_report` 依次遍历题集给的修复、回归两组名字。这里固定选用 `pass_and_fail` 这个分支，另外的 `fail_only` 有不同逻辑。

设一组名字里被计成功和失败的条数分别为 $s$ 和 $f$。`compute_fail_to_pass` 和 `compute_pass_to_pass` 在 $s+f>0$ 时返回 $s/(s+f)$，在 $s+f=0$ 时均返回 1。两组比值都为 1 才由这段程序标为完全解决。一个容易读错的注释提到安静地成功。实际 `test_passed` 要求名字存在，`test_failed` 对缺失名字会返回真。对 `SKIPPED`，两者都返回假。

## 把 14 组构造输入送入这段代码

[复查程序](swe-grading-20261211.py)先核对 Git blob 与 SHA-256，再只编译列出的类型、常量和函数定义。给两个仓库名分别接上已核对的解析函数，显式选择上述计分分支。使用固定 Parquet 的真实题号和测试名，两侧标记、测试状态文字及非空补丁占位值是教材构造的。没有执行待测代码、克隆待修仓库、启动容器或重建历史评测。记录中 `found` 指日志检查是否通过。每个二元数组的顺序是成功、失败。[所有输入的摘要与计分结果](swe-grading-20261211.json)

### Pylint 的十个修复名和空回归表

只换第一个名字的状态，另九个一律给 `PASSED`。最后一行把全部十个置为跳过，单独检查分母变成零的分支。

| 输入 | 修复组的成功、失败 | 代码返回的解决状态 |
| --- | --- | --- |
| PASSED | 10、0 | 完全 |
| FAILED | 9、1 | 部分 |
| ERROR | 9、1 | 部分 |
| XFAIL | 10、0 | 完全 |
| SKIPPED | 9、0 | 完全 |
| 缺少这一行 | 9、1 | 部分 |
| 十项全为 SKIPPED | 0、0 | 完全 |

“完全”在这里专指评分函数的返回值。最后一行没有一条实际通过的记录。建立自己的评测时，应该同时列出要求数、实际收集数、明确通过、跳过和未知。遇到空分母时，先说明这一组原本就没有任务，还是一组应做的检查全没形成有效结果。

### SymPy 的一个修复名和 113 个回归名

基线把每个清单名都标成 `ok`，修复名为 `test_solve_modular`。`test_residue` 未列在两组名字里。下表每行均从基线单独构造。

| 输入 | 修复组 | 回归组 | 是否记解决 |
| --- | --- | --- | --- |
| 全部按基线 | 1、0 | 113、0 | 是 |
| 另加清单外的 test_residue 失败 | 1、0 | 113、0 | 是 |
| 用 test_residue 通过替换修复行 | 0、1 | 113、0 | 否 |
| 少第一条回归记录 | 1、0 | 112、1 | 否 |
| 修复名出现两次，先失败后通过 | 1、0 | 113、0 | 是 |
| 同样两行，先通过后失败 | 0、1 | 113、0 | 否 |
| 全部通过的文字后又有超时标记 | 未汇总 | 未汇总 | 否 |

第二行的额外失败被解析到了，状态表有 115 项。评分时没有遍历那项。最后一行则在解析前返回。仅仅记录“未解决”，会丢失这两步之间的区别。

## 与实际记录分开核对

完成这些构造对照后，另从四份公开提交找到[两题的八份历史测试输出和八份报告](swe-output-20261211.md)。可核对收集异常、失败断言和评分项。上面十项全跳过的输入仅用于理解边界行为，在这八份历史报告里没有观察到这个案例。

## 重做

先按 [Claude 四份提交的输入说明](claude-swe-20261211.md)准备固定题集，使用 PyArrow 22.0.0。下面两条命令可使用同一份 Parquet。默认路径也可指向已核对的 Devstral 题集。

~~~sh
python -B -X utf8 research/reading/claude-swe-20261211.py --fetch --output submissions.json
python -I -B -X utf8 research/reading/swe-grading-20261211.py --fetch --dataset .references/claude-swe-20261211/verified-test.parquet --output counts.json
~~~

从独立空目录取回五份源码和许可文件，再关闭下载选项复跑。两次输出的 SHA-256 都为 `19d676aac6c4a7e8cb926981ce9857c580b594771a8d058080f71a42e45dc82e`。替换临时副本的 `grading.py` 为错误内容后，校验拒绝该文件，已生成的输出保留原字节。
