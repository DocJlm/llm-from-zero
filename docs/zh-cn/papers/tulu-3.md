---
id: paper-tulu-3
title: 带读 Tülu 3，一条回答究竟算过了几条要求
description: 从表 15 的偏好数据、式 6 的长度分母和两处 IFEval 标签读到真实计分代码，手算三份答卷的四种分数。
kind: paper
part: 偏好训练与可核验评测
order: 382
originalTitle: "Tülu 3: Pushing Frontiers in Open Language Model Post-Training"
originalUrl: https://arxiv.org/abs/2411.15124v5
sourceChecked: 2026-12-10
prerequisites:
  - id: course-direct-preference-optimization
    title: 偏好对与回答的对数概率
    link: /zh-cn/course/10-finetuning/direct-preference-optimization
related:
  - model-tulu-post-training
  - lab-glm45-reward-gradients
  - course-group-relative-policy-optimization
sources:
  - title: Tülu 3 原报告
    url: https://arxiv.org/abs/2411.15124v5
    version: v5，表 6、15、23，式 5、6 与图 18
  - title: Open Instruct 的 DPO 函数
    url: https://github.com/allenai/open-instruct/blob/70859d52751b7d778cfa51c6f277802d1eceab6b/open_instruct/dpo_utils.py
    version: 固定实现的错位、有效标签、两种回答内归约与 DPO 损失
  - title: OLMES 的 IFEval 实现
    url: https://github.com/allenai/olmes/blob/a5d196f109ec2a1fa9e8247fddce3ae4bf5b1598/oe_eval/dependencies/ifeval/utils.py
    version: 同期实现中的严格、宽松和按题或按约束汇总
---

# 带读 Tülu 3，一条回答究竟算过了几条要求

你要找出 Tülu 3 为什么更会按指令作答。论文里有 354,192 条数据，有 82.4 的成绩，也有被选中的训练检查点。这三个数字分别属于不同环节。先跟一对训练回答走到损失函数，再把一份已经写好的回执交给评分器。

## 表 15 的 354,192 对是给哪个模型的？ {#mixture-checkmarks}

