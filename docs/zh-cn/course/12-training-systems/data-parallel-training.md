---
id: course-data-parallel-training
title: 两份数据，怎样合成同一次更新
description: 从两个模型副本的一次更新出发，推导有效目标加权、空批次参与和no_sync累积，接着解释梯度桶、分布式采样与完整更新边界的保存。
kind: course
part: 第十二编 · 训练系统与资源核算
order: 1210
prerequisites:
  - id: course-moving-training-to-gpu
    title: 把同一训练任务搬到GPU：设备、精度、分母和计时
    link: /zh-cn/course/07-first-training/moving-training-to-gpu
  - id: course-training-step-execution
    title: 一次参数更新，程序到底做了什么
    link: /zh-cn/course/12-training-systems/training-step-execution
  - id: course-distributed-collectives
    title: 多个进程怎样交换结果
    link: /zh-cn/course/12-training-systems/distributed-collectives
related:
  - course-training-memory-lifecycle
  - course-training-profiling
  - course-sequence-packing
  - course-checkpoints-resume
  - course-training-precision
goals:
  - 说明相同初值、梯度与优化器状态怎样共同决定副本更新的一致性
  - 从全局有效目标均值推导每个rank的损失缩放
  - 区分空微批、空rank和整个更新窗口无有效目标
  - 将no_sync的范围与梯度累积、通信和更新时点对应起来
  - 解释梯度桶顺序、采样补齐和检查点边界为什么影响正确性
  - 运行并读懂两个进程与独立全批参照的一次更新对照
sources:
  - title: PyTorch Distributed — Experiences on Accelerating Data Parallel Training
    url: https://arxiv.org/abs/2006.15704v1
    version: 2020-06-28；DDP设计、桶顺序和有限性能实验的历史依据
  - title: PyTorch DistributedDataParallel
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/nn/parallel/distributed.py
    version: v2.8.0；初始化、no_sync、桶与join采用范围
  - title: PyTorch DDP Reducer
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/reducer.cpp
    version: v2.8.0；默认平均、固定桶顺序和桶重建的采用范围
  - title: PyTorch DistributedSampler
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/data/distributed.py
    version: v2.8.0；补齐、截尾、rank切片和set_epoch
  - title: PyTorch distributed backend documentation
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/distributed.md
    version: v2.8.0；CPU与Gloo、Windows支持及连接条件
---

<script setup>
import DdpCoordinate from '../../../.vitepress/theme/components/DdpCoordinate.vue'
import RankShares from '../../../.vitepress/theme/components/RankShares.vue'
</script>

# 两份数据，怎样合成同一次更新

学习助手有十个待预测的词。一个进程处理前三个，另一个处理后七个。每边都算出了 loss，也都调用了 `backward()`。

接着把两份梯度平均，各自更新一次，结果就一定和“一个进程看完十个词”相同吗？

还不能下这个结论。假如两边的 loss 都先除以本地词数，前三个词合起来占一半权重，后七个词也占一半。原本每个词应当占十分之一，现在前三个词各占六分之一，后七个词各占十四分之一。程序也许顺利跑完，优化的目标却已经变了。

这一章把一次更新拆给两个进程，再检查怎样把它们接回来。我们会用到上一章的 all-reduce，但通信求出了正确的平均值，不代表这个平均值就是想训练的目标。

下载[第十二编训练系统实验包](/labs/training-systems/training-systems.zip)，从解压后包含 `labs` 的目录运行。Lab72 随附两个 Linux 进程各自的结果。只核对保存的张量可直接运行本节的核验命令；重新启动训练需要可用的 Gloo 传输。

## 1. 分出去的是数据，每边仍有一份模型

先把一台设备上的训练程序复制成两份，分别放到两个进程里。每个进程有自己的编号，叫 **rank**。本例编号是 0、1，进程组大小为 2。

它们的分工可以画成这样：

```text
数据的一部分 → rank 0 的完整模型 → 本地梯度 ┐
                                            ├→ 合成梯度 → 每边各更新一次
另一部分数据 → rank 1 的完整模型 → 本地梯度 ┘
```

每边都有全部模型参数，通常也有全部梯度和本地优化器状态。输入数据不同，前向产生的激活不同；两边需要协调的是最后用来更新的梯度。

这种方式叫**数据并行**。PyTorch 的 `DistributedDataParallel`，简称 **DDP**，负责其中的模型副本协调和梯度同步。它不会自动把 Python 数据列表平分给各进程；如果两个进程都读取完整列表，它们可能重复训练同一批数据。

在多 GPU 场景里，常见安排是一进程对应一张 GPU。但 rank 是进程身份，并不天然等于 GPU 编号；单机多卡时常用 `local_rank` 选择本机设备。先理解两个 CPU 进程也能理解这里的数学，GPU 会带来另一层设备和通信条件。

### 同一份梯度，还要从同一个参数出发

记参数为 $\theta$，学习率为 $\eta$，合成后的梯度为 $g$。普通 SGD 更新是：

$$
\theta' = \theta-\eta g.
$$

如果两个进程的 $\theta$、$\eta$、$g$ 相同，它们得到相同的新参数。可如果一个从 $\theta_0$ 出发，另一个从 $\theta_1$ 出发，即使减去同一个向量，也不会自动走到一起。

