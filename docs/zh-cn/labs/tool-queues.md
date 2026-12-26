---
id: lab-tool-queues
title: 六步校对，为什么调个顺序就少等三分钟
description: 给六项工作排班，分清等资料、等工位和实际执行。再用本地线程查看缺失结果怎样阻止后续操作。
kind: lab
part: 工具调用与任务调度
order: 411
hardware: 浏览器可操作。Python 3.10 以上标准库可在 CPU 上复核，单卡和多卡扩展按需选做。
code: labs/204-tool-queues
sourceChecked: 2026-12-26
prerequisites:
  - id: course-agent-control-loop
    title: 多走几步以后，怎样让过程停得下来
    link: /zh-cn/course/15-applications/agent-control-loop
related: [paper-flash-task-time, model-deepseek-shared-history, model-kimi-k3, course-delivering-a-debuggable-assistant, course-untrusted-data-and-permissions]
sources:
  - title: Kimi K3.2 Flash 发布文
    url: https://www.kimi.com/news/kimi-k3-2-flash
    version: 2026-12-25，分工案例、局限与基准表的设置
  - title: DeepSeek-V4.1-Flash-1214 发布说明
    url: https://api-docs.deepseek.com/news/news261214/
    version: 2026-12-14，工具并行与端到端时间图
  - title: Dynamic Multithreaded Algorithms
    url: https://ocw.mit.edu/courses/6-046j-introduction-to-algorithms-sma-5503-fall-2005/41ba2bd0da08d73b8b211daa43a75be6_dyn_multi_alg.pdf#page=3
    version: MIT 6.046J，Handout 29，第 3–5 页，工作量、最长依赖链与调度
---

<script setup>
import ToolQueues from '../../.vitepress/theme/components/ToolQueues.vue'
</script>

# 六步校对，为什么调个顺序就少等三分钟

交作业前，你请两位同学帮忙查一张图。一个查数据出处，一个核对图下的小字。三分钟后，负责验算的人来了，却连原始表格都没拿到。要是刚才先读表，会快多少？

## 同一个工位一次只做一件事 {#queue-demo}

把能接一项工作的名额叫作一个**工位**。每个助手一次占用一个工位，开工后不中断。先用六张任务卡在纸上排时间。每张卡上的分钟数都是为了手算而设定的。

- **A 定版本，2 分钟。** 把同一份材料交给所有人。在第 2 分钟完成。
- 拿到版本以后，可以做 **B 查出处，6 分钟**，**C 读表格，4 分钟**，**D 核图注，3 分钟**。三人各查一件事，不必等另外两项。
- **E 复算，先用 5 分钟。** 需要 C 交来的表格。换工位不用搬运时间。
- **F 汇总，2 分钟。** B、D、E 的结果都到齐才能开始。

下面的四个字母表示优先级。有空位时从左向右找第一件资料齐全、还没开工的事。新的一分钟开始前，先收齐刚好在这一刻交回的结果。斜线只画资料已经到手却没有空位的时间。

<ToolQueues />

先点“重置”。两个工位选 **BCED**。第 2 分钟，B 和 C 同时开始。第 6 分钟 C 交表，腾出的工位马上给 E。第 8 分钟 B 结束，D 接上。第 11 分钟，D 和 E 同时完成。F 再用两分钟，**第 13 分钟交卷**。

现在选 **BDCE**。B 和 D 先占满两个工位。C 从第 2 分钟等到第 5 分钟，第 9 分钟才交表。此刻 E 虽然能立刻开始，还是要到第 14 分钟才能交回结果。F 推迟到第 16 分钟结束。六项工作一项都没省，三分钟就差在表格晚到了。

<details class="check-question"><summary>为什么 C 有三分钟斜线，E 却没有？</summary>

在 BDCE 下，C 从第 2 分钟就有材料，只差工位。E 直到第 9 分钟才拿到表，拿到就能开始。E 前面的空白代表输入还没准备好。如果只看排队记录，会漏掉沿依赖关系传来的延误。

换成 BCDE，读表从第 2 分钟开始。不过第 6 分钟先做了图注，复算这次要等到第 8 分钟 B 腾出工位。整件事在第 15 分钟结束。

</details>

## 为什么十个工位也突破不了十三分钟 {#longest-chain}

把复算时长恢复到 5。依次选 1、2、3、10 个工位。沿着 A、C、E、F 用手指画一条线。后一项每次都要用到前一项的结果，因此这条线至少要花 $2+4+5+2=13$ 分钟。B 那条线要 10 分钟，D 那条要 7 分钟。最长的一条称为**关键路径**。这里只有输入依赖，没有把工位排队算进路径。

另一笔账从所有工位做了多久开始。六张卡合计 $W=22$ 个工位分钟。如果有 $p$ 个工位，每分钟至多能做 $p$ 个工位分钟的工作。以整分钟为单位，完工时间 $T$ 不能小于 $\lceil W/p\rceil$。再记最长依赖链的时间为 $L$，两条限制要同时满足。

$$
T\geq\max\bigl(\lceil W/p\rceil,L\bigr).
$$

两个工位时，这两个数分别是 11 和 13。BCED 恰好能用 13 分钟交卷，因此这个排法已经达到了最短用时。多开几个工位能让 D 更早完成，可 F 还是得等 E。

<details class="check-question"><summary>把 E 改成 1 分钟，两个工位能在第 10 分钟交卷吗？</summary>

