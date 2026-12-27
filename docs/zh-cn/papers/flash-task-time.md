---
id: paper-flash-task-time
title: 带读两篇 Flash 发布文，十个助手能快十倍吗
description: 从 Kimi K3.2 Flash 的十个子助手读到 DeepSeek 1214 的并行工具，区分总工作量、等待、通过率和一次演示能支持的结论。
kind: paper
part: 工具调用与任务调度
order: 410
originalTitle: Kimi K3.2 Flash：我们第一个 Flash 模型
originalUrl: https://www.kimi.com/news/kimi-k3-2-flash
sourceChecked: 2026-12-26
code: labs/204-tool-queues/tool_queues.py
prerequisites:
  - id: course-agent-control-loop
    title: 多走几步以后，怎样让过程停得下来
    link: /zh-cn/course/15-applications/agent-control-loop
related: [model-kimi-k3, model-deepseek-shared-history, lab-tool-queues, paper-claude56-score-units, course-comparing-uncertain-scores]
sources:
  - title: Kimi K3.2 Flash 发布文
    url: https://www.kimi.com/news/kimi-k3-2-flash
    version: 2026-12-25，分工案例、局限与基准表的设置
  - title: DeepSeek-V4.1-Flash-1214 发布说明
    url: https://api-docs.deepseek.com/news/news261214/
    directoryLabel: "DeepSeek-V4.1-Flash-1214: More Autonomy, Less Effort"
    version: 2026-12-14，工具并行与端到端时间图
  - title: Dynamic Multithreaded Algorithms
    url: https://ocw.mit.edu/courses/6-046j-introduction-to-algorithms-sma-5503-fall-2005/41ba2bd0da08d73b8b211daa43a75be6_dyn_multi_alg.pdf#page=3
    version: MIT 6.046J，Handout 29，第 3–5 页，工作量、最长依赖链与调度
  - title: DeepSeek-V4.1-Flash-1214 模型卡
    url: https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/1589ebaad349c28fa53ee02584ff0b48c1728522/README.md
    version: 1589ebaa，第 47–67 行，成绩、工具框架、耗时和提示编码
---

# 带读两篇 Flash 发布文，十个助手能快十倍吗

你有一份报告要交。第一位同学查出处，第二位复算表格。两人都完成后，你还得把结果合在一起。多找八个人帮忙，交付时间就能缩短到原来的十分之一吗？

