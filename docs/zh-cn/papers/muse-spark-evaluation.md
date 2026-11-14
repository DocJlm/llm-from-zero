---
id: paper-muse-spark-evaluation
title: 带读 Muse Spark，读数之前先找分母
description: 逐页核对首发评测的尝试次数、工具设置和评分器，用同一列数据区分候选覆盖与最终答案。
kind: paper
part: 测试时推理与评测
originalTitle: Muse Spark Eval Methodology
originalUrl: https://ai.meta.com/static-resource/muse-spark-eval-methodology
order: 335
sourceChecked: 2026-11-14
code: labs/180-card-ballots
prerequisites:
  - id: course-scoring-text-and-code
    title: 答案怎样从文本变成分数
    link: /zh-cn/course/14-evaluation-reliability/scoring-text-and-code
related: [model-meta-muse, lab-card-ballots, course-test-time-compute]
sources:
  - title: Muse Spark 首发研究文
    version: 2026-04-08
    url: https://ai.meta.com/blog/introducing-muse-spark-msl/
  - title: Muse Spark Eval Methodology
    version: 首发六页 PDF
    url: https://ai.meta.com/static-resource/muse-spark-eval-methodology
  - title: Glimmer-30B 的固定配置
    version: cec94fc
    url: https://huggingface.co/meta-models/Muse-Glimmer-30B/blob/cec94fcfd6512f2cfe708138c32533b346ea4f69/config.json
---

# 带读 Muse Spark，读数之前先找分母

想象同一道题做四次，依次得 0、0、1、0。把四次分数平均，得到 $1/4$；只问“四次中有没有一次正确”，得到 1。如果要把四张草稿收走、只交一个答案，还得先规定谁来选。这三句话足以帮我们读懂 Muse Spark 首发评测方法里的几种口径。

## 翻到单项说明，先查同一道题做了几次

第 1 页说，除另有说明，每题做一次。往下就有例外。GPQA Diamond 把四次运行平均；ARC-AGI 2 使用公开的 120 道题，指标是 pass@2；ZeroBench 有 100 道主问题，看 pass@5。LiveCodeBench Pro 则用多次尝试降低对单次成绩估计的波动。读到“四次”先问是在估计平均单次表现，还是给一次交卷四个机会。[评测方法第 1–3 页](https://ai.meta.com/static-resource/muse-spark-eval-methodology) · [回到 Muse 家族](/zh-cn/models/meta-muse)

算 pass@k 还有个容易漏掉的动作。假设同一题已有 $n$ 个固定候选，其中 $c$ 个正确，从里面等概率、不放回抽出 $k$ 个。“一个也没抽对”有 $\binom{n-c}{k}$ 种，所有抽法有 $\binom{n}{k}$ 种。两者相除再用 1 减，就得到这叠候选的覆盖率。当错签不足 $k$ 张时，分子的组合数取零。这个计算允许评分者用标准答案辨认覆盖；真正替用户选一张答案的人没有这份额外信息。[动手枚举固定候选](/zh-cn/labs/card-ballots)

## 两页成绩表要对齐题名和工具条件

第 5 页 Thinking 表把 HLE 分成无工具 42.8、有工具 50.4 两行。第 6 页 Contemplating 表对应的是 50.2 和 58.4。若比较同一种模式开关工具，就沿同一张表向下读；若比较两种模式，就翻页找相同工具条件。把 42.8 与 58.4 直接相减，同时改变了两项设置。方法文列出 HLE 使用 2500 道题和模型评分；比较多个模型时还要留意自报成绩、作者复跑成绩以及脚注。[方法说明及两张结果表](https://ai.meta.com/static-resource/muse-spark-eval-methodology)

第 6 页明确说，Contemplating 先生成方案，经过修订、聚合，按最终输出评分。即使某张草稿答对，只要最后交错，该题仍然失分。正文另有一幅有工具 HLE 的图，纵轴是准确率，横轴是延迟的对数，曲线按并行路线数区分。让更多路线同时做题，等待时间可以接近，所有路线合计消耗的计算仍可能增加。图中横轴没有给出可以还原具体秒数的数值刻度。[首发研究文的测试时推理图](https://ai.meta.com/blog/introducing-muse-spark-msl/)

## 同题同分，也可以来自不同评分器

SimpleVQA 把回答分为正确、错误、未作答，并以正确数除以题目总数。MMMU Pro 提取最后一个符合格式的选项，CharXiv Reasoning 则用模型判断与参照答案是否等价。一次含糊的解释在这些规则下可能得到不同结果。要复核表上的一格，最好保留题目、所有登记槽、工具条件、最终提交内容和评分器版本，才有机会区分生成、选答与判分的变化。[方法第 2 页](https://ai.meta.com/static-resource/muse-spark-eval-methodology) · [答案怎样从文本变成分数](/zh-cn/course/14-evaluation-reliability/scoring-text-and-code)

<details class="check-question"><summary>把四次单次尝试的正确率取平均，与 pass@4 会一样吗？</summary>

对 0、0、1、0，平均单次得分为 1/4，四次中至少一次答对的指示值为 1。

</details>

<details class="check-question"><summary>四月评测表中哪两个数适合对比无工具时的模式变化？</summary>

Thinking 的 42.8 和 Contemplating 的 50.2，各自取自同名无工具 HLE 行。

</details>

<details class="check-question"><summary>某个内部候选对、最终聚合错，Contemplating 得几分？</summary>

按最终提交计分，该题得零。若算候选覆盖，同一组候选会显示命中。

</details>
