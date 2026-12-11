---
id: model-mimo-25-26
title: MiMo-V2.5 与 V2.6，怎样认出一层权重和一次训练
description: 从两层投影的形状倒推 KV 头数，估算长文缓存，再沿五个后训练发布件找到各自的底座与训练信号。
kind: model
part: 混合注意力与多教师后训练
order: 362
family: MiMo
versions:
  - MiMo-V2.5
  - MiMo-V2.5-Pro
  - MiMo-V2.6-Flash-RL
  - MiMo-V2.6-Flash-MOPD
  - MiMo-V2.6-Pro-RL
  - MiMo-V2.6-Pro-MOPD
  - MiMo-V2.6-Distill-Qwen-9B
sourceChecked: 2026-12-10
prerequisites:
  - id: model-mimo-v2-flash
    title: MiMo-V2-Flash 的局部层与全局层
    link: /zh-cn/models/mimo-v2-flash
related:
  - paper-mimo-v26
  - lab-mimo-25-26
  - resource-memory-ledger
sources:
  - title: Xiaomi MiMo-V2.5 模型卡及同修订文件
    url: https://huggingface.co/XiaomiMiMo/MiMo-V2.5/blob/e810e497e21470fcaa726f403ecbf2c369cddb13/README.md
    version: e810e497；家族对照表、配置、层类型分支和已发布分片头
  - title: Xiaomi MiMo-V2.5-Pro 固定配置
    url: https://huggingface.co/XiaomiMiMo/MiMo-V2.5-Pro/blob/c3b82a1356f9b15a1b903d7840f5277ce5944e70/config.json
    version: c3b82a13；层表、投影宽度及窗口
  - title: MiMo-V2.6 技术报告
    url: https://arxiv.org/abs/2610.11959v1
    version: v1，第 5.6、7.1 与 7.2 节
---

# MiMo-V2.5 与 V2.6，怎样认出一层权重和一次训练

要让模型读完一份 4,096 token 的档案再回答问题，得给已经读过的文字留多少空间？模型每读一个位置，就算出一些键（K）和值（V）。后面的提问用键找相关位置，从值取回信息。许多层都会各存一份。要算这笔账，先找出每层存几组键值、存多宽、存多远。

## 用投影行数认出 KV 头 {#read-qkv-shape}

在 V2.5 的模型卡上，家族对照表给普通版标了全局 8 个 KV 头、滑窗 4 个。固定配置给出的组合相反。遇到这个差异，可以利用一条独立的信息核对。线性投影把一行输入变成一行新数值，权重矩阵有多少输出行，就能生成多少个数。发布件把查询、键和值三个投影接在一起保存。按实现，输出行数为

$$
R=H_qd_k+H_{kv}(d_k+d_v).
$$

