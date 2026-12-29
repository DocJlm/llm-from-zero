---
id: course-activation-recompute
title: 少留一些中间结果，反向时再算回来
description: 从一笔需要中间值的导数开始，推导分段重计算的保存与计算取舍，再用两条相同更新路径理解PyTorch非重入checkpoint、早停和正确性边界。
kind: course
part: 第十二编 · 训练系统与资源核算
order: 1206
prerequisites:
  - id: course-training-step-execution
    title: 一次参数更新，程序到底做了什么
    link: /zh-cn/course/12-training-systems/training-step-execution
  - id: course-training-memory-lifecycle
    title: 为什么能加载，却不能完成一次更新
    link: /zh-cn/course/12-training-systems/training-memory-lifecycle
  - id: course-training-precision
    title: 把数存得更短，更新为什么还能积起来
    link: /zh-cn/course/12-training-systems/training-precision
related:
  - course-training-profiling
  - course-compute-and-bandwidth
  - course-moving-training-to-gpu
  - course-checkpoints-resume
goals:
  - 根据具体导数判断哪些中间信息要保存或重新计算
  - 从段入口与当前段内部两项费用推导平方根方案及其限制
  - 读懂固定PyTorch版本的non-reentrant与early_stop调用
  - 检查随机状态、闭包和可变状态是否使重建偏离原计算
  - 区分数值等价、外层保存槽、设备峰值与实际时间
code: labs/68-activation-recompute/run_lab.py
sources:
  - title: Training Deep Nets with Sublinear Memory Cost
    url: https://arxiv.org/abs/1604.06174v2
    version: v2，2016-04-22；第3—8页的依赖、分段与递归，第8—10页的测量边界
  - title: Mixed Precision Training
    url: https://arxiv.org/abs/1710.03740v3
    version: v3，2018-02-15；第3—5页，与前章的精度位置衔接
  - title: PyTorch activation checkpoint
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py
    version: v2.8.0；non-reentrant公共接口、输入保存、early_stop、RNG与context相关范围
  - title: PyTorch saved_tensors_hooks
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/graph.py#L239-L328
    version: v2.8.0；pack/unpack、引用与最内层hooks合同
---

<script setup>
import RecomputeClosure from '../../../.vitepress/theme/components/RecomputeClosure.vue'
</script>

# 少留一些中间结果，反向时再算回来

学习助手多加了几层，参数仍然能装下，可是一整批材料的前向刚结束，内存就快满了。你检查过日志，没有把每层输出都塞进列表；那些数据是反向传播还要用的。

能不能少留一点，等反向真的走到那一层，再把需要的数算出来？

可以，但要留下足够的信息，而且重算时不能换成另一个函数。这一章就沿着这两件事走：先看反向究竟缺什么，再决定在哪里留下入口、在哪里花额外计算。

上一章让部分数用更少的位表示。这一章保持本次实验的精度不变，改变中间结果的保存方式。两种方法可以配合，但需要分别核对：哪些数变短了，哪些数少存了，哪些计算又做了一次。