现在总工作量 18，最长链变成 A、B、F 的 10 分钟。两条限制给出的下界是 10。再看首尾，A 开始前没有其他事能做，F 开始时其他工作已经做完。两头独占 4 分钟，中间四件事合计 14 个工位分钟，两个工位至少还需要 7 分钟。因此 **11 分钟**才有可能。

选 BCDE 验证。一个工位从第 2 分钟查出处到第 8 分钟，接着用 1 分钟复算。另一个工位从第 2 分钟读表到第 6 分钟，核图注到第 9 分钟。F 正好在第 11 分钟结束。这回让 D 先于 E 开工反而更快。

</details>

## 解压以后，程序怎样复算 {#local-threads}

[下载 Lab204 离线包](/labs/tool-queues/tool-queues.zip)。在能看到 labs 目录和 LICENSE.md 的位置打开终端。先比较两种顺序，再试一分钟复算。

```sh
python -B -X utf8 labs/204-tool-queues/tool_queues.py
python -B -X utf8 labs/204-tool-queues/tool_queues.py --priority BDCE
python -B -X utf8 labs/204-tool-queues/tool_queues.py --priority BCDE --recheck 1
```

在 `tool_queues.py` 里找 `schedule`。它每轮直接跳到最近的一项完成的时刻，把刚结束的任务全记完再开工。网页则按分钟往前走。两边的每个起止时刻都可以用包里的 reference.json 逐项对照。

程序还会试不同的排法。把中间四张卡排成一列，一共有 $4!=24$ 种顺序。相邻的卡片之间有三个空隙，在其中一些空隙切开，给每个工位一小列。每列必须从前往后执行，还要遵守 C 在 E 之前的要求。若 E 被放到同一列的 C 前面，两张卡会互相等待，放弃这一列队伍的安排。

为什么这样能找到最短时间？把任何可行安排按工位分行，保持每行顺序再拼起来，就会出现在上述枚举中。每行下一步一旦输入齐全、前一步结束，就让它开始。给定分行和顺序，提前做完不会推迟其他任务。最后取所有合法安排中最短的一个。这里用到了时长固定、工位等价、没有抢占、没有额外共享资源这些假设。

```sh
python -B -X utf8 labs/204-tool-queues/tool_queues.py --check
python -B -X utf8 -m unittest discover -s labs/204-tool-queues
```

第一条核对 108 个网页组合。测试里另一个求解器每次走一分钟，逐一尝试当前可以开工的任务子集，也允许有意空着工位。两种最优值算法核对了 90 组条件。网页显示的是三种选项中最快的一种，程序在这个小例子的所有面板条件下确认它能达到最优。换一张任务图需要重新检查。

## 真实执行时，失败能不能传下去

现在让两个线程校对一份很小的本地材料。一次正常读表，另一次故意让 C 取不到表。

```sh
python -B -X utf8 labs/204-tool-queues/tool_queues.py --threads
python -B -X utf8 labs/204-tool-queues/tool_queues.py --missing
```

看每行的四项，依次为本次运行的线程编号、开始和结束时刻、状态。时间单位为纳秒。第一轮应得到件数合计 $2+4+5=11$。第二轮中，B 和 D 即使完成，E 和 F 也都列在 `blocked` 里。最终结论为 `null`。如果拿零填上，读者就可能真的以为那张表上没有一件东西。

最先启动的两项并行任务设有一个会合点，等两条线程都到达才放行。可以检查时间区间是否重叠。这个安排改变了耗时，小例子只验证并发和先后条件，不能用来给模型测速。

如果工位换成生成回答和更新模型的两组设备，排队时间为零，能保证用上最新模型吗？在[五批回答的时间线](/zh-cn/course/11-reinforcement/rl-resource-costs#batch-versions)里，先对照第 2 批开工和第 1 批更新结束的时刻。

## 怎样改成一次有模型的试验

1. **CPU 先保存同一份材料。** 自拟十张小表，每张给出版本、出处、图注、三项整数与合计。另存一份空表、一份缺失表和一份合计写错的表。先定义可接受的输出，要求同一版本、数字相符、引用可查。空表可以有合计零，缺失和错误需单列。工具只读指定材料，所有写入都留到审批之后。
2. **单卡先只改变并发数。** 用能装下的固定小模型处理同一批任务。保持采样参数、提示模板、生成上限、工具返回值和重试规则一致。先做一个请求，量完峰值显存再试两个请求。每步记录请求进入、实际开始、完成、失败、输入输出词元数。一次申请两个工位不保证显卡同时跑两个请求，服务端排队要另记。
3. **多卡先分任务，再比较分工。** 每卡装得下完整副本时，先按任务号分给不同副本。另一组让同一任务的独立步骤分到不同卡，记录传表和合并耗时。若多卡合起来才放得下一份模型，先按[显存账本](../resources/memory-ledger)核算，一整个并行组可能只能提供一个服务实例。
4. **对照结论。** 同题、同输入各跑一次串行和并行，再交换顺序重做，冷启动与热缓存分别报告。逐题核结论、端到端时间、各步时长、工具次数、总词元和失败状态。恢复时按任务、资料版本和步骤去重，未通过的结果不能解锁后续步骤。更换调度模型或加入子助手时另开一组，保留共用的时间与调用上限。

回到[多步控制器](/zh-cn/course/15-applications/agent-control-loop#dispatch)检查什么时候允许开工。再读[Kimi 和 DeepSeek 的两种并行](../papers/flash-task-time)，分清一次工具调用、一次模型回答和整件任务。
