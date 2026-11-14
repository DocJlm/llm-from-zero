---
id: paper-phi-textbooks
title: 带读 Phi 的两本课本，删题以后谁得了分
description: 对照两篇技术报告的训练用量、材料混合与分组得分，从表中找回分母，判断实验能支持的结论。
kind: paper
part: 数据、训练与评测
originalTitle: Textbooks Are All You Need / Textbooks Are All You Need II
originalUrl: https://arxiv.org/abs/2306.11644v2
order: 340
sourceChecked: 2026-11-14
code: labs/182-catalog-neighbors
prerequisites:
  - id: course-evaluation-contamination
    title: 测试题会不会已经被学过
    link: /zh-cn/course/14-evaluation-reliability/test-contamination
related: [model-microsoft-phi, lab-catalog-neighbors, course-data-cleaning-dedup]
sources:
  - title: Textbooks Are All You Need
    url: https://arxiv.org/pdf/2306.11644v2
    version: v2，表 1、3 与第 2.3、5.2 节
  - title: Textbooks Are All You Need II
    url: https://arxiv.org/pdf/2309.05463v1
    version: v1，第 2 节及表 2、3
---

# 带读 Phi 的两本课本，删题以后谁得了分

一张考卷共 164 道题。两次都答对约一半，显示的总分都是 50.6%。如果据此写“删去相似练习后，一切照旧”，就会错过第一份报告表 3 里最值得看的两行。先弄清删的是哪份材料，再把总分拆开。[Phi 家族的版本与结构](/zh-cn/models/microsoft-phi)

## 材料有多大，训练时读了多少

第一篇报告第 4 页把约 6B 词元的筛选代码与问答、不足 1B 的合成教材列入预训练，再用约 180M 词元的编程练习和解答微调。B 表示十亿，M 表示百万。把同一本教材反复读几遍，书本身的页数不变，读过的总页数却会增加。第 7 页说训练共进行 36000 步，选用第 24000 步的检查点作为 phi-1-base；到这个检查点已处理略超 50B 词元。随后才用练习微调。[第 4 页材料说明](https://arxiv.org/pdf/2306.11644v2#page=4) · [第 7 页训练过程](https://arxiv.org/pdf/2306.11644v2#page=7)

报告写基座的 HumanEval 成绩约 29%，表 1 中微调后的 Phi-1 为 50.6%。要专门测量“习题形式”贡献了多少，可以设计一个额外对照：从同一个基座出发，再训练相同数量的词元，一边读习题，一边读其他材料，用相同考题、生成和判分规则比较。原文这两个分数已经包含了继续训练这一变化。[表 1](https://arxiv.org/pdf/2306.11644v2#page=2)

## 表 3 怎样把 83 道通过拆开

作者用向量表示比较语义，用抽象语法树比较程序结构，寻找微调练习库中与 HumanEval 测试题接近的题。按一个阈值标出近邻后，删的是**微调练习**，重新训练后仍在同一组 164 道题上评估。表 3 把测试题按**原练习库里是否有相似题**分组。[第 5.2 节与表 3](https://arxiv.org/pdf/2306.11644v2#page=13)

取阈值 0.95，第一组有 71 道，第二组有 93 道。下表的正确数由题数和原文显示到一位小数的百分比反推；以原模型第一组为例，$58/71\approx81.7\%$。

| 原练习库中的近邻 | 题数 | 原模型通过 | 删减后重新训练通过 |
| --- | ---: | ---: | ---: |
| 有 | 71 | 58 | 53 |
| 无 | 93 | 25 | 30 |
| 合计 | 164 | 83 | 83 |

两组净变化分别为 −5、+5，恰好抵消。只有逐题的配对记录才能判断具体哪些答案翻转。如果把阈值放宽到 0.8，两个组的分母又变成 116、48，重新训练后的正确数合计是 74。比较两个阈值时，分组成员和保留下来的训练材料都变了。你可以拿八张固定的书架卡，亲手查看同一个现象。[书架近邻实验](/zh-cn/labs/catalog-neighbors)

## 第二篇里的三个名字要连同配方一起读

第二篇报告第 3 页列出 Phi-1.5 的三种配方。Phi-1.5 的训练从随机初始化开始，训练时约 80% 的词元来自新增合成自然语言材料，约 20% 来自 Phi-1 的材料，合计训练 150B 词元。web-only 版用筛选后的网页与代码；web 版混合筛选网页、Phi-1 代码材料与新增合成自然语言材料。它们的网络结构相同。[第 3 页配方](https://arxiv.org/pdf/2309.05463v1#page=3)

看表 2 的 ARC-Challenge 一列，web-only、web、Phi-1.5 依次为 0.329、0.449、0.444。换到 BoolQ 一列，依次为 0.632、0.728、0.758，Phi-1.5 在这项任务上超过了 web。再看表 3，作者对 MMLU 给两个示例，对 SQuAD 使用精确匹配。要把这些数字用在自己的比较里，至少要说明任务、提示、判分方式和分母。[第 4 页表 2、3](https://arxiv.org/pdf/2309.05463v1#page=4)

<details class="check-question"><summary>两组准确率直接相加除以二，能得出总分吗？</summary>

71 题和 93 题的权重不同。先加正确数，再除以 164，即 (58+25)/164。

</details>

<details class="check-question"><summary>两次都是 83 道通过，能知道多少道的答案真的变了吗？</summary>

表里能读出两个子组的净变化。任一组内部都可能同时发生从对到错、从错到对；精确翻转数需要逐题数据。

</details>

<details class="check-question"><summary>150B 是需要准备 150B 个互不重复的词元吗？</summary>

这里指训练过程中累计处理的词元。同一批材料可以重复采样，所以要分开记录材料规模与训练用量。

</details>
