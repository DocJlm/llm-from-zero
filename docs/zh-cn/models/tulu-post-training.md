---
id: model-tulu-post-training
title: Tülu 怎样从示范回答走到可核验的奖励
description: 辨认示范、成对偏好和可验证奖励各自需要的训练样本，用真实发布件的输出头形状区分会续写的策略和只给一项分数的模型。
kind: model
part: 开放后训练与指令遵循
order: 381
family: Ai2 Tülu
versions:
  - 初代 Tülu、Tülu 1.1 与 Tülu 2 的混合示范和训练分支
  - Llama 3.1 Tülu 3 的 8B、70B、405B 发布件
  - Tülu 3.1 8B 的最终强化学习更新
sourceChecked: 2026-12-27
prerequisites:
  - id: course-direct-preference-optimization
    title: 怎样比较两份完整回答
    link: /zh-cn/course/10-finetuning/direct-preference-optimization
related:
  - paper-tulu-3
  - model-olmo-history
  - lab-glm45-reward-gradients
sources:
  - title: How Far Can Camels Go?
    url: https://arxiv.org/abs/2306.04751v1
    version: 初版，第 4 页的人工与混合示范数据
  - title: How Far Can Camels Go? 修订版
    url: https://arxiv.org/abs/2306.04751v2
    version: v2，第 4 页第 3.3 节，混合示范与 Tülu 1.1 的命名
  - title: Camels in a Changing Climate
    url: https://arxiv.org/abs/2311.10702v1
    version: 初版，开篇的 Llama 2、SFT 和 DPO 发布分支
  - title: Camels in a Changing Climate 修订版
    url: https://arxiv.org/abs/2311.10702v2
    version: v2，第 1 页，示范微调与 DPO 的发布分支
  - title: "Tülu 3: Pushing Frontiers in Open Language Model Post-Training"
    url: https://arxiv.org/abs/2411.15124v5
    version: v5，表 6、15、23，偏好目标与基于可验证奖励的训练
  - title: 8B 最终策略与后续更新
    url: https://huggingface.co/allenai/Llama-3.1-Tulu-3.1-8B/blob/46239c2d07db76b412e1f1b0b4542f65b81fe01f/README.md
    version: 3.1 模型卡与对比图；8B 各阶段和更大规模的发布件分别核对
---

# Tülu 怎样从示范回答走到可核验的奖励

同事请你写一份收货回执，要求提到 `receipt`，最后写 `FIN`。教助手完成它，有三种不同的反馈。你可以交给它一份写好的回执，可以并排给它两份再指出哪一份更好，也可以让它自己写，用几行程序逐条检查结果。三种办法都叫后训练，但训练时手里有的材料不一样。

## 先给示范，再给偏好 {#from-examples-to-pairs}

