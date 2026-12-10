---
id: lab-card-ballots
title: 展牌答签实验，猜中过几次才算答对
description: 六张展牌与三十张手写答签，枚举单张命中、至少一次命中和实际交卷，观察空签与平票怎样计分。
kind: lab
part: 测试时推理与评测
hardware: Python 标准库与 CPU；实验包内附单卡与多卡的设计。
order: 336
sourceChecked: 2026-11-14
code: labs/180-card-ballots
prerequisites:
  - id: course-scoring-text-and-code
    title: 答案怎样从文本变成分数
    link: /zh-cn/course/14-evaluation-reliability/scoring-text-and-code
related: [model-meta-muse, paper-muse-spark-evaluation, course-test-time-compute, paper-o1-learning-to-reason]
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

<script setup>
import CardBallots from '../../.vitepress/theme/components/CardBallots.vue'
</script>

# 展牌答签实验，猜中过几次才算答对

展馆有六张牌，每张印着圆、方或三角。每张牌都留了五个辨认位置，有的写对，有的写错，有的没写。请先看“山岬”，抽三张，检查第 1、2、3 个登记槽。不改变手里的签，分别问：当中有没有正确签？把票数最多的答案交出去，能拿分吗？

<CardBallots />

## 先数清哪六种抽法会命中

山岬只有第 3 张写了正确的圆。每个三签组合只出现一次，抽到哪三张与抽出的先后顺序分开处理。十种抽法里，包含第 3 张的有 $\binom{4}{2}=6$ 种，另外四种都没抽到它。因此随便抽一张的正确率是 1/5，三张里至少有一张对的比例是 6/10。若恰好抽到前三张，答案是方、方、圆。手中有圆，投出的却是方。选答人只能看收上来的签，评分者才拿牌面核对。[首发报告怎样给最终答案计分](/zh-cn/papers/muse-spark-evaluation)

切到“长桥”，把抽签数改成 2，任选两个空槽。一张没收到，也是一种抽法。先到先交指**在抽中的槽里**交出原登记顺序最靠前的非空签；按票选先比较票数，平票时也取原登记顺序最早的并列答案。换槽只改变这一次的展示，每张牌的整组比例仍由全部等可能抽法决定。

## 给六张牌同样的分量

每次抽三张，六张牌的单签平均为 4/15，覆盖平均为 37/60。改交最早的非空答案，实际交对比例为 1/3；按票选则是 2/5。把抽签数改成五，覆盖升到 5/6，按票选交对 1/2。增加尝试使“有人猜中”更常见，选答规则仍能丢掉正确结果。这里的数来自 30 个手写登记槽；比较真实模型时还得记录生成方式和预算。[Muse 的 Thinking 与 Contemplating](/zh-cn/models/meta-muse)

再读[第一代 LLaMA 报告的两列数学成绩](/zh-cn/papers/llama-1#vote-budget)。先遮住投票列，按普通生成给两个模型排序。再只看投票列，检查每题用了多少次候选生成。两次排序为什么会不同？仅凭汇总分，还能还原每道题都抽到了哪些答案吗？

如果把每张牌的考核改成“四次必须全部正确”，分母怎样数？[o1 带读中的四答实验](../papers/o1-learning-to-reason#four-ballots)展示两种同样对八次的安排，并用本页的原始答签再算一遍。

## 下载并独立核算

[下载展牌答签 CPU 实验包](/labs/card-ballots/card-ballots.zip)。解压进入 card-ballots 目录，使用 Python 3.10 或更新版本运行：

~~~sh
python -B run.py --k 3 --rule first
python -B run.py --k 3 --rule vote
python -B check.py
~~~

前两条输出逐牌计数和约分后的比例。第三条用另一种方法枚举槽位，核对所有组合以及平票、全空时的交卷。实验包还给出真实模型单卡采样、多卡并行生成时怎样锁定题目与选择规则，以及怎样分开计算总工作量和等待时间。

<details class="check-question"><summary>山岬抽三张为什么只有十种抽法？</summary>

从五个登记槽选三个，集合内固定按原顺序排列，有 5×4×3/(3×2×1)=10 种。

</details>

<details class="check-question"><summary>如果抽到两个空槽，分母是否少一？</summary>

这仍是可能抽到的一组，留在分母里，交卷为空且不得分。

</details>

<details class="check-question"><summary>换一组手里的签，六牌等权成绩为什么不变？</summary>

选定的组合只决定这一例的交卷，汇总栏已经对每张牌的全部等可能组合求过平均。

</details>
