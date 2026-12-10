---
id: model-qwen-hybrid-state
title: Qwen3.5 到 3.8，停在半句时要带走什么
description: 手算一次门控状态更新，用四个真实门张量续算同一段输入，再比较七份发布配置中的稠密、稀疏和视觉分支。
kind: model
part: 混合架构与推理状态
family: Qwen
versions: ["Qwen3.5-0.8B、35B-A3B、397B-A17B", "Qwen3.6-35B-A3B", "Qwen3.8-27B、Flash-Next、2.4T-A95B"]
order: 392
sourceChecked: 2026-12-11
code: labs/24-qwen3/carry_state.py
prerequisites:
  - id: course-linear-attention-state
    title: 怎样把历史积进一份状态
    link: /zh-cn/course/09-modern-architectures/linear-attention-and-state
related: [model-qwen3, paper-qwen3, lab-qwen3, course-inference-kv-cache, model-deepseek-shared-history]
sources:
  - title: Qwen3.5-0.8B 模型卡
    version: 2fc06364，24 层排列与原生上下文
    url: https://huggingface.co/Qwen/Qwen3.5-0.8B/blob/2fc06364715b967f1860aea9cf38778875588b17/README.md
  - title: Qwen3.5 固定递推实现
    version: Transformers v5.9.0，逐词更新与两个门
    url: https://github.com/huggingface/transformers/blob/0a2757da521a7a49b8143d9e0c938f08747d682e/src/transformers/models/qwen3_5/modeling_qwen3_5.py
  - title: Qwen3.8-Flash-Next 模型卡
    version: 812d96e1，QSA、训练与发布配置
    url: https://huggingface.co/Qwen/Qwen3.8-Flash-Next/blob/812d96e10a0dd82b69d749e68693698cf6c36daa/README.md
  - title: Qwen3.8-2.4T-A95B 模型卡
    version: 4f885e51，开放检查点与托管型号
    url: https://huggingface.co/Qwen/Qwen3.8-2.4T-A95B/blob/4f885e51d6bbfee5866446d56d3f96f336c39723/README.md
---

# Qwen3.5 到 3.8，停在半句时要带走什么

模型读完“甲借给乙”，要等下一批输入才知道借的是什么。普通注意力层可以留下前文的键和值；Qwen 的一些层把读过的信息写进一张固定形状的数表。恢复到一半时，这两类历史都得按层交还。先看这张数表里只有一个格子的情形。

## 半句以后从哪一个数续算？ {#carry-one-number}

假设每一步先保留旧数的一半，再看当前目标值与这个保留值差多少，把差的一半补回去。初值为零，目标依次是 4、0、2。

| 步 | 目标 | 保留下来的数 | 补回的修正量 | 写回状态 |
| --- | ---: | ---: | ---: | ---: |
| 1 | 4 | 0 | 2 | 2 |
| 2 | 0 | 1 | −0.5 | 0.5 |
| 3 | 2 | 0.25 | 0.875 | 1.125 |

在第二步后把 0.5 保存下来，接着输入 2，最后仍得到 1.125。如果重启时把状态清零，最后就变成 1。即使程序能正常输出一个数，也可以用这道题检查它是否真的接上了前文。[下载续算实验](/labs/delta-carry/delta-carry.zip)

真实的门控 Delta 网络把一格扩成矩阵 $S$。设本步键 $k$、查询 $q$ 为列向量，目标值 $v$ 是向量。旧状态的保留率记为 $r$，本步修正的比例记为 $b$。先算 $D=rS$；由键从中读到 $D^\top k$，还需补的差是 $v-D^\top k$。完整的一步为：

$$
S_{\rm new}=D+b\,k(v-D^\top k)^\top,\qquad
o=S_{\rm new}^\top q/\sqrt{d_k}.
$$

