---
id: model-qwen-hybrid-state
title: Qwen3.5 到 Qwen4，停在半句时要带走什么
description: 用四个真实门张量续算一段输入，再从两代 35B-A3B 的分片里找出短词组查找表，算清两份权重为何相差四十多 GB。
kind: model
part: 混合架构与推理状态
family: Qwen
versions: ["Qwen3.5-0.8B、35B-A3B、397B-A17B", "Qwen3.6-35B-A3B", "Qwen3.8-27B、Flash-Next、2.4T-A95B", "Qwen4-35B-A3B、FP8"]
order: 392
sourceChecked: 2026-12-27
code: labs/24-qwen3/carry_state.py
prerequisites:
  - id: course-linear-attention-state
    title: 怎样把历史积进一份状态
    link: /zh-cn/course/09-modern-architectures/linear-attention-and-state
related: [model-qwen3, paper-qwen3, lab-qwen3, course-inference-kv-cache, model-deepseek-shared-history]
sources:
  - title: Qwen4-35B-A3B 模型卡与权重分片
    version: c93e56b8，核读版本说明、架构、分词及 33 份文件头。旧七版沿用 12 月 11 日核查范围，另复查 3.5 同型号。
    url: https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/README.md
  - title: Qwen4-35B-A3B-FP8 量化配置
    version: 96ea0a85，另核 33 份文件头中的类型、形状、区间及比例尺
    url: https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/blob/96ea0a8503cae69ab63ba4710bce595e50d2998e/config.json
  - title: Qwen3.5-35B-A3B 权重索引
    version: 2508b243，比较 14 个分片的头部记录
    url: https://huggingface.co/Qwen/Qwen3.5-35B-A3B/blob/2508b2437e382c605eb0fc52b83f5545960f6b4a/model.safetensors.index.json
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

<script setup>
import QwenStorage from '../../.vitepress/theme/components/QwenStorage.vue'
</script>

# Qwen3.5 到 Qwen4，停在半句时要带走什么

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

## 同叫 35B-A3B，为什么多了四十多 GB？ {#same-label}

你已经保存了 Qwen3.5-35B-A3B 的全部分片，给 Qwen4-35B-A3B 也留出同样大的空间。两个名字都写着 35B，打开配置都能数到 40 层，每层都有 256 个路由专家，每个位置从中选 8 个。磁盘空间够吗？

先分清三件事。**35B** 是卡片对模型规模的一种概括，**A3B** 指一个词元大约激活的参数规模。下载时却得把这份检查点交付的张量都算进去，连这一轮没选到的专家也要保存。这里 B 指十亿，GB 指十亿字节。

这次用[同型号的 3.5 发布版](https://huggingface.co/Qwen/Qwen3.5-35B-A3B/blob/2508b2437e382c605eb0fc52b83f5545960f6b4a/README.md#L52-L72)和 [Qwen4 发布版](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/README.md#L38-L68)逐项对照。Qwen4 这份检查点沿用了上面 Flash-Next 的层序，每三层门控 Delta 接一层稀疏注意力。主干里从零编号的 3、7 一直到 39 层有索引器。每块 4 个位置，512 块的选择预算对应 2,048 个位置。配置里的位置上限则是 1,048,576。**能给多长的输入编号**与**一次选择多少历史块**回答的是两个问题。前面七份配置的 262,144 不能照搬到这里。

还有一项要回到“甲借给乙”来看。假设先把它分成「甲」「借」「给」「乙」四个词元。读到「乙」时，除了单独查「乙」，还可以拿最近两个词元「给乙」、三个词元「借给乙」去查表。这样一段连续的词元叫 **n 元组（n-gram）**。实际分词要看分词器，这里用单字方便手算。

模型卡把二元、三元组的嵌入表另列在 35B 之外。这张表在不同请求间共用。上面算的递推状态要跟着请求走。若分两批读，在「给」后切开，还得有办法在下一批找到前面的「借」「给」，才构得出跨过切点的三元组。

<QwenStorage />

### 一张表能解释多少差额？ {#table-parts}

在 [Qwen4 分片索引](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/model.safetensors.index.json)中查 `ngram_embedding.shard_`，编号从 0 到 127。这 128 块是表的分块，装在 33 个权重文件中的一部分。每块的形状都是 1,250,028 行、128 列。每个 BF16 数值占 2 字节。

$$
128\times1{,}250{,}028\times128\times 2
=40{,}960{,}917{,}504\ \text{字节}
$$

前两份全部张量相差 41,742,868,888 字节。表占差额的 **98.1%**。切到“扣除查找表”，还差 781,951,384 字节。这个减法只用来查差额。删掉这些表会破坏模型，不能这样制作小版本。

为什么这张表没有把答案写成“需要再买 41 GB 显存”？文件记录了有多少数、怎样保存。运行时把表放在哪个设备、一次取几行、哪些设备各放一份，取决于实现。要判断能否运行，还要加上[推理缓存和临时空间](../resources/memory-ledger#qwen-storage)。这些分片没有告诉我们训练语料配比，也不能单独证明增加查找表提高了多少分。

<details class="check-question"><summary>FP8 每个数用一字节，为什么文件没缩到一半？</summary>

先只看张量。Qwen4 发布版的一半约为 56.823 GB。[FP8 版](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/blob/96ea0a8503cae69ab63ba4710bce595e50d2998e/config.json)实际约为 60.157 GB。部分张量保留了 BF16，那些数仍占两个字节。量化还要记录把低精度数值换回原来尺度的比例尺。按[分片复算练习](../labs/qwen3#qwen4-scales)逐项相加，可以查到多出的 3,333,303,038 字节。算整个文件时，两边还要另加各自的文件头。

</details>

### 更新了三个文件，哪些权重变了？ {#mtp-files}

发布说明说，12 月 7 日更新了多词元预测（Multi-Token Prediction，MTP）模块。它让模型在预测下一个词元之外，还能提出后续位置的候选。这里先核文件，无须跑生成。

对照[更新前](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/849378c8db0d4537b7c6731738147378729d8920/model.safetensors.index.json)与[更新后](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/model.safetensors.index.json)的索引，名称和位置都没变。33 个分片里只有第 31、32、33 片在仓库登记的文件摘要变了。三片的文件头也逐字节相同。文件头告诉你张量叫什么、存在哪里、形状多大。**具体的值变了，形状可以不变。**

第 31 片里有 8 个以 `mtp.` 开头的张量，还有 166 个别的张量。只看整片的摘要，无法指出哪一个数被改过。[主干权重不变](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/README.md#L9-L14)来自发布方说明。模型卡把 MTP 另列为 2B，索引中按 `mtp.` 名称找到的 31 项合计 858,624,768 个存储元素。仅凭前缀不能解释这两个口径的差异。若要测提速，还需固定输入、采样和服务环境，再量生成时间。