初代 Tülu 的实验从已经预训练的语言模型出发，比较不同来源的指令与回答。论文把人工来源的示范配在一起，再加入由 GPT 模型生成回答的数据，形成另一份混合。看这类实验时，先问“哪些技能的示范覆盖了”，然后问“换一类任务还会不会”。单看训练对话总条数，回答不了这两个问题。[初代论文，第 4 页](https://arxiv.org/pdf/2306.04751v1#page=4)

如果一张表只写了“以 Llama 2 为底座”，能断定它就是 Tülu 2 吗？[初代论文修订版第 4 页](https://arxiv.org/pdf/2306.04751v2#page=4)在介绍人工示范和混合示范之后，给沿用这条配方、改以 Llama 2 为底座的版本另起了编号 **Tülu 1.1**。还得看训练时喂给模型的是哪一批示范。

Tülu 2 把新的混合示范用于 Llama 2 的监督微调（SFT），又发布了在 SFT 之后做直接偏好优化（DPO）的版本。监督阶段可以从一份示范学“应该怎样接着写”；偏好阶段的一份样本则要包含同一问题的两份候选以及谁更受偏好。比较基础版、SFT 和 DPO 时，要对准同一个起点和同一套题。官方还用这份混合示范训练过 Code Llama，基座已经不同。[Tülu 2 原论文](https://arxiv.org/abs/2311.10702v1)

在[第二篇报告修订版的第一页](https://arxiv.org/pdf/2311.10702v2#page=1)沿着发布顺序读，先找到 V2 混合数据，再找到用它微调的模型，最后找到接着做偏好优化的分支。看见 Tülu 2 这个名字，不能自动把最后一步算进去。

## 8B 目录里，哪个文件能接着写回执？ {#which-head-writes}

到 Tülu 3，8B 发布件中既有 SFT、DPO 和最终策略，也有后缀为 RM 的奖励模型。它们的配置都写着 32 层、隐藏宽度 4096。打开发布文件头看最后一层，差别才显出来。

| 固定 8B 发布件 | 输出权重形状 | 一个位置的隐藏向量映射到哪里 |
| --- | --- | --- |
| SFT、DPO、最终策略、3.1 最终策略 | [128264, 4096] | 词表中 128,264 个候选的分数 |
| RM | [1, 4096] | 一个标量分数 |

策略拿到一段前文，可以给下一个 token 的候选打分。RM 的分类头只给一项读数，不能直接把这一项解成词表分布。按两份文件头的 BF16 存储计算，光这层就相差 $(128264-1)\times4096\times2=1,050,730,496$ 字节，恰好等于原版 8B 最终策略和 RM 两份索引所列张量载荷的差额。形状相同也不保证训练后的数值相同。[8B 策略文件](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B/tree/666943798adbde0b1aff34626007e26986a3c107) · [8B 奖励模型文件](https://huggingface.co/allenai/Llama-3.1-Tulu-3-8B-RM/tree/84e607acab8adab64fa8cdaa26a9391d28362802)

## 哪些回答可以交给程序发奖励？ {#a-checkable-reward}

Tülu 3 在 DPO 之后继续让策略采样回答。第 31 页图 18 给的是一道有核验条件的题：取出模型回答里的答案，检查是否满足条件，通过则给固定奖励。式 8 的实验把通过值设为 10，否则为 0。实际策略目标还包含对偏离参考策略的约束。算术题可以核对抽取的终值；收货回执可以查关键词和结尾。至于回执中的日期是否真的对应这次送货，还需要送货记录。程序能判哪一项，奖励才覆盖哪一项。[Tülu 3 图 18 与式 7、8](https://arxiv.org/pdf/2411.15124v5#page=31)

8B 原版这一阶段用 PPO。模型卡中的 3.1 更新沿用同一 8B DPO 起点，改变最终强化学习阶段，使用 GRPO，并重新选过超参数。GRPO 可以在同一题的多份回答中比较得分。若所有回答得到相同奖励，这一组的奖励差就为零。把“没有单独训练的奖励模型”读作“没有奖励”，就会漏掉实际给反馈的检查程序。另外，名字里开头的 Llama 3.1 指基座，后面的 Tülu 3.1 才是这次后训练版本。[3.1 更新说明](https://huggingface.co/allenai/Llama-3.1-Tulu-3.1-8B/blob/46239c2d07db76b412e1f1b0b4542f65b81fe01f/README.md) · [组内比较怎样影响梯度](../labs/glm45-reward-gradients)

### 两份回执都过关，组内还能区分谁更好？ {#receipt-credit}

把同一道题交给两个人。要求是写出 `receipt`，并且末尾为 `FIN`。甲写一行 `receipt FIN`，乙第一行写 `FIN`，第二行才写 `receipt`。先决定用什么规则检查，再为两份回答各记一分或零分。

<details class="check-question"><summary>检查原文与允许分别删行，得到的奖励差一样吗？</summary>

严格检查时，甲得 1，乙得 0。两份都减去组内均值 0.5，得到 +0.5 和 −0.5。按[这份带读中实际运行的宽松规则](../papers/tulu-3#four-scores)，乙的原文能通过关键词检查，删掉最后一行又能通过结尾检查。每条要求可以各找一份通过的版本。于是甲、乙都得 1，减去均值后都变成 0。

这是把评测结果拿来做奖励的自拟练习。这里用 1 和 0 方便手算，论文式 8 用 10 和 0。没有用这两份回执训练 Tülu。要看中心化后的数如何进入梯度，可以[换一个参数起点](../labs/glm45-reward-gradients#same-reward-new-start)。

</details>

<details class="check-question"><summary>把奖励头的一个读数复制成 128,264 份，就能接着写回执吗？</summary>

若每个词都拿到同一个数，归一化后每个候选的概率都等于 $1/128264$。改变这个共同的数也不会改变分布。需要能为不同候选分别打分的输出头。两份 8B 文件的总字节差能帮助定位头部结构的变化，却不能证明其他矩阵的内容逐项相同。

</details>

拿两批固定答案，先用同一套规则打分，再对每批各换一次规则。沿着[对照实验的四格记录](/zh-cn/labs/controlled-comparisons#_2-在运行前-先写下你预期得到的数)，横着看评分的影响，竖着看换答案的影响。如果只留对角线的两个数，你能把差异分给哪一步？

## 想重做其中一步，要准备多少资源？ {#policy-payloads}

8B、70B、405B 最终策略的发布索引列出的张量载荷分别约为 14.958、131.417、755.961 GiB。8B 的数字可由 16,060,653,568 字节除以 $2^{30}$ 得到。这只核算发布文件中的张量。训练还要说明参数用哪种精度、是否同时保存参考模型、梯度与优化器状态，以及怎样按设备切分。七份所核模型卡把权重许可列为 Llama 3.1 Community License。[70B 发布件](https://huggingface.co/allenai/Llama-3.1-Tulu-3-70B/tree/cfc1d855e534a0b9b82a9cea6bf9e8dda30b10d7) · [405B 发布件](https://huggingface.co/allenai/Llama-3.1-Tulu-3-405B/tree/eac9accdae0f6d693c79f55b4d6ad792966c47ae)

若关心的是算法，先用[第十编的小模型实验](../course/10-finetuning/direct-preference-optimization)就能比较同一回答内求和、按长度平均会给出怎样的梯度。若关心那份回执到底合不合格，打开[原论文带读](../papers/tulu-3#four-scores)，给相同的三份答卷算四个分数。这两次复算分别检验训练目标和评测方法。
