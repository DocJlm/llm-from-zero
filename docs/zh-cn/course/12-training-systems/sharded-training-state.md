---
id: course-sharded-training-state
title: 把训练状态分开存，怎样完成同一次更新
description: 从重复的Adam统计出发，推导ZeRO三阶段的状态与通信账，再看FSDP2的逐组聚集、共享参数、CPU卸载和分片检查点。
kind: course
part: 第十二编 · 训练系统与资源核算
order: 1211
prerequisites:
  - id: course-training-memory-lifecycle
    title: 为什么能加载，却不能完成一次更新
    link: /zh-cn/course/12-training-systems/training-memory-lifecycle
  - id: course-distributed-collectives
    title: 多个进程怎样交换结果
    link: /zh-cn/course/12-training-systems/distributed-collectives
  - id: course-data-parallel-training
    title: 两份数据，怎样合成同一次更新
    link: /zh-cn/course/12-training-systems/data-parallel-training
related:
  - course-training-precision
  - course-compute-and-bandwidth
  - course-training-profiling
  - course-checkpoints-resume
  - resource-memory-ledger
goals:
  - 说明参数、梯度和优化器状态分别由谁保存、何时需要完整值
  - 在明确精度与副本假设后推导ZeRO三个阶段的每rank状态载荷
  - 解释FSDP2分组、root保留、子组重分片和padding怎样改变临时载荷
  - 区分共享参数的名字、对象身份与梯度贡献
  - 分开核算rank间通信、CPU搬运与实际时间
  - 为一次分片更新和状态往返设计独立参照与逐坐标检查
sources:
  - title: ZeRO — Memory Optimizations Toward Training Trillion Parameter Models
    url: https://arxiv.org/abs/1910.02054v3
    version: 2020-05-13；三阶段状态分析、通信模型与当时实现范围
  - title: Getting Started with Fully Sharded Data Parallel — FSDP2
    url: https://github.com/pytorch/tutorials/blob/b5637fab3b5a7a0d5687ca8c865b9045428e03f0/intermediate_source/FSDP_tutorial.rst
    version: 2025-07-24固定提交；分组、DTensor、精度和状态字典教程
  - title: PyTorch fully_shard implementation
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fully_shard.py
    version: v2.8.0；主函数、分组、重分片与梯度同步的采用范围
  - title: PyTorch FSDP2 parameter lifecycle and collectives
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param_group.py
    version: v2.8.0；结合同提交参数与集合实现的采用范围
  - title: PyTorch checkpoint state dict interfaces
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py
    version: v2.8.0；分片与全量表示、加载入口和优化器状态初始化
  - title: PyTorch Distributed Checkpoint
    url: https://docs.pytorch.org/docs/2.8/distributed.checkpoint.html
    version: 2.8版本文档，2026-09-20资料快照；同步save/load的接口条件
---

<script setup>
import ShardLifetime from '../../../.vitepress/theme/components/ShardLifetime.vue'
</script>

# 把训练状态分开存，怎样完成同一次更新

学习助手已经用上了两个训练进程。上一章为了让它们完成相同的更新，要求两边的参数、合成后的梯度和 Adam 历史状态保持一致。

这时可以问一个很实际的问题：既然两份 Adam 历史状态相同，为什么还要各存一整份？

假设参数只有四个数。我们可以约定：rank 0 负责前两个数的更新，rank 1 负责后两个。每个人只保存自己负责部分的历史状态。算出梯度以后，把相应部分交给负责人；负责人更新完，再把新参数交给需要它的进程。

难点在于，“分开保存”不能改变“这一次究竟更新了什么”。哪个坐标归谁、什么时候要完整参数、谁需要参加通信、保存后怎么找回原来的状态，都得说清楚。

下载[第十二编训练系统实验包](/labs/training-systems/training-systems.zip)，从解压后包含 `labs` 的目录运行。Lab73 的逻辑分片实验保存了参数所有者、状态和一次更新后的检查点。

## 1. 先省掉重复的历史记录

在普通 DDP 中，一个 rank 的状态大致可以写成：

```text
完整参数 θ
完整梯度 g
完整 Adam 一阶统计 m、二阶统计 v
本进程这批数据产生的激活和保存张量
```

不同 rank 的激活来自不同数据，通常不同。前面三类则有很大一部分重复：相同的参数经过相同的梯度更新，得到相同的参数与 Adam 状态。

对参数的一个坐标 $j$，Adam 的一阶、二阶更新分别是：

$$
\begin{aligned}
m'_j&=\beta_1m_j+(1-\beta_1)g_j,\\
v'_j&=\beta_2v_j+(1-\beta_2)g_j^2.
\end{aligned}
$$

这里 $g_j$ 是已经按训练目标正确合成的梯度。计算这一坐标的新状态，不需要另一坐标的 $m$、$v$。因此可以给每个坐标指定一个 **owner**，也就是负责保存和更新它的 rank。

```text
                         合成后的梯度
                        /            \
rank 0：θ 的前半，m/v 的前半      rank 1：θ 的后半，m/v 的后半
            ↓                                  ↓
      更新前半部分                        更新后半部分
            \                                  /
                    需要时聚齐完整参数
```

这个图只画了更新责任。前向时各 rank 仍然处理各自的数据，也可能临时持有完整参数。不要据此想象成“一个线性层由 rank 0 算前半列、rank 1 算后半列”：那是另一种计算拆分方式。

这种消除数据并行中重复状态的方法，是 **ZeRO** 的核心思路。名字里的 Zero Redundancy Optimizer 指向减少冗余；实际训练仍有临时副本、激活和通信缓冲区，不是所有重复存储都变成零。

### 算法、实现与接口先分开

这一章会遇到四个名字：

| 名字 | 本章用它指什么 |
| --- | --- |
| ZeRO | 按阶段分片优化器状态、梯度、参数的方法；原论文另有处理剩余内存的 ZeRO-R |
| DeepSpeed | 包含 ZeRO 等实现的训练软件；具体配置要结合它自己的版本解释 |
| FSDP1 | PyTorch 的旧一代 FSDP 接口与实现 |
| FSDP2 | 本章采用的 PyTorch 2.8 `fully_shard` 接口和逐参数 DTensor 表示 |

它们有关联，但不能把一篇 ZeRO 论文中的公式当成所有软件版本的完整内存说明，也不能拿 FSDP1 的接口限制直接解释 FSDP2。

