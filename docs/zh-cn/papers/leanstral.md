---
id: paper-leanstral
title: 带读 Leanstral，证明器给了什么反馈
description: 沿训练轨迹、FLTEval 和 AVL 树案例，核对允许的证明、样本分母与推理预算。
kind: paper
part: 形式化推理与证明工程
originalTitle: Leanstral
originalUrl: https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf
order: 293
sourceChecked: 2026-11-08
prerequisites:
  - id: course-test-time-compute
    title: 同一个模型，多想一会儿能换来什么
    link: /zh-cn/course/11-reinforcement/test-time-compute
related: [model-leanstral, lab-proof-contract, paper-devstral-agents]
sources:
  - title: Leanstral
    url: https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf
    version: 固定 12 页报告，图 1–5、表 1–3
  - title: FLTEval 样例定义
    url: https://github.com/mistralai/FLTEval/blob/dceeaa723cf4bb75adbb6bd890acfd15b6e630bc/docs/dataset_schema.md
    version: 固定 dceeaa7
  - title: LeanstralSafeVerify
    url: https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/Main.lean
    version: 固定 fb9c583
---

# 带读 Leanstral，证明器给了什么反馈

如果题目本身有错，模型一直找不到证明，你会给它零分吗？先看允许的答案。报告第 3 页的一类环境明确允许证明命题或证明它的否定；第 4 页的项目任务则列出仓库中必须补完的声明。拿同一条反例去交这两种题，评分规则完全可能给出不同的结果。[固定原文](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf) · [试一次反例开关](/zh-cn/labs/proof-contract)

## 第 2–4 页，怎样造出能打分的题

从一个已经被项目接纳的 PR 出发，在其基础提交上恢复环境，保留必要的接口改动，找出变化的定理和定义，把证明或函数体替换为占位。用原 PR 补丁跑一次，排除连参考答案也通不过的题。最后交给模型的是任务、待补文件和工具。原项目原本允许尚未解决的声明，也要与本题必须完成的声明分开，否则可能把既有欠账错算给这次提交。[报告第 2.1–2.2 节](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf)

训练分三段。中期训练使用 65 亿个去重后的 Lean 专用 token，另混入通用代码代理等数据。监督微调中，Lean 代理轨迹占可训练 token 的一半；作者筛掉宣称成功却没有编译反馈的行为。强化学习的混合比例是项目 PR 50%、单定理环境 20%、可证明或反驳的多轮任务 30%。用监督模型对各样本试八次，挑解出率低但非零的题。一道题八次全失败，可能很有研究价值，但当前策略很难从这批尝试中比较哪种动作更好。[报告第 2–3 页](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf)

CISPO 更新使用当前策略与采样策略对同一生成 token 的概率比，截断过大的比值，求梯度时把该权重当常数。工具返回的错误信息进入后续上下文；把这些返回也作为要预测的目标，就改变了训练问题。原文给模型生成的 token 传播轨迹末端结果，而且不同环境的奖励细则有别：格式正确可以获部分奖励，证明或反驳的完整奖励还需核准公理等条件。[报告第 4 页](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf) · [CISPO 带读](/zh-cn/papers/minimax-m1-cispo)

## 图 2，把一次尝试拉长能多解几题 {#newly-solved}

PutnamBench 共 672 题。图 2 固定每题八次尝试，改变每次的累计轨迹预算。上限为 20 万、100 万、200 万和 400 万 token 时，候选中至少出现一次通过的题数分别为 244、493、573、587。最后一段预算翻倍，通过题数净增 14。它没有告诉我们每一道失败题都花满预算，也没有把八次尝试变成一次提交。[报告图 2](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf)

把两个预算下通过的题号各写在一张纸上。如果前一张上的 573 题全留下来，后一张就多了 14 个新题号。可若有 6 题只在前一张上出现，后一张就得增加 20 题，才凑够 587。两种情况都符合图里的总数。

还能把范围缩到多小？第一张纸外面一共只有 672 − 573 = 99 题，所以新通过的题数在 **14 到 99** 之间。要把它缩成一个数，需用题号求差集，或确认评测保留了每一次较小预算下的成功记录。图里的总数本身没给出这种保证。

再看 miniF2F。每条轨迹最多 200 万 token、每题四次时，验证集通过 244/244，测试集 242/244。剩余两道测试题后来分别多试 1 次和 37 次才完成。引用“全部解出”时要带上这段追加预算。PutnamBench 比较也有一处原始数字差异：图 1 标 Seed-Prover High 为 580 道，表 1 记为 581 道；Leanstral 的 587 道在两处一致。[报告图 1 和表 1](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf)

## 表 3，用题号对齐项目修复

