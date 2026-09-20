# Lab81 实现静态审查

状态：2026-09-21 静态审查封版。已完整读五份 Lab81 文件与作者交接，I1–I3 均已在最终版定点核到修正；未发现需要在既定离线测试前继续修改的阻塞。本记录不代表任何程序、测试或模型请求已经运行。

## 1．实际范围与所读版本

| 文件 | 字节数 | SHA-256 | 实读范围 |
|---|---:|---|---|
| `labs/81-inference-benchmark/run.py` 首版 | 12482 | `f8a889046fb6439892e29a81126e1de0168d939dec4de7d6beaf34de6312123f` | 全部 258 行 |
| 同文件中断修订版 | 12961 | `81e0c3e5d1932c047cf85b32afb5283fba7b1eddea8cb0997a19f4a18cf85669` | 定点读 176–250 行：提交竞态、当前轮 unknown、后续未开始轮 |
| `labs/81-inference-benchmark/cases.json` | 3438 | `e08b2db77690c1f9cd7ab918b01c16bdb15c8a0ff24e29e0f244ada96a254e24` | 全部 66 行 |
| `labs/81-inference-benchmark/summary.py` 首版 | 13619 | `ecb10c480ba26475158d5f9ad5cc57103a2ce106b7561021106d189b6fa0832c` | 全部 252 行 |
| `labs/81-inference-benchmark/test_benchmark.py` 初读版 | 11155 | `58e30654faef5942edebe066cc1b1678f9da04e20c1cfad17de31eebce0a7160` | 全部 207 行；八个测试方法、辅助人工记录和 mock 范围，只读未执行 |
| `labs/80-model-service/client.py` | 13122 | `dfd38d34eb6473bb0a9ce759c5032ba83617315ca00c96b32c95b8c540a8e45a` | 63–303 行；完整 ChatStream 类、非流式结果函数、run 与 main，含本次采用字段、退出码、保存及流式覆盖关系；未重审 1–62 行 SSE 字节解析器 |

最终交接身份如下，均以磁盘实际字节计算。初读表保留审查过程中的真实版本，不把原问题定位改成修订后的行号。

| 最终文件 | 字节数 | SHA-256 | 最终读取 |
|---|---:|---|---|
| `labs/81-inference-benchmark/run.py` | 12961 | `81e0c3e5d1932c047cf85b32afb5283fba7b1eddea8cb0997a19f4a18cf85669` | 265 行全部已读，补核未变前段和 main |
| `labs/81-inference-benchmark/cases.json` | 3438 | `e08b2db77690c1f9cd7ab918b01c16bdb15c8a0ff24e29e0f244ada96a254e24` | 66 行全文；最终身份未变 |
| `labs/81-inference-benchmark/summary.py` | 15763 | `6fac2b3cd42797d9b338072d9daf8d32ae3188cab3a7434303f328d2f6cc945e` | 最终 284 行全文，包括全部修订分支 |
| `labs/81-inference-benchmark/test_benchmark.py` | 13020 | `7bbbfce986936c314e5ae3f3b402c5627b62ed64b720cac5a557e068b60f348f` | 最终 232 行全文；一次合并输出截断后，补读 30–232 行 |
| `labs/81-inference-benchmark/README.md` | 12041 | `05a0b0fb1b495985ad4521a303276b2d6920aa7e3088141a4fac0431188c6eab` | 全部 188 行；截断输出中遗漏的开头已单独补读 |
| `research/reading/inference-benchmark-lab-author-note.md` | 6529 | `892a2189d17d3fb1b5b26c1402b54cbb60d26454e8a3c7702e5060cb98368df0` | 全部 64 行 |

本代理先前参与统计来源研究并独立审过本实验设计，未撰写这些实现。本次继承已封版设计审查，不重复上游来源阅读。

仅读取文件、打印行号及计算字节 SHA。未导入 Lab/Torch、运行 CLI/help、测试、线程池、子进程、HTTP、统计函数、人工请求模拟或模型。

## 2．已反馈的实际问题

### I1．三项必需点全真时仍可能有合理的质量失败

位置：首版 `summary.py:89–95`，尤其 93 行。

`grade_state` 只接受 `fail`、`quality_pass=False` 且 `not all(criteria)`。但题集还有明确的额外拒绝条件：例如 Q05 的两步计算都对，却另外声称产生了非零量化误差。三项必需点可全真，整体仍应失败；现行格式却迫使评分人把一个已满足的点改假，或者得到 invalid。

已发 root 与实现者。建议保留三项点判断的真实性，允许 `fail + quality_pass=False + 三个 bool`，在 reason 写明额外的实质矛盾；也可以用明确的拒绝字段实现同一含义。无需增加模型题集或运行。

已闭合：最终 `summary.py:83–96` 要求已评行填写依据，并允许三项全真但整体 fail；README 136–143 行明确如何填写；原有测试方法内 203–206 行补了该人工判分断言。这里只核代码与文字，没有执行断言。

### I2．协议完成判断应排除外层身份/终态的显式矛盾

位置：首版 `summary.py:128–136`。

