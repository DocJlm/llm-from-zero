---
id: paper-deepseek-r1
title: 带读 DeepSeek-R1，六个学生和两个 32B 应该怎样比
description: 对读首版论文第 2.4、3.2、4.1 节与发布仓库，追踪示范来源、同规模的两条训练路线、单次命中率与共识交卷。
kind: paper
part: 推理模型训练与蒸馏
order: 372
originalTitle: "DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning"
originalUrl: https://arxiv.org/abs/2501.12948v1
sourceChecked: 2026-12-10
prerequisites:
  - id: model-deepseek-r1
    title: R1 基座、教师与学生
    link: /zh-cn/models/deepseek-r1
related:
  - course-reasoning-model-pipeline
  - course-learning-from-a-teacher
  - paper-o1-learning-to-reason
  - course-test-time-compute
sources:
  - title: DeepSeek-R1 首版研究报告
    url: https://arxiv.org/html/2501.12948v1
    version: v1，2025-01-22，第 2.4、3.2、4.1 节及表 5、表 6
  - title: DeepSeek-R1 模型仓库的评测说明
    url: https://github.com/deepseek-ai/DeepSeek-R1/blob/0cf78561f1d51c84a21b2190626b21116d5c68bb/README.md
    version: 0cf78561，采样设置及 Distilled Model Evaluation 表
---

<script setup>
import SixtyFourVotes from '../../.vitepress/theme/components/SixtyFourVotes.vue'
</script>

# 带读 DeepSeek-R1，六个学生和两个 32B 应该怎样比

