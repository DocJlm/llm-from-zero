# Lab75 独立静态实现审查

2026-09-21。审查者 `/root/kl_independent_review`；scheduler 作者 root，其余实现作者 `/root/olmo_lab_review`。本人未参与本批设计/代码撰写，只新增本记录，不改源、配置、设计、作者记录、结果或 Git。

**结论：在固定 4 stage、8 microbatch、2 队列×2 组正整数耗时、零通信的范围内，未发现首次固定执行前必须修正的实质问题。** 可以交 root 进行既定唯一四图运行；本结论不是模拟结果、保存包验收或网页验收。没有求不均衡总时长，也没有通过执行任何候选来获得结论。

## 1. 完整读取范围及版本

八个实现文件全文已读；行号来自当前原文件。全部 SHA 与作者 handoff 一致。

| labs/75-pipeline-schedules/ 文件 | 完整行数 | 字节 | SHA256 |
| --- | ---: | ---: | --- |
| `scheduler.py` | 117 | 5971 | `430a97e63f9e1ff442d7f988af5d163bd4627ae415c789c1c18b663009b03f6f` |
| `checker.py` | 168 | 10425 | `e2d8c465a899a42f09b80ca9517347b5d084a78f9c5cc42a997cafafcc4a7c56` |
| `protocol.py` | 113 | 6051 | `3223caaed25a0e25af673381c49b41e57f8037217cb23badacc80d8d3c5391be` |
| `run_lab.py` | 169 | 9186 | `e96fa2985e48ea9f71cb5bb928fa1a539f0e171477e10138de77e102b9ce4416` |
| `renderer.py` | 18 | 1061 | `bf784ba28425e16d14a053a5523845a64bfe803b532248cd5730c0306e4c5c97` |
| `viewer.html` | 198 | 17777 | `5405b961d401a92585a8576f270b7f7518140e388a12d8eb2438a36a6a8a6a25` |
| `config.json` | 36 | 2408 | `e5327cad6f86782bdcc1b2907344a21cc1f73cfd9b8f9234214979de88a10620` |
| `README.md` | 81 | 7651 | `ceede5ade2b33557d8b9e9bfd207c53312a929ff30d5da63316294f749e05a7d` |

另全文读以下 research/reading 文件。初次合并输出在设计独立审查中段截断，已单独补读该文件 90–156 行，未把截断输出当完整阅读。

| 文件 | 行数 | SHA256 |
| --- | ---: | --- |
| `training-systems-pipeline-design.md` | 72 | `596abfa1b4fb0ce31be2392ebb2a671975f54b9a06ba986bb57794be638be187` |
| `training-systems-pipeline-design.json` | 36 | `e5327cad6f86782bdcc1b2907344a21cc1f73cfd9b8f9234214979de88a10620` |
| `training-systems-pipeline-design-independent-review.md` | 156 | `f63dc7df8d8f5818ba7c900b848d97c0aa9c3db3b0edeca1abd2ea76e07b3be0` |
| `training-systems-pipeline-root-intake.md` | 11 | `c443932f5841fc1c434421951a275900c77c16ddf39e9765ab1b85c3523a5f6c` |
| `training-systems-pipeline-lab-root-preflight.md` | 15 | `9b5cdf72c2feaa2ab061b0023e87c594e148e0d7fcc82869279fdea52c5169a9` |
| `training-systems-pipeline-lab-author-check.md` | 62 | `248892f98b908321208be5afb10e30d4d630718143ea1777b44f10ec7387d566` |
| `training-systems-pipeline-lab-handoff.md` | 57 | `91a8f4daa111bf8517ad12bf9321570fc13997455431a78e71bdb5696c393c4a` |

`training-systems-pipeline-reading.md` 本轮仅核生成合同身份（13496 B，SHA `60afb59f3800c0057e206dde3f2901ddc2efc276f16602f8da79f4b99cd98a99`），未新增全文阅读，更未重新读其论文/PyTorch 上游。原文依据继承现有明确研究记录，不冒称本轮原文审计。

## 2. 调度器：队头、结束与保留

- `scheduler.py:4–17` 自行构造队列；1F1B 的 warmup 按当前 fixture 得到四份指定顺序，不借 checker 的字面队列。`55–75` 只看每 stage 当前 index，设备忙或前驱未完成就等待，不跨过队头另选事件。前驱包括本地上一项、F 的上游 F、B 的本地 F 与下游 B。
- `38–54` 先处理所有 end=t 的运行事件，再由 `55–90` 启动新项。正 duration 排除了同刻新开始即完成；每 stage 的 running 记录保证串行占用。`102–104` 无运行项但未完成会明确失败；否则跳最早 end，不用 sleep/busy-loop。
- `98–101` 以全部 64 项 completed 为终止条件，还核 running/active 均空、所有队列取尽；不是最后 B 刚启动就结束。`106–117` 之后才统计和写逻辑更新边界，没有真实 optimizer。
- `28–31` 先把容器装进调用者 sink；开始事件对象、日志、区间、队列位置、attempted/completed 计数分别持有。`79–90` 的事件和区间是同一批可见对象，后续 end 写回也保留在报告中；普通异常不依赖函数最终 return 才取得已生成数据。当前活动集合的检查点快照在每个变更时刻 end/start 全部处理后保存，部分异常时则以已有事件/区间/日志和最后成功快照说明进度，不能把它误称完整时点快照。

