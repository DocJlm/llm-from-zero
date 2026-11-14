---
id: model-granite-4
title: Granite 4.0 怎样保存一段对话
description: 对照首发四种配置，分清哪些层保留逐位置的键和值，哪些维持固定大小的状态，推导两种 Micro 的缓存交点。
kind: model
part: 混合序列模型与推理
family: IBM Granite
versions: ["Granite-4.0-Micro", "Granite-4.0-H-Micro", "Granite-4.0-H-Tiny", "Granite-4.0-H-Small"]
order: 319
sourceChecked: 2026-11-14
code: labs/175-hybrid-history
prerequisites:
  - id: course-selective-state-spaces
    title: 从两个数的记忆讲起：选择性状态空间与 Mamba
    link: /zh-cn/course/09-modern-architectures/selective-state-spaces
related: [paper-granite-4, lab-hybrid-history, course-inference-kv-cache]
sources:
  - title: IBM Granite 4.0 发布文
    url: https://www.ibm.com/new/announcements/ibm-granite-4-0-hyper-efficient-high-performance-hybrid-models
    version: 2025-10-02
  - title: H-Micro 原始配置
    url: https://huggingface.co/ibm-granite/granite-4.0-h-micro/blob/d5f01a3ea75f088947be3aae039f4ad52837dfde/config.json
    version: 固定 d5f01a3
  - title: 混合模型与动态缓存实现
    url: https://github.com/huggingface/transformers/blob/47b0e478f324b54f177ea7998a0791870fdd0324/src/transformers/models/granitemoehybrid/modeling_granitemoehybrid.py
    version: Transformers 4.57.3
---

# Granite 4.0 怎样保存一段对话

两位读者同时问书里的例题。为了接着生成下一个词，模型得记住每条对话到现在为止的计算结果。想像两种记账办法：一种每来一个位置，就给它单独留一行；另一种一直用同样大小的工作表，每来一个位置就更新表里的数字。Granite 4.0 的两种 Micro 正好能用来比较这两种做法。

若想追溯 4.0 以前数据配比和模型版本的变化，可先读[从 13B 到 3.3 的检查点沿革](/zh-cn/models/granite-early)。

## 四十层里谁在逐行记账

2025 年 10 月的首发包含四种指令模型。Micro 的 40 层都是注意力层。H-Micro、H-Tiny 和 H-Small 的第 6、16、26、36 层使用注意力，其余 36 层使用 Mamba2。若在配置数组里从零开始数，会看到 5、15、25、35。注意力层为过去的每个位置保留键和值，供后来的查询比较；Mamba2 层保留卷积所需的短历史，以及随输入更新的循环状态。[IBM 发布文](https://www.ibm.com/new/announcements/ibm-granite-4-0-hyper-efficient-high-performance-hybrid-models) · [H-Micro 的层序](https://huggingface.co/ibm-granite/granite-4.0-h-micro/blob/d5f01a3ea75f088947be3aae039f4ad52837dfde/config.json)

还有个容易混淆的选择。对话历史怎样更新，和每个位置经过哪组前馈参数，是两个问题。H-Micro 用普通稠密前馈，H-Tiny、H-Small 则在共享部分之外还有路由专家。H-Tiny 每个位置从 64 个路由专家里选 6 个，H-Small 从 72 个里选 10 个。读公告里的结构图时，要先确认图上画的是哪个型号。首发的这四种配置也与后来加入仓库的 4.0 8B 有别。[固定版本的型号清单](https://github.com/ibm-granite/granite-4.0-language-models/blob/de23701d1627c767cfc91a0ccfa360a5b247dde2/README.md)

## 一个位置多占多少

只算一条对话，每个元素用两字节。Micro 的每个注意力层有 8 个键值头，每头 64 个数。一个位置需要 $2\times8\times64\times2=2048$ 字节，第一个 2 代表键和值各一份。乘 40 层，就是 81920 字节。H-Micro 的键值头与头宽相同，只需为 4 层付这笔账，每个新位置增加 8192 字节。

H-Micro 另外有两块固定开销。以一层为例，卷积缓存要保存 $(4096+2\times128)\times4$ 个元素，循环状态有 $64\times64\times128$ 个元素。乘两字节再乘 36 层，两项合计 39002112 字节。这些数的意义是实际实现要存的张量形状；序列变长，循环状态中的**内容**一直在变，元素个数却保持原样。[缓存类的构造与更新](https://github.com/huggingface/transformers/blob/47b0e478f324b54f177ea7998a0791870fdd0324/src/transformers/models/granitemoehybrid/modeling_granitemoehybrid.py) · [改变长度，查看三项载荷](/zh-cn/labs/hybrid-history)

## 把两条对话换个顺序

假设第一条对话刚问完茶杯价格，第二条正在问馆藏年代。调度器交换两行后，注意力层的键和值、卷积状态、循环状态都得跟随各自的请求。只交换键值，尺寸照样合法，下一步却可能混入另一条对话的信息。可用一个小模型做检验：先把两条请求放在同一批，解码途中交换顺序，再把每条末位输出和整段重新计算的结果对齐。输入位置也要跟随各自已处理的长度。[缓存与位置编号](/zh-cn/course/13-inference-deployment/kv-cache)

在这样逐项数张量以后，再回头读发布文里的内存比较，便能分清算式覆盖了哪一部分，以及报告使用的批大小、精度和上下文长度。[八幅发布图怎样读](/zh-cn/papers/granite-4)

后续的 4.1 与 4.2 使用稠密底座。沿版本往后读，可以把这里的结构变化与[对话模板和后训练的变化](/zh-cn/models/granite-41-42)分开核查。

<details class="check-question"><summary>H-Micro 有 40 层，为什么键值字节数只乘 4？</summary>

配置中只有四层使用注意力，另外三十六层分配的是卷积和循环状态。

</details>

<details class="check-question"><summary>Mamba2 状态的形状固定，能推出模型忘了更新它吗？</summary>

形状只规定能存多少元素。每次处理新词元都会根据输入和原状态更新数值。

</details>

<details class="check-question"><summary>H-Tiny 每次只激活部分专家，能用激活专家数计算 KV 缓存吗？</summary>

需要数注意力层、键值头、每头宽度、长度与元素字节。路由专家数描述前馈计算。

</details>