“蒸馏学生得了 72.6 分，直接做强化学习得了 47.0 分。”如果把这句话写进实验报告，读者会追问：两边从同一规模的模型出发吗？得分是一次提交，还是允许模型答许多次再挑一份？教师示范的费用算在哪边？这几个问题分别要在训练段落、表头和讨论中找。[论文 v1](https://arxiv.org/abs/2501.12948v1)

## 先在训练段落找出谁交给学生什么

读第 2.4 节，作者先列了用于微调的约八十万条样本，再列学生的基座。把它们画成两条线，一条从 Qwen 或 Llama 的权重进入学生，另一条从整理后的题目与回答进入监督训练。两条线汇合时，学生用自己的词表学习在示范前缀后预测下一个 token。这就解释了六个学生为什么仍有各自的层数、词表和模型结构。[第 2.4 节](https://arxiv.org/html/2501.12948v1#S2.SS4) · [六个学生的基座与形状](../models/deepseek-r1#one-extra-matrix)

若要复算训练成本，还得知道整理这批数据花了多少、学生看到多少有效目标 token、优化器走了几步。只知道八十万条，不能把它换算成八十万个词或八十万道独立题。第十编的[教师实验](../course/10-finetuning/learning-from-a-teacher)给了一个可逐项对照的小例子，输入前缀和监督目标都保存在包里。

## 表 6 的两个 32B 到底改了什么？ {#two-32b-rows}

翻到第 4.1 节。研究者另取 Qwen 的 32B 基座，直接进行大规模强化学习，使用数学、代码和 STEM 题目，训练超过一万步。这一行名叫 `DeepSeek-R1-Zero-Qwen-32B`。读名字时要保留末尾的 Qwen-32B，首发的大型 R1-Zero 用的是 V3-Base。另一行 `DeepSeek-R1-Distill-Qwen-32B` 则是第 2.4 节的监督微调学生。[第 4.1 节与表 6](https://arxiv.org/html/2501.12948v1#S4.T6)

| 同一张表的两行 | AIME 2024 单次 pass@1 | AIME 2024 共识 cons@64 |
| --- | ---: | ---: |
| 直接强化学习的 Qwen-32B | 47.0% | 60.0% |
| 蒸馏的 Qwen-32B | 72.6% | 83.3% |

先横着读。47.0 到 60.0 是同一行换交卷规则，相差 13.0 个百分点。再竖着读。47.0 到 72.6 是固定单次规则换训练路线，相差 25.6 个百分点。若把左上角和右下角相减，改变的就有两个条件。把 25.6 全部归因于某个损失公式还需要控制数据来源、采样量和计算资源；这两行衡量的是作者实际比较的整套训练安排。

## 同一批样本有几种交卷办法？ {#two-score-columns}

作者对需要采样的评测使用温度 0.6、top-p 0.95，每题生成 64 份回答以估计单次提交正确率；一月仓库说明列出的生成长度上限为 32,768 token。估计 pass@1 时，可用多份回答观察“一次交卷有多大机会答对”。计算共识时，要先查看同一题的候选最终答案，按投票规则选出一个，再评这个答案。[首发仓库的评测说明](https://github.com/deepseek-ai/DeepSeek-R1/blob/0cf78561f1d51c84a21b2190626b21116d5c68bb/README.md#4-evaluation-results)

把 64 份缩成五张签。正确答案记为甲。在第一道题上抽到“甲、甲、乙、丙、丁”，甲的票最多；另一道题抽到“甲、甲、乙、乙、乙”，乙的票最多。两题各有两张正确签，交单张的平均成绩完全相同，交票数最多的答案却一对一错。正因为错答有可能集中在同一个答案上，只有单次正确率还算不出共识成绩。可以用[o1 的四题练习](./o1-learning-to-reason#four-ballots)再区分“至少对一次”和“四次全对”。

## 四十张错票集中到什么程度，才会改变交卷结果？ {#forty-wrong}

把单题的候选数放大到 64。假设最终答案已经整理成甲、乙、丙三类，甲正确，始终有 24 票。其余 40 票只能分给乙和丙。移动滑块，看一次随机取一份的命中比例是否变了，再看票数第一的答案是否变了。

<SixtyFourVotes />

这里的 64 份是为练习设定的，用来研究规则。没有拿到论文中某一道题的 64 份原答。我们只在最高票唯一时直接选它；并列时明确留下待定结果。

<details class="check-question"><summary>甲没有拿到过半票，为什么仍能独占第一？</summary>

记乙得到 $b$ 票，丙就是 $40-b$ 票。甲要独占第一，须同时满足 $b<24$ 和 $40-b<24$。所以 $16<b<24$，乙可以拿 17 至 23 票，一共七种整数分法。乙拿 16 票时丙与甲并列，乙拿 24 票时乙与甲并列。超过这两个边界向外走，错答就能独占第一。

这里用的是“比每一个其他答案的票数都多”。若规则要求“超过所有选票的一半”，24 票永远不够。比较两个写着 vote 的程序时，要把这条规则也读出来。[四张签平票时怎样改判](./o1-learning-to-reason#tie-order)

</details>

<details class="check-question"><summary>把表 6 的右下角减去左上角，36.3 个百分点能拆成哪两步？</summary>

从直接强化学习的 47.0 出发，先换到蒸馏学生的单次成绩 72.6，再换成共识的 83.3，两步分别加 25.6 和 10.7。也可以先在直接强化学习这一行从 47.0 走到 60.0，再向下走到 83.3，两步分别加 13.0 和 23.3。

总变化相同，分到“换交卷方式”的数却相差 2.3 个百分点。单独说“投票多了多少分”必须指定在哪一行比较。仅凭这些汇总值既没有逐题配对，也无法判断 2.3 的差距是否稳定。

</details>

把“哪一张答卷被交付”变成一次可以重复的操作。[同一批候选换一次规则](/zh-cn/labs/candidate-selection#用同一批解答换一次规则)让你固定答案再换选择方法。找出候选里已经有正确解、最后却交错的一题，记录是票数、平票规则还是检查结果改变了选择。

## 44.0 和 50.0 分别在哪张表？ {#which-baseline}

v1 表 5 的 QwQ-32B-Preview 行，AIME 2024 的 pass@1 为 50.0；v1 表 6 同一行也是 50.0。打开固定提交的仓库 README，在蒸馏模型结果表的相应位置却是 44.0。三处的 cons@64 均为 60.0。这里能核实的是文件、行、列和显示值。单凭这些数还无法判断使用了哪些原始回答，也无法决定哪一处该改。[v1 表 5](https://arxiv.org/html/2501.12948v1#S3.T5) · [v1 表 6](https://arxiv.org/html/2501.12948v1#S4.T6) · [仓库中的蒸馏模型表](https://github.com/deepseek-ai/DeepSeek-R1/blob/0cf78561f1d51c84a21b2190626b21116d5c68bb/README.md#4-evaluation-results)

**设想接到一句需要复核的话。** “蒸馏学生的单次成绩比 QwQ-32B-Preview 高 28.6 个百分点。”这句话是直接从论文表 5 得出的吗？

<details class="check-question"><summary>先找基线出现在哪一行</summary>

按论文表 5 是 $72.6-50.0=22.6$ 个百分点。按固定 README 是 $72.6-44.0=28.6$ 个百分点。后一个差值可以从仓库表复算，不能在旁边只标“论文表 5”。保留文件版本、行名、题集、计分列与取值，人们才能看出差别来自基线的读数。

</details>
