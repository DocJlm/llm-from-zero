---
id: paper-bge-m3
title: 带读 M3 论文，三条检索路线从哪里选候选
description: 沿图 2 手算三种得分，复核 MIRACL 表中的候选深度、十八种语言平均与自蒸馏消融。
kind: paper
part: 检索与应用
originalTitle: "M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation"
originalUrl: https://arxiv.org/abs/2402.03216v5
order: 347
sourceChecked: 2026-12-27
code: labs/185-reading-room-retrieval
prerequisites:
  - id: course-retrieval-vectors
    title: 怎样把问题和段落变成可比较的向量
    link: /zh-cn/course/15-applications/retrieval-vectors
related: [model-bge, lab-reading-room-retrieval, course-fusion-and-reranking, course-retrieval-answer-evaluation]
sources:
  - title: MIRACL 开发集 · 各语种题表和相关性标注
    url: https://huggingface.co/datasets/miracl/miracl/tree/5be20db9509754dadad47689368639fcec739c00
    version: 固定版本 5be20db9。2026-12-27 核对 18 种语言的题号、标注与表 1 加权口径，未重跑检索
  - title: M3-Embedding
    url: https://arxiv.org/pdf/2402.03216v5
    version: v5，图 2、式 1–2、表 1 和表 5–6
---

# 带读 M3 论文，三条检索路线从哪里选候选