下载[第十二编训练系统实验包](/labs/training-systems/training-systems.zip)，从解压后包含 `labs` 的目录运行。打开 Lab68 的普通分支和重算分支，可以在同一次更新的位置比较梯度与存储。只想用 Python 标准库看懂这份记录，可以直接[复算两份并集](#storage-union-code)。

## 1. 少存一个数，反向就得知道从哪里找回来

先离开完整解码器，做一笔纸面计算。输入是 $x$，可训练权重是 $w$，依次计算：

$$
\begin{aligned}
u&=wx,\\
h&=u^2,\\
L&=\frac12(h-5)^2.
\end{aligned}
$$

$u,h$ 是中间结果，$L$ 是这道小题的损失。取 $x=1.5,w=2$，前向得到 $u=3,h=9,L=8$。

现在从损失往回走：

$$
\begin{aligned}
\frac{\partial L}{\partial h}&=h-5=4,\\
\frac{\partial h}{\partial u}&=2u=6,\\
\frac{\partial u}{\partial w}&=x=1.5.
\end{aligned}
$$

所以权重梯度是：

$$
\frac{\partial L}{\partial w}
=4\times6\times1.5=36.
$$

如果原前向把 $u=3$ 保存了，求平方的导数时直接取它。如果没有保存 $u$，但还留着 $x=1.5$ 和这次使用的 $w=2$，就能再做一次乘法，恢复 $u=3$，继续得到相同的导数。

这里多做了一次计算，换掉了一段时间里对 $u$ 的保存。对这一个标量未必值得；在模型里，一个中间表示可能有几百万个元素，取舍才会变得明显。

也别由这个例子推断“所有算子都保存输入”。指数、softmax、归一化等有不同的求导规则和实现。需要保存输入、输出还是辅助量，要看反向真正用到什么；有些参数不求梯度，其值仍可能用于把梯度传给更前面的层。这个依赖在[一次更新的执行过程](/zh-cn/course/12-training-systems/training-step-execution)中已经拆过。

### 删掉变量名，和安排重算，是两件事

写 `del u` 只是删除一个 Python 引用。如果自动求导节点还保存着所需的数据，它不会因为这个变量名不见了就自动消失。如果数据真的没有任何人保存，而反向又需要它，程序也不会自行猜测怎样重建。

因此我们需要显式安排：保留某段计算的入口，把一部分内部保存换成“以后从入口再算”。这种做法叫**激活重计算**，也常称 **activation checkpointing**。

这里的 checkpoint 是计算过程中的保留点。之前[恢复训练](/zh-cn/course/04-neural-networks/checkpoints-and-resume)所说的磁盘检查点，是把模型、优化器、随机状态等写入文件以应对中断。两个词相同，职责不同。激活重计算不会自动写训练文件，也不会让 Adam 的历史状态不再需要保存。

## 2. 把16层分成四段，反向就有地方重新出发

设有16个按顺序相连的层。第 $i$ 层把 $x_{i-1}$ 变成 $x_i$；下标只是层号，$x_0$ 是进入这条链的输入。

普通前向一路计算到 $x_{16}$，同时为反向保留所需的中间信息。另一种安排把层分成四段：

```text
保留入口         保留入口         保留入口          保留入口
  x0               x4               x8                x12
   │                │                │                 │
  层1—4   ──────→  层5—8   ──────→  层9—12  ──────→  层13—16 → loss
```

原前向仍然要算完16层，不能跳过。区别在于：段内一部分原本要留到反向的数据不再长期保存。

反向先到最后一段。从 $x_{12}$ 出发，用原来那组参数重新执行这一段所需的前向，临时留住局部反向要用的数据。完成这段反向，得到传给 $x_{12}$ 的梯度，随后继续处理前一段。

接着从 $x_8$ 重建第9—12层，再从 $x_4$、$x_0$ 依次向前。这时我们长期保留的是几个段入口，而不是所有段的全部内部数据；当前正在处理的一段仍需要局部空间。

这一过程有两个不能漏掉的条件。

第一，**所有阶段还属于同一次参数更新**。重建与求导使用的权重要与原前向对应。本章在全部反向完成后统一step；如果提前改变了后续求导或重建还会读到的权重，就不再对应原来的计算。

第二，重算没有截断跨段的梯度。最后一段传回的梯度仍要穿过更早的层。如果为了“省内存”在段入口直接 `detach()`，切断了该求导关系，前面的 Embedding 或其他层可能不再得到应有梯度，那是改变了训练，不是正确的重计算。

这套按段重建的时间线对应《Training Deep Nets with Sublinear Memory Cost》第5页的算法1。论文还讨论更一般的依赖图和执行安排；这里先用链式网络把保存与重建的关系讲清楚。[固定论文v2](https://arxiv.org/abs/1604.06174v2)

## 3. 为什么会出现“平方根内存”

先限定一个适合手算的模型：共有 $n$ 层，按链相连，每层反向所需的中间信息大小近似相同。把它们分成 $k$ 个近似等长的段。

设一个单位中间表示大小为 $s$ 字节。暂时忽略首尾常数、层内临时工作区、别名共享及参数状态，就有两项费用：

| 要留的东西 | 量级 | 为什么 |
| --- | --- | --- |
| 各段入口 | $ks$ | 每段需要一个重新出发的位置 |
| 当前段的局部数据 | $(n/k)s$ | 反向到某段时，要临时重建约 $n/k$ 层 |

于是一个解释取舍的简化账为：

$$
M_{\mathrm{middle}}(k)\approx s\left(k+\frac{n}{k}\right).
$$

$M_{\mathrm{middle}}$ 只描述这里列出的中间数据保存费用。不是任何程序的精确字节数：整数分段、边界重复和实际生命周期都会影响细节。不能一面忽略这些常数，一面把式子的结果当作某张卡上的准确峰值。

段太少，入口少，但当前段太长；段太多，段内短了，入口又多了。仍取 $n=16$：

| 段数 $k$ | 每段层数 $n/k$ | 简化费用单位 $k+n/k$ |
| ---: | ---: | ---: |
| 1 | 16 | 17 |
| 2 | 8 | 10 |
| 4 | 4 | 8 |
| 8 | 2 | 10 |
| 16 | 1 | 17 |

四段时两项各为4，合计8。这个表也说明，包得越大或切得越碎，都不保证越省。端点出现17而不是16，正是因为这份近似账还另计了入口，不能把它当成对普通路径的精确逐对象计数。

![16层等大小链的纸面分段费用：横轴为段数，绿色为入口项k，棕色为当前段n/k；不含参数和优化器状态。](/images/training-systems/recompute-segments.svg)

### 把最佳点推出来

为了先找规律，暂时把 $k$ 当作正的连续数，对括号求导：

$$
\begin{aligned}
q(k)&=k+\frac{n}{k},\\
q'(k)&=1-\frac{n}{k^2}.
\end{aligned}
$$

$q$ 是去掉单位字节 $s$ 后的费用。令一阶导数为0，得到 $k=\sqrt n$。又因为 $q''(k)=2n/k^3>0$，这里是最小点；代回得到 $q=2\sqrt n$。

所以在这些条件下，中间数据保存量随层数增长的阶从 $O(n)$ 变为 $O(\sqrt n)$。大写 $O$ 描述增长阶，忽略不随 $n$ 变化的常数；**它没有说总训练内存只剩原来的平方根**。如果层数增多的同时参数也线性增多，权重与优化器那部分仍可能按 $O(n)$ 增长。[论文第5页公式1、第6页异质层讨论](https://arxiv.org/abs/1604.06174v2)

真实的 $k$ 还必须是1到 $n$ 之间的整数。不能整除时，有的段会长一点，当前最长段接近 $\lceil n/k\rceil$；$\lceil\cdot\rceil$ 表示向上取整。实际比较需按具体分段列出大小。

### 入口和段内部，不一定一样贵

若每个入口费用为 $a$ 字节，每层局部数据平均费用为 $b$ 字节，同一简化模型变成：

$$
M(k)=ak+\frac{bn}{k}.
$$

$a,b$ 都是正数，并且只在这个简化条件下保持不变。连续最佳点满足：

$$
k_* = \sqrt{\frac{bn}{a}}.
$$

入口越贵，倾向少分几段；局部数据越贵，倾向缩短每段。最后还要限制 $1\leq k\leq n$ 并选择整数。这个式子已经足以说明，见到一个深度就直接开“每 $\sqrt n$ 层一段”，缺了费用条件。

模型里的层可能完全不等大。长上下文 attention 与一个小逐元素操作的保存费用不同；跨段跳连也可能让某个早期结果必须继续保留。一个边界若是小 view，却让更大 storage 活着，其费用还不能只按 view 的 `numel` 算。此时要回到[同点存储与别名](/zh-cn/course/12-training-systems/training-memory-lifecycle)，重新列依赖和生存期。

### 再递归，能不能存得更少

还可以对当前段继续分段，按层级重建。在特定链式条件下，原论文给出对数级保存方案；但它需要更多重建工作。若递归深度是 $O(\log n)$，每层递归合计要处理 $O(n)$ 前向工作，总前向计算可能达到 $O(n\log n)$。

因此不能把“对数级保存”与简单分段方案“约多一遍前向”的代价拼在一起。它们是不同取舍；本章的 PyTorch 实验只有一个区域，不实现这套递归调度。[论文第7—8页公式2、3](https://arxiv.org/abs/1604.06174v2)

## 4. 多做一遍前向，训练时间就多三分之一吗

只做运算量估算时，设一次原前向工作量为 $F$，原反向为 $B$。这里 $F,B$ 表示同一口径的工作量，可以按 FLOP 计，不是毫秒。

若某个分段方案合计额外重建约一遍原前向，则：

$$
\begin{aligned}
W_{\mathrm{ordinary}}&=F+B,\\
W_{\mathrm{recompute}}&\approx2F+B.
\end{aligned}
$$

$W$ 表示上述前反向工作合计，暂不含优化器等其他阶段。进一步假定 $B\approx2F$，两者的比值约为 $4F/(3F)=4/3$。

这给了一个容易理解的量级，却不是实测运行时比值。反向并非处处恰好等于两倍前向；现代 checkpoint 还可能提前停止重建。重新执行会改变算子调用、缓存与搬运，省下空间后也可能允许另一种 batch。设备上还有启动、通信和并行等待，不能用一项算术工作比直接替代它们。

原论文在历史模型和硬件上的额外时间，是其第10页图7对应条件的测量；不能转写为所有 Transformer 固定增加30%。真正比较要采用[计时章](/zh-cn/course/12-training-systems/training-profiling)的同一任务、同一边界和正确同步，另外保留正确性对照。

本章 Lab68 不计时，也不采设备峰值。它先检查更基本的一步：少保存以后，算出的这次更新还对应原来的目标吗？

## 5. 在PyTorch里包住两层，先把边界写清楚

我们沿用1936参数小解码器：两个 Transformer Block，宽度8，两个头，FFN宽度32。输入已经查过 token 与位置表，进入两个 Block 的张量形状为 `[2,4,8]`。

把两层放进同一个函数，称为一个 region，也就是准备重算的区域。下面是 **Lab68 计算部分的简化摘录**：已有固定模型 `model`、CPU整数输入 `ids`，省略观察器、记录与文件保存；不是另一份独立训练入口。

```python
from torch.utils.checkpoint import checkpoint, set_checkpoint_early_stop

def region(value):
    for block in model.blocks:
        value = block(value)
    return value

boundary_input = model.embed(ids)
with set_checkpoint_early_stop(True):
    block_output = checkpoint(
        region, boundary_input,
        use_reentrant=False,
        preserve_rng_state=True,
        determinism_check="default",
        debug=False,
    )
logits = model.head(model.final_norm(block_output))
```

Embedding 在区域前；最后的归一化和输出头在区域后。两个 Block 的输入输出形状都为 `[2,4,8]`，最后 `logits` 为 `[2,4,7]`。region 没有把边界输入 detach 掉，所以反向仍可以通过它回到 Embedding 参数。

普通路线直接写 `block_output = region(boundary_input)`，其余计算和目标不变。这样才能将差异明确放在保存与重建方式上。

### non-reentrant在这里指哪一条实现

本章固定 PyTorch 2.8.0，显式传 `use_reentrant=False`，选择非重入实现。它记录原前向的 autograd 依赖，再用内部保存与解包机制安排需要时的重建；不是把整个区域永久放进 `no_grad`，也不是切断它的梯度。

它仍要留下区域输入和管理信息。某些区域内部原本要交给反向的张量，会由内部的占位记录管理，反向需要时再重建。参数、梯度、优化器、外部变量仍持有的张量，不会自动被清掉。[公共接口](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L343-L501)、[输入保存与占位机制](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L777-L838)

另一种 reentrant 实现有不同的图记录、输入输出和反向接口条件。这里不让同一个例子在两者间隐式切换；读别人的代码时先看这个参数，不要只认出 `checkpoint` 函数名就认为行为一致。

### early_stop为什么可能让函数尾部不执行

反向需要的是相应的中间信息，不一定要再次把整个 Python 函数完整跑到 `return`。非重入实现开启 early_stop 后，收集够这次重算所需的信息，就可能提前结束重建。

因此一个区域可能在原前向“进入一次、正常返回一次”，在反向又“进入一次”，却没有第二次正常返回标记。这个差别本身不能证明计算失败，更不能根据两次进入就说完整前向执行了两遍。

固定2.8接口使用上面独立的 `set_checkpoint_early_stop(True)` 上下文，包住原前向调用即可。这里没有给 `checkpoint` 传 `early_stop=True` 关键字，不能把其他版本的调用方式直接混进来。[开关与作用时机](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L738-L765)、[内部提前结束](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1060-L1106)

不要依赖区域尾部顺便做一次“必须发生”的业务动作。写文件、推进数据游标、累计训练步数，应该放在明确的一次更新边界，不能藏在一个可能再次执行且提前结束的区域里。

## 6. 重建时，还是原来那个函数吗

输入相同、参数相同，是起点。但函数还可能依赖随机数、外部变量和会被修改的状态。

### 随机mask也参与了这一次求导

用一个不运行的纸面函数看随机性：

$$
f(w,x;m)=mwx,\qquad
\frac{\partial f}{\partial w}=mx.
$$

$m$ 是本次抽到的0或1，$x$ 是输入，$w$ 是权重。这个例子只解释固定 mask 对导数的作用，没有包含实际倒置 Dropout 的缩放。

取 $x=2$。原前向抽到 $m=1$，对应导数是2；如果重建时用另一个 $m'=0$，它描述的就是另一条随机计算路径，导数为0。正确重建要与原先的随机选择对上，不能只说“两次都调用了 Dropout”。两次也可能巧合抽到相同 mask，一次偶然相同并不能验证所有随机情况。

`preserve_rng_state=True` 就服务于相关随机状态的保存与恢复。固定2.8非重入路径保存 CPU RNG，并处理一种由位置参数中的张量推断出的非CPU设备类型的相关 RNG；不是自动备份所有设备和所有随机源。重建在相应的恢复上下文里执行，退出后再恢复外部 RNG 的进展。[RNG推断与保存](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L97-L201)、[重建时的恢复](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1498-L1569)

Python `random`、NumPy、自建 `torch.Generator`、区域内临时迁移到未覆盖设备上的随机操作，都不能由这个参数一概保证。接口接受关键字参数，也不意味着设备推断自动覆盖任意藏在关键字或外部对象里的设备。本章把边界张量作为位置参数传入，使用CPU、无Dropout的固定模型；它的结果不能承担多设备随机重放的证明。

### 闭包里换了东西，形状可能一点没变

Python 函数可以使用定义它时外面的变量，这种引用关系叫闭包。例如区域内部读外部系数 $c$，算 $u=cx$ 后再平方。原前向用 $c=2$，反向前把它改成3，即使输入形状不变，重算已经换了数学关系。

具体自动求导实现可能报错，也可能把旧图与新的中间值混在一起；不能期待任何变化都能由默认检查发现。不要在前向与反向之间改区域依赖的参数、输入或外部数值。

还有一个容易写错的循环：逐层创建 `lambda x: block(x)`，却让这些函数捕获同一个随后不断变化的 `block` 变量。等反向需要调用时，它可能已经指向最后一层。Lab68直接在一个稳定函数里遍历固定的 `model.blocks`，没有这类延迟捕获。

### 两次平方都是 9，梯度还能反号吗？ {#closure-replay}

先把上面的闭包缩成一个能手算的例子。取 $x=1.5$，函数从外面读系数 $c=2$，先算 $u=cx=3$，再算 $y=u^2=9$。现在求的是 **$y$ 对输入 $x$ 的导数**。平方这一层传回 $2u=6$，乘法这一层再乘 2，得到 12。

只改一行，在前向结束后、调用反向之前把 $c$ 设成 $-2$。如果用新系数把整道题从头算一遍，$u$ 是 $-3$，平方还是 9，导数是 $2\times(-3)\times(-2)=12$。可是在重计算里，整道题并没有从头换掉。

<RecomputeClosure />

先关掉提前停止，选“−2”。你会看到两次平方都得到 9。重建送回的是 $u=-3$，平方的反向因此给出 $-6$。接下来仍沿**原先的乘法**往回走，乘的是 2，最后得到 $-12$。它既不符合原函数，也不符合从头使用新系数的函数。

再选“3”。把新函数独立求导会得到 $2\times4.5\times3=27$，沿原图却得到 $2\times4.5\times2=18$。打开提前停止，最后一条“平方后”记录消失了，错误梯度仍在。改变执行到哪里，解决不了两次读取的值不同。

<details class="check-question">
<summary>用 PyTorch 2.8 在 CPU 上重现这六种情况</summary>

把下面的代码保存为 `closure_replay.py`，运行 `python -B -X utf8 closure_replay.py`。最后一行把 `True` 改成 `False` 再运行一次。每行依次给出重算系数、原输出、输入梯度和实际追加的事件。每次都新建输入，不跨次累积梯度。

```python
import torch
from torch.utils.checkpoint import checkpoint, set_checkpoint_early_stop

def try_again(next_c, early):
    c = 2
    events = []
    x = torch.tensor(1.5, dtype=torch.float64, requires_grad=True)

    def region(v):
        u = c * v
        events.append(("乘完", float(u.detach())))
        y = u.square()
        events.append(("平方后", float(y.detach())))
        return y

    with set_checkpoint_early_stop(early):
        y = checkpoint(region, x, use_reentrant=False,
                       preserve_rng_state=True, determinism_check="default")
    c = next_c
    y.backward()
    return float(y.detach()), float(x.grad), events

for c in (2, 3, -2):
    print(c, try_again(c, True))
```

这里故意换了一个 Python 数，张量的形状、类型和设备没有变。实验采用 PyTorch 2.8.0 的 CPU 非重入实现，不做优化器更新。观察列表只记数值，不参与计算。不要靠改动闭包来控制重建，实际使用时应让两次读到相同的系数，例如把固定的数作为显式参数传入。这段反例与下文的 Lab68 分开运行。

</details>

### 多执行一次的副作用，不会自行回滚

有些模块会更新 buffer，例如训练态 BatchNorm 的运行统计。区域如果在重建时再次修改它们，即使当前输出看起来接近，留下的状态也可能不同。其他副作用还包括增加全局计数、写缓存、读走下一份数据。

保存 RNG 不负责撤销这些变化；early_stop 又可能让副作用只执行到某一处。因此最容易开始的区域，是固定参数、固定输入、没有数据消费和可变业务状态的一段 Tensor 计算。需要有状态模块时，必须单独定义其原前向与重建语义，再对照状态；不能只检查 loss。

### 精度上下文也要对应

上一章讲过 autocast 会影响所选运算精度。固定实现会捕获并在重建时设置相应的 autocast 状态；这不等于增加一套主权重，也不替任意自定义精度逻辑证明正确。

`context_fn` 可以提供原前向与重建各用的两个上下文。它是一个控制接口，不能把两次计算随意改成不同语义后仍假定导数相同。本章不传它，使用默认空上下文，也没有开启 autocast 或编译。[autocast与context实现](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1481-L1542)

## 7. 没报错，为什么还得比较梯度

参数名 `determinism_check` 很容易让人误以为“开启后就逐值证明了结果完全相同”。固定2.8的默认检查主要比较保存张量的 shape、dtype、device，内部还核对相应保存结构与数量。

这些条件有用，但两张形状、精度、设备相同的表，数值完全可以不同。这个检查也没有替你把普通路径的所有梯度算一遍，再与 checkpoint 路径逐元素比较。[元数据字段](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1042-L1053)、[结构匹配](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L840-L908)

因此小机制对照至少要让两路使用相同的初值、输入、目标和所需随机状态，再检查：

- 原前向的输出与 loss。
- 所有应当参与求导的参数梯度，包括区域前的 Embedding。
- 同样一次优化器更新后的参数和历史状态。
- 需要保持的 buffer、随机状态及实际调用次数。

不能先跑普通路径更新一次，再在同一个已更新模型上跑 checkpoint 路径，最后把差值归到重计算。保存初态也不能只换一个 `state_dict` 变量名；用于对照的 Tensor 副本应独立，不跟着第一条路径改变。

比较还要指定数值标准。CPU float64、固定原实现有利于看清小例子的误差；换精度、并行或内核后，要按任务需求预先定义可接受误差，不能看到差异后临时放宽门槛。一次小对照回答的是这些条件下的计算关系，长期训练质量仍需另有评测。

## 8. Lab68：同一批8个目标，各更新一次

[Lab68代码](https://github.com/DocJlm/llm-from-zero/tree/main/labs/68-activation-recompute)复用 Lab28 模型定义。它使用与本编开头相同的七个符号，输入与目标为：

```text
ids     = [[0, 1, 3, 4],
           [0, 2, 3, 4]]
targets = [[1, 3, 4, 6],
           [2, 3, 4, 6]]
```

输入与目标形状都为 `[2,4]`，目标已经错位一次；没有PAD，loss是8个目标的平均交叉熵。Embedding输出 `[2,4,8]`，经过两个Block仍为这个形状，输出头得到 `[2,4,7]`。

固定Python3.12、PyTorch2.8.0+cpu，CPU float64、算子内线程数为1，初始化种子为20261206。原模型先按默认FP32初始化，再转换成float64；两条路径都从同一份独立初态恢复。它没有Dropout或BatchNorm，AdamW学习率0.001，betas为(0.9,0.95)，eps为1e-8，weight decay为0，关闭foreach、fused、AMSGrad与capturable。

普通路径与checkpoint路径**各做一次原前向、loss、backward和更新**，合计两次更新、16次有效目标呈现。重建不再增加一份监督loss，也不额外调用优化器。材料重复使用，不构成新的16条独立样本或学习能力测试。

比较覆盖所有29个参数对象、1936个参数元素，包含token与位置Embedding梯度。没有对整数ID求导，也没有保留 `boundary_input` 的逐位置梯度，不能声称已经测了后者。

### 一次forward结束，看哪些外层保存仍能找到

两路都在原前向和loss外层装一对 `saved_tensors_hooks`。如前面的内存章，pack返回与原数据共享storage的detached包装，记录器只留元信息和该返回对象的弱引用。包装由自动求导保存；记录器自身不长期抓住Tensor数据。

F观察点固定在loss产生、外层hook上下文退出之后，backward和输出证据clone之前。两条路径此时都持有边界输入、Block输出、logits与loss。先观察，再复制数值证据，避免某一路先多存一堆报告副本。

但这里比普通模型多了一层条件：**同一时刻只有最内层的一对 saved hooks 生效。** checkpoint内部有自己的保存占位与重建hooks，它们会遮盖外层观察器。[固定hooks合同](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/autograd/graph.py#L239-L328)、[checkpoint内部hooks](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/utils/checkpoint.py#L1060-L1173)

因此，外层看到的是区域外的保存，以及输入保存器交给外层的边界或管理张量；它看不到所有内部占位对象，更没有采集重建时全部临时空间。外层槽减少，不能读成“内部什么都不留”。

报告分开保存三类数：

| 字段 | 含义 |
| --- | --- |
| `historical_slot_count`、`historical_logical_bytes` | 原前向期间外层登记过多少槽，逐槽元素载荷相加多少；可能重复storage |
| `reachable_slot_count`、`reachable_logical_bytes` | F时还能通过这些packed弱引用访问的槽及其元素载荷和 |
| `reachable_storage_bytes`、`storage_groups` | F时对仍可达对象按设备、storage地址与容量去重后的集合，以及同点别名 |

容量为0的管理张量也可以占一个槽，但多个空对象的零地址不构成共享数据证据。某个包装死亡，也不证明它曾指向的storage没有别的持有者。参数、输入等本来就可能与保存槽共享数据，不能全部算作额外激活。

这里只称“F时外层packed可达存储集合”，不称CPU进程占用、GPU allocated/reserved或峰值。当前实验也没有做计时，不能将字节差换成速度收益。

### 怎么读这份实验

若要自行生成记录，在仓库根目录使用上述固定环境，并选择全新输出目录：

```bash
python -B -X utf8 labs/68-activation-recompute/run_lab.py --output labs/68-activation-recompute/results/my-recompute
```

入口拒绝覆盖已有目录，不下载模型。它将固定来源、初态和两路的原始Tensor证据一同保存。`report.json`记实际完成数、阶段事件、F观察、检查与成功文件身份；`run-start.json`只是启动时状态，不能代替结束报告。

在解压后能看见 `labs` 的目录，把下面的代码保存为 `read_recompute.py`，运行 `python -X utf8 read_recompute.py`。这一步只读已有报告。先看第一行，随书记录开头是 `complete True`。再看最后八行，逐项核对检查名和结果。

```python
import json
from pathlib import Path

folder = Path("labs/68-activation-recompute/results/reference-v1")
report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
print(report["status"], report["complete"], report["actual_counts"])
for name, arm in report["arms"].items():
    print(name, arm["counts"])
    print("region events:", arm["region_events"])
    sample = arm["observation"]["at_F"]
    print("F slots:", sample["reachable_slot_count"])
    print("F storage bytes:", sample["reachable_storage_bytes"])
for check in report["checks"]:
    print(check["name"], check["passed"])
```

先确认是否完整，再看检查和数值。源代码里写了检查，并不代表某份运行已经通过。如果失败发生在保存阶段，也不能把已完成的更新说成没发生。

特别是 `optimizer.step()` 若中途抛错，attempted为1、completed为0，只表示调用没有完整返回；部分参数或状态可能已经改变。应保留失败与已完成量，不能直接在这个未知状态上自动重试。

### 这次实际保留下来的证据

随书[参考报告 report.json](https://github.com/DocJlm/llm-from-zero/blob/main/labs/68-activation-recompute/results/reference-v1/report.json)完整结束，8类检查全部通过。实际两次原前向、两次loss、两次backward、两次更新，共16次有效目标呈现，没有额外的更新后验证前向。

两条路径的logits和loss、全部29个参数梯度，以及一步后的参数、optimizer与buffer比较组，最大绝对差都为0。报告中的逐Tensor精确相等检查也通过；两路都确实改变了参数，每个参与更新对象的Adam计数都到了1。CPU随机状态和buffer在本次规定边界保持一致。

这支持的是当前CPU float64、固定输入与无随机模块下，两条路线得到相同的这一次更新。没有更新后的新loss，也没有泛化评测，因而不能改写成“重计算提升了训练质量”。

F时点记录如下，字节按对应字段的定义计算：

| 路线 | 历史保存槽 | F时可达槽 | 可达槽逻辑载荷/字节 | F时去重storage/字节 |
| --- | ---: | ---: | ---: | ---: |
| 普通 | 63 | 63 | 34568 | 33096 |
| checkpoint | 15 | 15 | 3304 | 2856 |

本次两路所有历史packed槽在F都仍可达，所以各自历史载荷与可达载荷相等；这不是对其他运行的保证。checkpoint的槽号2是一个容量为0的管理张量，槽号从0开始。它仍算一个槽，不给存储贡献字节。

实际重建日志更能说明early_stop的含义。两路原前向都完整进入、返回两个Block；普通路径反向没有再次进入region，checkpoint反向留下了：

```text
region进入
  Block 0进入
  Block 0正常返回
  Block 1进入
```

没有追加Block 1与region的正常返回标记，但整个backward与更新完成，数值比较也通过。也就是说，进入第二个Block以后，所需保存信息已足以让这次重建提前结束；不能把日志补写成“两层完整又算一遍”。实际两路合计3次region进入、6次Block进入，它们是调用入口计数，不是运算量或时间。

### 少了 30,240 字节，哪部分还在模型里？ {#storage-overlap}

如果把普通路径的 33,096 减去重算路径的 2,856，能不能在显存预算里直接减掉 30,240 字节？

先挑一组容易查的数。打开普通路径的 `observation.at_F.storage_groups`，找到包含槽 8 的那一组。它有 1,536 字节，`also_named_by` 一栏写着 `parameter.blocks.0.attention.qkv.weight`。这行告诉你，前向为反向保留了一份权重引用，模型也一直拿着这份权重。切换到重算路径，外层保存槽里找不到这个名字了。再查同一时点的 `named_objects`，权重仍在。

还有另一种重复。普通路径的槽 12 和槽 14 形状分别为 `[2,2,4,4]` 和 `[4,4,4]`。两个槽各有 64 个双精度数，逐槽相加是 1,024 字节，查存储组却只有一份 512 字节。**先把槽按底层存储合并，再看每组还被谁持有。**

| F 时点外层可达的非空存储组 | 普通路径（字节） | 重算路径（字节） |
| --- | ---: | ---: |
| 还由两个 Block 的参数持有 | 12,800 | 0 |
| 还由其他命名对象持有 | 1,728 | 1,728 |
| 没在命名清单里找到 | 18,568 | 1,128 |
| 合计 | 33,096 | 2,856 |

表里第一行的 0 表示**外层记录与这些参数重叠的字节数**为零。两路模型都保留了权重。第二行包括输入编号和目标各 64 字节、区域入口和出口各 512 字节、末尾归一化的两个参数各 64 字节，以及输出头权重 448 字节。

现在把明确持有的对象也算进来。两路的命名清单各自覆盖 17,224 字节。表的前两行已经包含在清单中，只需补上第三行。

- 普通路径得到 17,224 + 18,568 = **35,792** 字节。
- 重算路径得到 17,224 + 1,128 = **18,352** 字节。

两份并集相差 **17,440 字节**。原来的 30,240 里有 12,800 来自与 Block 参数重叠的部分。剩下的 17,440 也只能说明这两个清单合起来相差多少。清单没列出所有持有者，外层还看不到区域内的全部记录，反向重建时的临时空间更不在这个时点里。要谈显存峰值，仍须沿完整更新过程测量。

<details class="check-question">
<summary>第 1202 节只列出 16,200 字节，为什么合并后也是 35,792？</summary>

回到[第 1202 节的重叠账](/zh-cn/course/12-training-systems/training-memory-lifecycle#一个实际的重叠账)，把观察时点选为“第 1 步 · 前向与损失结束”。先读出共用的 13,504 字节。

Lab68 把区域入口 `boundary_input` 和出口 `block_output` 也单独列了名字。它们各有 512 字节，已经能通过普通路径的槽 3 和槽 53 找到。多列两个名字，明确持有的容量增加 1,024，共用部分也增加 1,024，合并时恰好抵消。

试着把两份记录分别算一遍。Lab66 是 16,200 + 33,096 − 13,504。Lab68 普通路径是 17,224 + 33,096 − 14,528。比较的是各自报告里的形状、槽号、共享关系和容量。两个实验分别运行，不能跨报告用地址认定是同一块内存。

</details>

#### 在实验包里复算两份并集 {#storage-union-code}

在解压后能看见 `labs` 的目录新建 `check_union.py`。先用 `named_objects` 建一张表，再把外层仍可达的每个槽补进来。同一路径的同一时点，设备、存储起始地址、容量都相同就只记一次。这里的地址来自底层存储，容量为零的槽不参与合并。

```python
import json
from pathlib import Path

folder = Path("labs/68-activation-recompute/results/reference-v1")
report = json.loads((folder / "report.json").read_text(encoding="utf-8"))

def storages(rows):
    return {
        (r["device"], r["storage_data_ptr"], r["storage_nbytes"])
        for r in rows if r["storage_nbytes"] > 0
    }

def size(groups):
    return sum(capacity for device, address, capacity in groups)

for name in ("ordinary", "checkpoint"):
    sample = report["arms"][name]["observation"]["at_F"]
    named = storages(sample["named_objects"])
    packed = storages(sample["reachable_slots"])
    print(name, size(named), size(packed), size(named & packed),
          size(packed - named), size(named | packed))
```

执行 `python -X utf8 check_union.py`。每行的五个数依次是命名清单、外层保存、两边共用、仅在外层找到、合并去重。集合运算符 `&` 取两边都有的组，`-` 去掉右边也有的组，`|` 合并两边。

```text
ordinary 17224 33096 14528 18568 35792
checkpoint 17224 2856 1728 1128 18352
```

把 `size(packed - named)` 换成 `size(named - packed)` 再跑一次。普通路径会得到 2,696，重算路径会得到 15,496。相差的 12,800 字节又出现了，这次是在模型还持有、外层却没有登记的那一边。

## 9. 选择哪一段，先看你想减少的那一项

如果最主要的是Adam状态，包更多checkpoint不会消除这些历史表。如果保存的中间结果占了很大一部分，才进一步寻找合适区域：它的输入需要留多大，内部原本要存多少，重新执行成本又是多少。

也要检查程序是不是自己把节省空间的机会抵消了。例如把每层输出追加到列表里供稍后打印，即使内部保存策略改变，那个列表仍会持有Tensor。写 `output.detach()` 再追加也仍可能保留storage；只需要标量或统计时，应按实际需求记录。

区域粒度影响边界保存与重建费用。每个小算子都包一次，可能带来很多入口与管理成本；把整个大模型包成一段，又可能在反向重建时需要很大的局部空间。等层链的式子提供思路，具体模块还需按真实shape、别名和依赖选择。

重计算也可以与混合精度或梯度累积配合，但不能把不同改动的收益和风险混在一起：精度影响表示与运算，累积影响一次更新如何分批，重计算影响反向所需信息如何取得。它们仍须共享正确的有效目标分母和参数更新边界。历史混合精度方案中的工作副本与主权重条件，见[前章](/zh-cn/course/12-training-systems/training-precision)及[固定论文第3—5页](https://arxiv.org/abs/1710.03740v3)。

遇到问题时，可以顺着下面的线索排查：

| 现象 | 先核对 |
| --- | --- |
| 输出接近，梯度却不同 | 原前向与重建的参数、随机状态、精度上下文和闭包是否相同 |
| Embedding没有梯度 | 是否把边界输入detach了，或关闭了仍需训练区域的梯度路径 |
| 默认检查没报错，训练状态却变了 | buffer、副作用及逐值梯度对照；默认检查不逐值比较 |
| region多进入一次，却没有对应返回 | 是否在backward阶段，early_stop是否提前结束；保留实际事件 |
| 外层保存槽少了，显存仍不足 | 常驻状态、外部Tensor引用、重建局部空间和真正分配器峰值 |
| 更新未完成，却打算直接重试step | 是否已有部分参数/状态变化；先保留失败并回到有定义的恢复点 |

以后要测GPU节省量，应保持任务、精度与更新边界可比，分别检查首步和已有优化器状态的后续步，正确设置峰值统计与同步。CPU外层hook集合没有提供这些设备读数；也不能凭一次小更新的数值相等就宣布大规模训练质量和速度已经验证。

## 练习：留下什么，重算什么

### 1. 重建找回一个中间值，导数还能接上吗

设 $x=2,w=1$，仍按 $u=wx,h=u^2$ 计算，但本题损失改为 $L=\frac12(h-1)^2$。求前向结果、权重梯度和输入梯度。如果只保留 $x,w$ 来恢复 $u$，能否得到同样的导数？如果把 $u$ detach再计算后续loss，又改变了什么？

<details>
<summary>展开详解</summary>

前向为 $u=2,h=4,L=4.5$。依次得到 $\partial L/\partial h=3$、$\partial h/\partial u=4$，所以传到 $u$ 的梯度为12。

再乘 $\partial u/\partial w=x=2$，权重梯度为24；乘 $\partial u/\partial x=w=1$，输入梯度为12。

保留相同的 $x,w$ 可以重建 $u=2$，在保持同一求导关系的安排下得到相同结果。detach则切断通往原 $u$ 上游的自动求导联系。若它是唯一通路，原权重不会从这份loss收到梯度；即使后来让detached副本自己求梯度，也不会自动接回原来的 $w$。数值刚好相同不代表梯度路径相同。

</details>

### 2. 64层怎样得到平方根，而不是总内存除以8

考虑等大小链，$n=64$，每单位中间数据为2MiB。采用 $M=s(k+n/k)$ 这份简化账，分别算 $k=4,8,16$。普通路径的中间数据项按 $ns$ 记。若另有固定256MiB状态，并假定它与这些中间项同时存在、不重叠，简化总账如何变化？

<details>
<summary>展开详解</summary>

$k=4$时是 $2(4+16)=40$ MiB；$k=8$时是 $2(8+8)=32$ MiB；$k=16$时又是 $2(16+4)=40$ MiB。连续最佳点 $\sqrt{64}=8$ 恰好是整数。

普通中间项为 $64\times2=128$ MiB，最佳分段项在这个模型里为32MiB。它的比值是4，不是8；$O(\sqrt n)$的写法省略了系数，不能把增长阶当这道题的准确比例。

加上题设固定状态，总账从384MiB变为288MiB，差96MiB，下降25%。不能把整个384MiB按中间项比例除以4。题目明确给了同时存在和不重叠条件；真实程序还须检查实际时序、workspace、别名及分配器统计，这些纸面数不是峰值测量。

</details>

### 3. 入口比较贵，最佳段数还等于平方根吗

设 $n=36$，每个段入口费用为 $a=4$ 个单位，每层局部数据费用为 $b=1$ 个单位。按 $M(k)=ak+bn/k$ 求连续最佳点，并比较整数 $k=3$ 与 $k=6$。本题都能整除，不计额外边界常数。

<details>
<summary>展开详解</summary>

一阶导数为 $4-36/k^2$，令其为0，得 $k=3$。二阶导数为 $72/k^3>0$，因此是连续最小点。

$M(3)=4\times3+36/3=24$；$M(6)=4\times6+36/6=30$。简单照搬 $\sqrt{36}=6$ 会忽略入口更贵这一条件。

一般公式是 $\sqrt{bn/a}$，之后还需限制在合法范围并选整数。若层大小、跨段依赖或storage关系改变，连这份加法模型也要重新核对，不能只换进一个平均字节数就宣布最优。

</details>

### 4. 多一遍前向，为什么不能直接报1.33倍时间

设按同一运算计数口径，原前向为 $F=100$ 单位，反向为 $B=200$ 单位，暂不含更新等其他阶段。某种重计算方案额外前向恰好为100单位。求工作量比，并说明哪些条件还没回答墙钟时间。若early_stop使额外工作只有60单位，这个工作量比又是多少？

<details>
<summary>展开详解</summary>

第一种原工作为300，新工作为400，比为 $4/3\approx1.33$。它是所列运算工作的比，不是时间实测。

真实耗时还受搬运、调用与同步、并行重叠、缓存、具体运算路径及其他阶段影响。还要确认改变保存方式是否带来其他开销，任务和计时边界是否保持一致。

若额外工作为60，新工作为360，比为1.2。这道题明确给了60；实际不能用“少了一个return标记”推算出这个数字。region或Block进入次数不足以准确计数完整算子工作，也不能据此推出时间。

</details>

### 5. 两个保存槽，共用一份数据，能说省了多少吗

某个F时点有三个可达槽：槽A逻辑载荷64字节、槽B为32字节，两者共用同一份64字节storage；槽C容量与载荷都为0。历史还登记过槽D，但它的packed包装此时已死亡。A的storage也由模型参数持有。请给出可达槽数、逻辑载荷和去重storage容量，并说明为何不能把这个容量称为额外激活或释放量。

<details>
<summary>展开详解</summary>

可达槽为A、B、C，共3个。逻辑载荷和为96字节，非空storage去重后为64字节。C仍是一个管理槽，但空对象共同的零地址不提供共享数据证据；它贡献0字节。

D不能凭历史地址加入本时点并集，也不能仅因其包装死亡就断言底层数据已释放。A、B共用的64字节还由模型参数持有，所以不能全记为额外激活，即使保存槽以后消失，模型也可能继续持有它。

此外，题目只给外层可达对象，没覆盖所有内部holder、临时工作区和其他引用。结果既不是完整活跃内存，也不是设备allocated/reserved或峰值。两个时点的这类集合差，不能无条件翻译成实际释放量。

</details>

### 6. 这份“checkpoint验证报告”还缺什么

报告写：“两路shape相同，default determinism_check没报错；checkpoint区间进入两次，因此完整前向多跑一次。我们在普通路径更新后直接运行checkpoint路径，loss不同但仍可判定正确。模型没有Dropout，所以也证明preserve_rng可以恢复所有随机源。”请逐项改正，并说明若step中途报错、completed为0，能否原地直接重试。

<details>
<summary>展开详解</summary>

形状和默认检查不足以证明逐值正确。应从独立保存的同一初值、输入和相关状态开始，比较原输出、loss、全部参数梯度以及同样一次更新后的参数与optimizer状态。第二路不能从第一路已更新的模型继续，否则先比较到的是不同起点。

区间额外进入可能在early_stop下提前结束；不能由进入数宣布完整重跑，更不能换算准确FLOPs或时间。应保留进入/正常返回的阶段记录。

无Dropout模型没有覆盖随机mask重放；preserve_rng的覆盖也受具体CPU/设备状态路径限制，不自动保存Python random、NumPy、自建generator或任意buffer。需要随机与可变状态时另作有明确边界的验证。

step的completed为0只说明调用未完整返回，不保证参数或optimizer状态完全未变。应保存异常和真实完成量，回到有定义的恢复点或明确失败处理方案，不能在可能部分更新的对象上盲目再执行一次。

</details>