## 3. 独立检查：没有第二次排程

`checker.py:3–10` 的队列是独立字面常量；本轮 AST literal_eval 比较它与设计字面数组一致，没有调用候选 local_queue。`38–58` 检查完整 64 ID 恰好一次、字段与 ID 对应、全部 completed、逻辑版本、队列耗尽以及 attempted/completed。

`60–87` 从独立队列和 F/B 定义重新构造前驱集合，要求候选自报集合精确一致，再用原事件 end 核 `start=max(pred.end)`、固定耗时与串行。检查器没有推进全局时钟或另生成事件；这证明范围是**给定队列下没有多余空等**，不是所有算法的全局最优调度。

`89–104` 核每个 start/end 日志恰好一次、时间来自原事件，并按 `(time,end优先)` 核所有同刻结束在所有开始之前。`106–137` 用已保存 F_start/B_end 构成半开区间，逐变化时点查询 membership，与候选累计集合/计数/字节对照，不共用增减 helper。最后归零及队列峰值均有独立检查。`139–168` 核事件总时间、各 stage 忙/闲、利用率分母、均衡纸面关系和末尾边界；非均衡 T 没有字面答案。

检查的 group/details 在 `28–36` 提前 append 到 driver 提供列表；demand 在 `13–19` 先保存 label/pass 后抛错，stats 另保存 observed_stats。大多数逐项 detail 不重复存一份 expected/observed 数值，但完整原事件、前驱、区间、快照与固定输入都保留；本实现没有宣称每项 detail 都存了数值双份。这些已足以按原始数组另行审读，不要求为本次静态检查扩一套结果格式。

## 4. 驱动、失败及来源合同

`run_lab.py:2–3` 的普通 if guard 位于 import 与输出创建之前，不依赖 assert；全五源没有 assert 节点。`19–37` 排他创建新目录并由报告先持有四案例。`40–46` 汇总的是已持有的部分计数，不恢复执行；`77–93` 每案例只调用一次 simulate，再检查同一 timeline。检查列表在调用前已属于报告。

`95–130` 核总预算、来源、渲染/保存字节，并要求最终 report/progress 同字节及 manifest 成功写入才正常返回。`133–153` 捕获普通异常及 BaseException，保留已完成案例和正在进行案例，尽力写 failure/progress。若 manifest 等最后保存失败，旧 report 可能已经写出，但 failure 标记或失败 progress 使其不构成成功包。README 的硬终止/磁盘失败不保证最后内存状态已落盘限制准确；没有要求用新故障注入来重复证明它。

`protocol.py:6–12,54–72` 从脚本位置定位仓库，绑定七个生成文件与三份合同；config 与原设计保持相同字节。README 没进 SOURCE_NAMES，运行后更新说明不会改变生成身份。`75–113` 只读 manifest/结果/源身份与既有完成声明；run 的机制 imports 只出现在 `run_lab.py:72–74`，verify 分支 `164` 不调用它们。没有结果目录动态代码加载，异地 cwd 的来源定位在静态上成立；结果路径按传入值 resolve，因此 README 提醒用绝对路径正确。

只读 verify 不重新核每个数学关系，hash 也不是数字签名。这是 `protocol.py:76,111–113` 与 README:58 明确的范围，不能在后续结果交接中扩写成再次通过独立调度检查。

## 5. HTML 与实际静态检查

`renderer.py:5–18` 仅嵌入已经 complete/checked 的案例数组、fixture 和 sources，转义可结束 script 的字符；不会调用调度器。`viewer.html:78–190` 读取 JSON、复制排序数组、按已有 start/end 线性缩放坐标、列出原事件/区间/快照与统计；不推演调度、不生成新的事件时刻。DOM 文本用 textContent；没有外部网络依赖。图、标签及 README 区分抽象时间、累计设备忙/闲、声明载荷与实测硬件量。

本轮实际静态检查：五源 `ast.parse` 通过；config JSON 及与原设计逐字节一致；checker 两套字面队列一致；三份合同 SHA 匹配；首部普通 guard 与无 assert；八文件 SHA 与 handoff 匹配。HTML 唯一 JSON 插入标记，唯一可执行 script 文本送 `node --check --input-type=commonjs`，仅语法解析 exit 0；没有执行 JS、构造临时数据或渲染页面。检查时没有 results 目录。

## 6. 未测边界与交接

实际调度/候选 import/CLI/help/checker/render/模型/真实通信/故障注入/浏览器调用均为 **0**；没有求不均衡 T，没有产生四图、事件数组或结果 HTML。完整预算仍是待 root 唯一执行的四条时间线、256 个 F/B 事件标签、0 实际模型 F/B/优化器。

本轮没有扩大到任意 stage/microbatch/通信时延、真实流水线梯度等价、异步权重、GPU 性能、硬终止容错或浏览器辅助技术验收。首次运行结果、一次异地 cwd 只读核验，以及实际鼠标/键盘/窄屏交互都仍需各自实际执行后记录。没有必须修改的源或新增实验建议；本记录封版后停写，交 root 执行既定下一步。
