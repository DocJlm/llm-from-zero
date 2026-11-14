---
id: model-pairrm
title: PairRM 怎样比较两份回答
description: 从杯子题的两个回答，追踪一段联合输入、三个特殊位置、两个打分和一次换位。
kind: model
part: 偏好与后训练
family: LLM-Blender
versions: [pair-ranker, PairRM, PairRM-hf]
order: 350
sourceChecked: 2026-11-14
code: labs/187-answer-order
prerequisites:
  - id: course-preferences-reward-models
    title: 两个回答哪个好：偏好数据与奖励模型
    link: /zh-cn/course/10-finetuning/preferences-and-reward-models
related: [paper-llm-blender, lab-answer-order]
sources:
  - title: PairRM 原始发布模型卡
    url: https://huggingface.co/llm-blender/PairRM/blob/5b880cc73776ac75a835b3e0bd5169bcb5be013b/README.md
    version: 发布权重、候选预算、训练集及较早的 pair-ranker
  - title: DebertaV2PairRM
    url: https://github.com/yuchenlin/LLM-Blender/blob/33204d2712944b6b17996f7c079e74cd963ccc7c/llm_blender/pair_ranker/pairrm.py
    version: 固定实现的三个前缀与共享评分头
---

# PairRM 怎样比较两份回答

三盘杯子，每盘四只，碎了一只。老师要求“写出剩余数量和一个简短算式”。一份回答写了三乘四，却直接答 12。另一份只写“11”。你能指出前者算错、后者漏了算式。如果交给 PairRM，它会把题目和这两份回答一起读，再表示偏向哪边。在这道英文原题上，两个摆法都偏向那份写了三乘四的错误回答。[查看原题与实测分数](/zh-cn/labs/answer-order)

## 先数一数要读几段话

第十编的标量奖励模型能对每条回答单独打分。对固定题目 $x$，若 B 得 3 分，D 得 1 分，那么 B 对 D 的优势是 2，D 对 B 的优势必为 −2。PairRM 也做减法，但减号两端的数来自同一次联合阅读。换了对手，或者只把左右对调，两端都要重新计算。[第十编的标量奖励头](/zh-cn/course/10-finetuning/preferences-and-reward-models)

固定模型使用 DeBERTa 编码器。给题目、左回答和右回答各加一个专门的标记，依次放在同一串输入里。杯子题 B 在左、D 在右时，整串有 53 个词元。三个标记位于下标 1、34、49。从 0 开始数，标记出现在它所代表的段落前。编码器处理全部输入后，这几个位置已能吸收其他位置的信息。[作者的推理实现](https://github.com/yuchenlin/LLM-Blender/blob/33204d2712944b6b17996f7c079e74cd963ccc7c/llm_blender/pair_ranker/pairrm.py)

## 顺着三个位置找到两个数

取最后一层的三个 1024 维向量 $h_x,h_L,h_R$。把题目向量和左侧向量拼接，得到 2048 个数；右侧同理。共享的小网络先线性变换，再过 $\tanh$，最后映射到一个数。用 $g$ 表示这套计算，模型输出 $g([h_x;h_L])-g([h_x;h_R])$。这里分号表示把两列数首尾接起来。共用权重允许模型对两侧应用相同的打分规则，两侧表示本身仍可不同。[打分头源码](https://github.com/yuchenlin/LLM-Blender/blob/33204d2712944b6b17996f7c079e74cd963ccc7c/llm_blender/pair_ranker/pairrm.py)

| 输入顺序 | 左侧打分 | 右侧打分 | 左减右 |
| --- | ---: | ---: | ---: |
| B、D | 2.953 | −2.440 | 5.393 |
| D、B | −0.573 | 3.229 | −3.802 |

第二行 B 移到右边，分数变成 3.229。若单独缓存“B 的分数”再拿去和任意回答比，就会丢掉配对信息。再试 A 对 A，两份文本逐字相同，读到的原始分差约为 −0.342。把它记录下来，可以检查模型是否受左右位置影响。计算四个回答的胜场时要排除自比。[重放两种顺序](/zh-cn/labs/answer-order)

## 论文和发布包各解决哪件事

2023 年 LLM-Blender 中的 PairRanker 为同一道题的候选排序，GenFuser 可继续读排在前面的若干回答，生成一份新答复。后来的 PairRM 沿用联合比较思路。作者的模型卡将较早的 pair-ranker 与 PairRM 分列，前者给题目和两个回答各留 128 个位置，后者列出的预算分别为 1224、412、412。长回答若在关键结论之前就被截断，评分依据会跟着变化。[固定模型卡的预算表](https://huggingface.co/llm-blender/PairRM/blob/5b880cc73776ac75a835b3e0bd5169bcb5be013b/README.md) · [LLM-Blender 原文带读](/zh-cn/papers/llm-blender)

PairRM 卡片列出六个偏好数据源，涵盖摘要反馈、问答比较、对话等。要判断它是否适合自己的评分任务，可以先把“数字对不对”“是否按要求解释”分开标注，再对比人和模型各自怎样处理这两个条件。两个杯子回答的输赢只能说明这一对输入的结果。[模型卡的训练数据列表](https://huggingface.co/llm-blender/PairRM/blob/5b880cc73776ac75a835b3e0bd5169bcb5be013b/README.md)

<details class="check-question"><summary>两边都是 A，为什么同一套打分参数还能算出两个数？</summary>

左右标记不同，输入位置也不同。共享的打分头拿到的是两个不同的末层向量。

</details>

<details class="check-question"><summary>四个不同回答，每对都要试两个方向，需要几条非自比记录？</summary>

每个回答在左边时有三个可选对手，共 4 × 3 = 12 条。

</details>

<details class="check-question"><summary>要替换 B 的对手，之前缓存的 B 分能直接用吗？</summary>

需要按新对手重新构造联合输入。上表的 B 在相同对手、不同顺序下就已经取到不同的数。

</details>
