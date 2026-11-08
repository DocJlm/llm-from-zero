---
id: model-mathstral
title: Mathstral 做同一道数学题，为什么会有三个成绩
description: 从两组手写解答看多数票和奖励选优，再读 MATH 成绩、分学科差值、7B 权重与候选缓存。
kind: model
part: Mistral与小模型
family: Mistral / Mathstral
versions: ["Mathstral-7B-v0.1"]
order: 283
sourceChecked: 2026-11-08
code: labs/64-test-time-selection
prerequisites:
  - id: course-test-time-compute
    title: 同一个模型，多想一会儿能换来什么
    link: /zh-cn/course/11-reinforcement/test-time-compute
related: [model-mistral-early, paper-numina-aimo, lab-candidate-selection, model-magistral]
sources:
  - title: MathΣtral
    url: https://mistral.ai/news/mathstral/
    version: 2024-07-16 发布文与两张原图
  - title: Mathstral 7B v0.1 模型卡
    url: https://huggingface.co/mistralai/Mathstral-7B-v0.1/blob/ec3a48484ef241dfe03282edcb0f25e564923823/README.md
    version: 固定版本的运行示例与六模型评测表
  - title: 发布配置
    url: https://huggingface.co/mistralai/Mathstral-7B-v0.1/blob/ec3a48484ef241dfe03282edcb0f25e564923823/config.json
    version: ec3a484，语言骨干与上下文
---

# Mathstral 做同一道数学题，为什么会有三个成绩

一块 12 米长的布，裁掉 3 米，还剩多少？抽屉里有五张解答纸，末尾分别写着 **8、8、8、9、9**。每张都有一个由评分员给的分数，依次是 **1、2、3、8、7**。如果你只能交一张纸，按出现次数会交出 8；挑分数最高的一张会交出 9。自己动手算一下，12 − 3 = 9。五张纸早已写好，交卷办法仍能改变这道题的得分。

