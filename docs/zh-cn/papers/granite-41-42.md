---
id: paper-granite-41-42
title: 带读 Granite 两次训练，三种尺寸各走哪条路
description: 从预训练数据比例与不同阶段的词元总数，读到 4.2 分尺寸训练图、BFCL 版本和官方图表中的数值差异。
kind: paper
part: 后训练与推理评测
originalTitle: "Granite 4.1 LLMs: How They’re Built / Granite 4.2 technical blog"
originalUrl: https://huggingface.co/blog/ibm-granite/granite-4-2
order: 323
code: labs/176-reading-room-turns
sourceChecked: 2026-11-14
prerequisites:
  - id: course-reasoning-model-pipeline
    title: 推理模型如何形成
    link: /zh-cn/course/11-reinforcement/reasoning-model-pipeline
related: [model-granite-41-42, lab-reading-room-turns, course-chat-templates-labels]
sources:
  - title: Granite 4.1 技术博客
    url: https://huggingface.co/blog/ibm-granite/granite-4-1
    version: 核至 2026-11-14
  - title: Granite 4.2 技术博客
    url: https://huggingface.co/blog/ibm-granite/granite-4-2
    version: 核至 2026-11-14
  - title: 固定的 4.2 对话模板
    url: https://huggingface.co/ibm-granite/granite-4.2-3b/blob/4e9c275e232f10211ec88644d106a1f6a1b60e06/chat_template.jinja
    version: 4e9c275
---

# 带读 Granite 两次训练，三种尺寸各走哪条路

看 4.1 博客的数据配比图，第一阶段有 20% 是代码，第二阶段升到 30%。代码比例上升，模型这一阶段读到的代码词元也变多了吗？把左侧标出的阶段总量乘回来，答案便变了。[4.1 数据配比图](https://huggingface.co/blog/ibm-granite/granite-4-1)

## 百分比的分母藏在每根柱的左侧

第一阶段总量约 10 万亿词元，代码约占 20%，对应约 2 万亿。第二阶段总量约 2 万亿，代码约占 30%，对应约 0.6 万亿。换句话说，第二阶段每读一百个词元更容易遇到代码，但整个阶段的代码量更少。前四阶段标出的总量之和为 $10+2+2+0.5=14.5$ 万亿。第五阶段还有上下文扩展，不能从这四根柱的总和推出第五阶段拆分后的精确计数。

再看长上下文表的行名，里面是 4.1 的 **base** 模型。3B 在 32K 和 128K 两列分别为 75.0 和 58.0。作者另写明扩展到 512K 的那一步用于 8B、30B。训练序列长度、评测输入长度和某次对话能否答对三个问题，需要各自的证据。[4.1 长上下文训练与 RULER 表](https://huggingface.co/blog/ibm-granite/granite-4-1)

## 一张流程图，为什么要沿虚线读一遍

4.1 的 SFT 筛选图把模型评分与规则检查列为两部分。强化学习流程图接着把多领域训练、偏好、身份与知识校准、数学训练排成先后阶段。4.2 博客换成另一条课程路线：先是可验证奖励和专项训练，然后只有 8B、30B 走软件、终端与搜索任务；3B 沿虚线进入最后的偏好训练。30B 的第二段 SFT 还保留了约 16% 的旧混合数据。拿一套训练超参数解释整个家族之前，先标明讨论的尺寸与阶段。[4.1 流程图](https://huggingface.co/blog/ibm-granite/granite-4-1) · [4.2 分尺寸流程与阶段表](https://huggingface.co/blog/ibm-granite/granite-4-2)

4.2 的系统图用两个方向的箭头表示当前模型送去生成轨迹、已评分轨迹送回训练。阶段表又把每步题数与每题生成次数分列，例如 256 题、每题 16 个候选，对应计划中的 $256\times16=4096$ 个候选。每个候选包含多少工具轮次和词元，还需要另外记账。用[阅览室实验](/zh-cn/labs/reading-room-turns)可以看到，仅加一条工具返回值就会改变下一步的输入。

## 先看任务名称和版本，再比较数字

4.1 的工具调用横条写 BFCL v3，图下注明比较时关闭思考。4.2 工具图和结果表写 BFCL v4，3B、8B、30B 分别为 52.41、50.29、61.39。两个版本的题目与规则需要先对齐，不能把两篇文章里的数直接相减来衡量训练收益。4.2 的推理图标 pass@1，软件任务图标解决率，3B 在相应软件任务表项写 NA。它没有可引用的该项数值。[两个版本的输入与训练差异](/zh-cn/models/granite-41-42) · [4.2 结果表与图](https://huggingface.co/blog/ibm-granite/granite-4-2)

同一篇 4.2 博客内部也有值得保留的差异。一般工具使用图中，τ³-bench 三根柱标为 51.0、66.3、68.0；正文表中对应三列是 45.78、58.06、62.00。差距超过只保留一位小数会产生的误差。原文没有在这两处说明原因。引用时可注明用的是图或表，并保留版本与原始数字；要确定哪组对应目标评测，需要进一步的运行清单。[4.2 图 6 与结果表](https://huggingface.co/blog/ibm-granite/granite-4-2)

<details class="check-question"><summary>代码比例从 20% 升到 30%，为什么对应的词元量还能下降？</summary>

阶段总量从约 10 万亿降到约 2 万亿。比例要乘各自阶段的分母。

</details>

<details class="check-question"><summary>3B 在一项软件评测上是 NA，算家族平均时可用零补上吗？</summary>

应记录为缺少报告值。零分代表实际测得没有成功，两者支持的结论不同。

</details>

<details class="check-question"><summary>哪个细节能直接判断 τ³-bench 图表差异超出了四舍五入？</summary>

仅看 3B，表中的 45.78 保留一位小数是 45.8，而图中是 51.0。

</details>