PyTorch 2.8 的 DDP 默认 `init_sync=True`。构造时先检查相关参数形状，再从组内源 rank 同步参数；本章默认进程组的源是 rank 0。因此初始化随机数不同不一定留下不同权重，但这个同步要确实发生。[固定构造代码](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/nn/parallel/distributed.py#L842)

把 `broadcast_buffers=False` 写进配置，不会关闭这次参数同步。它控制的是 buffer；参数与 buffer 是两类状态。反过来，若关闭 `init_sync`，调用方就要自己保证参数一致，不能继续依赖默认构造广播。

常规迭代主要同步梯度，不是每次更新后都用 rank 0 的参数覆盖别人。因此，不能靠“下一轮 DDP 会修好”掩盖一个进程多做了 `step()` 的错误。

### Adam 还记得以前发生过什么

换成 Adam，两边当前参数与梯度相同也还不够。它会保存过去梯度的一阶、二阶统计，还有更新计数。仅以一阶统计为例：

$$
m_t=\beta_1m_{t-1}+(1-\beta_1)g_t.
$$

$m_t$ 是本次更新后的统计，$\beta_1$ 控制旧信息保留多少，$g_t$ 是当前梯度。若两个进程原来的 $m_{t-1}$ 不同，相同的 $g_t$ 也不会把差异立刻消除。

例如取 $\beta_1=0.9$、$g_t=2$。一边旧值为 0，新值为 0.2；另一边旧值为 1，新值为 1.1。这只是状态更新的手算例，已经足以说明：广播参数不会替你广播另外构造的优化器历史。

所以“副本保持一致”需要一整组条件：相同的参数起点、同样的合成梯度、相同优化器状态和超参数，以及同样的更新或跳步决定。混合精度里若一个进程跳过更新，另一个继续更新，同样会破坏这个条件。

## 2. 先决定每个词占多少，再决定怎样平均

回到十个有效目标的例子。这里的“有效目标”是参加 loss 的预测位置，可能是一个 token；PAD、被忽略的提示词位置不一定计入。具体 mask 要沿用当前训练任务的定义。

假设前三个目标的损失和为 3，后七个目标的损失和为 21。我们想求十个目标的平均损失：

$$
L=\frac{3+21}{3+7}=2.4.
$$

如果先分别求本地均值，再让两边各占一半，会得到：

$$
\frac12\left(\frac33+\frac{21}{7}\right)=2.
$$

这两种平均都有定义，但回答不同问题：前者让每个目标同权；后者让每个进程同权。进程是程序怎样分工的选择，通常不应决定一个训练词有多重要。

### 从损失总和推到 DDP 的梯度

把这个例子写成通用记号：

| 符号 | 本章含义 |
|---|---|
| $P$ | 参与这次同步的进程数 |
| $r$ | 某个 rank，取 $0,\ldots,P-1$ |
| $n_r$ | rank $r$ 在本次更新窗口中的有效目标数 |
| $S_r(\theta)$ | 这些有效目标的损失总和 |
| $N=\sum_r n_r$ | 整个更新窗口、全部 rank 的有效目标总数 |

目标为全局 token 均值，并且 $N>0$ 时：

$$
L(\theta)=\frac{\sum_r S_r(\theta)}{N}.
$$

mask 与 $N$ 来自固定数据，不随参数 $\theta$ 改变，所以梯度是：

$$
\nabla L=\frac{1}{N}\sum_r\nabla S_r.
$$

本章采用 DDP 的**默认梯度平均路径**：没有自定义通信 hook，没有改变除数的 `join`，进程组大小固定为 $P$。这条路径会把各 rank 交来的梯度平均。因此，本地用于 `backward()` 的标量应该是：

$$
L_r^{\mathrm{backward}}=\frac{P}{N}S_r.
$$

验证一下通信后的结果：

$$
\begin{aligned}
g_{\mathrm{DDP}}
&=\frac1P\sum_r\nabla L_r^{\mathrm{backward}}\\
&=\frac1P\sum_r\frac{P}{N}\nabla S_r\\
&=\frac1N\sum_r\nabla S_r.
\end{aligned}
$$

本地多乘的 $P$，正好抵消 DDP 按 rank 平均时的除数。$N$ 才负责实现“每个有效目标同权”。

这不是“多卡就把学习率乘卡数”。我们没有修改更新规则，只把梯度归约中的除数对齐到了预定目标。学习率仍是另一个选择。

固定 2.8 Reducer 的默认路径会在梯度入桶时先除以组大小，再调用 SUM 归约；数学上等价于平均。实际浮点执行的加法、除法顺序可能不同，不要求与单进程逐位相同。[Reducer 入桶处理](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/reducer.cpp#L355)、[默认 SUM 路径](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/default_comm_hooks.cpp#L46)

### 如果 loss 接口已经返回本地均值

当 $n_r>0$，本地均值为 $\bar L_r=S_r/n_r$。同一个缩放可改写为：

$$
L_r^{\mathrm{backward}}
=\frac{P n_r}{N}\bar L_r.
$$

只有每个 rank 的有效数相等时，前面的系数才恰好为 1。两个 batch 的张量形状相同，也不代表有效目标数相同：其中一边可能有更多 PAD，或者 SFT 的 assistant 标签更少。

还有一个很容易忽略的区别：用于训练反向的本地标量，不一定是你希望显示在日志里的平均 loss。记录全局平均，应把**未缩放的损失总和**和有效数分别汇总，再除。不能随手平均各 rank 的本地 mean，并沿用“全局 token loss”这个名字。

<details>
<summary>如果目标是损失总和，或者还加了正则项呢？</summary>

若目标明确是全局损失总和 $\sum_r S_r$，本地可反向 $P S_r$，经过默认 DDP 平均得到全局梯度和。直接反向 $S_r$ 则得到全局和的 $1/P$。先写目标，再推缩放，不必死记某个系数。

若目标是全局 token 均值加一个共享正则项：

$$
L=\frac{\sum_r S_r}{N}+\lambda R(\theta),
$$

其中 $\lambda$ 是正则强度，各 rank 可以使用：

$$
L_r^{\mathrm{backward}}
=\frac{P}{N}S_r+\lambda R(\theta).
$$

相同正则梯度在各 rank 出现一次，再被按 rank 平均，仍是一份 $\lambda\nabla R$。不要把所有项一起乘 $P/N$，却还声称正则强度没变。优化器内的权重衰减另有执行方式，不能直接与这里的显式损失项混用。

</details>

可以用[四段补空题的双进程实验](/zh-cn/labs/glm130b-gradient-shrink#uneven-targets)试一次。两端各读两段，左边有 19 个有效目标，右边有 15 个。先算清楚每个目标在总梯度里的权重，再和一个进程把四段一起算的结果比较。

## 3. 没有有效目标，不等于这个进程可以离场

设 rank 0 有五个有效目标，rank 1 一个也没有。此时 $N=5$，全局目标完全由 rank 0 的数据决定，但两个进程仍是同一个 DDP 组。

rank 1 的本地损失总和是 0，本地均值却没有定义。它不能去算 $0/0$；也不能直接跳过 `backward()`，让另一个 rank 等待它从未发出的梯度通信。

正确做法是在这个小模型里保留一条**连接模型参数的零损失路径**。

下面是一个局部工具函数，适用于本章 PyTorch 2.8 的张量合同：`logits` 形状为 `[B,T,V]`，`targets` 是同设备的 `int64` 张量 `[B,T]`，所有目标 ID 在 `0..V-1`；`mask` 为同设备的 0/1 张量 `[B,T]`。调用方保证 logits 及算出的每个位置 CE 都有限；只检查 logits 有限，还不能普遍保证有限精度下的 CE 不溢出。它返回标量损失总和及逐位置 CE，不启动模型或进程。

```python
import torch.nn.functional as F

def masked_token_sum(logits, targets, mask):
    # logits: [B, T, V]；本例 V=6。
    # cross_entropy 的二维输入是 [位置数, 类别数]。
    vocab_size = logits.shape[-1]
    token_ce = F.cross_entropy(
        logits.reshape(-1, vocab_size),
        targets.reshape(-1),
        reduction="none",
    ).reshape_as(targets)  # [B, T]
    loss_sum = (token_ce * mask.to(token_ce.dtype)).sum()
    return loss_sum, token_ce
```

这里显式整理了类别维度。把 `[B,T,V]` 原样传给交叉熵，并不会自动把最后一维当类别；接口中的维度约定必须对齐。

当 mask 全为 0，函数仍先从模型输出计算有限 CE，再把各位置乘 0。若 CE 已是 NaN 或无穷大，乘 0 不能把它清除，应先排查数值问题。本例有限 CE 得到的零标量，计算图仍连着 logits，也就连着产生 logits 的参数。反向会沿原图传播零梯度，DDP 所需的参数梯度参与关系仍在。

与它不同，另造一个 `requires_grad=True` 的标量零，只能给那个新张量求导，不能把模型参数接进来。把 loss `.detach()` 后再打开 `requires_grad` 也修不回已经断掉的路径。

三个“空”需要分开看：

| 情况 | 当前窗口的全局有效数 | 本章处理 |
|---|---:|---|
| 某个微批没有有效目标 | 可能大于 0 | 该微批走连接模型的零损失，继续既定累积顺序 |
| 某个 rank 整个窗口为空 | 仍可能大于 0 | 该 rank 贡献零局部梯度，照常参加最终同步与更新 |
| 所有 rank 的整个窗口都为空 | 0 | 共同确认后跳过该窗口的 F/B/step，不除以 0 |

空 rank 在同步**之前**贡献零，不等于同步**之后**还应拿到零梯度。只要另一边有贡献，all-reduce 后两边都得到同一份全局梯度，都要按相同规则更新。

全局为空时，所有 rank 应先完成同一次目标计数归约，再作相同的跳过决定。不要让各 rank 仅按自己的 $n_r$ 判断是否退出。

为什么不干脆拿零梯度调用一次 `step()`？有权重衰减或历史动量时，零梯度也可能让参数发生变化，优化器计数也会推进。跳过更新是一项明确决定，不是“梯度恰好为零”的另一个说法。

实际数据耗尽、某个 rank 提前结束整个循环，又是另一种问题。DDP 的 `join` 为不均匀输入提供专门协议，但不会自动替你补上应用自己写的目标计数 all-reduce。初次实验不使用它，也不让某个 rank 提前离场。[固定 join 合同](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/nn/parallel/distributed.py#L1747)

## 4. 两个微批，只更新一次，分母放在哪里

有时一边一次放不下全部数据，需要分成两个小批次。我们在[把同一训练任务搬到 GPU](/zh-cn/course/07-first-training/moving-training-to-gpu)里已经用过梯度累积。多进程时要再决定：什么时候同步累积的梯度？

设一个更新窗口有 $K$ 个微批，用 $k$ 标记。每个 rank、每个微批的有效损失和为 $S_{r,k}$，整个窗口有效数为：

$$
N=\sum_r\sum_{k=0}^{K-1}n_{r,k}.
$$

每个微批都反向：

$$
L_{r,k}^{\mathrm{backward}}
=\frac{P}{N}S_{r,k}.
$$

注意分母是同一个窗口总数 $N$，不是每轮临时变动的微批计数。累积完，再经默认 DDP 平均，结果是：

$$
g=\frac{1}{N}\sum_r\sum_k\nabla S_{r,k}.
$$

已经按 $N$ 归一，就不要再“为了累积两个微批”额外除以 2。那会把整个梯度再缩小一半。

### 三个目标加一个目标，应该各占多少？ {#three-plus-one}

先在一个进程里看两个微批。第一批的三个有效位置各产生 1、3、5 的损失，第二批只有一个有效位置，损失为 7。假如先在每批里平均，再把两次结果各除以二后相加，会得到 $(3+7)/2=5$。若把四个位置放到一起平均，得到的是 $(1+3+5+7)/4=4$。

<details class="check-question"><summary>同一个 7，为什么一次占一半，一次只占四分之一？</summary>

第一种做法让两批各占一半。第一批还要把这份额平摊给三个位置，每项占 $1/6$。第二批只有一项，独占 $1/2$。第二种做法中，每个位置都占 $1/4$。

若损失接口已经返回本批均值，想恢复后一个目标，应给两批均值分别乘 $3/4$ 和 $1/4$。得到 $3\times3/4+7\times1/4=4$。换到多进程还要一起算全局有效数，再考虑通信对梯度做了什么。

</details>

可以对照 [Happy-LLM 的微调训练步](https://github.com/datawhalechina/happy-llm/blob/1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96/docs/chapter5/code/ddp_sft_full.py#L63-L82)。那几行先把逐位置损失除以累积步数，再求本批有标签位置的平均。每个微批都有有效目标且累积窗口完整时，对应上面的第一种做法。遇到[截短后没有任何回答目标的微批](../10-finetuning/chat-templates-and-labels#cut-before-labels)，还要单独处理零分母。

### no_sync 包住的不只是 backward

DDP 的 `no_sync()` 暂时不在这些 backward 中同步梯度，让它们留在本地积累。退出后第一个正常的 forward/backward 才同步已积累的梯度。官方合同明确要求 forward 也在上下文里。[固定 no_sync 实现及说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/nn/parallel/distributed.py#L1423)

下段是**一次更新窗口的局部函数**，不是完整多进程启动脚本。前提是两个 CPU rank 已建立同一默认进程组；`ddp` 已包装相同结构的模型，优化器与其参数对应。`microbatches` 是可重复遍历的 list 或 tuple，恰有两个 `(x,y,mask)`，各为 `[1,3]`；不能传只可消费一次的 iterator 或 generator，因为函数会先遍历计数，再遍历执行前向和反向。x/y 是合法 `int64` ID。它复用上一节的损失函数，并只适用于本章默认平均、不含 AMP/clip 的路径。

```python
from contextlib import nullcontext
import torch
import torch.distributed as dist

def one_window(ddp, optimizer, microbatches):
    # 先数完整窗口，不能一边训练一边换分母。
    local_count = sum(int(mask.sum().item())
                      for _, _, mask in microbatches)
    count = torch.tensor(local_count, dtype=torch.int64)  # CPU/Gloo
    dist.all_reduce(count, op=dist.ReduceOp.SUM)
    global_count = int(count.item())
    optimizer.zero_grad(set_to_none=True)
    if global_count == 0:
        return {"skipped": True, "valid_targets": 0}

    scale = dist.get_world_size() / global_count
    for index, (x, y, mask) in enumerate(microbatches):
        context = ddp.no_sync() if index == 0 else nullcontext()
        with context:
            logits = ddp(x)  # [1, 3, 6]，forward 在同一上下文内。
            loss_sum, _ = masked_token_sum(logits, y, mask)
            (scale * loss_sum).backward()

    # 完整实验在这里保存全部梯度，再执行下面的更新。
    optimizer.step()
    return {"skipped": False, "valid_targets": global_count}
```

这段代码故意只保留更新顺序，未替代后文的进程启动、超时和保存设计。第一微批后不能 `zero_grad()`，否则前半份贡献丢失；不能先 `step()`，否则第二微批已在不同参数处计算，无法再与同一初值的全批梯度对应。

`no_sync` 也不是一个“里面不会发生任何通信”的罩子。构造同步、buffer 同步、自写的目标计数归约有各自的触发条件。本例的计数归约在窗口前完成，模型没有 buffer，避免把这些通信混在一起。

梯度裁剪同样要等完整梯度形成。若各 rank 先独立裁剪，再平均，一般不同于先得到全局梯度再裁剪，因为裁剪不是线性操作。带 loss scaling 的训练还要遵守完整窗口反缩放的顺序，见[把数存得更短，更新为什么还能积起来](/zh-cn/course/12-training-systems/training-precision)。

## 5. 梯度什么时候发出去：不是算好一个就随便发一个

一个语言模型有很多参数张量。每得到一个很小的梯度就单独通信，启动次数会很多；等所有梯度都算完，再发一个巨大的整体，又可能让设备先算、后等，错过重叠机会。

DDP 把一些梯度放进同一块通信缓冲区，称为 **bucket，梯度桶**。一桶的梯度都准备好以后，它具备了发起归约的条件。

还需要另一个条件：各 rank 对“这是第几桶”有共同约定。

假设只有两桶 A、B。rank 0 先算好 A，rank 1 先算好 B。如果它们都不问顺序，立即归约本地最先就绪的桶，有可能把 A 与 B 当作同一次通信的双方。即使大小碰巧相同，这个数值结果也没有训练意义。

所以“本地准备好”与“可以作为下一桶发出”是两件事。固定 2.8 Reducer 用 `next_bucket_` 按桶序推进。后面的桶先准备好，也要等前面的桶到达规定位置；不同进程才能归约相同参数对应的梯度。[桶顺序代码](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/reducer.cpp#L1046)

### 桶大小为什么没有一个到处最优的数字

小桶可能更早具备通信条件，但会增加启动和调度开销；大桶减少次数，却要等待更多梯度就绪。模型的反向顺序、计算量、设备与网络都会改变取舍。

固定 2.8 接口的默认上限是 25 **MiB**，不是 25 个张量，也不是每一步必有一只恰好 25 MiB 的桶。参数的 dtype/device、单个张量大小和分配过程都会影响实际布局。

还要分清第一轮与后续轮次。普通 `find_unused_parameters=False` 路径等情况下，首轮可先采用很大的桶上限，之后再根据实际梯度就绪顺序重建桶，并协调各 rank 使用一致映射。2020 论文里的历史实现和未来工作，不能原封不动当成 2.8 当前行为。[首轮桶设置](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/nn/parallel/distributed.py#L1168)、[桶重建](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/reducer.cpp#L1866)

本章 54 参数、每例一次更新的小实验，能检验同步梯度是否对应预定目标，不能用来证明成熟多桶调度的重叠效果，更不能凭它选一个“最佳桶大小”。

### 重叠也要有证据

一种理想时序是：前面某桶已经通信，后面某层还在反向。这样可以把一部分等待藏在计算期间。但二者是否真的重叠、关键路径缩短多少，要看实际事件与依赖。

单看通信调用返回，不能宣布设备通信已经结束。更新前仍要保证梯度可用。也不能把 CPU 上两个区间看似交叠，就写成 GPU 实际执行交叠；[怎样知道时间花在哪里](/zh-cn/course/12-training-systems/training-profiling)介绍过这类计时边界。

2020 DDP 论文的不同模型、桶大小、后端与集群实验，支持“这些条件会改变收益”，没有提供任意硬件、任意模型都能线性扩展的保证。[原论文](https://arxiv.org/abs/2006.15704v1)

## 6. 数据真的只读了一遍吗

模型副本同步好了，训练目标仍可能在取样这一步改变。

给学习助手准备五条记录，编号 0、1、2、3、4。两个 rank 最好执行相同批次数，可五条记录不能平分。`DistributedSampler` 提供两种常见处理，但没有哪种能凭空解决“既不重复也不遗漏，还要每边一样多”的矛盾。

本例先固定 `shuffle=False`，看清索引：

| sampler 设置 | 用来分配的全局索引 | rank 0 | rank 1 |
|---|---|---|---|
| `drop_last=False` | `[0,1,2,3,4,0]` | `[0,2,4]` | `[1,3,0]` |
| `drop_last=True` | `[0,1,2,3]` | `[0,2]` | `[1,3]` |

第一行把开头的记录 0 补了一次，再按 rank 交错切片。补上的仍是有效训练记录，**不是**自动携带零 loss mask 的 PAD 样本。这轮记录 0 出现两次；假如照常平均所有呈现，它就比其余记录占更多权重。

第二行先截掉不能整除的尾部，记录 4 这一轮不出现。换一个 epoch 的 shuffle 后，被重复或遗漏的记录可能变化，但这不等于当前这一轮每条都恰好一次。[固定 DistributedSampler](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/data/distributed.py)

### 为什么有两个 drop_last

Sampler 处理的是“怎样让索引适合按 rank 分配”。DataLoader 接着在每个 rank 内把索引装成 batch，它的 `drop_last` 决定是否丢弃本 rank 不满一个 batch 的尾部。

例如上表第一行，每个 rank 有三个索引；若本地 `batch_size=2`，DataLoader 又设 `drop_last=True`，rank 0 只消费 `[0,2]`，rank 1 只消费 `[1,3]`。各自第三个索引 `[4]`、`[0]` 被丢弃。这次不再是“补齐后的六条都训练过”，而是又经过了一层丢尾。

训练统计要数实际消费的数据与有效目标，不能只拿 dataset 长度当分母。评测更需要明确：若要求五条原始样本各评一次，重复样本是否剔除、怎样按全局 ID 汇总，必须事先约定。仅仅把各 rank 平均分数再平均不能自动修好重复。

### 补了一条又丢了两条，分母写几？ {#count-presentations}

沿用上面的五条记录。设编号 0 到 4 的误差依次为 1、1、0、1、4，先固定参数，不做更新。采样器先补一个编号 0，再让两个进程各自分批。

| 要回答的问题 | 实际相加的误差 | 平均值 |
| --- | --- | ---: |
| 五条原记录各算一次 | 1 + 1 + 0 + 1 + 4 | 7/5 |
| 保留两边的尾批，按六次实际读取统计 | 1 + 1 + 0 + 1 + 4 + 1 | 8/6 |
| 两边各丢尾批，按四次实际读取统计 | 1 + 1 + 0 + 1 | 3/4 |

在第二行，按原始编号去掉一次重复的 0，可以复原第一行。在第三行，编号 4 从没送进计算。即使手头有每个进程读过的所有编号，也得把缺的那条补算，才能报告五条记录各算一次的结果。[第四编的四条记录](../04-neural-networks/data-and-batches#which-three)还有一种更难察觉的情况，漏了一条，数字却正好相等。

### set_epoch 改变排列，不保存游标

需要每轮不同 shuffle 时，所有 rank 使用一致的 sampler seed 和 epoch，使它们能构造同一份全局排列，再各取自己的切片。应在创建该轮 iterator 前调用 `sampler.set_epoch(epoch)`。

不改变 epoch，会重用相同次序。让不同 rank 随意用不同 seed，也不是“随机得更多”：它们可能分别从不同排列取片，造成意外重复与遗漏。

`set_epoch` 只提供生成这一轮排列的条件，不代表已经消费到第几批。后面恢复训练时，还要保存实际消费位置；有 DataLoader 预取时，已经请求的数据与已经参加更新的数据也可能不同。

## 7. 完整副本解决了分工，没有把模型内存平分

两个 rank 各处理一半数据，可以降低各自需要保留的激活量，但普通 DDP 没有把一半参数交给另一个 rank 保存。每边仍要放得下完整模型，以及这条训练路径所需的本地状态。

用后面实验的 54 个 float64 参数算一笔小账：

$$
54\times 8=432\text{ 字节}.
$$

这是一个副本的参数元素载荷。同形状的 dense 梯度另有 432 字节。两份副本的参数合计 864 字节，梯度合计也为 864 字节；不会因为数据平分，就自动各只留 27 个参数。

普通 SGD 在 `momentum=0` 时没有额外的动量张量，但 DDP 还有梯度桶，程序还有输入、输出、激活与记录。上述数字没有包含 Python 对象、通信库和分配器等开销，不能写成进程内存峰值。

`gradient_as_bucket_view=True` 可以改变梯度与桶之间的存储关系。固定版本说明应在第一轮之后观察这类节省；它不意味着参数或优化器状态已经分片。我们在最小对照中关闭它，让问题先集中在同步目标上。[bucket view 合同](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/nn/parallel/distributed.py#L572)

若单个副本连必要的参数、梯度和优化器状态都放不下，只把数据再分细并不能保证解决。要拆开训练状态，那是后续 ZeRO/FSDP 要回答的问题。这里先用[状态生命周期](/zh-cn/course/12-training-systems/training-memory-lifecycle)的办法逐项记账，别把“加了两张卡”直接换算成“每张卡内存减半”。

## 8. 用 54 个参数，做一次能看清问题的对照

下面用一个固定小实验检查：两个进程真的参与了同步吗？分母算对了吗？更新后的权重，是否与把数据放在一起算相同？配套代码在仓库 `labs/72-data-parallel-training`；Linux CPU/Gloo 的两进程运行已完成，结果和阅读方法放在 8.6 节。它回答更新是否正确，模型质量和速度需要另外研究。

模型很小：看见当前 token，预测紧随其后的 token。它是一个 bigram 条件模型，没有注意力，也没有跨多个位置的上下文建模。这样可以把 DDP 的问题与 Transformer 的复杂计算分开。

### 8.1 参数和初值先写定

词表有六项：`PAD、甲、乙、丙、丁、EOS`，对应 ID 0 到 5。

| 参数 | 形状 | 标量数 |
|---|---|---:|
| `embedding.weight` | `[6,4]` | 24 |
| `head.weight` | `[6,4]` | 24 |
| `head.bias` | `[6]` | 6 |
| 合计 | — | 54 |

形状流为：

```text
token ID [B,3]
    ↓ embedding 查表
向量 [B,3,4]
    ↓ 线性 head
logits [B,3,6]
    ↓ 逐位置交叉熵，恢复位置形状
CE [B,3]
    ↓ 乘 mask 后求和
标量损失总和
```

按表中参数顺序、每个张量的行主序，把所有标量编号为 $j=0,\ldots,53$。初值规定为：

$$
\theta_j=\frac{(j\bmod 7)-3}{16}.
$$

这里的 $\bmod$ 是取余。分母 16 让这组字面初值便于精确表示，避免初值来源不清；不是一种通用模型初始化推荐。每例都从这些值重新开始。

为观察构造同步，rank 0 使用这组初值，rank 1 在构造 DDP **之前**给每个值加 $1/8$。保存两份不同起点，再调用默认 `init_sync=True` 的 DDP 构造；同步后两边全部 54 个值应与 rank 0 的字面初值完全相同。

这个偏移只用于构造前观察，不在训练中继续保留。全批参照也从 rank 0 的初值开始。

模型实现可以用显式 `nn.Parameter` 与 functional embedding/linear，直接放入固定张量。若先构造会随机初始化的模块再覆盖参数，就应如实记录发生过随机初始化，不能把“最终权重固定”说成“从未调用随机数”。

环境和训练规则固定为 CPU、float64、PyTorch 2.8.0、Gloo；普通 SGD 的学习率为 0.1，动量与权重衰减均为 0。不使用稀疏梯度、`padding_idx`、Dropout、BatchNorm、额外 buffer、AMP 或裁剪。

DDP 固定 CPU 设备设置，关闭 buffer 广播、unused 参数查找、static graph 与 bucket view；不加自定义通信 hook、编译或 join。模型的参数顺序、形状和 stride 在两边一致。具体实现仍要记录所用软件完整版本和构建，版本名字本身不是运行通过的证据。

### 8.2 两例只改变一个 mask

每个 rank 都有两个微批，每个微批一行、三个位置。下面的 y 已经是预测目标，不再平移一次：

| rank / 微批 | 输入 x | 目标 y | 例 A mask | 例 B mask |
|---|---|---|---|---|
| 0 / 0 | `[1,2,3]` | `[2,3,5]` | `[1,1,1]` | `[1,1,1]` |
| 0 / 1 | `[2,4,0]` | `[4,5,0]` | `[1,1,0]` | `[1,1,0]` |
| 1 / 0 | `[0,0,0]` | `[0,0,0]` | `[0,0,0]` | `[0,0,0]` |
| 1 / 1 | `[3,0,0]` | `[5,0,0]` | `[1,0,0]` | `[0,0,0]` |

例 A 的有效数是 rank 0 有 5 个、rank 1 有 1 个，总计 6。第一份微批在 rank 1 上为空，但该 rank 整个窗口不是空的。

例 B 只把最后一行的 mask 改为全零，两个 rank 的有效数变为 5、0，总计 5。它检验整个空 rank 仍参加同步的情形。没有另外加“全组为空”的第三次运行；这个分支已在前面给出明确处理合同。

例 A 每微批损失总和乘 $2/6$，例 B 乘 $2/5$。两边均按第一微批 `no_sync`、第二微批正常同步的顺序，最后各更新一次。

### 8.3 单进程参照怎样保持独立

对每一例，把表中四行按原顺序拼成 `[4,3]`，一次送入未包装 DDP 的相同模型，得到 `[4,3,6]` 的 logits。参照独立从这四行 mask 计数，用全部有效 CE 总和除以 6 或 5。

参照每例只做一次 forward、一次 backward、一次 SGD step。它不调用候选路径的 `P/N` 缩放助手，也不从候选输出报告中读取 N 来替代自己的计数。

这里共享模型结构与 CE 算子，比较对象是“同一目标经过不同分工后是否得到相同更新”，不是重新验证 CE 的整个实现。

需要保存并比较的内容包括：

- 构造 DDP 前后的两份参数，核实初始广播确实生效。
- 各微批的逐位置 CE、mask、局部有效数、未缩放总和与实际反向标量，核对目标和分母。
- 同步 backward 后、step 之前的全部 54 个梯度，分别比较 rank 0、rank 1 与参照。
- step 后全部 54 个参数，再分别比较两 rank 与参照。

梯度和更新值先要求有限，再使用固定门限：

$$
|a-b|\le 10^{-12}+10^{-10}|b|.
$$

$a$ 是 rank 的保存值，$b$ 是独立全批参照值。不要看到差异再调整容差。参数构造同步的字面初值另要求完全相同；它与不同求和顺序带来的梯度舍入问题不是一回事。

注意参数和梯度保存应形成独立数字快照。如果只把原 Tensor 对象放进列表，稍后 `step()` 原地改参数，所谓“更新前参数”可能跟着变了。先保存哪一时点的值，是这个对照的一部分。

### 8.4 实际计算量怎样数

| 范围 | F | B | `step()` | 有效目标呈现 |
|---|---:|---:|---:|---:|
| A：两个 rank 合计 | 4 | 4 | 2 | 6 |
| A：独立全批参照 | 1 | 1 | 1 | 6 |
| B：两个 rank 合计 | 4 | 4 | 2 | 5 |
| B：独立全批参照 | 1 | 1 | 1 | 5 |
| 合计 | 10 | 10 | 6 | 22 |

这是**两个独立逻辑更新案例**，不是依次训练六步。六个 step 调用包含两边副本的四次，以及两份参照的两次。

候选的八次前向各处理三个位置，共 24 个 CE 位置；参照的两次前向各处理十二个位置，也有 24 个。合计 48 个位置中，有效目标呈现为 22 次。对照会重复使用数据，22 不表示有 22 条独立新样本。

两 rank 只启动一组 worker，顺序跑 A、B；每例重新构造模型、DDP 与 SGD。构造调用从 rank 侧数共四次。目标计数的显式 SUM 是每 rank 每例一次，共四个 rank 侧调用、两次组归约。

后一个数字不是总网络通信次数。DDP 构造还有形状检查、参数同步，backward 还有 Reducer 归约。不能拿“应用自己写了两次 all-reduce”就声称程序只通信两次，也不从参数数预填实际桶数。

### 8.5 CPU 可以验证什么，GPU 还欠哪些条件

CPU/Gloo 两进程完成上述对照后，为这两个固定案例提供了真实通信参与和数值等价证据。它没有测吞吐，也没有证明多 GPU 更快。

Windows 上要特别区分文档支持范围与当前构建实际情况。固定文档把 Windows distributed 标为 prototype；`is_gloo_available()` 检查后端是否存在，还没有验证端点与两个 worker 能否连通。启动失败应留下具体阶段和异常，不换成 `world_size=1` 后沿用“两进程通过”的名称。[后端与 Windows 说明](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/docs/source/distributed.md#L60)

实现采用可 import 的独立脚本，在 `if __name__ == '__main__'` 下启动两个 worker；父进程选定同一个端点传给它们。进程组超时 60 秒，父进程给两 worker 一个共同的 120 秒截止期限。这个计时是为有界退出，不是性能测量。失败时只清理本次创建的 worker，不扫描端口杀别人的进程；也不在异常路径再加一个可能继续等待的 barrier。

如果以后在两张 GPU 上做同样的等价检查，要固定设备映射、匹配的 Torch/CUDA/NCCL 构建，计数张量也放到对应通信设备。仍是这两例、同一数据与比较口径；它是另一次运行，其调用量要另记。这里的小模型、一次更新和 float64 计算不适合作吞吐基准。

真正研究桶与计算是否重叠，要换成有足够工作量的固定模型，越过相关初始化与桶重建阶段，事前写明预热、测量、trace 的完整调用预算，再看多 rank 的关键路径。不能从这个等价设计里凭空补出一组“多卡加速比”。

沿用这四行输入和 54 个参数，还可以在 CPU 与单 GPU 上分别跟踪梯度、优化器状态和设备分配器。试着先算出第一步 AdamW 会创建多少字节，再读程序输出。[单次更新的张量与显存账单](../../resources/memory-ledger#one-update-storage)

### 8.6 运行一次，再看空 rank 的梯度

在 Linux、Python 3.12 的独立环境里安装固定 CPU 版本：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0+cpu
```

已有符合版本要求的环境，可以直接使用。Windows 读者可在 WSL 的 Linux 环境执行。固定 2.8 所用 Gloo 的 MSVC 构建分支关闭了 UV 传输；因此遇到 `unsupported gloo device`，应先核查所用构建，而不是不断换端口。FileStore 解决的是两个进程怎样找到彼此，不能补上通信库没有编入的设备传输。[固定构建配置](https://github.com/pytorch/gloo/blob/c7b7b022c124d9643957d9bd55f57ac59fce8fa2/CMakeLists.txt#L43)

回到仓库根目录，运行完整两例。输出目录必须是新的，避免覆盖上一次结果：

```bash
python labs/72-data-parallel-training/run_lab.py --output labs/72-data-parallel-training/results/my-run
```

只核对随书保存的成功包，在 Windows 或 Linux 上都可以运行下面的命令。

```bash
python labs/72-data-parallel-training/run_lab.py --verify labs/72-data-parallel-training/results/reference-linux-v1
```

`--verify` 只读 JSON、校验文件身份和保存数字的关系，不导入模型，不启动进程组，也不重新做前后向。它不会把一次已保存的实验悄悄变成第二次训练。当前核验器按结果里记录的系统解释 FileStore 路径和文件 URI。从别的工作目录运行时，传脚本和结果的绝对路径。

先打开成功包里的 `run.json`。`validation.actual_completed` 应对应 8.4 节的次数；`validation.comparisons` 按案例、rank 和字段，记录全部坐标的比较。已保存结果如下，表中取两个 rank 的最大绝对差：

| 案例 | 两 rank 有效目标数 | 梯度最大绝对差 | 更新值最大绝对差 |
|---|---|---:|---:|
| A | 5、1 | 2.082e-17 | 8.810e-20 |
| B | 5、0 | 6.939e-18 | 8.132e-20 |

两个 rank 的全部 54 个梯度和全部 54 个更新值，都通过了事前规定的有限值与容差检查；构造后的初值也精确一致。不同求和次序可能留下很小的浮点差异，不要求所有梯度逐位相同，也不因为差异很小就省掉比较。

接着看 `rank-1-B_empty_rank.json`。在 `microbatches` 中，这个 rank 两次 `backward_loss` 都是 0，第一次 backward 后的梯度全为 0；第二次参与同步后，最终 `gradients` 却与全批参照一致。它没有贡献本地有效目标，却仍要接收别的 rank 的贡献，并维护同一份更新后的模型。

还有两个值得自己翻看的字段：`initial_before_ddp` 保留了 rank 1 特意加上的 1/8，`initial_after_ddp` 显示广播后已与 rank 0 一致；`optimizer.state` 是空字典，对应本例没有动量的 SGD。看到空字典不代表所有优化器都没有额外状态。

成功包的参照、两个 rank、退出和临时目录清理均完整结束。仓库还保留了另一次初始化失败的包，不能拿里面完成的参照冒充 DDP 成功。失败停在哪一步、已经做了多少计算，同样是可以检查的实验记录。

#### 空进程怎样从零梯度走到新的参数？ {#ddp-coordinate}

先选例 B 和编号 53。它是输出层最后一个偏置，影响模型给 EOS 的分数。只看进程 1，前三行分别告诉你三件事。这个参数起先是 0.1875，构造 DDP 后变为 0.0625。第一次反向结束，这个进程的本地梯度是 0。

<DdpCoordinate />

例 B 中，进程 1 的第二个微批也没有有效目标。它仍然执行同步，收到的梯度约为 $-0.22053598$。学习率为 0.1，所以更新后的参数约为 $0.0625-0.1\times(-0.22053598)=0.08455360$。若把第一次反向后的零误当作最终梯度，这个数就对不上了。

再看编号 0。两边同步后的梯度的确都是 0。它对应 PAD 的嵌入分量，本例中输入为 PAD 的位置都没计分。把编号换成 48，它是输出层给 PAD 的偏置，梯度却不为零。因为在有监督的位置上，即使正确答案不是 PAD，预测 PAD 的分数仍参与了 softmax 分母。这里输入嵌入和输出权重也没有共享。

最后保持编号 53，把 B 换成 A。进程 0 的第一批内容完全一样，为什么第一次反向后的梯度却变了？回到整轮分母。B 用 $2/5$，A 用 $2/6$，差别在第一次反向之前便已经出现。

### 8.7 四个目标全在一端，梯度为什么少了一半？ {#half-on-one-side}

先看一轮批改。甲手里四道题都要计分，乙手里另外四个位置都不计分。若甲交出四题的平均分，乙交零，两个人的分数再平均一次，甲的成绩就被除以了二。按全部有效题目算，应该直接采用甲的平均分。

接下来把同一笔账用在梯度上。上面的 Lab72 有 54 个参数。为便于和[流水线实验](../../labs/microbatch-reduction#same-eight-different-split)核对，这里换用 Lab193 的十二个参数，给两个进程各放一份完整网络。每个进程领两个微批，每批两个位置。下面的分数写的是**一个位置在最终目标里占的份额**。横线表示有输入，但这个目标不计分。

先选“一端全空”和“按进程”，看下方同步后的数。保持同一批输入，把规则换成“按位置”，再读一次。

<RankShares />

“按进程”特意给没有有效目标的一端记零，仍把两个进程各算一半。这是一个对照约定。若本来就要每个目标等权，这条规则会让四个目标各占 $1/8$，总共才占一半。“按位置”让每个有效目标占 $1/4$。两种规则下，第一项梯度分别约为 −0.01524628 和 −0.03049255。比较用未舍入数，前者正好是后者的一半。

<details class="check-question"><summary>三道题在左边，一道题在右边，右边那道题能占多少？</summary>

选“三对一”。左边两批有效数是 2、1，右边是 0、1。按位置分，右边这道题是四道中的一道，占 $1/4$。按非空微批分，共有三批，它独占其中一批，得到 $1/3$。按进程分，右边独占一个进程的份额，得到 $1/2$。三种分法下没有一道题的内容被替换。

</details>

<details class="check-question"><summary>两端最后一批都没有目标，第二次反向还传了什么？</summary>

选“末批都空”。每个进程的第一批各有两个有效目标，第二批都没有。第一次前后向放在 `no_sync` 里面，第一项梯度分别约为 0.10646006 和 0.10226342，暂留在各自的副本上。第二批把一个连在计算图上的零反传，触发了整轮的同步。两端最后都得到约 0.10436174。

换到“两端全空”，两批都没有贡献可合并。程序先让两端共同数目标，然后一起跳过这轮反向。这个例子不执行参数更新。

</details>

<details class="check-question"><summary>第一次没有负数，为什么同步后会变成负数？</summary>

选“一端全空”和“按位置”。进程 0 第一次是正的，进程 1 只有零。第二次同步前，进程 0 还要加上自己的第二个微批。由同步后约 −0.03049255 的结果倒推，进程 0 两批相加约为 −0.06098511。第一批约为 0.10646006，因此后一批贡献约 −0.16744516。这里的两个本地贡献相加，和两个进程之间的平均，发生在不同位置。

</details>

上方的十二参数实验使用 PyTorch 2.7.1+cpu，与 Lab72 的 2.8.0+cpu 分开记录。这是两份完整副本使用 [PyTorch DDP](https://docs.pytorch.org/docs/2.7/generated/torch.nn.parallel.DistributedDataParallel.html) 的读数，两个进程使用 Gloo 通信。每次只改有效目标或平均规则，起始权重保持不变。下载[两份副本复算包](/labs/rank-shares/rank-shares.zip)，从解压后含 `labs` 的目录运行下面一行，就能用 Python 标准库查看各端的份额并核验全部保存结果。

~~~bash
python -B -I -S labs/193-microbatch-reduction/rank_shares.py 11110000 --check
~~~

把八位数改成 `11100001` 就是“三对一”。程序用 `local_first` 表示根据解析导数算出的本端两批之和。网页的“第一次反向后”只包含本端第一批。想亲自启动两个进程，可以按包内 `START.txt` 复跑。再到[梯度桶的带读](../../papers/ultrascale-pipeline#bucket-or-log)看另一份实现在哪里除以二。

## 9. 保存一份权重，和接着同一次训练，不是一件事

回想[检查点与训练恢复](/zh-cn/course/04-neural-networks/checkpoints-and-resume)：继续训练需要的状态比拿模型做预测更多。分布式训练又增加了“状态在哪个 rank、保存在哪个时点”的问题。

### 完整更新边界最容易说清楚

当本轮同步 backward、梯度处理和 step 全部完成，各 rank 参数与优化器状态确实一致时，可以约定一个 rank 保存公共模型及优化器状态。保存底层 `ddp.module.state_dict()` 可避免额外的 `module.` 包装前缀；恢复时仍要明确加载对象和设备。

这不是说所有信息只存一份就足够。以下状态应分开考虑：

| 状态 | 为什么需要 |
|---|---|
| 模型参数、必要 buffer、优化器历史 | 决定下一次更新的数值起点；buffer 是否跨 rank 相同要单独判断 |
| 全局更新号、scheduler、scaler | 决定学习率、精度缩放和是否推进更新 |
| 数据与分词版本、采样规则 | 决定下一批本应读什么 |
| sampler seed/epoch、各 rank 实际消费游标 | 区分同一排列的不同位置，避免重复或跳过已消费数据 |
| 各 rank 的必要 RNG 状态 | 恢复随机变换、Dropout 等后续随机行为 |
| 进程组、world size、分片及完成标记 | 说明保存包怎样对应各份状态，是否已经全部写完 |

构造时广播模型参数不会把这些状态一起广播。尤其是优化器已建立不同历史的情况，参数相同只是恢复条件的一部分。

### 如果恰好在 no_sync 中途保存呢

第一微批刚做完时，rank 0、rank 1 的梯度可能完全不同，因为还没有同步。此时只存 rank 0 的参数，没有保存任何一个 rank 的累积贡献。

要从这个位置继续，至少还要知道每 rank 的已有 grad、整个窗口分母、已经完成哪些微批、各自数据/RNG 状态，以及下一步应执行哪个同步阶段。把它当作“完整更新边界的检查点”加载，再从下一窗口开始，会丢掉已经算过的内容。

因此，本章最小实验只保存同步更新完成后的状态，不增加半窗口恢复运行。固定 54 参数、无动量 SGD、无随机数据和预取时，JSON 足以表达参数、超参数、显式空动量状态、案例 ID 与消费位置。把这些数字读回核对，能确认它们属于哪个更新；没有实际恢复再计算，就不应声称已经证明后续训练轨迹相同。

未来改变 world size，还会改变样本分配、累积方式与浮点求和顺序。“还能继续优化同一个目标”与“后续每个数逐位相同”是不同承诺。

### 失败也需要留下做过什么

这份两进程设计可以先完成两份全批参照，再启动 worker。这样若通信初始化失败，参照已发生的 2F/2B/2step 也必须保留，不能因为最终失败就写成整个任务没有计算。

各 rank 独立保存进度，父进程汇总已有参照、rank 文件与退出状态。每次边界分别登记 attempted 和 completed：函数尚未返回、已返回但保存失败、整个案例已核验，是不同状态。普通异常尽量保留当前案例已完成部分；磁盘故障、强制退出或函数尚未返回的局部数组不作完整保存保证。

已有输出目录在创建模型与进程前拒绝覆盖。只读保存验证使用 JSON、哈希和保存值算术，不从结果目录载入 Python，也不为了检查一次结果再启动两个进程重跑模型。保存来源身份是为了对应代码与输入，不是把自带清单当作能抵御任意篡改的外部证明。

## 10. 不一致时，先按错误发生的位置查

看到两边最终参数不同，不要先调学习率。先找到从哪个边界开始失去对应：

| 现象 | 先核对什么 |
|---|---|
| 构造后两 rank 参数仍不同 | 是否真的构造同一组 DDP，是否关闭 init_sync，参数注册顺序/形状是否一致，是否在构造后又单独改了参数 |
| 梯度都存在，但与全批有系统倍数差 | 本地是 sum 还是 mean，N 是否覆盖全窗口，是否多除一次 P 或微批数 |
| 不等长度才出现差异 | 是否平均了各 rank 的本地 mean，mask 是否被错误地按物理位置计数 |
| 空微批处报错，或另一 rank 一直等待 | 是否用独立零张量替代模型 loss，是否跳过了 forward/backward，collective 顺序是否一致 |
| 累积结果只剩后一个微批 | 是否在微批之间清梯度，是否提前更新参数 |
| 希望少同步，却仍看到通信 | forward 是否放进 no_sync；看到的是否是构造、buffer 或应用计数通信 |
| 两边梯度相同，参数却越走越不同 | 优化器历史、学习率、step 次数、scaler 跳步决定是否一致 |
| 保存后的“更新前”值也变了 | 是否保留了会被原地修改的对象引用，而没有制作独立数字快照 |
| 每轮样本计数对不上 | sampler 是否补齐或截尾，DataLoader 是否再次 drop_last，是否在创建 iterator 前设置 epoch |
| CPU 小例通过，却无法判断多卡是否更快 | 正确性对照没有提供吞吐或重叠证据，需要另一个固定预算的测量设计 |

这些检查不要求先构造几十种异常。把一次窗口的输入、有效数、缩放、同步前后边界和 step 记录清楚，通常已经能区分“目标变了”“通信没有按约定参与”“状态没有从同一起点开始”。

## 11. 练习：先判断平均的是谁，再动公式

### 练习 1：三个词与七个词

两个 rank 分别有 3、7 个有效目标。对于某一个参数，它们的局部损失**总和**的梯度分别是 6、28。默认 DDP 按 rank 平均。

1. 全局 token 均值的正确梯度是多少？
2. 若两边直接反向各自的局部 mean，得到多少？
3. 用 $P/N$ 缩放局部总和时，两边分别向 DDP 交出什么梯度？

<details>
<summary>展开详解</summary>

全局有效数 $N=3+7=10$，正确梯度为：

$$
g=\frac{6+28}{10}=3.4.
$$

局部 mean 的梯度分别为 $6/3=2$、$28/7=4$。DDP 再平均得到 $(2+4)/2=3$，因为它让两个 rank 同权，增加了小数据分区中每个目标的相对权重。

使用 $P/N=2/10$，两边交出的梯度分别为：

$$
\frac{2}{10}\times6=1.2,
\qquad
\frac{2}{10}\times28=5.6.
$$

默认平均后是 $(1.2+5.6)/2=3.4$。若接口只能返回局部 mean，分别乘 $2\times3/10=0.6$ 与 $2\times7/10=1.4$，结果相同。

这里比较的是同一个参数处的梯度，数据和 mask 不依赖该参数。不能把这些手给的数写成模型训练日志。

</details>

### 练习 2：空 rank 应不应该更新

两个 rank 的有效数为 5、0。rank 0 的局部损失总和对某参数的梯度是 10；rank 1 的 mask 全零，模型图仍相连。P=2，普通 SGD 学习率 0.1，参数起点均为 1。

求两边同步后的梯度和更新后的参数。若 rank 1 同步后仍强行把梯度清零，再调用 step，会发生什么？全组有效数若改为 0，又应该如何处理？

<details>
<summary>展开详解</summary>

本例全局 $N=5$。rank 0 反向标量乘 $2/5$，交出的梯度为 $10\times2/5=4$；rank 1 贡献零。DDP 平均后，两边都得到：

$$
g=\frac{4+0}{2}=2.
$$

两边都按同一规则更新：

$$
\theta'=1-0.1\times2=0.8.
$$

rank 1 没有自己的有效目标，但它保存的是共同模型副本，仍要应用合成梯度。如果同步后清掉自己的梯度，在本题无动量无衰减的 SGD 条件下，它会留在 1，立即与 rank 0 不一致。

如果全组有效数是 0，两 rank 应完成同一次计数归约后共同跳过窗口，不计算 $P/N$，不 forward/backward/step。这个行为和本题“局部空、全局不空”不同。对于有动量或衰减的优化器，不能用一次零梯度 step 冒充跳过。

</details>

### 练习 3：两个微批与错误的额外除二

采用例 A：rank 0 两个微批有效数为 3、2，rank 1 为 0、1。对于某参数，四个局部损失总和的梯度依次为 6、2、0、4。

请给出整个窗口正确梯度，说明 no_sync 应包住哪些操作。如果每个微批在 $P/N$ 缩放之后又除以微批数 2，会得到什么？

<details>
<summary>展开详解</summary>

总有效数 $N=3+2+0+1=6$，正确梯度为：

$$
g=\frac{6+2+0+4}{6}=2.
$$

系数 $P/N=1/3$。rank 0 本地积累 $(6+2)/3=8/3$，rank 1 积累 $(0+4)/3=4/3$；最终平均为：

$$
\frac12\left(\frac83+\frac43\right)=2.
$$

每个 rank 的第一个微批，forward、loss 构造和 backward 都放在 no_sync 内。第二个微批在外面完成正常 forward/backward，同步累积结果。窗口开始清梯度一次，中间不清，不提前 step，最后只更新一次。

额外再除微批数 2，所有贡献都减半，最终梯度变为 1。它改变的是整个目标的梯度尺度，不能用“这是梯度累积惯例”解释成与原目标相同。

rank 1 的第一微批是空微批，仍按图相连的零损失参加这个顺序；不能为它跳过既定 forward/backward 后还假定协议没有变化。

</details>

### 练习 4：五条记录，实际用了哪几条

数据索引为 `[0,1,2,3,4]`，两个 rank，sampler 不 shuffle。

1. `DistributedSampler(drop_last=False)` 给每个 rank 哪些索引？
2. 若本地 DataLoader 的 `batch_size=2, drop_last=True`，最终消费哪些？
3. 若关闭 DataLoader 的丢尾、使用 sampler 补齐后的全部索引，为什么评测汇总不能直接说“原五条记录的平均值”？

<details>
<summary>展开详解</summary>

Sampler 补到六个索引：`[0,1,2,3,4,0]`。按 rank 交错切片，rank 0 得到 `[0,2,4]`，rank 1 得到 `[1,3,0]`。

DataLoader 再按本地两条一批装载，丢弃末尾不足两条的批次，于是只消费 rank 0 的 `[0,2]` 和 rank 1 的 `[1,3]`。索引 4 与补出来的第二个 0 没有被消费。这个结果来自两层规则，不能单靠 sampler 的总长度推断。

若保留本地尾批并消费全部六次呈现，索引 0 计两次，其他各一次。除以六得到的是这六次呈现的平均，不是原五条独立记录同权平均。评测可事先采用无重复分配，或按全局样本 ID 明确去重再计算指标；仅平均 rank mean 不能删除重复。

训练中重复是否可以接受取决于既定取样目标，不能一概说所有补齐都错误。但报告必须说清实际呈现，而非将补齐自动解释为无效 PAD。

</details>

### 练习 5：为什么准备好了还不能发

模型有桶 A、B。rank 0 的就绪顺序是 A→B，rank 1 是 B→A。有人建议每个 rank 都立即归约自己的第一个就绪桶，以减少等待。

说明这可能破坏什么。固定桶顺序又付出了什么代价？一份 54 参数、只做一次更新的报告，能不能据此证明“25 MiB 是最优桶大小，通信与 GPU 反向充分重叠”？

<details>
<summary>展开详解</summary>

Collective 的相互对应依赖各 rank 的调用顺序和张量合同。若两边的第一次调用分别装了 A、B，即使形状恰好相同，也可能把不同参数的梯度合在一起；形状不一致则还可能报错或等待。就绪顺序不能取代共同的桶身份。

固定桶顺序让 rank 1 暂时留住已准备好的 B，等 A 能作为下一桶发出。代价是局部等待，但这样才能保证通信语义正确。调优应围绕合理分桶、计算就绪顺序和重叠机会展开，不能通过打乱各 rank 对应关系“省等待”。

那份小报告不能支持性能结论：54 参数工作量极小，只有一次更新，也没有实际 GPU trace、稳定轮次或不同桶配置的固定工作量比较。固定版本首轮还可能采用特别的桶设置，后续按实际就绪顺序重建。默认 25 MiB 是配置上限，不是该次真实桶大小、桶数或最优性证明。

CPU/Gloo 的等价结果最多支持所测输入下的参与和更新正确性，不能推出 NCCL 带宽或 GPU 执行重叠。

</details>

### 练习 6：同一权重文件，为什么接不回原训练

两 rank 使用 Adam。第一微批在 no_sync 内做完后，程序只保存了 rank 0 的模型权重。恢复时两边都加载这份权重，重新创建 Adam，再从下一窗口开始。

指出至少四种丢失的信息。若改为本章的固定无动量 SGD 小例，在完整同步更新后保存 JSON，并只读检查参数完全一致，能够声称已经验证后续恢复轨迹吗？

<details>
<summary>展开详解</summary>

首先丢掉了各 rank 已累积但未同步的梯度。其次，没有保存 Adam 一阶/二阶统计与 step 计数。还缺整个窗口的分母、已完成哪些微批和下一同步阶段，以及各 rank 的实际数据消费位置。若数据变换或模型有随机行为，还缺各 rank RNG；使用 scheduler/scaler 时，也缺它们的状态。

重新创建 Adam 不会从参数中推断以前的统计。直接跳到下一窗口则丢弃了已经做过的第一微批工作。DDP 构造广播参数也不会替这些本地状态补档。因此即使权重文件成功加载，恢复的训练过程已经改变。

本章小例在完整同步更新后保存，避开了半窗口 grad 的额外状态；普通无动量 SGD 也没有 Adam 那些非空历史。只读 JSON 能核保存参数、超参数、案例和来源对应关系，却没有执行恢复后的下一次计算，不能声称验证了后续轨迹。

准确说法是：已保存并核对这个边界的有限状态；若未来要证明恢复行为，需要另行约定后续输入与状态、对照连续运行，并计入实际新增计算。本章不为凑恢复成绩悄悄增加训练。

</details>