2024 年 7 月，Mistral 发布了面向数学和科学问题的指令模型 Mathstral 7B。它以 Mistral 7B 为基础，发布于团队与 Project Numina 合作期间。发布文在 MATH 数学题集上给出三个数。要解释它们，先要问清每道题的最终回答怎样产生。[Mathstral 发布文](https://mistral.ai/news/mathstral/)

## 把三条成绩放回各自的答题方式

发布文先报告 **56.6%**。让模型为一道题产生多个候选，再按答案投票，报告数值变为 **68.37%**。用一个强奖励模型给 64 个候选评分、挑出一份，报告为 **74.59%**。这里的奖励模型充当阅卷员，分数影响哪份解答能交出去。这个步骤发生在使用模型答题时，通常称为**测试时计算**。

后两项相差 6.22 个百分点。要判断这其中有多少来自评分器，需要让两条规则看到同一批原始候选。还需要固定提取答案的方式。比如一张写“半米”，一张写“0.5 米”，如果只比较末尾字符串，两个相同答案会被拆成两票。发布文在奖励选优一项写明了 64 个候选，多数票一项没有单列候选数，也没有给出足以重建评分器的权重和完整评分过程。[原文成绩段落](https://mistral.ai/news/mathstral/)

再试一次。第二题的正确答案是 4，五份候选为 4、4、4、5、6，手设分数为 1、2、3、9、4。这回投票答对，最高分交出了 5。两道教学题的正确答案都曾出现在候选里，各自用哪种规则才能选中却不同。做实验时，至少保存三项：原始候选里有没有正确答案、规则实际选中谁、选它花掉多少额外计算。

## 一张榜单里有好几种分母

模型卡比较了六个模型。读列标题比读加粗的数字更早一步。GSM8K 的 8-shot 表示提示中有八个示例；AIME 列的 maj@16 表示按 16 个候选投票。一个控制模型看见什么，一个控制生成后怎样选答案。Mathstral 在 AIME 2024 这一列是 **2/30**，即 30 题答对 2 题。Qwen2 7B 同列也是 2/30。在 MATH 列，Mathstral 为 56.6，Qwen2 为 56.8。在 GSM8K 的八示例条件下，Mathstral 为 77.1，DeepSeek Math 7B 为 80.6。选一列比较之前，先写下题集、提示和计分规则。[固定模型卡与表头](https://huggingface.co/mistralai/Mathstral-7B-v0.1/blob/ec3a48484ef241dfe03282edcb0f25e564923823/README.md)

发布文还有一张 MMLU 分学科图。每根柱子的纵轴是 Mathstral 准确率减去 Mistral 7B 准确率。初等数学、大学物理向上，职业会计向下。一根向下的柱子告诉你数学专化之后这一科的相对变化；要知道该科错了几道，还需知道题数及实际准确率。发布的模型卡将许可列为 Apache 2.0，可下载配置与权重。公开材料足以检查结构和结果口径，完整数学训练集的每道题及每个训练步骤的效果仍有空白。[发布文分科图](https://mistral.ai/news/mathstral/)

## 从 7B 的名字算到一次推理要存的数

配置里有 32 层，隐藏宽度 4096。32 个查询头共用 8 个键值头，每头宽 128。想象有 32 位读者，每四人共用一份用于查找的索引。查询投影的输出宽度还是 4096，键、值投影的输出宽度各为 $8\times128=1024$。一层中的查询、键、值、输出四组权重合起来是 $2\times4096^2+2\times4096\times1024$。前馈部分有三次连接 4096 和 14336 的投影。两套词矩阵分开计数，还要加上归一化层每个通道的缩放参数。[模型配置](https://huggingface.co/mistralai/Mathstral-7B-v0.1/blob/ec3a48484ef241dfe03282edcb0f25e564923823/config.json)

下面直接用 Python 算。最后一行里的 4096 是整网末尾的一次归一化。输出为 **7,248,023,552** 个参数。

~~~python
width = 4096
attention = 2 * width**2 + 2 * width * 1024
feedforward = 3 * width * 14336
per_layer = attention + feedforward + 2 * width
weights = 32 * per_layer + 2 * 32768 * width + width
print(weights)
~~~

还要存已经读过的位置的键和值，即 KV 缓存。假设只有一条序列，缓存用每元素 2 字节的 BF16，在所有层都填满 32768 个位置。每个位置共需 $32\times2\times8\times128\times2=131072$ 字节，整条缓存正好 **4 GiB**。同时保留多条完整、各自独立的缓存时，需求会随条数增加；共享提示前缀、分批运行、提早停止都可能改变峰值。模型卡示例只生成最多 256 或 512 个新 token。窗口上限、生成预算、实际长度应分别记账。[原生参数](https://huggingface.co/mistralai/Mathstral-7B-v0.1/blob/ec3a48484ef241dfe03282edcb0f25e564923823/params.json) · [推理示例](https://huggingface.co/mistralai/Mathstral-7B-v0.1/blob/ec3a48484ef241dfe03282edcb0f25e564923823/README.md)

## 怎样用自己的题做一次公平比较

先在 CPU 上用本书的三道原创题练习。保留同一组候选，切换计票与最高分，找出“答对的候选已经有了，交卷却丢分”的那一题。随后若要研究真实模型，先用一小批未参与调参的题，固定模型修订、分词器、聊天模板、随机种子和每条生成上限。每次生成把题号、候选号、末尾答案及生成长度写下来。两种选择器共用这些记录；评分器的输入、版本和调用次数另存。把单次回答、候选覆盖和最终交付按题统计，再换种子检查结果会不会翻转。[动手比较候选](/zh-cn/labs/candidate-selection)

<details class="check-question"><summary>把一个确定会答错的候选复制十遍，哪项指标肯定不变？</summary>

候选中是否存在正确答案保持不变。最高票答案可能改变。如果复制项的评分低于唯一最高分，按最高分选择的结果也保持不变。
</details>

<details class="check-question"><summary>AIME 的 2/30 能读成 16 次生成里有两次正确吗？</summary>

30 是题数，每题汇成一个最终答案以后统计得分。16 是每题计票使用的候选数。这一格没有报告逐条候选的正确比例。
</details>

<details class="check-question"><summary>把上下文从 32768 缩到 8192，理论上哪部分降到四分之一？</summary>

在单序列、各层各位置都缓存且精度不变的假设下，KV 从 4 GiB 降到 1 GiB。模型参数仍有 7,248,023,552 个，不能把权重字节也除以四。
</details>

另一个数学模型的公开提交给出了完整的提取、过滤与计票代码。沿着其中的一张票，可以查清平票、空票和程序报错会发生什么。[NuminaMath 竞赛博客带读](/zh-cn/papers/numina-aimo)


如果同一道题允许交形式证明，候选还可以交给程序核验。沿[Leanstral 专题](/zh-cn/models/leanstral)看一次能够检查声明与公理依赖的交付。