翻到第 6 页表 1。Dense+Sparse 的平均分是 70.4，All 是 71.5。很容易据此写下“加上第三路，提高 1.1 分”。先把手指移到表下的实验设置。前者把两份各有 1000 条的名单取并集；后者只接收稠密检索的前 200 条。要检验多向量打分单独带来的变化，得先让两种方法拿到相同的名单。[原表 1 与实验设置](https://arxiv.org/pdf/2402.03216v5#page=6)

## 在图 2 下面读懂三个分数

稠密分把查询、文档各压成一个单位向量，再做一次点积。词面分对每个出现的词元计算一个非负权重，同一编号出现多次时取最大值。设查询中“蓝”“卡”的权重分别为 0.4、0.3，候选文档对应权重为 0.5、0.6，那么这两个共有词元合计贡献 $0.4\times0.5+0.3\times0.6=0.38$。这是演算用的小数；实验中可以查看发布权重算出的实际值。[第 4 页](https://arxiv.org/pdf/2402.03216v5#page=4) · [核对每个词元的贡献](/zh-cn/labs/reading-room-retrieval)

逐词匹配为每个查询位置寻找最接近的文档位置。比如两个查询位置分别与三个文档位置得到两行相似度，第一行是 0.2、0.8、0.3，第二行是 0.7、0.1、0.5。先分别取 0.8 和 0.7，再按两个查询位置平均，得到 0.75。同一个文档位置也可以被多个查询位置选中。若把矩阵转过来，对每列取最大后平均，得到 $(0.7+0.8+0.5)/3$，结果变了。公式里的查询长度是有方向的。[三种表示及式 1](https://arxiv.org/pdf/2402.03216v5#page=4)

## 一行表格需要附哪张候选名单

表 1 用 MIRACL 开发集，在 18 种语言内部做查询与段落匹配。指标 nDCG@10 会看相关文档在前十里的位置，排在前面贡献更高。读某一格时，既要看是哪种语言，也要看进榜前有哪些文档有资格参加打分。

| 表中方法 | 哪些文档有机会得到最终分数 | 表中平均 |
| --- | --- | ---: |
| Dense | 稠密索引检索前 1000 | 69.2 |
| Sparse | 词面索引检索前 1000 | 53.9 |
| Multi-vec | 稠密前 200，再逐词匹配 | 70.5 |
| Dense+Sparse | 两路前 1000 的并集 | 70.4 |
| All | 稠密前 200，再合三路分 | 71.5 |

Dense+Sparse 给稠密、词面分的系数分别为 1 和 0.3；All 另给逐词分系数 1。用作者显示的 18 个 Dense 分数等权平均得到约 69.239，按表中精度是 69.2。这是对不同语种结果的平均。若想求把所有问题放在一起的平均，还要知道每种语言的题数。[第 6 页表 1](https://arxiv.org/pdf/2402.03216v5#page=6)

给候选名单上的每个段落补一个题号，再按[四处缺口的核对办法](/zh-cn/labs/assistant-research#missing-places)追到最终回答。同一题既漏掉材料又答错时，两个阶段都应保留失败记录。统计受影响的问题总数时只数一次题号。

## 同一行成绩，为什么算出了两个平均分？ {#query-weights}

假设只看 Dense 一行中的两列。阿拉伯语是 78.4，英语是 56.9。抛一枚公平的硬币，正面从阿拉伯语题库里随机抽一道，反面从英语题库里随机抽一道。两种语言各有一半机会，平均分估计为 $(78.4+56.9)/2=67.65$。如果先把两套题混在一起，再等概率抽一道，平均分还一样吗？

[算词错率时也会碰到这个问题](./minimax-speech#weights)。那里每组有多少个参考词，决定了按词汇总时这组占多少。这里要数的是每种语言有多少道检索题。

先打开 [MIRACL 开发集的统计表](https://huggingface.co/datasets/miracl/miracl/blob/5be20db9509754dadad47689368639fcec739c00/README.md)。阿拉伯语有 2896 道题，英语有 799 道题。每题同样重要，阿拉伯语成绩就要占更大的比重。用论文表格里已经舍入的分数估算，得到

$$
\frac{2896\times 78.4+799\times 56.9}{2896+799}\approx 73.75.
$$

把这个检查扩展到全部 18 种语言，要多走一步。这个版本的说明表只列出 16 种语言。在[德语题表](https://huggingface.co/datasets/miracl/miracl/tree/5be20db9509754dadad47689368639fcec739c00/miracl-v1.0-de/topics)和[约鲁巴语题表](https://huggingface.co/datasets/miracl/miracl/tree/5be20db9509754dadad47689368639fcec739c00/miracl-v1.0-yo/topics)里，还能找到 305 和 119 道开发题。把每种语言的题号与该语言的标注表逐一对齐，共 13,495 道题。

| 表 1 的行 | 每种语言等权 | 按开发题数加权 |
| --- | ---: | ---: |
| Dense | 69.24 | 71.26 |
| Sparse | 53.88 | 56.69 |
| Multi-vec | 70.56 | 72.63 |
| Dense+Sparse | 70.37 | 72.35 |
| All | 71.49 | 73.38 |

两列都从论文公开的一位小数出发。第二列让每种语言占十八分之一。第三列假设每个语种的均分覆盖这份题表中的全部题，再按题数折算。没有原始逐题分数，不能据此还原未舍入的总体均分。报告里的原始成绩仍看表 1。

<details class="check-question"><summary>标注表有 130,408 行，为什么不能直接当作题数？</summary>

每行记录某道题和某个段落是否相关。一道题可以配很多个段落。按行数加权，会让标注段落多的语言获得额外权重。只统计这批文件中的标签，有 31,119 个 1 和 99,289 个 0。没出现在表中的题目与段落组合仍然没有标注。

这两种标签还意味着，若其余计分条件完全相同，线性增益与指数增益在这些已标注项上逐个相等。可以回[四档增益的对照](../course/15-applications/retrieval-answer-evaluation#same-three)切到“只看相关”，再比较两张榜。

</details>

## 三路怎样教回同一个编码器

再看图 2 的虚线。各路先对同一查询的一组候选打分，综合得分可以对候选形成一份软目标，让某一条较弱的分支也得到其他分支提供的排序信号。第 4 页式 2 则从正例和一组负例构成的分母出发，要求正例相对负例有更高分。这两项分别解释了数据标注和模型自己的综合判断怎样参与训练。[图 2 和自蒸馏](https://arxiv.org/pdf/2402.03216v5#page=4)

第 9 页表 5 对照有无自蒸馏。稠密分支从 68.7 到 69.2，词面从 36.7 到 53.9，逐词从 69.3 到 70.5。这个设置中，变化最大的是词面分支。紧接着的表 6 比较训练阶段的组合，仅列稠密结果，从直接微调的 60.5，到加入 RetroMAE 的 66.1，再到加入无监督阶段的 69.2。两个表的最后一格都可能出现 69.2，回答的实验问题却不同。[第 9 页表 5–6](https://arxiv.org/pdf/2402.03216v5#page=9) · [BGE 模型家族](/zh-cn/models/bge)

<details class="check-question"><summary>稀疏检索看见一条好文档，All 就一定能用到它吗？</summary>

All 在这项实验只重排稠密前 200。文档若没有被稠密路选中，就不能进入 All 的名单。

</details>

<details class="check-question"><summary>一个词元在文档出现三次，是否把三个权重相加？</summary>

M3 的词面表示对同一编号取最大权重。点积阶段再乘以查询中该编号的权重。

</details>

<details class="check-question"><summary>能把表 5 的 17.2 解释为所有场景的召回率提升吗？</summary>

这是 MIRACL 开发集上有无自蒸馏的词面分支 nDCG@10 显示数之差。换任务、指标或候选流程都需要重新评测。

</details>