翻到第 23 页。表 15 的第一列列出偏好数据的来源，后面两列分别给 8B、70B 打勾。六个来源两列都勾，合计 251,519 对。Persona IF 的 19,890 对只在 8B 列打勾；WildChat Unused 的 82,783 对只在 70B 列打勾。于是 8B 选入 $251519+19890=271409$ 对，70B 选入 $251519+82783=334302$ 对。把每个来源行只加一次才得到 354,192。若把两个模型的列总数直接相加，六个共有来源会计两遍。[原论文表 15](https://arxiv.org/pdf/2411.15124v5#page=23)

下方图 8 和图 9 又换了对照。图 8 改变拿来训练的不同提示数量；图 9 中的三种数据规模都从相同的 64k 个不同提示出发，通过给已有提示配更多回答扩大数据。两个实验都能让样本条数变多，只有前一种同时增加了不同问题的数量。

## 式 6 中，两个回答要各除一次 {#two-response-lengths}

给定一个提示，令 $a$ 表示被偏好回答在当前策略下的完整对数概率减去它在参考模型下的完整对数概率，另一个回答的差值记为 $b$。普通 DPO 把 $\beta(a-b)$ 送入 sigmoid。式 6 中，两个回答各有自己的有效 token 数 $n_a,n_b$，送入的量改为 $\beta(a/n_a-b/n_b)$。每个回答先在内部除以自己的长度，之后再比较；把已经算好的差除以两个回答的总长度，一般得不出同一个结果。[原论文第 21 页，式 5、6](https://arxiv.org/pdf/2411.15124v5#page=21)

在本书 Lab55 的固定 CPU 小模型上，第一对回答分别计六个、三个目标。令 $\beta=0.5$，用同一检查点，求和时第一对的比较值为 −0.045213，改成按各自长度平均后为 −0.008790。四对偏好的平均损失也从 0.697207 变成 0.694052。固定 Open Instruct 的原函数与本书程序对这四对回答给出的分数及全部 840 个参数梯度相符。发布的 8B DPO 配置用的是长度归约和 $\beta=5$；把这个系数用于同一小模型，平均损失为 0.704210。这些结果来自本书的四对样本。[作者的 8B 配置](https://github.com/allenai/open-instruct/blob/70859d52751b7d778cfa51c6f277802d1eceab6b/configs/train_configs/tulu3/tulu3_dpo_8b.yaml)

**从实验包重算。** 下载[第十编 CPU 实验包](/labs/finetuning-experiments/finetuning-experiments.zip)，在解压后含 `labs` 的目录运行下面的 Python。`before` 保存了同一次前向的逐回答对数概率之和。前四条是各对中的偏好回答，后四条是另一份回答。

~~~python
import json
import math
from pathlib import Path

path = Path("labs/55-dpo/outputs/cpu-formal-identity-v2/report.json")
row = json.loads(path.read_text(encoding="utf-8"))["before"]
delta = [p - q for p, q in zip(row["policy_logps"], row["reference_logps"])]
pairs = len(delta) // 2
for beta, average in [(0.5, False), (0.5, True), (5, True)]:
    values = [s / n for s, n in zip(delta, row["counts"])] if average else delta
    margins = [beta * (values[i] - values[i + pairs]) for i in range(pairs)]
    losses = [math.log1p(math.exp(-m)) for m in margins]
    print(f"{margins[0]:.6f}", f"{sum(losses) / pairs:.6f}")
~~~

## 82.4 在两张表里用了什么列名？ {#two-ifeval-labels}

第 10 页表 6 把 IFEval 行标成 `prompt loose`。8B 的 SFT、DPO、最终策略三列是 72.8、81.1、82.4。第 36 页表 23 把行标成 `Strict`，8B 的 DPO 和最终策略却同样写成 81.1、82.4。8B 模型卡沿用了 `prompt loose` 的写法。同期 OLMES 的 `ifeval::tulu` 配置把“按提示、宽松”选作主指标，并输出另外几种指标。要判断论文每个数当时具体取自哪个输出字段，还需要那次评测的原始记录。只凭相同的小数无法确定。[论文表 6](https://arxiv.org/pdf/2411.15124v5#page=10) · [论文表 23](https://arxiv.org/pdf/2411.15124v5#page=36) · [Tülu 评测预设](https://github.com/allenai/olmes/blob/a5d196f109ec2a1fa9e8247fddce3ae4bf5b1598/oe_eval/configs/tasks.py#L1227-L1245)

论文还说明，8B 每 100 个训练步评一次，选择最终检查点时考虑了 MATH 与 IFEval 表现。想检验新场景，可以保留另写的题，等选择完成后再打开；用于选模型的分数和随后取得的结果各有用途。

## 三份答卷怎样得到四个分数？ {#four-scores}

请给下面三份答卷判分。甲和乙都要求含 `receipt`、末尾为 `FIN`；丙只有一条要求，不能含逗号。

| 答卷 | 原始回答 | 严格判对的要求 |
| --- | --- | --- |
| 甲 | 第一行 `FIN`，第二行 `receipt` | 提到关键词，结尾不合要求 |
| 乙 | 同一行 `receipt FIN` | 两条都对 |
| 丙 | `left, right` | 有逗号，未通过 |

严格地按题判，只有乙全部满足，得 $1/3$。若按要求逐条计，甲对一条、乙对两条，共五条里对三条，得 $3/5$。

<details>
<summary>改用宽松规则，甲会怎样？先猜再展开。</summary>

固定评分器会尝试原文、去掉开头或结尾一行、去星号等候选。它对**每条要求分别**寻找能通过的候选。甲的原文已经含 `receipt`；只留第一行时又以 `FIN` 结尾。两条各自得到真，于是甲整题也通过。对甲试遍这些候选，实际没有一条同时包含关键词又以 `FIN` 结尾。乙仍通过，丙仍失败，宽松题级分为 $2/3$，宽松约束级分为 $4/5$。

</details>

这三份答卷在同期原评分函数上复算得到上述四个数。要判断某个真实模型是否能写出合规回执，还需要取它实际生成的原文，在相同约束与口径下评分。[严格与宽松评分源码](https://github.com/allenai/olmes/blob/a5d196f109ec2a1fa9e8247fddce3ae4bf5b1598/oe_eval/dependencies/ifeval/utils.py) · [回到 Tülu 的阶段与输出头](../models/tulu-post-training#which-head-writes)
