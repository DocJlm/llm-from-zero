# Lab81 作者交接：固定并发对照与离线汇总

2026-09-21。代码、题集、README和离线测试已编写；**作者没有执行 Lab81 的测试、CLI/help、import、子进程、线程池、HTTP请求或模型**，也没有执行旧Lab80。此文是待独立审查/执行的交接，不是“实验通过”或性能报告。没有生成模型成绩、曲线或运行产物。

## 已交付接口

- `labs/81-inference-benchmark/cases.json`：六题，每题三个准则，保留实质错误示例。
- `run.py --out <全新attempt目录> --environment <非空JSON对象context.json>`：先保存全部24项plan、24行未评grades、题目和payload；按R01 A/C1、R02 B/C2、R03 B/C2、R04 A/C1执行Lab80 CLI。固定socket操作30秒、subprocess等待60秒、无重试、无预热，无额外模型请求。
- `summary.py --run <已有attempt目录> --out <新报告JSON>`：只读产物与人工评分，保留24项、四轮和缺失信息。不导入runner、不调用子进程或网络。
- README：已有服务的上下文填写、真实运行、取消、评分、离线汇总及离线检查步骤。
- `test_benchmark.py`：八个具名测试方法，只用临时人工文件、mock和预置时钟值。作者没有运行。

正文作者可直接引用的离线命令是 `python3.12 -B -X utf8 -m unittest discover -s labs/81-inference-benchmark -p test_benchmark.py -v`。它不需要服务，但结果不能代替真实请求的验证。

## 相对冻结设计的明确修订

冻结设计 `inference-benchmark-lab-design.md` 没有继续改写，以下修订均已落实到实际题集/代码/README：

1. Q01、Q05明确要求计算过程；Q02、Q03明确要求理由，避免问法没有要求却由评分准则扣分。实际六问以cases.json为准。
2. `graded=pass+fail`，unscorable与unreviewed单列。初始criteria三个null、quality_pass=null。允许三必需点全true但整体fail：reason必须解释额外实质错误，不能迫使评分人把已满足的点改假。
3. 只记父进程subprocess调用时点和客户端响应证据。不声称观察到OS实际启动或服务器到达次序。没有到达证据时server_arrival_time为null。
4. 首段内容分位数只选协议完成P中有有限非负first_content记录的项，明确n与缺失原因；不会将失败流收到的一段文字混入该集合。
5. 缺终态时采取保守unknown：submit附近可能已经接受工作而future尚未赋值，记录submission_attempted；已开始轮次缺outer记outer_record_missing，只有明确未进入的后续轮次才能not_started。
6. `task_total_seconds`止于日志关闭后、outer-result写入前，不包含它自己的终态JSON写盘；完整轮时长D包含请求收尾文件写入。
7. 协议P同时核外层task_id、child_started一致性、inner产物哈希、实际请求覆盖、HTTP200、DONE、模型/响应身份与stop/length终态。只做已有产物的有限一致性检查，不重新实现SSE。
8. `known_effective_passes`是已知下界。带final的有效值还要求轮收尾记录有效、六项有明确可分类终态、没有待评/无效评分；缺失/unknown时保留null。`protocol_not_confirmed_complete=6-P`明确含取消、未启动和未知，不当统一的服务器失败数。
9. 现存但不能解析为JSON对象的outer/inner文件记invalid；确实不存在的文件才记missing，保留实际读取错误，不混为一种结束状态。

subprocess等待timeout不等于精确60秒硬截止；创建、终止和回收开销另计。采用root已核的CPython3.12.10边界，作者全文读了本地 `inference-benchmark-driver.md`，没有再扩读上游或执行来源代码。

## 八项预设离线检查的范围

| 方法 | 预设人工检查 |
|---|---|
| test_prepare_fixed_plan_and_exclusive_output | 24项/ABBA/未评null/client子目录留空/拒绝复用输出 |
| test_one_mocked_cli_and_outer_timing | 单次mock CLI、参数数组、shellFalse、60秒等待参数、人工时间差、日志关闭 |
| test_mock_timeout_keeps_partial_files | mock TimeoutExpired，保留人工响应前缀，缺inner与cleanup未知 |
| test_interrupt_preserves_current_unknown_and_later_unstarted | mock轮函数中断，当前6项unknown、后续18项未开始，无真实线程池 |
| test_r7_empty_single_and_tail | 空/单值/R7插值；拒绝bool、负数与非有限数 |
| test_full_denominators_and_first_content_subset | 混合人工产物、graded分母、unscorable、E/6和完整D、first_content集合；已评分但round缺失或outer未知时final为null |
| test_unreviewed_keeps_quality_pending_and_invalid_grades_visible | 未评保持pending、重复ID不丢24项；三criteria全true但有额外矛盾可整体fail |
| test_missing_done_and_changed_inner_identity_are_not_complete | inner哈希改变、缺DONE、outer task_id不匹配或child_started矛盾均不进入P |

`setUp`在prepare之前启用真实子进程与线程池的禁止mock；具体子进程分支测试再用局部mock替代，没有真实socket或模型。这些是拟执行断言，不能标记为已通过。所有时间/文本都显式标人工unit fixture，不是采集的请求数据。

## 有意保留的范围

不计算token吞吐、TPOT、ITL、pooled分位数，不画图，不访问metrics，不做服务重启/清缓存或配置扫描。没有服务器实际到达/回收观测；硬终止、断电、磁盘故障及重复强制中断不能保证最后一份记录完整。人工评分结论不由代码生成。

只有root在独立静态审查闭合后安排一次既定离线测试；作者不自行“先试一次”。没有实际执行24请求，所有运行步骤留给读者。

## 本次落盘身份

以下为作者收口时的实际磁盘字节，非内存字符串估算：

| 文件 | 字节数 | SHA-256 |
|---|---:|---|
| cases.json | 3438 | `e08b2db77690c1f9cd7ab918b01c16bdb15c8a0ff24e29e0f244ada96a254e24` |
| run.py | 12961 | `81e0c3e5d1932c047cf85b32afb5283fba7b1eddea8cb0997a19f4a18cf85669` |
| summary.py | 15763 | `6fac2b3cd42797d9b338072d9daf8d32ae3188cab3a7434303f328d2f6cc945e` |
| README.md | 12041 | `05a0b0fb1b495985ad4521a303276b2d6920aa7e3088141a4fac0431188c6eab` |
| test_benchmark.py | 13020 | `7bbbfce986936c314e5ae3f3b402c5627b62ed64b720cac5a557e068b60f348f` |

当前只通过静态文字检查及文件身份读取确认落盘；没有运行AST/compile/import来替代上述未执行说明。独立审查与实际离线执行的状态由各自后续记录补充。