论文称 FLTEval 有 169 个项目任务。初版在表 3 中的 pass@8 是 31.0%，pass@16 为 31.9%；七月发布文把旧版 31.9% 标为 pass@8。1.5 的 pass@1、2、4、8 分别为 28.9%、34.6%、38.9%、43.2%。作者还把 Vibe 中的八次尝试与 Claude Code 中的一次尝试并列。工具环境和可用候选数随模型一起变动，单凭这些行无法识别模型本身贡献了多少。[三月发布文](https://mistral.ai/news/leanstral/) · [七月发布文](https://mistral.ai/news/leanstral-1-5/) · [表 3](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf)

另有一套可直接检查的开源样例。按 instance_id 连接题目、提交和归档结果，固定版本有 162 个题号：49 个成功、111 个未成功、2 个出错。从原始题集算是 49/162，约 30.25%；仅在完成判定的题上算是 49/160，即 30.625%。样例的模型字段写 sweagent_sample_0，文档称这组文件用于演示数据与报告结构。它不能用来反推出论文中未公开的逐次轨迹。[样例说明](https://github.com/mistralai/FLTEval/blob/dceeaa723cf4bb75adbb6bd890acfd15b6e630bc/docs/dataset_schema.md) · [归档结果](https://github.com/mistralai/FLTEval/blob/dceeaa723cf4bb75adbb6bd890acfd15b6e630bc/evaluation_results/sweagent_sample_0.leanstral_sweagent_sample_0.json)

162 题中列出了 2791 项待修复声明，同一题内按名去重为 2781 项。评分器分别检查待修复与须保留的两组，空组按通过处理；两组都全过才算这一题完成。假设一个 PR 包含三个必修声明，你证明了两个，不能把它计作三分之二个“已修好项目”。若想报告声明完成比例，可以另列，但要保留项目级分母。[评分实现](https://github.com/mistralai/FLTEval/blob/dceeaa723cf4bb75adbb6bd890acfd15b6e630bc/flteval/harness/grading.py)

把[样例题集](https://github.com/mistralai/FLTEval/blob/dceeaa723cf4bb75adbb6bd890acfd15b6e630bc/data/flt_sample/test.jsonl)里的声明按题号分堆，就能看出两种计数差在哪儿。先保留列表原样，最后一列才去掉同一题里重复出现的名称。

| 题目的归档状态 | 题数 | 待修复声明条目 | 题内按名去重后 |
|---|---:|---:|---:|
| 成功 | 49 | 247 | 247 |
| 未成功 | 111 | 2420 | 2410 |
| 执行出错 | 2 | 124 | 124 |

能不能据此报出声明通过率为 247/2791？试想某题的三项都修好了，却破坏了一项原来通过的声明。这题仍会落进第二行。247 只数了第一行里有多少项待修复，没有数第二行里究竟修对了几项。要计算声明通过率，还需要逐项检查记录，并说明怎样处理执行出错和名称重复。

## 图 4 和图 5，形式证明究竟保证了什么

图 4 研究 AVL 树插入。先在代码里规定哪些操作增加一个 tick，再证明满足平衡条件的树有高度上界。若插入成本至多 $48h+48$，高度 $h\leq 2\log_2(s+1)$，代入即可得到成本不超过 $96\log_2(s+1)+48$。公式中的 $s$ 是树的大小，tick 是给定程序的成本单位。能推出这个上界，靠的是前提 IsAVL 和对应实现；换一个会移动整段内存的实现，原证明不能直接搬过去。[报告图 4](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf)

图 5 的方向恰好相反。作者把 Rust 仓库翻译成 Lean，让模型提出可验证的性质，先尝试证明；若证明失败，再尝试证明否定。有一个解码函数在无符号整数最大值上先加一，引出溢出反例。57 个成功翻译的仓库中，47 条性质被证伪，11 条指向真实缺陷，归并为 5 个不同根因。形式系统可以核对反例推导，不能自动保证模型猜出的每条性质都代表使用者的需求。[报告第 9–11 页](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf)

## 自己核对

<details class="check-question"><summary>将 2 个执行错误从分母去掉，衡量的问题如何改变？</summary>

49/162 问给定全部题目能交付多少。49/160 限定在已有判定的题目上。两种分母相差的正是执行失败，也可能是部署时会遇到的损失。

</details>

<details class="check-question"><summary>为什么不能把“未找到证明”直接当作命题为假？</summary>

有限时间内可能没有搜到已有证明。要交一份反驳，需要构造并通过核验的否定证明，而且题目要允许这种答案。

</details>

<details class="check-question"><summary>为什么图 4 的 96 不能拿来估算一台电脑的毫秒数？</summary>

96 是由两个形式上界合成的系数。CPU 时间还与具体操作、编译和硬件有关；原证明只对所定义的 tick 计数负责。

</details>

再回[模型专题](/zh-cn/models/leanstral)看总参数、激活量和压缩窗口，就能将模型规模、搜索预算与核验条件放回同一条推理轨迹。