普通版有 64 个查询头，查询和键每头宽 192，值每头宽 128。第 0 层文件头记录的矩阵是 `[13568,4096]`。第二个数是输入宽度。拿第一个数做减法，扣掉查询占的 $64\times192=12{,}288$ 行，还剩 1,280 行。每组键值占 $192+128=320$ 行，刚好放下 **4 组**。第 1 层有 14,848 行，相同的减法得到 **8 组**。这一步只用了形状。[普通版固定配置](https://huggingface.co/XiaomiMiMo/MiMo-V2.5/blob/e810e497e21470fcaa726f403ecbf2c369cddb13/config.json) · [投影实现](https://huggingface.co/XiaomiMiMo/MiMo-V2.5/blob/e810e497e21470fcaa726f403ecbf2c369cddb13/modeling_mimo_v2.py)

还差一步才能给这些数贴上“全局”和“滑窗”的标签。实现逐层读取 `hybrid_layer_pattern`，0 走全局，1 走滑窗。第 0、1 层依次是全局与滑窗。配置、代码和两层实际权重头在这里指向同一组头数。Pro 的两个张量均为 `[27136,6144]`，扣掉 $128\times192$ 行后，各余 2,560 行，两个分支都是 8 组。[普通版固定模型卡](https://huggingface.co/XiaomiMiMo/MiMo-V2.5/blob/e810e497e21470fcaa726f403ecbf2c369cddb13/README.md) · [Pro 固定实现](https://huggingface.co/XiaomiMiMo/MiMo-V2.5-Pro/blob/c3b82a1356f9b15a1b903d7840f5277ce5944e70/modeling_mimo_v2.py)

## 让第 129 个位置进来 {#cache-at-129}

两款模型都给滑窗设了 128 个位置。设想一个会及时丢弃过期键值的引擎。序列从 128 延长到 129 时，滑窗层移出一项再放入一项，全局层的记录多出一项。即使两层都处理了新 token，它们占用的有效字节也会发生不同变化。

| 固定发布件 | 普通版 | Pro |
| --- | ---: | ---: |
| 全局层 / 滑窗层 | 9 / 39 | 10 / 60 |
| 全局 KV 头 / 滑窗 KV 头 | 4 / 8 | 8 / 8 |
| 专家层数，每层可选专家数，每 token 选用数 | 47，256，8 | 69，384，8 |
| 发布方给出的总参数 / 激活参数 | 310B / 15B | 1.02T / 42B |

以单序列、每个缓存元素 2 字节计算，每个保留位置的每个 KV 头占 640 字节。普通版存下 4,096 个位置时，全局层要 $9\times4\times4096\times640$ 字节，滑窗层要 $39\times8\times128\times640$ 字节，加起来是 **114.375 MiB**。把头数对调，算出来就是 201,523,200 字节。Pro 按同口径合计 **237.5 MiB**。MiB 是 $2^{20}$ 字节。实际引擎还可能预留整页、保留额外前缀，或在设备间复制一部分键值。做估算时请把这些另列。实验允许自己设长度、批量和元素字节数。[运行缓存实验](../labs/mimo-evidence-ledger#cache-cases)

专家数量回答的是另一个问题。一个 token 通过专家层时只路由给一部分专家，同一批的其他 token 可能走别的专家。部署时要给整套已发布权重找存放位置。普通版的分片索引还列有视觉、音频编码和语音嵌入的条目；Pro 的这份索引只列 `model` 与 `lm_head` 两种顶层前缀。要判断某个具体输入能否处理，应查对应发布件的输入说明和实验条件。[V2.5 发布说明](https://mimo.xiaomi.com/mimo-v2-5) · [Pro 索引](https://huggingface.co/XiaomiMiMo/MiMo-V2.5-Pro/blob/c3b82a1356f9b15a1b903d7840f5277ce5944e70/model.safetensors.index.json)

把位置 129 写到纸上，再按[窗口边界的画法](/zh-cn/course/09-modern-architectures/hybrid-attention#窗口-3-的确切含义)标出当前位置算不算一格。若算一格，宽 128 的窗口最多再容纳 127 个较早的位置。随后单列任何始终保留的特殊位置，别把它们也扣一次。

## 同一副骨架上可以有不同的检查点 {#identify-checkpoints}

V2-Flash 介绍了混合注意力和从多位教师学习的方法。到 V2.6，公开的权重进一步区分了训练阶段。复查成绩前，给实验记录填上三栏：拿哪个底座起步、经历哪段训练、最后给谁打分。

| 发布件 | 文本主干线索 | 怎样辨认训练阶段 |
| --- | --- | --- |
| Flash-RL、Flash-MOPD | 48 层，宽 4,096，39 层滑窗 | 两份固定配置逐字节相同。应记录各自的仓库和修订。 |
| Pro-RL、Pro-MOPD | 70 层，宽 6,144，60 层滑窗 | 同一规模的两个阶段也有相同配置。RL 后另有多教师在线蒸馏阶段。 |
| Distill-Qwen-9B | Qwen3.5 文本主干，32 层，宽 4,096 | 24 层线性注意力和 8 层完整注意力。MiMo 提供生成的训练数据，学生在 Qwen3.5-9B 的基础上做监督微调。 |

[Flash-RL](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Flash-RL/blob/9ab15d2b55a7c40b0886b26ca22ef3b52f1d9f92/config.json) · [Flash-MOPD](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Flash-MOPD/blob/a4e75e0c97f418be3bca40d6371c3a09638c0b94/config.json) · [Pro-RL](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-RL/blob/c8cea722e6b03e0358b9e0ae3684b6d9c6fa01e8/config.json) · [Pro-MOPD](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-MOPD/blob/e94b6b4e3b4fb80f7093c87a4c4e26b093dfc66a/config.json) · [9B 学生配置](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Distill-Qwen-9B/blob/4ebd5043501b335f24e4968767f3995ab43e60a4/config.json)

训练信号也有两种读法。如果教师写好整段参考回答，学生可以学习预测示范中的下一个词。如果让学生先尝试回答，再请教师给学生实际走过的词打分，两者看到的错误就可能不同。报告把后一种做法接到固定对话历史上。可以在[图 13 带读](../papers/mimo-v2-6#fixed-prefix)里跟踪一次具体的错答。

## 自己核两笔账

::: details 两款模型都从 128 增长到 129 个位置，各多出多少有效缓存？
普通版只有全局层增加有效负载，增加 $9\times4\times640=23{,}040$ 字节。Pro 增加 $10\times8\times640=51{,}200$ 字节。这个差值可以用实验里相邻两次的 total_bytes 相减来核。
:::

::: details 同事说用了“MiMo 9B 蒸馏模型”。要重做他的视觉题，还应问什么？
先拿到确切仓库、修订与数据处理配置，再对题集版本、提示、图像输入与评分口径。表 6 中 9B 做完监督微调以及在每一领域再做强化学习的数分属不同列。单凭“9B”无法选定其中一列。
:::
