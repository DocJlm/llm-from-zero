---
id: model-nemotron-h
title: Nemotron-H 把历史留在哪些层
description: 沿四种基座的层序和权重索引理解混合网络，看清 47B 的发布结构以及长序列吞吐的比较条件。
kind: model
part: 混合架构与受限搜索
family: NVIDIA Nemotron
versions: ["Nemotron-H 4B", "Nemotron-H 8B", "Nemotron-H 47B", "Nemotron-H 56B"]
order: 331
sourceChecked: 2026-11-14
code: labs/179-strip-block-search
prerequisites:
  - id: course-selective-state-spaces
    title: 从两个数的记忆讲起：选择性状态空间与 Mamba
    link: /zh-cn/course/09-modern-architectures/selective-state-spaces
related: [paper-nemotron-h, lab-strip-block-search, model-minitron]
sources:
  - title: Nemotron-H 技术报告
    version: arXiv v4
    url: https://arxiv.org/pdf/2504.03624v4
  - title: NVIDIA ADLR 家族发布文
    version: 2025-03-21
    url: https://research.nvidia.com/labs/adlr/nemotronh/
  - title: Nemotron-H-47B-Base-8K 配置
    version: 81a3fb4
    url: https://huggingface.co/nvidia/Nemotron-H-47B-Base-8K/blob/81a3fb4fd39b749212e32cdafb02a865b0705d12/config.json
---

# Nemotron-H 把历史留在哪些层

读到一段话的第八千个词元，有的层还保存着每个早先位置的键和值，有的层只保留一份不断更新的状态。把这两种层放进一条网络，长文本的计算和存储会怎样变化？先沿一条真实模型的层序走一遍。

## 一层到底做哪件事

Nemotron-H 的配置用三个符号列出工序。M 表示 Mamba-2，把到目前为止的信息压入状态；星号表示自注意力，当前查询能按内容向前面的位置取值；连字符表示前馈层，对当前位置的向量做变换。这里每个符号独占一个残差块。以 8B 为例，先经过三对 Mamba 和前馈层，接下来是又一个 Mamba，然后才遇到第一个注意力层。从零编号，它在位置 7。手指放在论文图 2 的重复框上，按框边的次数展开，就能找到其他三个注意力层，位置分别是 18、29、40。[报告图 2、表 1](https://arxiv.org/pdf/2504.03624v4) · [选择性状态怎样更新](/zh-cn/course/09-modern-architectures/selective-state-spaces)

固定的 8K 发布配置中，4B 与 8B 都有 52 层，各有 24 个 Mamba、24 个前馈和 4 个注意力层。4B 的残差宽度为 3072，8B 为 4096。相同的工序数容得下不同的矩阵尺寸。4B 模型卡把权重追溯到 8B 的剪枝与蒸馏，列出 380B 词元的恢复训练。[4B 模型卡](https://huggingface.co/nvidia/Nemotron-H-4B-Base-8K/blob/faba3b731ad7ea5781b9518ae75fb610a94affcf/README.md) · [4B 配置](https://huggingface.co/nvidia/Nemotron-H-4B-Base-8K/blob/faba3b731ad7ea5781b9518ae75fb610a94affcf/config.json)

## 把 56B 缩到 47B 时，层数该信哪份资料

56B 发布配置有 118 层，注意力占 10 层，其余各有 54 个 Mamba 和前馈层。47B 的固定配置有 98 层。按符号逐个数，再用同一版本的权重索引逐层查：含 Q、K、V 和输出投影的有 5 层，含状态转移与卷积权重的有 45 层，含前馈上下投影的有 48 层。报告第 18 页写的是 5、44、49，两份记录总和都是 98。复现发布权重时应采用与该版本的索引逐层对应的数目；引用论文实验时应注明作者的表述。[发布配置](https://huggingface.co/nvidia/Nemotron-H-47B-Base-8K/blob/81a3fb4fd39b749212e32cdafb02a865b0705d12/config.json) · [权重索引](https://huggingface.co/nvidia/Nemotron-H-47B-Base-8K/blob/81a3fb4fd39b749212e32cdafb02a865b0705d12/model.safetensors.index.json) · [报告第 18 页](https://arxiv.org/pdf/2504.03624v4)

把长度记作 $L$，批量取 1。固定 47B 配置每个注意力层有 8 个键值头，每头 128 维。若每个位置的键和值都保留，5 层共需 $5\times2\times8\times128\times L=10240L$ 个元素。Mamba 的状态有自己的固定形状，卷积还要保留短历史；模型权重、运算中的临时张量也各有开销。图 7 的横轴是每秒每 GPU 产生的输出词元数。报告用长 65536 的输入、长 1024 的输出并尽量扩大批量。单条请求等第一个输出要多久，需要另一种计时。[报告图 7](https://arxiv.org/pdf/2504.03624v4) · [纸带预算实验](/zh-cn/labs/strip-block-search)

后续 3 Nano 将普通前馈计算换成稀疏专家，3 Super 又把发往专家的数据压窄。沿[五个发布版本的层序与专家宽度](./nemotron-latent-width#five-releases)可以查到哪条支路仍接收完整向量。

## 接上一幅图，会多出多少输入

该家族的视觉语言版本另接图像编码器和两层投影。报告举例把图像切成 3×2 块，并加一张全图缩略图，共七张 448×448 的小图。每张分成 32×32 个视觉位置，四个相邻位置拼接后变为 256 个。七张图合计 $7\times256=1792$ 个投影后的视觉位置，此外还要计入块编号等文本标记。第一阶段固定图像编码器和语言模型，只训练连接它们的投影；第二阶段再一起微调。[报告第 19 页](https://arxiv.org/pdf/2504.03624v4) · [47B 候选怎样选出来](/zh-cn/papers/nemotron-h)

<details class="check-question"><summary>8B 的第一个注意力层为什么叫第 7 层？</summary>

前面是三对 Mamba、前馈，再加一个 Mamba，共七个位置使用 0–6，所以下一个位置的编号是 7。

</details>

<details class="check-question"><summary>47B 中应当给几层分配注意力键值缓存？</summary>

发布配置、第 18 页文字与权重索引在这一项相符，都是 5 层。

</details>

<details class="check-question"><summary>七块图像产生的 1792 个位置是否就是整个提示的长度？</summary>

这个数只计下采样后的图像位置，提示里还要加块编号、文字与其他控制标记。

</details>
