---
id: paper-phi-vision-budget
title: 带读 Phi 视觉推理报告，多给图块以后谁受益
description: 从小字定位出发，读懂分辨率消融的四列成绩、三个训练阶段，以及重复数学样本时改变的条件。
kind: paper
part: 多模态
originalTitle: Phi-4-reasoning-vision-15B Technical Report
originalUrl: https://arxiv.org/abs/2603.03975v1
order: 342
sourceChecked: 2026-11-14
code: labs/183-patch-budget
prerequisites:
  - id: course-image-resolution-and-documents
    title: 小字、表格与多图为什么更难
    link: /zh-cn/course/16-multimodal/image-resolution-and-documents
related: [model-microsoft-phi, lab-patch-budget, course-visual-language-connectors]
sources:
  - title: Phi-4-reasoning-vision-15B Technical Report
    url: https://arxiv.org/pdf/2603.03975v1
    version: v1，图 3、表 1–4
---

# 带读 Phi 视觉推理报告，多给图块以后谁受益

看一张列车时刻表。要回答“末班车几点走”，得先认出很小的数字，还得知道它在哪一行。假如缩图时把 8 和 3 的左边笔画抹成了一样，后面即使多写几步推理，也很难找回这个区别。微软团队把可留给一幅图的格子数调大，观察哪些任务的成绩跟着变。翻到报告第 4 页，先圈出表注里的 **5B**。封面写的 15B 是发布模型，表 1 用的是专门做对照的小型变体。[报告第 4 页](https://arxiv.org/pdf/2603.03975v1#page=4)

## 沿着图 3 追一格像素

图像先经过 SigLIP-2 视觉编码器。它把许多像素组织成图块，再结合周围图块产生向量。跨模态投影器是一个小型前馈网络，把向量换成语言骨干可以接收的宽度。图像向量和问题的文字向量按输入顺序一起交给 Phi-4-Reasoning。读到图注里的 *soft tokens* 时，可以把手指放在投影器的出口。那里传过去的是一排数值向量，模型还没有写出“末班车”三个字。[图 3](https://arxiv.org/pdf/2603.03975v1#page=4) · [Phi 家族的视觉分支](/zh-cn/models/microsoft-phi)

## 把表 1 的两行按列相减

固定动态分辨率方法，只换最多允许的视觉位置数。下面保留作者列出的原始分数，最后一列用较大预算减较小预算。

| 测试 | 上限 2048 | 上限 3600 | 相差几个百分点 |
| --- | ---: | ---: | ---: |
| MathVista | 45.2 | 44.9 | −0.3 |
| ScreenSpot | 81.5 | 79.7 | −1.8 |
| ScreenSpot-Pro | 9.2 | 17.5 | +8.3 |
| V*Bench | 51.3 | 56.0 | +4.7 |

在 ScreenSpot-Pro 上，$17.5-9.2=8.3$。对于需要定位细小界面元素的题，更高分辨率有机会留下关键细节。再读上一行，ScreenSpot 的变化方向相反。只给出一句“定位提升了”，读者便无法知道指的是哪套题。还可以在相同上限 2048 比较多裁块加 S² 与动态分辨率。V*Bench 的两格分别是 57.1 和 51.3，可见预算和处理方法是两个需要分别记录的条件。[原表 1](https://arxiv.org/pdf/2603.03975v1#page=4)

3600 是最多可以使用的位置数。对于长条图，按同一倍率放大两条边，还要凑成整数行和列，有时会剩下空间。可以用一张 48 × 320 像素的标签亲手检查哪些行装有图像。[图块预算实验](/zh-cn/labs/patch-budget)

## 训练的三个阶段分别改了谁

先看表 2 的勾号。第一阶段给图和说明文字，视觉编码器、语言骨干都冻结，只让中间的投影器学习。第二阶段给单幅图及指令，把三个部分一起训练。第三阶段继续更新三个部分，任务扩到长上下文、多图和负责任 AI 训练。回到时刻表例子，第一阶段让图像表征能接上语言空间，第二阶段提供学习按问题作答的监督，第三阶段允许题目跨越几张表。[表 2](https://arxiv.org/pdf/2603.03975v1#page=5)

表 3 把训练样本数、训练 token 总量和每条序列的长度上限分行列出。三阶段的长度上限依次为 2048、8192、16384。训练 token 总量中的第二阶段一格是 188.5B，约占三阶段总量 $188.5/(1.4+188.5+12)\approx93.4\%$。这些数能说明主要训练量花在哪个阶段。要推算硬件时间，还需要每步的有效工作量和设备吞吐。[表 3](https://arxiv.org/pdf/2603.03975v1#page=5)

## 重复一道数学题，也改变了实验条件

第 8 页的另一组 5B 实验保留 100 万条通用图文。作者将同一批 15 万条数学记录重复三次，得到表中的 45 万条。固定界面操作数据为 45 万条时，MathVista 从 37.4 到 36.0，ScreenSpot-V2 从 48.2 到 48.3。换成 85 万条界面数据，再做同样比较，两列分别从 37.3 到 38.9、从 60.0 到 63.1。这四个差值回答的是不同数据配比下的问题。数学记录重复后，总训练条目也增加了 30 万；若要把重复次数的效果单独挑出来，还需要控制总量的对照。[表 4 与第 3.2 节](https://arxiv.org/pdf/2603.03975v1#page=8)

<details class="check-question"><summary>能给发布的 15B 模型填上表 1 的 17.5 吗？</summary>

表 1 的受测对象是 5B 测试变体，17.5 属于它在 3600 上限下的 ScreenSpot-Pro 对照。引用分数时需要同时写明模型、配置和题集。

</details>

<details class="check-question"><summary>想知道同一处理方法加预算的影响，应该选哪两行？</summary>

选两行 Dynamic resolution，逐列对照 2048 与 3600。换成多裁块会把处理方法也一起改变。

</details>

<details class="check-question"><summary>从 15 万到 45 万，增加了多少种不同的数学例题？</summary>

这里把同一批 15 万条记录各用三次。训练过程多看到 30 万条次，独立题目的数量没有由此增加。

</details>