这次打开两个窗口。左边放 [Kimi K3.2 Flash 发布文](https://www.kimi.com/news/kimi-k3-2-flash)，找到关于子助手的段落。右边放 [DeepSeek 12 月 14 日的发布文](https://api-docs.deepseek.com/news/news261214/)，找到两幅并排的折线图。两边都在讨论怎样少等一会儿。我们先看各自让什么东西同时工作。

## 十个子助手和两只钟 {#two-clocks}

Kimi 的例子是搭建一个大型三维场景。K3.1 Pro 负责协调，10 个 K3.2 Flash 子助手分头做，最后把 72 个场景组装进同一个工程。

先只抄完成时间。原来 3.5 小时，后来 1.8 小时。换成分钟是 210 和 108。假设起止规则和交付要求相同，这两个显示值可以算出三件事。

- **少等多久？** $210-108=102$ 分钟。
- **时间减少了百分之几？** 以原来的时间为分母，$102/210$ 约为 48.6%。
- **速度是原来的多少倍？** 完成同一份任务，按原时间除以新时间，$210/108$ 约为 1.94 倍。

现在看原文这段的最后一个百分数。约 65% 说的是词元用量降幅。把它直接填到第二个问题里，就把“处理了多少文字单位”和“你等了多久”混成了同一个量。

再给每位助手一只钟，只在它工作时走。假设十个助手同时各做 6 分钟。站在门口的人只等了 6 分钟，十只钟相加却是 60 个助手分钟。原文给出了门口那只钟的读数，但没有逐项写出每个助手何时开工、何时等待、返工多少次。不能用 $108\times10$ 代替实测的总工作量。

<details class="check-question"><summary>只看到 10 个子助手和 72 个场景，可以按每人 7.2 个场景估算完成时间吗？</summary>

7.2 是简单平均。若场景必须整件交付，平均数已经不代表每人实际做几件。还要知道哪些场景共享一个尚未定下来的布局，哪些必须等材质完成，以及最后合并需要多久。把所有任务平均分组，仍可能有一组最后才交卷。

</details>

## 一次回答里发出两次请求 {#overlap}

读 DeepSeek 的开头，再读[模型卡第 57 行](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/1589ebaad349c28fa53ee02584ff0b48c1728522/README.md#L57)。对照对象是 1017 和 1214。作者把总输出长度描述为相近，并指出并行调用工具减少了往返和等待。

用查资料来想。模型一次提出“读原表”和“查数据来源”两项请求，执行器确认二者没有依赖、都在允许范围内，才把工作交出去。如果分别等 4 秒和 6 秒，先后做要 10 秒，同时开始最快等 6 秒就可收齐。模型也可以在一次回答里列出两项请求，程序却因只有一个工位而逐项执行。要判断是否真的重叠，得查执行器的日志。

如果还要“根据原表复算合计”，第三项就要等第一项成功。只有参数完整、前置结果有效，才轮到它。试着在[六步排程](../labs/tool-queues#queue-demo)里选 BDCE，再选 BCED。留心查出处的结束时间有没有变。

这一段并不要求另起十个模型。一个助手可以让执行器同时做两件事。反过来，十个助手如果共用限流的一项服务，也可能一直排队。

## 图上向左和向上，各好在哪里 {#read-frontier}

放大[两张原图](https://api-docs.deepseek.com/img/v4.1_261214_perf_time_en.png)。先看图例，深色星形代表 1214，浅色三角形代表 1017。每种形状旁边还有 Low、High、Max 三个推理档位。

横轴用小时表示从任务开始到完成经过的时间，越往左，等待越短。纵轴的 Pass@1 表示只取一次尝试时的通过率，越往上，通过得越多。先用纸挡住右图。

1. **左图 DeepSWE v1.1。** 在深色星形中，High 比 Max 稍靠左，位置也稍高。只看这次图中两个量，High 既省时间又略高分。没有逐题记录，无法确认很小的分差能否重复。
2. **右图 Terminal-Bench 4.1。** 同样找这两颗星。Max 更高，也更靠右。这里多花的时间换来了更高的报告分。若必须按时交付，能不能选它还要看截止时间。

像左图那样，一个点在两个指标上都不差，至少一项更好，就说它**支配**另一个点。没有被其他候选支配的那些点组成**帕累托前沿**。图上的线只是把展示的设置连起来。两点之间的任意位置未必能选，更不能把连线斜率当成每秒生成多少词元。

<details class="check-question"><summary>已知一次任务平均用时 40 分钟，能承诺每次 60 分钟内完成吗？</summary>

两次分别用 10 和 70 分钟，平均也为 40。还要看超时率、逐题分布和失败后的重试规则。判断时间要求时，应报告按时且通过验收的比例，保留超时任务在分母里。

</details>

## 两份成绩表为什么要回去看脚注 {#compare-versions}

回到 Kimi 发布文开头的成绩表。选中 K3.2 Flash 和 DeepSeek-V4.1-Flash-1214 两列，先读前两行。第一行是 60.6 对 61.1。下一行名称加了 Science，版本号也变了，变成 47.1 对 46.5。若把两行看成同一批题，连哪列较高都会答错。

往下读到图底。Kimi 说明了推理档位、采样设置和编程测试用的运行框架。再读[DeepSeek 卡片第 47–55 行](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/1589ebaad349c28fa53ee02584ff0b48c1728522/README.md#L47-L55)。两个数字再次出现，不能据此给自己记两次独立实验。另一行 OSWorld 的星号还区分了 82 题离线子集和引用的其他报告值。即使两张表列出了同名测试，也要核对选了哪些题、用的工具、是否联网和如何判分。

下一步可读[十次作答算几次证据](./claude56-score-units#ten-runs)。回到两条家族线时，分别看 [Kimi 的分工边界](../models/kimi-k3#flash-teams)和 [DeepSeek 三版索引的变化](../models/deepseek-shared-history#flash-files)，把“发布方展示过什么”和“拿到哪些文件可以重做”分开。