当前完成条件核请求、inner SHA、状态、HTTP、DONE 和模型名，但未核 `outer.task_id` 是否对应当前计划项，也未排除 `child_started=False` 与 `child_exited` 的矛盾。建议将这两个最小一致性条件并入 P，遇到矛盾记录 issues，不把拷错项目或自相矛盾的记录计成协议完成。该建议已发实现者；不要求泛化成任意文件篡改测试平台。

已闭合：最终 `summary.py:118–151` 加入两项一致性条件并记录 issues；原有测试方法 208–229 行包含正确基线、身份变化和 child_started 矛盾分支。未执行。

### I3．现存坏 JSON 不能被分类成文件缺失

位置：首版 `summary.py:18–25、106–107`。

`load` 的 error 同时覆盖不存在、不可解析 JSON 和非 object，但后续只要 error 非空就选择 `outer_record_missing/inner_result_missing`。因此已经存在却写了一半或格式不符的文件被统计为“不存在”，违背设计里缺文件与坏文件分别记录的合同。错误字符串仍保留有帮助，但不能替代正确的分类字段。

建议在最小读取层区分 missing 与 invalid，保留实际 error。子进程中止可能留下部分 JSON，属于现有失败范围；无需扩展随机故障测试矩阵。已发送 root 与实现者。

已闭合：最终 `summary.py:102–117` 对存在却未能读成合法对象的 outer/inner 使用 invalid 默认状态，不存在则 missing，原读取错误仍进入 issues。此次仅源码核对，没有新增故障注入或测试方法。

## 3．已核到的设计落实

- Q01/Q02/Q03/Q05 已把梯度/计算过程/办法理由写进原问，关闭隐藏判分点；六题及四轮规模未增加。
- runner 先排他创建 attempt，持有所有 24 个计划 ID、评分空行和 payload，然后才建任务；`client/` 留给 Lab80 自己排他创建。每条仅一条 CLI 参数数组，无 shell 字符串、自动重试或额外预热。
- 每个 worker 只写自己的目录；主线程控制轮次与收尾。`task_total_seconds` 的截止在 stdout/stderr 关闭后、自身 outer JSON 写盘前；轮时长则包含 worker 产物收尾，不能将两种边界混为同一个量。
- Lab80 的 `--stream` 覆盖关系、实际 request 文件、首段非空 content 和最后内部 elapsed 时点与采用字段相符；响应 error、结束状态、保存身份与外层返回分别保留。子进程等待 60 秒不被写成端到端精确硬截止。
- 新 runner 的 `submission_attempted` 在 submit 前标记，覆盖已接受工作但 future 尚未赋值的中断窗口；缺失 future 不再自动证明未运行。最终收尾只有确知未进入的轮次才记未开始，已经开始的轮缺 outer 保留未知。已读此修订，未动态触发中断。
- 汇总器是标准库独立读取，不导入 runner 或 Lab80。计划必须包含固定 24 个 ID；`graded=pass+fail`，unscorable/unreviewed/invalid 单列。首段延迟只取协议完成且有有效时值者，单列样本数与缺值原因。R7、空集合 null、超时单独分组和不计算 pooled p95 的实现与固定小样本口径一致。
- 已完整读测试初版的八个方法。它们使用人工 JSON、临时目录、预给时钟值及对子进程的 mock；真实 `subprocess.run` 与 `ThreadPoolExecutor` 被禁止。覆盖固定计划/排他目录、一次 CLI 参数和外层时间、超时保留前缀、当前未知与后续未开始、R7 边界、分母/首段集合、未评/坏评分、DONE 与 inner 身份。人工时间和内容被显式标成 fixture；这些测试即使将来通过，也不能证明实际线程调度、子进程终止、HTTP 或模型行为。
- 最终测试仍为八个方法，禁止真实 child/pool 的 mock 已移到 prepare 之前。原有测试方法内补充了 round-finish 缺失、终态 unknown 不得给最终有效值，以及 I1/I2 的人工分支，没有增加真实执行面。
- root 补充的最终值门槛已在 `summary.py:190–231` 核到：除评分完成，还要求有效轮终态与全部项目可分类；否则保留已知有效数、final 为 null。`6-P` 更名为“未确认协议完成”，不把未知/取消统称服务失败。它仍只是保存产物的保守分类，不声称恢复了缺失事实。
- README 的命令、工作目录、已有服务前提、固定 24 次计划、评分编辑范围、新报告拒覆盖、Ctrl+C 和时钟解释均与实现相符。源文件绑定记录可追溯版本，既有环境 JSON 明确由读者提供，不伪装自动核验。README 没有预填模型成绩或声称离线测试证明真实服务性能。

## 4．交接与未测范围

本次反馈的 I1–I3 已静态闭合，五份文件与作者交接身份一致。按当前固定范围，可以交由 root 进行其已安排的八项离线人工测试；本代理不执行或追加测试。原设计/本次审查的计划请求数不是实际 HTTP 次数。

未做 AST/compile/import、CLI/help、单元测试、线程池、子进程、HTTP、模型或统计函数执行；所有辅助程序仅做文件读取、行号与 SHA。未验证实际操作系统进程中断、并发调度、超时回收、服务端取消、模型内容质量、缓存命中、吞吐或设备性能。未扩展系统强杀、重复 Ctrl+C、磁盘故障的通用恢复保证。只读汇总的有限一致性检查也不是任意历史文件被篡改后的安全审计。
