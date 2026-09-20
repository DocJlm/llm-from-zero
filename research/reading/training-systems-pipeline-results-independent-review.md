# Lab75 保存结果独立审读

2026-09-21。审查者 `/root/kl_independent_review`，未参与 Lab75 实现或首次执行。本轮只新增本记录。**结论：五文件的保存身份、四图全部原事件关系及 HTML 嵌入数组核对通过，未发现需修改结果的问题。** 不重跑 scheduler/checker/renderer/CLI，不生成新图，不打开浏览器。

## 1. 实际读取与身份

读取 `labs/75-pipeline-schedules/results/reference-v1/` 的五个原文件。report/progress 通过 JSON 结构化读取与原字节对照，没有把 707425 B 的重复字段全部逐行打印出来。HTML 仅读嵌入 JSON 和模板文本关系，没有执行其中 JavaScript。来源实现的解释继承本人的前一份完整静态审查 `training-systems-pipeline-lab-independent-review.md`（SHA `861833cb761cf433464859c62f923cf8b8d94281d8b0d462c3f33faaab9f05aa`），没有再次运行候选来“验证”。

| 原文件 | 字节 | SHA256 |
| --- | ---: | --- |
| `input.json` | 2408 | `e5327cad6f86782bdcc1b2907344a21cc1f73cfd9b8f9234214979de88a10620` |
| `report.json` | 707425 | `4e4cd6a3f62537d76f0138af98a64802c9020eef91d139ffef17d582f233966d` |
| `progress.json` | 707425 | `4e4cd6a3f62537d76f0138af98a64802c9020eef91d139ffef17d582f233966d` |
| `timeline.html` | 351983 | `49ce3f21212cf75599425a583a506e5fae805ec60095f06feee088df7de78c79` |
| `manifest.json` | 2270 | `1e925939ded413a7d8af275036d618382954718028aff8314edbf1e8fbf8bfae` |

manifest 的四个 artifact 身份全部匹配；其中十个 source/contract 身份逐项与现行文件相同，README 不在生成身份内。input 与 Lab config、冻结设计 JSON 三者逐字节相同。report/progress 完全同字节，complete/stage、输入身份、fixture 和 sources 一致，没有 failure.json。

HTML 中 `saved-data` 的 cases/fixture/sources 与报告对象精确相同；移去嵌入 JSON、放回唯一标记后，其余文本与固定 viewer 模板相同。报告记录的 HTML 字节/SHA 也匹配。这里核的是数据与模板绑定，不是视觉显示、悬停、键盘或移动端验收。

## 2. 独立关系核对方法

用标准库作**一次四图全部保存关系核对**，未 import 任何 Lab 模块。独立写出 fill-drain 字面队列与四条 1F1B 字面队列，先与设计 oracle 对照，再从每个 `(stage,phase,microbatch)` 构造必须存在的前驱。此过程读取已存事件 end，不维护运行队列、不推进时钟、不生成事件起止时间，也没有第二个调度器。

对每图全部 64 事件核：期望 ID 集合、唯一性、字段、completed/版本 0、队列耗尽、固定耗时；前驱包含本地上一项、F 的上游 F、B 的本地 F 与下游 B；自报前驱与独立集合完全相同，且 `start=max(前驱end)`（无前驱为 0）、`end=start+duration`，本 stage 不重叠。

对每图全部 128 日志核：每事件 start/end 各一次、时间来自事件、按时间非降序，同刻所有 end 在任何 start 之前。对全部 32 活动区间核 F_start/B_end 和给定载荷；在全部保存变化时点重新查询 `F_start≤t<B_end`，与候选活动集合、数量、字节对应。最后时点全部归零，独立区间峰值与保存统计一致。

从已保存事件求最大 end、分 stage 的 duration 和、闲时、利用率分子/分母、总设备忙/闲，并与整个 stats 对象精确对照。逻辑更新标记的时间等于全部事件完成时刻，32 个 B 均 completed，版本 0→1，numeric_optimizer_calls=0。没有把逻辑标记当实际更新，也没有预设非均衡 T 使检查通过。