这里 $d_k$ 是键的维数。左乘的 $k$ 决定向矩阵哪些方向写入，$q$ 决定读哪个方向。手算例把键、查询和维数都设成 1，把两个门都设成 0.5。发布实现中两个门分别从输入计算；保留率要把带负号的对数衰减量再取一次指数。[框架里的更新次序](https://github.com/huggingface/transformers/blob/0a2757da521a7a49b8143d9e0c938f08747d682e/src/transformers/models/qwen3_5/modeling_qwen3_5.py#L327-L368) · [门的生成](https://github.com/huggingface/transformers/blob/0a2757da521a7a49b8143d9e0c938f08747d682e/src/transformers/models/qwen3_5/modeling_qwen3_5.py#L509-L523)

## 七个版本的第四层各做什么？ {#fourth-slot}

[Qwen3 首发系列](./qwen3)让我们区分了稠密前馈与混合专家前馈。到了下表这些版本，还要看每层**怎样读取历史**。它们的配置都按三层门控 Delta、再来一层注意力的节奏重复。读历史的算子和随后使用哪种前馈层，是两项可分别核对的选择。

| 开放权重 | Delta 层 / 每四层中的注意力层 | 前馈或读历史的差别 |
| --- | --- | --- |
| 3.5-0.8B | 18 / 6 | 稠密前馈，带视觉编码器 |
| 3.5-35B-A3B | 30 / 10 | 每词元从 256 个路由专家中选 8 |
| 3.5-397B-A17B | 45 / 15 | 从 512 个中选 10 |
| 3.6-35B-A3B | 30 / 10 | 保留 256 选 8 的规模与层序 |
| 3.8-27B | 48 / 16 | 稠密前馈，带视觉编码器 |
| 3.8-Flash-Next | 36 / 12 | 512 选 10；第四类槽位使用稀疏注意力 QSA |
| 3.8-2.4T-A95B | 69 / 23 | 512 选 10；开放的这份是文本模型 |

Flash-Next 很容易读错。配置把每第四个槽位仍写作 `full_attention`，模型卡却给出 **Qwen Sparse Attention（QSA）**：按小块选择历史。可以去第 3 层（从零编号）的权重索引找 `self_attn.indexer.index_qk_proj.weight`，第 7 层同样有，一直到第 47 层。这十二层都有索引器。配置给出的索引预算是 2,048，压缩比是 4。只从字段名称推断“每层都读完整历史”，会漏掉这个实现差别。[Flash-Next 发布配置](https://huggingface.co/Qwen/Qwen3.8-Flash-Next/blob/812d96e10a0dd82b69d749e68693698cf6c36daa/config.json) · [分片索引](https://huggingface.co/Qwen/Qwen3.8-Flash-Next/blob/812d96e10a0dd82b69d749e68693698cf6c36daa/model.safetensors.index.json)

读模型卡还要对齐训练阶段和交付物。3.5-397B 的卡片说明在训练中早期融合多模态词元；表内指向的是后训练权重，团队另有增加服务能力的 3.5-Plus。3.8-Flash-Next 描述了对不同类别的权重使用 Muon 和 AdamW 并从目标批量起步的配方。卡片没有给出足以单独测定这些改动对每项成绩贡献的逐项对照。3.8-Max 的托管服务支持视觉输入；2.4T-A95B 的公开文本配置和权重索引中没有视觉编码器。因此复现实验先写清所用仓库和版本。[3.5-397B 模型卡](https://huggingface.co/Qwen/Qwen3.5-397B-A17B/blob/8472618112abcbd45acbcdc58436aff4233c23f7/README.md) · [Flash-Next 训练与结构](https://huggingface.co/Qwen/Qwen3.8-Flash-Next/blob/812d96e10a0dd82b69d749e68693698cf6c36daa/README.md) · [2.4T 发布说明](https://huggingface.co/Qwen/Qwen3.8-2.4T-A95B/blob/4f885e51d6bbfee5866446d56d3f96f336c39723/README.md)

## 旧状态要多大，键值又要多大？ {#state-and-kv}

用 0.8B 的语言主干算一份账。一个 Delta 层有 16 个值头，每头的键宽和值宽均为 128。如果每项状态按 FP32 保存，单个序列的一层状态有 $16\times128\times128\times4=1{,}048{,}576$ 字节，即 1 MiB；18 层合计 18 MiB，另计短卷积历史。

六个普通注意力层各有两个键值头，头宽 256。若用 BF16 缓存，每位置的六层键值共 $6\times2\times2\times256\times2=12{,}288$ 字节。保留 1,536 个位置时，这一项也是 18 MiB。此后继续加长输入，键值一项继续增长。若换量化精度、并发数或缓存实现，要重做这份账。七份配置中写的原生位置上限均为 262,144，长度外推设置和托管服务的默认窗口另见对应卡片。[0.8B 配置](https://huggingface.co/Qwen/Qwen3.5-0.8B/blob/2fc06364715b967f1860aea9cf38778875588b17/config.json) · [推理时怎样数缓存](../course/13-inference-deployment/kv-cache)

## 只取四份门参数，能验证到哪一步？ {#four-gate-tensors}

实验包解压后，先运行 `python labs/24-qwen3/carry_state.py`，即可离线复算开头的三个数。然后加 `--trained`。这一次程序从固定 0.8B 检查点按字节范围读取文件头和第零层的四份参数，校验 SHA-256 后放入本地缓存。四份参数合计 65,632 字节。它们决定两个门；其余输入采用可重复的教学数值。

给 16 个头各送五个位置，让键在两个方向间切换。第一遍按顺序读完，第二遍分别在第 1、2、3、4 个位置后停下，保存每个头的矩阵再继续。四处续算的每个输出和终态均与同一程序的一遍计算相同。故意丢掉状态时，四个切点得到的最大输出差约为 0.7071、0.7333、0.7071、0.1768。这个实验测到的是状态接续；衡量模型的语言或图像理解能力，需要完整模型和相应评测数据。[四个张量所在的分片](https://huggingface.co/Qwen/Qwen3.5-0.8B/blob/2fc06364715b967f1860aea9cf38778875588b17/model.safetensors.index.json)

<details class="check-question"><summary>为什么每个头只用一张矩阵，还要保存不止一份历史？</summary>

一个请求有许多层和许多头，Delta 层各存各的状态，还有短卷积历史。普通注意力层另外存键值。只把最后一层的一个矩阵交给下次调用，恢复不了整个模型。

</details>
