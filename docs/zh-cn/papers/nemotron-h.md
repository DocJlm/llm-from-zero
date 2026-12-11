---
id: paper-nemotron-h
title: 带读 MiniPuzzle，候选为什么会换名次
description: 逐步读出从约四百个可行架构到三个候选的条件与评分，再从表 6 复算蒸馏前后的名次。
kind: paper
part: 混合架构与受限搜索
originalTitle: "Nemotron-H: A Family of Accurate and Efficient Hybrid Mamba-Transformer Models"
originalUrl: https://arxiv.org/abs/2504.03624v4
order: 332
sourceChecked: 2026-11-14
code: labs/179-strip-block-search
prerequisites:
  - id: course-architecture-budgets
    title: 模型变大之前，先把预算和对照算清
    link: /zh-cn/course/09-modern-architectures/architecture-budgets
related: [model-nemotron-h, lab-strip-block-search, model-minitron]
sources:
  - title: Nemotron-H 技术报告
    version: arXiv v4
    url: https://arxiv.org/pdf/2504.03624v4
  - title: NVIDIA ADLR 家族发布文
    version: 2025-03-21
    url: https://research.nvidia.com/labs/adlr/nemotronh/
  - title: Nemotron-H-47B-Base-8K 配置
    version: 81a3fb4
    url: https://huggingface.co/nvidia/Nemotron-H-47B-Base-8K/blob/81a3fb4fd39b749212e32cdafb02a865b0705d12/config.json
---

# 带读 MiniPuzzle，候选为什么会换名次

如果一张显卡只容得下三个候选中的一个，能不能把刚剪完分数最高的直接带走？作者在表 6 留下了一个可以遮住答案自己做的比较。先读箭头左边，再读右边；两次选出的模型并不相同。

## 先把装不下的方案筛掉

56B 教师可以少留整层，也可以把前馈层的中间宽度缩小。作者先在 128 个样本上逐层试删，用输出头之前的表示与原模型之差来估计该层的重要性；前馈神经元的激活统计另取 1024 个样本。接着枚举各种层数组合与前馈宽度。论文以 FP4、约一百万词元上下文为部署条件，正文把筛选阈值写成估计占用小于 31.7 GiB，约保留 400 个方案。图 10 绿线右边也画了点，因此不能把图上所有点都读作满足那条内存约束。[第 15–17 页，图 8–11](https://arxiv.org/pdf/2504.03624v4) · [分层数清内存](/zh-cn/models/nemotron-h)

下一轮拿一百万个验证词元问两个问题：学生概率最高的词元是否等于文本里实际出现的词元？是否等于教师概率最高的词元？假设文本下一个字是“雨”，教师和学生却都把“风”排第一，这个位置给第二项记一次命中，给第一项记零。作者据两项成绩排名，保留 130 个，再用下游任务比较并挑三个进入短蒸馏。第三个候选剪完时较弱，特意留下来观察能恢复多少。[报告第 17 页](https://arxiv.org/pdf/2504.03624v4)

## 把表 6 的箭头遮住一半

按表内 AVERAGE 行，三个候选刚剪完时依次是 63.3、62.1、53.7。给每个候选约 70 亿词元，由同一个 56B 教师提供输出分布，三者变为 69.3、69.6、69.5。原先第一名变成第三，原先第三超过了它。按恢复后平均分，作者选中第二个，再进行报告所述的 630 亿词元延长蒸馏。对概率分布使用正向 KL，教师占权重的一侧，温度取 1。[表 6 与第 3.4 节](https://arxiv.org/pdf/2504.03624v4) · [先读 Minitron 的蒸馏目标](/zh-cn/papers/minitron)

目标换成代码行会怎样？恢复后三者的代码平均分为 64.9、64.6、64.9，按印刷精度第一、三并列最高。表中的 AVERAGE 是作者报告的汇总值；把可见四个类别的均分再简单平均并不能还原它。读者能从 69.6 与 69.5 算出 $0.1$ 分的差，却不能只凭这两格判定这个差距对另一批题是否稳定。[第 18 页表头和图注](https://arxiv.org/pdf/2504.03624v4)

## 给重要性估计做一次反例

每次只删一道工序，会让后续工序接收新的输入。接着再删第二道时，两次影响可能相互抵消或增强。纸带实验穷举六选四的全部方案，让你在完全相同的预算下比较“两个单删误差相加”和“真的删去两道后重算”。它保留了筛选与重新打分这两个问题，数据、预算单位和评分均在实验页定义。[运行纸带实验](/zh-cn/labs/strip-block-search)

<details class="check-question"><summary>两个模型都贪心猜错，会给教师一致率贡献多少？</summary>

如果猜成同一个词元，一致率算一次命中，真实下一个词元的准确率算零次命中。

</details>

<details class="check-question"><summary>为什么不以 63.3 直接宣布胜者？</summary>

它是刚剪完的分数。相同的短蒸馏后，第二个候选在作者选用的平均分上更高。

</details>

<details class="check-question"><summary>按代码这一行，第二个候选也领先吗？</summary>

代码行恢复后分别为 64.9、64.6、64.9，第一和第三按表格显示精度并列。

</details>

把“选哪几个通道”改成“先投到一个较窄的空间”，校准所得的排序还能直接套用吗？在[投影前后的形状](/zh-cn/models/nemotron-latent-width#five-releases)上标出输入坐标和新坐标。两者若已混合，按原坐标的名次删列就改变了问题。