## 3. 核得的实际模拟结果

表内 T 是原事件最大结束时刻；忙/闲是从原事件 duration 汇总的抽象时间，**不是秒或硬件测量**。

| 固定案例 | T | 各 stage 忙时 | 各 stage 闲时 | 总设备忙/闲 | 活动快照数 |
| --- | ---: | --- | --- | --- | ---: |
| 均衡 / fill-drain | 33 | `[24,24,24,24]` | `[9,9,9,9]` | 96 / 36 | 23 |
| 均衡 / 1F1B | 33 | `[24,24,24,24]` | `[9,9,9,9]` | 96 / 36 | 32 |
| stage1 加倍 / fill-drain | 57 | `[24,48,24,24]` | `[33,9,33,33]` | 120 / 108 | 39 |
| stage1 加倍 / 1F1B | 53 | `[24,48,24,24]` | `[29,5,29,29]` | 120 / 92 | 44 |

两种时长输入中，fill-drain 每 stage 在途峰值均为 `[8,8,8,8]`，声明载荷峰值 `[512,384,256,128]` B；1F1B 均为 `[4,3,2,1]`，载荷 `[256,144,64,16]` B。这来自独立区间归属与峰值核对，不是只读取 stats 中几个常数。不能将各 stage 的峰值相加宣称整机瞬时峰值，更不能称 GPU 显存。

四案例各 64 事件、128 条 start/end、32 区间；实际数组合计 **256 事件、512 日志、128 区间、138 快照**。报告 simulations attempted/completed 各 4、events 各 256，与案例与数组计数相同；render attempted/completed 各 1。原报告的实际模型 F/B、optimizer、通信、sleep、随机、故障注入、独立第二模拟均为 0，与已审源的实现范围一致；不是本轮新增的运行量。

## 4. 保存检查计数并非照抄交接

以下逐个读取原 `checks[*].details` 数组长度再求和。六列顺序为 coverage、predecessors、同刻日志、半开区间、stats、逻辑边界；每组 status=passed，每条 detail.passed 为 true。

| 案例 | 六组各自 detail 数 | 实计总数 |
| --- | --- | ---: |
| 均衡 / fill-drain | `200,316,259,116,7,2` | 900 |
| 均衡 / 1F1B | `200,316,259,134,7,2` | 918 |
| stage1 加倍 / fill-drain | `200,316,259,148,4,2` | 929 |
| stage1 加倍 / 1F1B | `200,316,259,158,4,2` | 939 |

合计 24 组、3686 条原始 detail；另有 9 条 package_checks，均为 true。均衡多出的 stats 条目是事前纸面关系，区间检查条数随保存变化时点数量不同，不表示新增案例或另一轮模拟。本轮不把原 check 的 true 当唯一依据：第 2 节的事件/区间关系已另用独立标准库逻辑逐项核对。

## 5. 边界与交接

生成报告记录 Python `3.12.10 (tags/v3.12.10:0cc8128, Apr 8 2025, 12:21:36) [MSC v.1943 64 bit (AMD64)]`、Windows 环境及原工作路径。一次终端打印把中文路径显示为乱码后，用 JSON ASCII 转义定点确认保存字符串包含正确中文码点；原文件没有因此修改，这不是生成结果损坏。

root 交接称唯一首次 run 和随后唯一 foreign-cwd readonly verify 均 exit 0。**本轮没有再次执行这两个命令，也未把自己的 JSON 关系核对冒称该 CLI 的又一次通过。** 异地调用合同沿已审 source 定位；实际 CLI 成功记录由 root 持有。本轮没有浏览器检查，交互/窄屏验收留给 root。

固定不均衡输入下 57 与 53 的差异可以用于解释本例队列造成的等待差异；不能推出所有 1F1B 都更快、真实通信无死锁、微批梯度等价、异步训练质量或 GPU 扩展率。本轮 0 新模拟、0 模块 import、0 CLI/checker/renderer 调用、0 新 HTML/事件、0 模型/训练/通信/故障；原五文件保持字节。此结果审读完成，不建议追加重复运行或新参数扫描。
