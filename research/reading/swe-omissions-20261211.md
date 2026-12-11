# 11 个题号能否在另一套环境里通过

[Claude 3.7 Sonnet 的附录](https://www.anthropic.com/news/claude-3-7-sonnet)列出 11 个在当时内部环境里无法通过参考修改的题号。在[四份公开存档](claude-swe-20261211.md)中，其中部分题号却在解决名单里。这里把一行拆成一份提交、一个题号，再核同一行对应的评分表。四份存档与内部评测是否用同一环境、补丁或测试版本仍然未知。

## 先用一个读图失败的例子

`matplotlib__matplotlib-20488` 四次均记未解决。打开任意一行的评分表，查 `FAIL_TO_PASS`。它唯一的名字 `test_huge_range_log[png--1]` 出现在成功列表里。回归组的 111 个名字中，110 个记成功，余下一个是 `test_https_imread_smoketest`。

再看相应输出。该测试带有网络和不稳定标记，调用读图函数取远程图片。回溯在请求图片时出现 HTTP 403，末尾汇总也列出同名测试失败。行号从 1 算起。

| 记录 | 读图 | HTTP 403 | 失败汇总 |
| --- | ---: | ---: | ---: |
| [3.5 更新版 输出](https://swe-bench-submissions.s3.amazonaws.com/verified/20241022_tools_claude-3-5-sonnet-updated/logs/matplotlib__matplotlib-20488/test_output.txt) · [评分](https://swe-bench-submissions.s3.amazonaws.com/verified/20241022_tools_claude-3-5-sonnet-updated/logs/matplotlib__matplotlib-20488/report.json) | 411 | 436 | 658 |
| [3.7 Sonnet 输出](https://swe-bench-submissions.s3.amazonaws.com/verified/20250224_tools_claude-3-7-sonnet/logs/matplotlib__matplotlib-20488/test_output.txt) · [评分](https://swe-bench-submissions.s3.amazonaws.com/verified/20250224_tools_claude-3-7-sonnet/logs/matplotlib__matplotlib-20488/report.json) | 420 | 445 | 667 |
| [Opus 4 输出](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-opus/logs/matplotlib__matplotlib-20488/test_output.txt) · [评分](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-opus/logs/matplotlib__matplotlib-20488/report.json) | 414 | 439 | 661 |
| [Sonnet 4 输出](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-sonnet/logs/matplotlib__matplotlib-20488/test_output.txt) · [评分](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-sonnet/logs/matplotlib__matplotlib-20488/report.json) | 400 | 425 | 647 |

即使这四份提交都在修复项上成功，保留的回归条件仍会使题目得零分。若只看新增修复项，统计就会变。是否应该替换远程图片、怎样重做对照，需查项目需要的网络行为、基线和参考补丁。这些日志不能说明远程请求为何被拒绝，也不能认定这就是内部评测排除本题的原因。检查过程没有访问图片地址或修改判定。

## 44 个组合里为什么只有 40 张测试清单

[固定清单](../manifests/swe-omissions-20261211.json)从四份元数据指向的公开地址按题号取文件。2026-12-11 请求了 44 份评分报告，取到 42 份。加上上面的四份输出，共 46 份，797,986 字节。两项 404 的状态和地址单列，未把错误页当作报告。

- 3.5 更新版的 `django__django-10097` 在原提交的 `no_generation` 名单，`sphinx-doc__sphinx-8595` 在 `no_logs` 名单。这两项没有评分报告。
- 两份 Claude 4 提交的 `sphinx-doc__sphinx-8595` 有报告。两份都写补丁存在，但 `patch_successfully_applied` 为假，未给出逐项测试表。保留字段事实，具体到哪一步失败不能由这个标志确定。
- 其余 40 份有测试表。将两组的成功与失败名分别合回，和固定题集中的两份清单逐名比对，包括重复次数。40 份全部吻合。修复组、回归组都无失败的有 19 份，仅修复组有失败的 8 份，仅回归组有失败的 5 份，两组都有失败的 8 份。这里说“组有失败”按报告字段定义，缺失状态也可能被计入失败，参见[一个收集错误与十项失败](swe-output-20261211.md)。

42 份报告各自的解决标志与四份总表中的题号成员关系逐项相符。其余两格保留为没有报告。下表从原始解决集合扣掉那一组里已解决的题数，未额外剔除缺报告或缺测试表的题。

| 提交 | 500 题中解决 | 11 题中解决 | 余下 489 题中解决 |
| --- | ---: | ---: | ---: |
| 3.5 更新版 | 245 | 5 | 240 |
| 3.7 Sonnet | 316 | 5 | 311 |
| Opus 4 | 366 | 5 | 361 |
| Sonnet 4 | 362 | 4 | 358 |

## 复算

先按[题集和提交输入](claude-swe-20261211.md)取得固定文件。从根目录运行[复算程序](swe-omissions-20261211.py)，可把 `--cache` 指到空目录。`--fetch` 只取清单内确实取得过的 46 份文件。两项缺件按当时的观测与归档名单对照，不能据此断言它们此后一直缺失。

~~~sh
python -I -B -X utf8 research/reading/swe-omissions-20261211.py --fetch --dataset .references/claude-swe-20261211/verified-test.parquet --output counts.json
~~~

独立目录重新取得 46 个文件后再关闭下载重算，两个输出与[逐题记录](swe-omissions-20261211.json)逐字节一致。把临时副本中的一份输出损坏后再次运行，程序拒绝输入，已有记录保留。上游的测试和模型没有在这里重跑，原件留在忽略目录。