读原论文时还要留意历史时点。ZeRO v3 分析了三个阶段；论文当时名为 ZeRO-100B 的大规模实测实现，采用的是优化器状态与梯度分片，再配合 ZeRO-R。参数分片的完整实现仍属于当时的后续工作。标题中的万亿参数目标和容量推导，不表示论文已经实际训练出一个万亿参数模型。[ZeRO v3，§5 与 §10](https://arxiv.org/pdf/1910.02054v3)

## 2. 三个阶段，分别少存了什么

先做一张能逐项复算的账。令 $\Psi$ 表示**不重复计算共享参数后的标量个数**，$P$ 表示数据并行组的 rank 数。

采用 ZeRO 原论文讨论的一套混合精度 Adam 假设：

| 状态 | 每个参数坐标的字节数 | 为什么存在 |
| --- | ---: | --- |
| FP16 参数 | 2 | 用于低精度计算的参数副本 |
| FP16 梯度 | 2 | 本账中的梯度存储精度 |
| FP32 主参数 | 4 | 以较高精度执行更新的主值 |
| FP32 一阶统计 $m$ | 4 | Adam 保存的梯度历史 |
| FP32 二阶统计 $v$ | 4 | Adam 保存的平方梯度历史 |

于是一个 rank 若全部保存，需要：

$$
(2+2+4+4+4)\Psi=16\Psi\ \mathrm{B}.
$$

下面把 FP32 主参数、$m$、$v$ 合称为待分片的优化器一侧状态，一共 $12\Psi$ 字节。这个分类是为了与原论文的 $K=12$ 对齐，不是说所有优化器都会额外保存一份 FP32 主参数。

### Stage 1：只让负责人保存优化器状态

每个 rank 仍保留完整 FP16 参数和梯度。主参数与两份 Adam 统计按坐标分给 $P$ 个 owner：

$$
M_1=4\Psi+\frac{12\Psi}{P}.
$$

$4\Psi$ 来自没有分片的参数与梯度；$12\Psi/P$ 来自均分后的主参数与统计。

更新以后，各 owner 只产生一部分新参数。下次大家要用完整参数计算，就要交换这些更新片段。省下的存储是用明确的协调过程换来的。

### Stage 2：梯度也只保留自己需要的部分

如果 rank 0 只负责前半参数，它在更新时不必持有后半的最终合成梯度。用上一章的 **reduce-scatter**：先对各 rank 的梯度做归约，再把归约后的不同片段交给不同 owner。

于是：

$$
\begin{aligned}
M_2
&=2\Psi+\frac{2\Psi}{P}+\frac{12\Psi}{P}\\
&=2\Psi+\frac{14\Psi}{P}.
\end{aligned}
$$

这里仍有一份完整参数，供本地前向、反向使用。已经归约并交付的梯度片段可以由 owner 保留；这不表示计算梯度的过程中从来不会出现较大的临时梯度缓冲区。

### Stage 3：平时连参数也只保存一片

多数层在一次前向中只轮到一次。计算第十层时，未必需要第一百层的完整参数继续占着设备内存。

因此可以平时只保存参数片，某一组要计算时才 all-gather，聚齐完整参数；用完后释放临时完整表示。这时理想的模型状态账为：

$$
M_3=\frac{16\Psi}{P}.
$$

三个阶段是累计分片：stage 2 包含 stage 1，stage 3 包含前两者。它们并不是三个互不相干的压缩算法。[原论文 §3–5](https://arxiv.org/pdf/1910.02054v3)

| 保存方式 | 每 rank 的理想模型状态载荷 |
| --- | --- |
| 普通数据并行 | $16\Psi$ |
| ZeRO stage 1 | $4\Psi+12\Psi/P$ |
| ZeRO stage 2 | $2\Psi+14\Psi/P$ |
| ZeRO stage 3 | $16\Psi/P$ |

这一表的单位都是字节。假设均分、忽略补齐，且没有把激活、通信暂存、预取或分配器缓存加进来。

### 用一个有限 rank 数检查直觉

设有 $10^9$ 个唯一参数、$P=4$，仍采用刚才五类状态的精度。模型状态载荷分别为：

$$
\begin{aligned}
M_{\mathrm{DP}}&=16\times10^9\ \mathrm{B},\\
M_1&=7\times10^9\ \mathrm{B},\\
M_2&=5.5\times10^9\ \mathrm{B},\\
M_3&=4\times10^9\ \mathrm{B}.
\end{aligned}
$$

这是十进制 16、7、5.5、4 GB。换成 GiB 要再除以 $2^{30}$。不能因为最后一个数是 4 GB，就据此说“四张 4 GB 显卡足够训练这个模型”。前向临时聚齐的参数和激活还没有算。

原论文中 stage 1、stage 2 的 4 倍、8 倍节省，来自 $P$ 越来越大时的理想极限：前者仍留下 $4\Psi$，后者仍留下 $2\Psi$。只有四个 rank 时，应当用上面的有限 $P$ 公式。

### 论文里的 15.6 GB，能拿来选卡吗？ {#zero-capacity}

有人把两个数字抄在了一行，“64 张卡，万亿参数，每张只用 15.6 GB”。先别急着查显卡型号。既然每参数一共要存 16 字节，整组就得存 $16\times 10^{12}$ 字节，也就是 16000 GB。64 张卡每张即使有 16 GB 可以用，合计也只有 1024 GB。是哪一行抄串了？

翻开 [ZeRO 论文表 1 和第 5.4 节](https://arxiv.org/pdf/1910.02054v3#page=11)。找到最右边的 **1T**，沿着参数也分片的那一列往下读。假设一个进程用一张卡，所有状态都留在这组设备内，没有卸载或额外的并行组。

| 分片组内的进程数 | 每卡平均承担每个原始参数的字节数 | 每卡模型状态 |
|---:|---:|---:|
| 64 | $16/64=0.25$ | 250 GB |
| 1024 | $16/1024=0.015625$ | 15.625 GB |

0.25 字节是按全模型参数量摊出来的平均值。负责某一片的进程照样要为自己那一片的每个参数存足 16 字节。第二行印成 15.6 GB，换成二进制单位约 14.552 GiB。论文表注用的是 32 GB V100 的容量条件。[第 10.1、10.2 节的实验](https://arxiv.org/pdf/1910.02054v3#page=17)另有配置，报告在 400 张 V100 上跑到 170B。把表格里的模型状态当成一次训练实测，就会把这两组证据混在一起。

下一步把一次计算需要的权重取齐。假设所有分片和上述状态仍在，另开一块空间放完整的一组 $2^{29}$ 个参数，每个两字节，恰好要 1 GiB。若还没用完这组，下一组已经取齐，就要另外放下 2 GiB。这里为了手算，约定两组等大、没有共享参数，也没有复用旧空间。

打开[显存计算器](/zh-cn/resources/memory-ledger#先动手改几个条件)，载入“1T · 分到 1024 卡”，先用 16 GiB，再试 16 GB。只取一组时为什么一边还有余量，另一边已经超了？[核对逐项结果](/zh-cn/resources/memory-ledger#zero-buffers)

### 换了精度策略，就重新列账

如果原参数本来就是 FP32，前向时临时转为 BF16，原 FP32 分片可能已经是优化器更新的主值。这时不能再机械额外加一份“FP32 master”。归约梯度若采用 FP32，也不能继续写成每坐标 2 字节。

做资源估算时，先写“哪个对象、存在哪里、用什么 dtype、保留多久”，再乘元素数。[状态生命周期](/zh-cn/course/12-training-systems/training-memory-lifecycle)与[训练精度](/zh-cn/course/12-training-systems/training-precision)中的分类仍然适用。

## 3. FSDP2 怎样在需要时拿到完整参数

现在让状态账沿时间动起来。本节固定讨论 PyTorch 2.8 FSDP2 的一个数据并行分片组。代码中的 **mesh** 描述参与进程与设备的组织方式，这里采用一维排列，不把多维并行布局一起塞进来。

### `fully_shard` 一次调用，定义一组共同通信的参数

假设学习助手由词嵌入、若干 Transformer block 和输出头组成。常见的分组方式，是先处理各个 block，再处理整个模型：

```python
# 结构示意，不是可以独立启动训练的脚本。
# 前提：进程组、设备、mesh 与各 rank 的一致初值已经准备好。
import torch
from torch.distributed.fsdp import fully_shard

for block in model.blocks:
    fully_shard(block, mesh=mesh)

# 已归入各 block 的参数不会再次收入 root 组。
fully_shard(model, mesh=mesh)

# 分片完成后再建立 optimizer，引用实际管理的参数。
optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate)
```

这里的 `model.blocks` 指模型中实现了前向的各个 block，不是让 `fully_shard` 直接作用于一个没有 `forward` 的容器。

每次调用都会收集尚未由先前子组管理的参数。最后的 root 调用管理剩余参数，例如嵌入、最后的归一化和输出头。root 是整个模型的外层管理组；它不是 rank 0，也不是只存在于某个进程的组。

这里分的是**参数组**，各组仍可使用同一个 mesh、同一批 ranks。一次 `fully_shard` 调用不表示新建了一批不同成员的 ProcessGroup。后文的 root 组、child 组，都按这个参数管理范围理解。

一组参数可以打包到一次 all-gather，其梯度也可以打包到一次 reduce-scatter。这使分组大小成为真正的设计选择：

| 分组方式 | 直接后果 | 需要付出的代价 |
| --- | --- | --- |
| 只对整个模型调用一次 | 开始计算前可能聚齐一个很大的参数组 | 平时分片很省，计算中的完整载荷仍可能很大 |
| 每个 block 一组 | 完整参数可以随层的计算逐组出现、释放 | 增加组与组之间的调度 |
| 切成很多极小组 | 单次临时参数少 | 小消息、启动与协调开销可能占上风 |

“层数更多，所以一定切得更细”不是可靠规则。最终要把可用内存、组大小、通信延迟和计算重叠一起看。[固定 `fully_shard` 主合同](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fully_shard.py#L80-L250)

### 一个子组经过怎样的生命周期

对前向后会重分片的子组，可以先读下面这条逻辑顺序：

```text
本地参数片
    ↓ all-gather
各 rank 得到本组完整参数
    ↓ 用各自数据完成本组前向
释放本组完整参数，仍保留本地片
    ↓ 反向需要本组参数时，再 all-gather
用完整参数计算本地梯度
    ↓ 释放完整参数；reduce-scatter 本组梯度
各 owner 得到自己负责的合成梯度片
    ↓ optimizer.step()
更新本地参数片与本地 Adam 状态
```

这里释放的是临时完整参数。反向需要的激活或保存张量有自己的生命周期，不会因为参数重分片就全部消失。是否对激活做重计算，是[激活重计算](/zh-cn/course/12-training-systems/activation-recompute)解决的问题。

源码还会细分参数释放和梯度归约：可以先把模块参数切回分片表示，再利用已保留的梯度引用启动归约。不能把“参数已经分片”误读成“梯度归约也已经完成”。

### 默认 root 为什么多留一会儿

PyTorch 2.8 的 `reshard_after_forward` 默认值是 `None`。完成 root 判定后，默认行为是：

- 非 root 组：前向后重分片，反向前再次聚集。
- root 组：前向后保留完整参数，省去对应的反向聚集。

因为整个模型前向结束后往往马上开始反向，root 的完整参数若刚释放就立刻重新聚集，未必划算。默认策略选择用更长的驻留时间换掉这次聚集。

显式设为 `True` 或 `False` 可以改变这个选择。因此“FSDP2 每组都在前向后释放参数”不是默认行为的准确描述。实现是在首次 lazy 初始化时识别 root 并调整该策略。[root 判定与默认调整](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_state.py#L153-L201)

该接口还接受特定整数，用较小子组保留另一种中间布局。这需要额外的 mesh 条件。本章先把完整保留与重新分片两种情况讲清，后面的固定实验也只使用这两种。

### 暂存不只有“当前这一层”

如果希望通信与计算重叠，就可能在计算当前组时提前聚集下一组。此时两个组的完整参数可能同时活着。

实际实现还有输入打包、聚集输出、逐参数 copy-out、流之间的事件依赖；某个通信结果可能因为下一次 copy-out 尚未完成而继续保留。于是：

$$
\text{静态分片载荷}+\text{一个组的完整参数}
$$

只能作为一个很简化的起点，不能直接当成真实 FSDP2 的峰值公式。预取更远可能提高重叠，也可能提高峰值。[聚集与 copy-out](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_collectives.py#L164-L372)、[组的生命周期](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param_group.py#L243-L510)

## 4. 切片时，最容易弄错的三个小地方

### 十三个数不能每人存六点五个

理想公式里的 $\Psi/P$ 是均分近似。实际张量还得按整数坐标切。

例如形状 `[3, 2]` 的参数 $E$ 有三行，按第 0 维分给两个 rank。可为每片预留两行，最后不足的行补零：

```text
全局 E，形状 [3, 2]
┌───────────────┐
│ E[0,0] E[0,1] │ → rank 0，两个有效行
│ E[1,0] E[1,1] │
├───────────────┤
│ E[2,0] E[2,1] │ → rank 1，一个有效行
└───────────────┘

rank 0 通信片：[E[0,0], E[0,1], E[1,0], E[1,1]]
rank 1 通信片：[E[2,0], E[2,1],      0,      0]
```

这时应分开记录：全局 6 个参数、rank 1 的 2 个有效本地值，以及它为通信准备的 4 个槽位。补齐的 2 个槽位不是新参数，不应获得 Adam 统计或被更新。

FSDP2 的分片参数使用 **DTensor** 表示。它不仅带本地那一片，还记录全局形状、设备 mesh 和 placements；后者描述张量沿哪一维分片或是否复制。有效本地视图与底层补齐存储也可能大小不同。

本章采用的 2.8 实现支持 dim 0 的这种尾片处理；切到非零维时，接口要求被切维度能整除相应分片组大小。不能把上图推广为“任意轴都能随意不等长切”。[参数初始化与补齐](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param.py#L258-L393)

### 两个名字，不一定是两份参数

语言模型常把输入词嵌入和输出头的权重绑在一起：

```python
# 只说明对象关系；省略模型的其他部分。
model.output_head.weight = model.token_embedding.weight
```

这表示两条属性路径指向**同一个 Parameter 对象**。若 $E$ 有 6 个值，唯一参数还是 6 个，不是 12 个。

但是前向使用了两次，梯度贡献要相加。对某个 rank：

$$
g_E^{(r)}
=g_{E,\mathrm{input}}^{(r)}
+g_{E,\mathrm{output}}^{(r)}.
$$

随后才对各 rank 的贡献做任务所需的归约。参数只更新一次，贡献不能漏掉一次，也不能把同一个已经相加的梯度再归约两份。

两份张量的数值刚好相同，不代表它们共享参数；保存后再分别创建两份相等数组，也不会自然恢复“以后始终共用同一参数”的关系。

FSDP2 会记录同一 Parameter 在受管理模块中的共享位置，切换表示时把同一个 Parameter 放回这些位置。本章的小设计把两个别名都放在一个 root 组中；任意跨组共享的模型还需要检查它自己的管理边界。[共享位置收集](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param_group.py#L712-L740)、[共享位置替换](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param.py#L591-L598)

### 分片不能替你决定初值

DDP 一章介绍过默认构造同步。FSDP2 的 `fully_shard` 不提供同样的初始化广播保证。

如果每个 rank 用不同随机初值建立完整模型，然后各自留下自己的片，拼起来可能仍然是一个合法形状，却未必是你打算与单进程参照比较的那一份模型。

应用需要先保证大家同意同一个逻辑初值，例如按确定性规则初始化，或使用匹配的分布式加载流程。恢复时还要确认同一坐标没有接上另一坐标的 Adam 历史。

优化器在分片后创建，才能引用实际分片管理的参数。若加载方式又替换了 Parameter 对象，还要检查优化器是否仍指向旧对象；不能只凭打印出来的数值相同判断连接正确。[FSDP2 教程的初始化、优化器与迁移说明](https://github.com/pytorch/tutorials/blob/b5637fab3b5a7a0d5687ca8c865b9045428e03f0/intermediate_source/FSDP_tutorial.rst#L42-L95)

## 5. 多了一次聚集，究竟多了多少通信

先约定口径：以下算**一个 rank 发送的字节**，不含它接收的字节，也不含全组其他 rank 的发送量。沿用[通信原语](/zh-cn/course/12-training-systems/distributed-collectives)中的理想环形模型，暂时忽略小张量尾片和消息元数据。

若完整载荷有 $\Psi$ 个同精度元素，all-gather 或 reduce-scatter 各对应每 rank 发送：

$$
\frac{P-1}{P}\Psi\quad\text{个元素}.
$$

stage 1/2 的一种基本调度是：归约并分发梯度、owner 更新、聚齐更新后的参数。stage 3 若所有组都在前向后释放完整参数，则每组是：前向参数聚集、反向参数聚集、梯度归约分发。

用 $b_p$ 表示传输参数的每元素字节数，$b_g$ 表示传输梯度的每元素字节数：

$$
\begin{aligned}
C_{1/2}
&=\frac{P-1}{P}\Psi(b_g+b_p),\\
C_3
&=\frac{P-1}{P}\Psi(b_g+2b_p).
\end{aligned}
$$

当 $b_p=b_g$，并且上述调用次数确实成立，第二式是第一式的 1.5 倍。这就是原论文相关近似的来源。[ZeRO v3，§7–8](https://arxiv.org/pdf/1910.02054v3)

若参数传输为 2 字节、梯度传输为 4 字节，比值则为：

$$
\frac{4+2\times2}{4+2}=\frac43.
$$

因此连“多 50% 字节”也不是所有混合精度策略都成立的结论。

### root 保留会改变次数

若 root 组有 $\Psi_R$ 个参数、子组总计 $\Psi_C$ 个参数，root 前向后保留、子组重分片，则同一简化口径下：

$$
\begin{aligned}
C=\frac{P-1}{P}\bigl[&\Psi_R(b_p+b_g)\\
&+\Psi_C(2b_p+b_g)\bigr].
\end{aligned}
$$

root 只算一次参数聚集，子组算两次。若还有梯度累积、局部保留、不同组采用不同精度，继续逐组逐阶段列调用，不能先套一个统一倍数。

### 字节增加，不等于时间按比例增加

通信时间还取决于消息启动延迟、链路、拓扑、拥塞以及有多少能藏在计算后面。较大的可用 batch 也可能改变固定训练 token 总量所需的更新次数。

因此“每步发送字节多了 50%”“每步慢了 50%”“完成相同训练 token 总量慢了 50%”是三个不同结论。只有第一个能直接从刚才那组简化公式得到。

原论文的性能图对应其硬件、模型并行度和 batch 等条件，有些比较还伴随 batch 变化。它们可以解释当时为什么选择某种设计，不能当成本章实验测出的普遍时间比例。

### 分片不改变正确的梯度分母

FSDP2 默认梯度归约的数学语义仍包含数据并行组上的平均。具体实现可能用 AVG，也可能用 SUM 配合前后缩放；FP16 路径还会拆分除数以控制中间数值范围。[固定归约除数实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_collectives.py#L605-L661)

这没有解决“不等有效 token 数”的目标定义。若两个 rank 的有效目标数不同，怎样使用全局分母，仍按[上一章的损失缩放](/zh-cn/course/12-training-systems/data-parallel-training)处理。

同样，停止梯度同步不等于这一轮没有通信。`set_requires_gradient_sync(False)` 控制梯度同步；参数仍可能需要聚集，尚未归约的完整梯度也可能为了累积继续占内存。梯度同步、参数是否重分片，是两个需要分别检查的选择。

## 6. 放到 CPU 上，设备内存就够了吗

如果分片以后设备仍放不下，可以考虑把某些状态搬到 CPU。这里的 **offload** 指训练期间改变状态驻留位置，不是把训练结束后的文件复制到电脑上。

PyTorch 2.8 的 `CPUOffloadPolicy` 让分片参数、分片梯度与优化器状态驻留在 CPU，并在 CPU 上执行优化器更新。计算时仍要准备设备上的完整参数。[策略定义](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_api.py#L58-L75)

可以沿一组参数看三段搬运：

```text
CPU 的本地参数片
    ↓ H2D：从主机搬到本 rank 的计算设备
设备上的本地参数片
    ↓ all-gather：在 ranks 之间交换参数片
设备上的完整参数 → 本地计算 → 梯度归约与分片
    ↓ D2H：把本地合成梯度片搬回 CPU
CPU 上的 owner 用参数、梯度、m/v 执行更新
```

H2D、D2H 分别是 host to device、device to host。它们与 rank 间 all-gather 经过的链路、同步条件可能不同，资源账也应分开。

这条路径可以降低设备上长期驻留的状态，但还有四项要检查：

1. CPU 内存能否容纳分片状态和保存时的额外表示。
2. 主机与设备之间搬运这些字节需要多久。
3. CPU 优化器更新是否跟得上训练节奏。
4. 完整参数、激活、预取和通信缓冲区在设备上同时存在时是否仍能放下。

固定实现默认使用 pinned memory 保存相关参数和梯度，以支持部分异步搬运。它占用 CPU 资源，也不意味着发起复制后 CPU 就能马上使用目标数据。

例如，新建 CPU 梯度且满足 pinning 条件时，可以走异步 D2H；已有 CPU 梯度需要累加时，该分支先做阻塞复制，再执行 CPU 加法。反向收尾还会等待记录的 offload event，保证 CPU optimizer 读到完成的数据。[归约与搬运](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_collectives.py#L375-L568)、[反向收尾](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/fsdp/_fully_shard/_fsdp_param_group.py#L484-L510)

所以 offload 的直接目标是改变容量约束。它可能让原先无法运行的任务能够运行，也可能因为搬运和 CPU 更新降低吞吐；如果它允许使用更合适的 batch，整体效果又会变化。需要在固定任务和设置下量，不能只看一个开关名判断速度。

原 ZeRO 论文讨论的 ZeRO-R 卸载实验主要涉及激活 checkpoint。它与这里的训练状态 CPUOffloadPolicy 不是同一个实验，引用时应保留各自的对象和条件。

## 7. 保存时，谁参加，谁写文件

模型终于能训练了。现在运行到某次更新结束，你想保存一个 checkpoint。

在普通单进程代码里，`state_dict` 很容易让人产生“已经拿到整份权重”的印象。分片以后，要把三个动作分开：

```text
对象状态 → 选定一种表示 → 必要时跨 rank 聚齐 → 写入存储
```

拿到一个字典还不表示文件已经写好；字典中的值也可能仍是 DTensor 分片。普通 `Module.state_dict()` 还保留对状态的浅层引用，不能把“先拿字典、继续训练、过一会儿再保存”自动理解为已经冻结了当时的全部数值。[Module 状态字典合同](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Module.html#torch.nn.Module.state_dict)

### 保存分片，与导出全量，是两条流程

| 目的 | 中间表示 | 哪些 rank 需要工作 |
| --- | --- | --- |
| 用分片检查点继续分布式训练 | 保留布局信息的本地分片 | 相关 ranks 按协议共同保存、加载 |
| 导出一份普通全量权重 | 聚齐成普通完整张量 | 相关 ranks 参加聚齐；指定 writer 写全量文件 |

在 PyTorch 2.8 的状态字典接口中，`full_state_dict=True` 请求全量表示。再配合 `cpu_offload=True`，可以让 rank 0 最终持有全量 CPU 字典，其他 ranks 最终得到空字典。

“最终空字典”不表示其他 rank 可以跳过这次调用：它们手里的分片是完整权重的一部分，聚齐时仍然需要参加。[状态表示选项](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L92-L137)

下面只演示**完整模型权重导出**的参加者和 writer，不包含优化器、数据位置等完整续训状态：

```python
# 分布式环境与 FSDP2 model 已准备好；所有相关 rank 执行本段。
import torch
import torch.distributed as dist
from torch.distributed.checkpoint.state_dict import (
    StateDictOptions,
    get_model_state_dict,
)

options = StateDictOptions(full_state_dict=True, cpu_offload=True)
full_model_state = get_model_state_dict(model, options=options)

# 普通全量文件只有一个 writer。
if dist.get_rank() == 0:
    torch.save(full_model_state, export_path)
```

把 `get_model_state_dict` 也缩进 rank 0 分支，会漏掉聚齐的参加者。反过来，把 `torch.save` 放到分支外，又可能让多个 rank 同时写同一路径；空字典不是“不会写文件”的特殊信号。

这段结构也不等于写入故障处理、原子替换或“所有 rank 已经知道文件保存成功”的完整协议。真实作业还需规定保存结果如何确认，才能让后续动作依赖它。

还有一个容量细节：最终字典在 CPU，不代表导出过程中没有设备暂存。固定实现会按 mesh 设备与布局进行聚集，之后再筛选持有者、搬到 CPU。训练刚好能放下，也可能在全量导出时遇到另一种峰值。[全量聚集与 CPU 转换](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/_state_dict_utils.py#L206-L331)

### DCP 解决分片存取，应用还要提供恢复对象

PyTorch Distributed Checkpoint，简称 **DCP**，可以按各 rank 的本地分片保存，加载时按目标布局读取需要的数据。同步加载接口要求先准备目标 tensor 的存储，相关 rank 的键集合和调用也要匹配。[DCP 2.8 同步保存与加载](https://docs.pytorch.org/docs/2.8/distributed.checkpoint.html)

可以把恢复过程理解为：

```text
建立目标模型与共享参数关系
    ↓
建立目标分片布局、目标状态与存储
    ↓
加载这些目标需要的分片
    ↓
通过对应加载接口安装模型/优化器状态并完成后处理
    ↓
核对坐标、布局、参数身份与训练游标
```

支持按目标布局加载，不表示随便换一个模型定义就能接着训练；跨版本兼容也不能凭此推定。这里的 `StateDictOptions.cpu_offload` 是状态导出/加载选项，与训练期间的 `CPUOffloadPolicy` 分别控制不同事情。

若只从 rank 0 的全量模型权重恢复，可研究独立的 `set_model_state_dict` 与 `broadcast_from_rank0=True` 合同。不要未经检查就替换成“rank 0 有字典、其他 rank 空字典，然后都调用组合 `set_state_dict`”：在这一固定版本里，组合入口会根据模型字典是否为空推导是否只处理优化器，可能改变某些 rank 是否进入模型加载。这是读接口实现时应区分的路径，不是一个已在此处验证的恢复配方。[模型加载](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L536-L602)、[组合入口](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L1361-L1378)

### 权重恢复，不等于训练轨迹恢复

继续 Adam 训练至少要找回相应的 $m$、$v$、计步与超参数。对一个真正的训练程序，还要考虑学习率调度、数据读取位置、随机数状态；如果在累积窗口中间保存，还包括已累积的梯度与窗口位置。

共享参数则要同时检查两个条件：数值恢复正确，两个使用位置仍指向同一个参数对象。仅比较两份数值相等，无法证明以后只更新一次。

即使一次状态文件往返完全一致，也只说明这次表示和读取保存了这些状态。要声称继续训练的轨迹一致，还需要同样的后续输入、状态使用方式与数值条件，并对后续更新做对应验证。[保存与续训](/zh-cn/course/04-neural-networks/checkpoints-and-resume)

<details>
<summary>深入一点：为什么“读出 optimizer 状态”也要看调用条件</summary>

不少优化器第一次 `step()` 时才创建历史状态。固定版本的状态字典辅助逻辑遇到“优化器还没有状态、参数也没有梯度”时，会临时放入零梯度、将学习率置零、调用一次 `step()`，随后恢复学习率并清理梯度。

这样可以建立待保存或加载的状态结构，但它说明 `get_optimizer_state_dict`、`get_state_dict` 不能在所有条件下都当成完全没有副作用的观测接口。零学习率也不表示所有内部计数都没有变化。

本章后面的最小设计直接给定已有的 $m$、$v$ 与逻辑计步器，不调用这些框架接口，避免为了观察状态而偷偷增加一次更新。[初始化 helper](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/checkpoint/state_dict.py#L605-L644)

</details>

## 8. 用十三个坐标核对一次分片更新

用普通 Python 标准库就能做这个实验：两个 owner 保存参数片和 Adam 状态，输入是**预先给定的梯度贡献**，检查它们完成一次更新后，是否与独立的全量参照一致。

下面先把固定输入和检查方法写清楚，再读 Lab73 保存的实际结果。这里没有模型前向、自动求导或 GPU 通信；“前向聚集”“反向聚集”只是模拟中的调度阶段名称。

### 8.1 固定对象，不靠一个大数组掩盖布局问题

使用三个唯一参数：

| 参数 | 全局形状 | 唯一标量数 | 管理组 |
| --- | --- | ---: | --- |
| $E$ | `[3, 2]` | 6 | root，输入嵌入与输出头共享 |
| $W$ | `[2, 2]` | 4 | child，中间变换 |
| $b$ | `[3]` | 3 | root，输出偏置 |

唯一参数总数为 $6+4+3=13$。如果把两个 $E$ 名字分别计算，会误数成 19。用 canonical 坐标给 13 个值编号 $j=0,\ldots,12$；canonical 在这里就是一套不因别名而重复的规范名称和顺序：先按行排列 $E$ 的 6 个坐标，再按行排列 $W$ 的 4 个坐标，最后是 $b$ 的 3 个坐标。

按 dim 0 分两片后：

| 参数 | rank 0 有效值 / 预留槽 | rank 1 有效值 / 预留槽 |
| --- | ---: | ---: |
| $E$ | 4 / 4 | 2 / 4 |
| $W$ | 2 / 2 | 2 / 2 |
| $b$ | 2 / 2 | 1 / 2 |
| 合计 | 8 / 8 | 5 / 8 |

全局是 13 个有效坐标、16 个参数通信槽位。3 个补齐槽全在 rank 1。每个 owner 只为有效值保存 $m$、$v$，不为补齐槽创建历史统计。

root 的完整 packed 参数缓冲区含 12 槽，child 含 4 槽。packed 表示把组内片段排进一个载荷缓冲区；访问不同参数的坐标映射当作视图，不再额外制造一套完整副本。

### 8.2 初值、贡献与更新规则全部写死

完整初值按下表给定。分子数组按 $j=0,\ldots,12$ 排列：

| 状态 | 分子数组 | 共同分母 |
| --- | --- | ---: |
| $p$ | `[-6,-5,-4,-3,-2,-1,0,1,2,3,4,5,6]` | 8 |
| $m$ | `[-1,0,1,-1,0,1,-1,0,1,-1,0,1,-1]` | 16 |
| $v$ | `[1,2,3,4,1,2,3,4,1,2,3,4,1]` | 32 |

逻辑旧 step 设为 2。这是给定的起始状态，不声称这些统计来自此前已经运行的两次训练。

每 rank 提供两条 $E$ 使用路径的贡献，以及 $W$、$b$ 的贡献：

| rank | 贡献 | 分子数组 | 分母 |
| --- | --- | --- | ---: |
| 0 | $E$ 输入路径 | `[1,2,3,4,5,6]` | 16 |
| 0 | $E$ 输出路径 | `[-2,-3,-4,-5,-6,-7]` | 32 |
| 0 | $W$ | `[1,-2,3,-4]` | 16 |
| 0 | $b$ | `[1,-1,2]` | 32 |
| 1 | $E$ 输入路径 | `[-1,-2,-3,-4,-5,-6]` | 32 |
| 1 | $E$ 输出路径 | `[3,4,5,6,7,8]` | 16 |
| 1 | $W$ | `[-2,1,-4,3]` | 32 |
| 1 | $b$ | `[-1,2,-3]` | 16 |

总计 38 个输入贡献。每 rank 先把两条 $E$ 路径相加，再在两个 rank 之间取均值。这里没有 token loss，也不拿这份均值代替上一章的有效 token 分母。

采用无 weight decay、无 AMSGrad 的 Adam 式更新，固定：

$$
\begin{aligned}
\beta_1&=\frac12,&\beta_2&=\frac34,\\
\eta&=\frac1{16},&\epsilon&=\frac1{1024},\\
t&=3.
\end{aligned}
$$

每个有效坐标先得到 $m'_j$、$v'_j$，再作偏差修正：

$$
\begin{aligned}
\widehat m_j&=\frac{m'_j}{1-\beta_1^3},\\
\widehat v_j&=\frac{v'_j}{1-\beta_2^3},\\
p'_j&=p_j-\eta\frac{\widehat m_j}{\sqrt{\widehat v_j}+\epsilon}.
\end{aligned}
$$

参照与候选都遵守这些公式，但应有独立实现。参照直接读取规范坐标和原始贡献，顺序更新 13 个值；候选从分片归约取得本地梯度，rank 0 更新 8 个、rank 1 更新 5 个，再按坐标重组。

不要让它们共用更新 helper、打包 helper 或 owner 寻址 helper。否则某个坐标错位可能在两边重复发生，最后仍然“比较通过”。两边可以共享不可变输入和标准库 `sqrt`。

### 8.3 先写事件顺序，再实现

固定 root 前向后保留完整参数，child 前向后释放：

| 阶段 | 发生什么 | 此阶段以后保留什么 |
| --- | --- | --- |
| 起点 | 每 rank 已有本地参数槽、有效 $m/v$ | 分片状态 |
| root 前向 | 逻辑 AG，产生 12 槽完整缓冲区 | root 完整参数 |
| child 前向 | 逻辑 AG，产生 4 槽；使用后释放 | root 仍保留，child 完整参数释放 |
| child 反向 | 再 AG 4 槽；使用给定贡献后释放参数；平均 RS | child 的 2 槽梯度输出 |
| root 反向 | 使用给定贡献后释放参数；平均 RS | 再保留 root 的 6 槽梯度输出 |
| owner 更新 | 仅对有效坐标更新一次 | 新参数、$m/v$、step 3；释放梯度 |
| 状态往返 | 保存一次，建立新对象并读取一次 | 相同布局、状态和共享别名 |

这里的 AG、RS 是同进程列表与坐标操作，不是真实通信。固定为 3 次逻辑 AG、2 次逻辑平均 RS。每次集合操作都有两个逻辑 rank 参加，不能把参加者数与操作数混为一谈。

RS 的输入、输出是不同缓冲区；输出包含补齐并保留到更新。一个缓冲区有多个访问名字，只算一份载荷。不同阶段的新缓冲区也应有新身份，避免因地址复用误把两次分配并为一次。

### 8.4 画出一笔有明确排除项的载荷账

这个模拟把每个数值槽按 8 字节计算，与 Python float 的 binary64 数值解释对应，但**不把它当成 Python 对象实际占用的内存**。

每 rank 固定有 8 个参数槽；两份 moment 只保存有效坐标。基线的纸面载荷是：

$$
\begin{aligned}
B_0&=(8+2\times8)\times8=192\ \mathrm{B},\\
B_1&=(8+2\times5)\times8=144\ \mathrm{B}.
\end{aligned}
$$

root 与 child 完整参数同时存在时，另加 $(12+4)\times8$ 字节。稍后的 root RS 阶段，参数已释放，但 child 梯度还剩 2 槽，root RS 输入与输出分别有 12、6 槽，所以纸面预期为：

$$
\begin{aligned}
Q_0&=(8+16+2+12+6)\times8\\
&=352\ \mathrm{B},\\
Q_1&=(8+10+2+12+6)\times8\\
&=304\ \mathrm{B}.
\end{aligned}
$$

这两个数是按指定事件与存储假设手工推导的预期峰值。实现时应由活跃缓冲区 ID 的集合逐阶段重算，不能把常数直接填进“测得峰值”字段。

本账排除了输入 fixture、独立参照、日志、JSON、Python 对象头、解释器、真实框架 copy-in/copy-out、流暂存、分配器与激活。它帮助核对“哪一份载荷还活着”，不预测 FSDP2 的实际设备峰值，也不拿 FP64 小模拟验证前面 FP16 与主副本条件下的 $16\Psi$ 公式。

### 8.5 怎样判断模拟有没有做对

检查分为八组，各自回答一个不同问题：

1. **输入**：13 个唯一坐标、38 条贡献、形状、初值、超参数与来源身份是否符合约定，全部数值是否有限。
2. **布局**：每个有效坐标是否恰好有一个 owner，三个补齐槽是否一直不参与更新，两个 $E$ 名字是否为同一对象。
3. **AG/RS**：逐槽检查来源与去向，RS 输出是否为正确坐标的全组均值；只看总和相同不够。
4. **更新**：比较 13 个合成梯度，以及 13 组新参数、一阶统计、二阶统计，共 52 对数值。
5. **载荷寿命**：从事件记录重算活跃缓冲区，检查 root 保留、child 释放及 RS 输入输出同时存在的阶段。
6. **预算**：分别记录每项操作的 attempted、completed，确认没有多做一次更新或重算验证。
7. **状态往返**：保存后新建对象，核对 39 个有效 $p/m/v$ 数值、step、超参数、名称、布局、补齐零和共享身份。
8. **保存身份**：拒绝覆盖已有输出目录，用文件字节 SHA 绑定源文件、checkpoint、报告与失败进度。

数值比较先检查有限性，再用：

$$
\begin{aligned}
e&=|x_{\mathrm{candidate}}-x_{\mathrm{reference}}|,\\
e&\le 10^{-12}+10^{-12}|x_{\mathrm{reference}}|.
\end{aligned}
$$

名称、形状、owner、覆盖、别名、整数 step 与补齐零做精确检查，不用浮点容差替它们遮错。

正常完成的一次设计预算是：参照更新 13 坐标，候选更新 13 坐标，合计 26 次 `sqrt`；3 次逻辑 AG、2 次逻辑 RS；一次状态写入与一次读取。状态往返后不再追加第二次更新。

只读验证器读取已经保存的 JSON 和字节身份，不重新调用更新、AG、RS 或 `sqrt`。它能检查保存记录绑定和结构，不能因为叫作 verify，就声称独立证明了全部数学实现。

若执行中失败，保留已完成组、当前阶段和实际调用计数；不要把已经算过的结果一律写成空数组，也不要自动改输入再跑。实验在失败后仍应告诉读者：问题发生前究竟做到了哪里。

### 8.6 运行后，先看坐标，再看“通过”

完整代码在 [Lab73](https://github.com/DocJlm/llm-from-zero/tree/main/labs/73-sharded-training-state)。用 Python 3.10 或更高版本，在仓库根目录运行，不需要安装 PyTorch：

```bash
python labs/73-sharded-training-state/run_lab.py run --output labs/73-sharded-training-state/results/my-run
python labs/73-sharded-training-state/run_lab.py verify --result labs/73-sharded-training-state/results/my-run
```

第一条命令运行一次固定模拟；输出目录必须是新的。第二条只核对保存文件与源代码身份、结果结构，不再执行更新。仓库的 `results/reference-v1` 保留了参考运行的原始文件，可以直接阅读，不必先重新运行。

该次运行完成了八组检查。13 个梯度与 39 个更新状态逐坐标比较，52 对数值的最大绝对差为 0；候选的有效参数分别由两个 owner 更新 8 个和 5 个。三次 AG、两次平均 RS、候选与参照合计 26 次 `sqrt`，均按固定数量完成。状态只写入、读回各一次，新对象中的共享身份也检查通过。

这些结果怎样读？打开 `report.json`，从下面几项开始：

| 保存项 | 看什么 |
| --- | --- |
| `initial_shards` | 两边的有效坐标与三个补齐槽，先确认分的确实是这 13 个参数 |
| `operations` | root 的 packed 顺序；rank 1 的偏置排在两个有效 E 值和两个补齐槽之后，不能直接挤到有效值后面 |
| `comparisons` | 每项的坐标、候选值、参照值与允许误差，别只看最后一个最大误差 |
| `payload.snapshots` | 哪些缓冲区同时活跃；按声明的槽位模型得到 352/304 B 峰值，不是显存测量 |
| `checkpoint` | 保存的状态与新建对象的状态对应，`restored_alias_is` 两项都为真 |

`checkpoint.json` 存 39 个有效状态值及恢复所需的布局、step 和超参数。`manifest.json` 绑定这次保存的文件和生成源码；更新读者说明不改变生成源码。参考包的只读验证也已通过。

差值为 0 只说明这组固定输入下的两条计算路径相符。我们还检查了坐标、对象共享与缓冲区寿命，才知道它没有仅靠两边一起取错值而“碰巧一致”。这里仍未调用真实 FSDP2，也没有在恢复后继续更新；前面关于框架通信、设备内存和续训轨迹的条件仍须分别验证。

#### 参数已经释放了，为什么后来反而更挤？ {#shard-snapshots}

在 `payload.snapshots` 里按出现顺序给十二个时点编号，从 1 开始。先选 rank 0 的第 3 个时点，再选第 10 个。你会看到临时完整参数从 128 字节降到了零，总数却从 320 增到 352 字节。

<ShardLifetime />

比较时可以先划掉两边都有的 192 字节。第 3 个时点同时放着两组完整参数，共 16 槽。第 10 个时点还留着 child 的 2 槽梯度，root 这次归约又同时占了 12 槽输入、6 槽输出。合计 20 槽，比先前多 4 槽，恰好是 32 字节。

停在第 10 个时点切到 rank 1。刚才的 20 槽一项也没少，差的 48 字节来自两份历史统计，每份都少存 3 个数。再回到第 1 个时点，差额依然是 48 字节。这也是检查程序有没有给补齐槽分配历史状态的一种办法。

### 8.7 升级到真实 FSDP2，要补齐哪些条件

这份设计是状态与协议模拟。真正多 GPU 对照需另行明确受支持的加速器、PyTorch 与通信后端版本、DeviceMesh、参数和归约精度、一致初值、自底向上的分组、共享参数所在范围以及优化器建立时点。

用固定数据定义同一全局 loss，再与全量参照比较梯度与更新；若观察内存，还要记录每 rank 的临时参数、通信缓冲区、激活、allocated/reserved 和同步边界。CPU offload、全量导出与分片保存各自带来额外路径，不能从一次简单模拟外推它们的吞吐或可靠性。

这次设计只恢复相同的两片布局和对象关系。它不验证 DCP、改变 world size、跨版本加载、磁盘故障恢复或继续训练的轨迹。

## 9. 遇到问题，先定位是哪一类状态

| 现象 | 先检查什么 | 为什么从这里查 |
| --- | --- | --- |
| 静态分片很小，第一次前向仍内存不足 | 是否只对整个模型分了一个大组；root、预取和 AG 暂存同时有多大 | 静态存储不包括临时完整参数 |
| 参数对得上，更新后对不上 | owner 梯度坐标、$m/v$、step、dtype 与初值；全局 loss 分母 | 同一参数值可以配上错误历史或梯度 |
| 只有尾部几个值错 | dim 0 切片长度、padding 与有效坐标映射 | 最后一片可能没有前一片那么多有效值 |
| 共享权重占了两份状态或被更新两次 | 两个名字是否引用同一 Parameter；optimizer 是否去重并引用正确对象 | 数值相等不能代替对象共享 |
| 关闭梯度同步后内存反而增加 | 未归约梯度是否保留累积；参数是否仍需聚集 | 少同步一次，可能多留一份完整状态 |
| offload 开启后更慢 | H2D、D2H、CPU step、pinning 与实际等待 | 容量改善不等于搬运免费 |
| 保存时卡住 | 所有需要提供分片的 rank 是否进入了同一聚集调用 | 只有 writer 写文件，不等于只有 writer 参加通信 |
| 保存文件有时是空字典 | 是否多个 rank 写同一个普通全量文件 | 非 writer 的空结果也可以覆盖文件 |
| 恢复权重正常，后续 loss 变了 | optimizer、计步、数据位置、RNG 与共享关系是否恢复 | 权重文件只包含继续训练所需状态的一部分 |

检查时先保留失败发生在哪个阶段、哪些通信已发起、哪些更新已完成。直接重跑一个随机初始化的新任务，很容易让原本可定位的问题消失在另一条轨迹里。

## 10. 练习

### 练习 1：八个 rank，真的省了八倍吗

一个模型有 $8\times10^9$ 个唯一参数，数据并行组有 8 个 rank。严格采用本章 FP16 参数、FP16 梯度、FP32 主参数与两份 FP32 Adam 统计的假设。分别算普通数据并行和三个 ZeRO 阶段的每 rank 模型状态载荷，使用十进制 GB。能据此判断 stage 3 可以用 16 GB 设备完成训练吗？

<details>
<summary>展开详解</summary>

把 $\Psi=8\times10^9$、$P=8$ 代入：

$$
\begin{aligned}
M_{\mathrm{DP}}&=16\Psi=128\ \mathrm{GB},\\
M_1&=(4+12/8)\Psi=44\ \mathrm{GB},\\
M_2&=(2+14/8)\Psi=30\ \mathrm{GB},\\
M_3&=(16/8)\Psi=16\ \mathrm{GB}.
\end{aligned}
$$

只有这张理想状态表里的 stage 3 恰好按 8 个 rank 均分。stage 1 仍有完整参数与梯度，stage 2 仍有完整参数，所以不是把普通数据并行的所有状态直接除以 8。

不能据此宣布 16 GB 设备可完成训练。临时聚齐、激活、通信输入输出、padding 与分配器等尚未计入；设备标称容量与程序报告使用的 GB/GiB 口径也要核对。真实策略若采用不同 dtype 或主副本安排，连这张状态表也需要重写。

</details>

### 练习 2：尾片少两个值，为什么通信片没有变短

沿第 0 维把 `[3, 2]` 的 $E$、`[2, 2]` 的 $W$、`[3]` 的 $b$ 分给两个 owner，每个参数分别补齐到等长片。列出两边的有效元素数和预留槽位数。如果把 $E$ 的两个使用名字都当独立参数，哪里会先出问题？

<details>
<summary>展开详解</summary>

$E$ 每片预留两行，也就是 4 槽。rank 0 有效 4 值，rank 1 有效 2 值；后者补 2 槽。

$W$ 每片一行，都是 2 个有效值和 2 槽。$b$ 每片预留 2 槽，rank 0 有效 2 值，rank 1 有效 1 值。

因此两边有效值分别为 8、5，参数槽位都是 8。全局 16 槽里只有 13 个参数，另 3 槽为补齐。通信布局要求的槽位与优化器应更新的坐标分别计数。

若按两个名字重复计算 $E$，唯一参数总数会从 13 误写为 19；随后可能重复分配 moment、重复注册 owner、甚至对同一个逻辑值做两次更新。检查顺序应先核对象身份与规范坐标，再建立布局；不要等最后比较参数才试图修补。

</details>

### 练习 3：少一次 root 聚集，改变了哪一项

root 有 $R$ 个参数、所有子组共有 $C$ 个参数。假设每个 rank 处理一轮前向和反向，没有累积；参数与梯度传输每元素都是 $b$ 字节。比较“所有组前向后都重分片”和“仅 root 保留”两种调度的单 rank 发送字节。这个差能直接换成省了多少秒吗？

<details>
<summary>展开详解</summary>

先用本章环形近似，每次 AG 或 RS 的每 rank 发送系数是 $(P-1)/P$。

所有组重分片时，每个参数涉及两次参数 AG 和一次梯度 RS：

$$
C_{\mathrm{all}}=\frac{P-1}{P}\,3b(R+C).
$$

仅 root 保留时，root 少一次反向前参数 AG：

$$
C_{\mathrm{keep}}=\frac{P-1}{P}\,b(2R+3C).
$$

差为：

$$
\Delta C=\frac{P-1}{P}\,bR.
$$

这是少发送的字节，同时 root 完整参数驻留更久。若改成收发总和，需按该口径再处理接收量；若有 padding，需按实际传输槽位重算。

这个差不能直接换成固定秒数。少掉的通信也许原本与计算重叠，也许处于关键等待路径；组大小、启动延迟、链路和调度都影响时间。相应的内存代价也要与其他同时活跃的缓冲区合起来看。

</details>

### 练习 4：共享参数只更新一次，为什么要加四份贡献

一个共享权重坐标在 rank 0 的输入、输出路径上分别得到贡献 $1/4$、$-1/8$；在 rank 1 上分别得到 $-1/2$、$3/8$。两 rank 等权平均后，这个坐标的梯度是多少？若结果为零，Adam 的这个参数是否一定不动？

<details>
<summary>展开详解</summary>

先在每 rank 合并同一参数的使用路径：

$$
\begin{aligned}
g^{(0)}&=\frac14-\frac18=\frac18,\\
g^{(1)}&=-\frac12+\frac38=-\frac18.
\end{aligned}
$$

再按两个 rank 平均：

$$
g=\frac{g^{(0)}+g^{(1)}}2=0.
$$

四份是计算路径的梯度贡献，不是四个独立参数。只需要一位 owner 保存该坐标的状态并更新一次。

梯度为零时，Adam 仍有 $m'=\beta_1m$。只要旧 $m$ 不为零，偏差修正后的一阶统计通常仍非零，参数就可能继续变化。旧 $v$ 与计步也会影响更新。这里没有引入 weight decay；如果优化器还带权重衰减，还要计入它的规则。

这说明“当前梯度相同”不足以判断两个 checkpoint 续训是否一致；它们必须配上对应的历史状态。

</details>

### 练习 5：怎么改这段全量保存代码

某人写了如下结构，想只让 rank 0 保存文件：

```python
if dist.get_rank() == 0:
    full_state = get_model_state_dict(model, options=full_options)
    torch.save(full_state, path)
```

其中 `full_options` 请求全量 CPU 模型字典。这段结构遗漏了谁？改完后，是否已经获得可恢复整段训练的 checkpoint？

<details>
<summary>展开详解</summary>

全量模型需要所有相关 rank 提供自己的分片。应把聚齐调用放到所有参与者执行的路径中，只把普通文件写入限制给 writer：

```python
full_state = get_model_state_dict(model, options=full_options)
if dist.get_rank() == 0:
    torch.save(full_state, path)
```

还应确认所有 rank 的调用顺序一致，writer 完成情况按应用约定报告。不能反向把 `torch.save` 也移到所有 rank 路径，让它们写同一文件。

这仍然只是模型权重导出。完整续训还需对应的优化器状态、step 与调度、数据位置、随机性，以及模型定义中的共享关系。若在累积中间保存，还要覆盖梯度和窗口状态。写入成功、恢复对象正确、后续轨迹一致，是分别需要检查的事情。

</details>

### 练习 6：同一个错，怎样骗过“两套实现一致”

候选分片程序与“独立参照”共用一个 `pack_by_owner()`。这个 helper 给两个有效坐标取错了梯度：坐标 0 读了坐标 1 的梯度，坐标 1 读了坐标 0 的梯度；参数值和两个 moment 仍按原坐标取。两边都通过这个 helper 更新，再把结果放回原坐标，最终差值全部为零。实验是否证明分片正确？请重新设计最少的核对项目，并说明一次 JSON 状态往返还不能证明什么。

<details>
<summary>展开详解</summary>

没有。这里错的是梯度与参数、moment 的对应关系，而两边共同沿用了这个错误。数值对照只有在参照与候选的关键错误路径足够独立时，才有排错价值。

要区分另一种情况：若参数、梯度和 moment 都按同一个置换重排，更新后又用逆置换还原，逐坐标 Adam 的数值可以完全正确。单说“交换了两个槽位”不足以证明更新错误；布局是否符合预定 owner 合同，还要另查。

参照应直接按规范名称和坐标读原始贡献、初值及 Adam 状态，完成全量更新；候选才走 owner、打包、AG/RS。两边不共享寻址和更新 helper。

同时增加结构核对：每个有效坐标恰被一个 owner 持有；逐个槽位检查全局坐标、来源 rank 与目标 local 地址；补齐槽不参与 moment 或更新；共享别名指向同一对象。最终比较全部 13 个梯度与 39 个更新状态，不能只比较总和或抽几个尾值。

状态往返应在新对象中核数值、步号、超参数、布局、补齐与共享身份。它最多证明这一保存表示的往返，没有执行下一次更新，因此不能证明后续训练轨迹；也没有验证 DCP、改变 rank 数、跨版本或磁盘部分损坏恢复。

</details>
