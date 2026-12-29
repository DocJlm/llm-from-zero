---
id: course-pipeline-parallel-training
title: 把不同层放到不同设备，为什么仍有空等
description: 跟着一批数据穿过四段模型，推导fill-drain与同步1F1B的依赖、保存状态和更新边界，再分清异步旧权重、气泡分母与真实系统限制。
kind: course
part: 第十二编 · 训练系统与资源核算
order: 1213
prerequisites:
  - id: course-activation-recompute
    title: 少留一些中间结果，反向时再算回来
    link: /zh-cn/course/12-training-systems/activation-recompute
  - id: course-distributed-collectives
    title: 多个进程怎样交换结果
    link: /zh-cn/course/12-training-systems/distributed-collectives
  - id: course-tensor-sequence-context-parallel
    title: 一层太宽，怎样拆开算同一个结果
    link: /zh-cn/course/12-training-systems/tensor-sequence-context-parallel
related:
  - course-data-parallel-training
  - paper-ultrascale-pipeline
  - lab-microbatch-reduction
  - course-sharded-training-state
  - course-training-memory-lifecycle
  - course-training-profiling
goals:
  - 解释切层与切microbatch分别改变什么，以及边界上为何要发送激活和返回梯度
  - 从本地队列与跨stage依赖理解fill-drain、同步1F1B和flush
  - 推导指定条件下的气泡比例、在途状态峰值和负载不均的限制
  - 分清同步累积、weight stashing、vertical sync与旧梯度的更新语义
  - 核对有效token分母、参数更新、重计算和真实张量持有的边界
  - 设计四张有独立检查的时间图，并说明它们不能证明的真实系统性质
sources:
  - title: GPipe — Easy Scaling with Micro-Batch Pipeline Parallelism
    url: https://arxiv.org/abs/1811.06965v5
    version: 2019-07-25；固定v5页内题名，同步累积、切批与重计算；网页题名存在版本差别
  - title: Efficient Large-Scale Language Model Training on GPU Clusters Using Megatron-LM
    url: https://arxiv.org/abs/2104.04473v5
    version: 2021-08-23；同步flush、1F1B、气泡分母、interleaving与通信条件
  - title: PipeDream — Fast and Efficient Pipeline Parallel DNN Training
    url: https://arxiv.org/abs/1806.03377v1
    version: 2018-06-08；原始1F1B、weight stashing与vertical sync，不自动并入后续会议版本
  - title: PyTorch pipeline schedules
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/pipelining/schedules.py
    version: PyTorch 2.8固定提交；单stage构造/step、GPipe及1F1B采用范围
  - title: PyTorch pipeline stage
    url: https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/pipelining/stage.py
    version: PyTorch 2.8固定提交；forward/backward缓存、状态清理与scale_grads采用范围
---

<script setup>
import PipelineLive from '../../../.vitepress/theme/components/PipelineLive.vue'
import { withBase } from 'vitepress'
</script>

# 把不同层放到不同设备，为什么仍有空等

学习助手有很多层，一张卡放不下。把前四分之一放到第一张卡，下一段放到第二张，直到第四张，看起来每张只用管原来的四分之一。

但第一张卡算完前，第二张还没有输入。第四张做完以后，梯度又要一段段传回来。只有一批数据在路上时，四张卡并不能同时忙起来。

可以再送进去一小批：第二张处理前一批时，第一张处理后一批。很快，每张卡面前都出现两类工作——新数据的前向，以及旧数据的反向。先做哪一个，决定等待多久，也决定要留多少中间结果。

这就是这一章要处理的问题。前一章把同一层的张量拆开算；这里把模型按层分成几段，再安排不同数据经过这些段的时间。参数什么时候更新，要另说清楚，不能只看图里是不是在交替 F 和 B。

下载[第十二编训练系统实验包](/labs/training-systems/training-systems.zip)，从解压后包含 `labs` 的目录运行。Lab75 的 `results/reference-v1/timeline.html` 可以离线打开，看同一阶段上的前向和反向怎样错开。

## 1. 分开模型，再分开一批数据

先把两个动作分开。

**切模型。** 沿计算顺序把层分成四段，编号 0、1、2、3。每段叫一个 stage，本文先让一个 stage 占一个设备。它保有这段的参数和计算职责，不像 DDP 那样每个设备都有完整模型，也不像状态分片那样仅仅分开保存状态。

**切数据批。** 一次准备更新参数的数据，可以有 32 条序列。将其分成八份，每份四条，就是八个 microbatch。每份仍要经过全部四段模型，只是出发时间不同。

这两种切法都不是把一条长序列切成八段独立注意力。上下文切分属于前一章的 CP；这里先沿样本批的维度切，每条序列的模型计算保留完整依赖。

| 对象 | 本章的含义 | 不能混成什么 |
| --- | --- | --- |
| stage | 连续的一段模型计算 | 一份完整模型的数据副本 |
| microbatch | 一次同步更新窗口内的一小份数据 | 一次独立 optimizer step |
| 更新窗口 | 所有这些 microbatch 共同贡献一次更新 | 每个 stage 各自随时更新 |
| F(s,m) | stage s 对 microbatch m 的前向 | 一次完整模型前向 |
| B(s,m) | 对应 stage、microbatch 的完整反向 | 一个新的数据批 |

本文的同步方案在整个窗口中保持参数版本不变。八个 microbatch 做完反向，梯度准备好后，才让各段的参数共同进入下一个逻辑版本。实际进程不必在同一个 CPU 时钟指令上同时调用 `step`，但下一窗口的计算不能混用前后两个逻辑版本。

## 2. 层的边界上，到底传什么

让第一段得到的表示叫 $H_0$，第二段输出叫 $H_1$，依此类推。对任意 stage $s$，可写成：

$$
H_s=f_s(H_{s-1};\theta_s).
$$

$f_s$ 是这一段的计算，$\theta_s$ 是这一段的参数，$H_{s-1}$ 是它需要的输入。第一段的输入记作 $H_{-1}=X$，来自训练数据；最后一段的输出用于计算损失。

前向时，stage 0 将 $H_0$ 发给 stage 1，后者继续计算。发送的是边界激活，并不需要为每个 microbatch 把这一段全部参数也传过去。

反向时方向相反。stage 1 算出“损失对 $H_0$ 的梯度”，将它返回 stage 0。stage 0 用这个上游梯度和本地前向保存的信息，继续算自己的参数梯度及更早输入的梯度。

```text
前向：数据 → stage 0 ──H0──> stage 1 ──H1──> stage 2 ──H2──> stage 3 → loss
反向：     stage 0 <─dH0── stage 1 <─dH1── stage 2 <─dH2── stage 3
```

若把边界张量暂时看成展平的向量，链式法则是：

$$
\begin{aligned}
g_s&=\frac{\partial L}{\partial H_s},\\
g_{s-1}&=
\left(\frac{\partial H_s}{\partial H_{s-1}}\right)^Tg_s,\\
\nabla_{\theta_s}L&=
\left(\frac{\partial H_s}{\partial\theta_s}\right)^Tg_s.
\end{aligned}
$$

$g_s$ 是后面传来的梯度；$g_{s-1}$ 要传给前面；参数梯度留在负责相应参数的地方参与更新。实现不需要真的构造这两张巨大 Jacobian 矩阵，自动微分计算的是它们与上游梯度的乘积。

这解释了为什么边界两边必须对上 **microbatch 编号、shape、dtype 和计算位置**。一个形状完全相同的梯度，如果属于另一批数据，照样算错。实际点对点通信还要匹配发送和接收，处理 buffer 的可用时刻；单有这张箭头图不能保证协议不死锁。

若一处普通边界保存一个 `[b,S,h]` 张量，精度占 $q$ 字节，则一份完整载荷为：

$$
bShq\ \text{字节}.
$$

$b$ 是 microbatch 的样本数，$S$ 是参与该稠密张量的序长，$h$ 是隐藏宽。只有梯度布局、精度也相同时，返回的对应梯度才同样是这个载荷。分片、压缩、padding 或多输出会改变它；字节数也不能直接当作通信耗时。

把[Llama 3 的并行分工](/zh-cn/papers/llama-3#_4-16384张卡怎样一起工作)画成一张座位图。选一处层与层的交界，先确认两层是否在同一段，再看同一段还用了几台设备。只有弄清这两层分工，才能决定一份激活值是整份送走，还是已经拆开。

## 3. 先把前向做完，再把反向做完

现在用四个 stage、八个 microbatch。只讨论各 stage 先做什么，不急着填开始时间。

最容易安排的一种顺序是：

```text
每个 stage：F0 F1 F2 F3 F4 F5 F6 F7 B0 B1 B2 B3 B4 B5 B6 B7
```

第一张卡做 F1 时，第二张可以做 F0；第三张随后接到 F0。多批数据逐级进入，设备慢慢忙起来，所以叫 fill，填充。前向都走完以后，反向逐级返回，最后排空，叫 drain。这类安排常称 **fill-drain**。

本文选择后向编号升序。固定 PyTorch 2.8 的 `ScheduleGPipe` 正是先用一个升序循环做前向，再用一个升序循环做后向。有些论文图采用别的后向顺序，不能只看“GPipe”这个名字，就把两种图的每一格当成相同。[固定 ScheduleGPipe](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/pipelining/schedules.py#L601-L723)

### 本地排好了，还要等邻居

队列第一项到了，并不表示它已经可以开始：

- F(s,m) 需要前一 stage 的 F(s−1,m) 完成，第一段除外。
- B(s,m) 需要本地 F(s,m) 完成，还需要后一段的 B(s+1,m) 完成，最后一段除外。
- 同一设备不能同时做两项本章定义的 F/B 工作，所以还要等本地上一项结束。

最后一段在自己的前向全部完成后才能开始 B0。更前面的段又要等反向传到自己。因此空闲格有不同原因：有的在等待输入，有的在等待返回的梯度，有的是本地队列有意把某项工作排在后面。

### 保存状态会越积越多

stage 0 做完 F0，不能立刻丢掉反向要用的信息，因为 B0 还没回来。等它继续做到 F7 时，八个 microbatch 都留下了待用状态。

这不等于要保留八份模型参数。同步窗口内参数固定，参数可以共用；需要分别记住的是每批数据对应的中间计算状态。重计算能减少其中一部分保存量，后面再拆这笔账。[GPipe v5 第 3–4 页](https://arxiv.org/pdf/1811.06965v5)

## 4. 旧数据能反向了，就先腾出它的状态

第一批数据已经走到最后一段时，前面的 stage 不必等所有新前向都做完。只要依赖满足，就可以让一个旧 microbatch 先做反向，再放进一个新前向。

这形成了 **1F1B**：稳态中交替做一次前向和一次反向。两个动作通常属于不同 microbatch，而不是拿同一批数据在每段立即 F 后 B。

本文固定的完整本地队列是：

```text
stage 0: F0 F1 F2 F3 B0 F4 B1 F5 B2 F6 B3 F7 B4 B5 B6 B7
stage 1: F0 F1 F2 B0 F3 B1 F4 B2 F5 B3 F6 B4 F7 B5 B6 B7
stage 2: F0 F1 B0 F2 B1 F3 B2 F4 B3 F5 B4 F6 B5 F7 B6 B7
stage 3: F0 B0 F1 B1 F2 B2 F3 B3 F4 B4 F5 B5 F6 B6 F7 B7
```

### 前面为什么先多做几次 F

最后一段做完 F0 就能从 loss 开始 B0；第一段却要等后面几段都做完相应工作。启动时，越靠前，通常越能先放入更多新 microbatch。

在这份固定 PyTorch 2.8 顺序里，stage $s$ 的 warmup 数是：

$$
w_s=\min(M,P-s).
$$

$M$ 是 microbatch 数，$P$ 是 stage 数，$s$ 从 0 开始。本例 $M=8$、$P=4$，所以先做的 F 数为 4、3、2、1。随后进入“先 B、还有新 F 就再做一个 F”的循环；前向发完后，剩余 B 构成 cooldown，排空尾部。[固定 Schedule1F1B](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/pipelining/schedules.py#L725-L868)

你也可能见到“先 warmup $P-s-1$ 次，接下来先 F 再 B”的写法。它把交替区间前的那次 F 算到了另一段，完整队列可以相同。比较实现时应对照整条队列，不能只看 warmup 那个数字。

所选 2.8 单 stage 调度接口还在构造时要求 $M\ge P$。上式里出现 `min`，不表示这个接口已经支持任意少量 microbatch；本例八批、四段满足它的条件。

### 交替不是立即更新

本章采用**同步 1F1B**。B0 完成以后，其梯度参与本窗口累积，参数还不更新。后面 microbatch 的前向仍使用本窗口的原参数。

等全部 B 完成，再结束这一窗口，推进一次参数版本。这个让流水线完成当前窗口、与下一版本隔开的边界，常称 **flush**。它保留同步更新的条件，也让窗口开头和结尾仍有空等。[Megatron 2021 第 3–4 页](https://arxiv.org/pdf/2104.04473v5)

所以，1F1B 首先改变的是工作顺序。至于何时更新、是否保留旧版本，需要另看调度所配的训练规则。

## 5. 少留了几批状态，不代表一定更快

先指定一个能纸面算清的时间模型：

- 四个 stage 的每次 F 都用 1 个抽象单位，每次 B 都用 2 个。
- 通信耗时为 0，不争链路；每个 stage 的计算串行。
- 八个 microbatch，沿上面两条固定顺序尽早开始。
- 不含重计算、额外输出整理、梯度通信或优化器耗时。

这里的“单位”不叫秒，也没有测量 GPU。

### Fill-drain 的 33 从哪里来

第一批前向穿过四段，要用四个 F 时间。此后最后一段每隔一个 F 时间完成下一批，八批前向的末尾在：

$$
(M+P-1)t_F.
$$

$t_F$ 是每段一次前向的耗时。反向以对应方式排空，需 $(M+P-1)t_B$，其中 $t_B$ 是每段一次反向耗时。因此：

$$
T=(M+P-1)(t_F+t_B).
$$

代入本例，就是 $11\times3=33$。每个设备真正做的工作为：

$$
W=M(t_F+t_B)=8\times3=24.
$$

差出的 9 是这个设备在本窗口中的总空闲。它不是额外执行了九次运算，而是在等依赖或启动、排空。

### 同步 1F1B 在这组条件下也为 33

交替顺序更早完成一些 B，减少在途状态；但它没有删除启动与排空所必需的路径。在上面的均衡条件下，所选同步 1F1B 的总长度同样是 33。这里不能画一张更紧凑的图，就宣称它必然缩短一次更新。[Megatron 2021 第 4 页的非交错调度比较](https://arxiv.org/pdf/2104.04473v5)

也可以直接沿队列推：前三段先把第一批前向传过来，末段的 F0 从时刻 3 开始，再用 1 做 F、用 2 做 B，所以末段 B0 在 6 结束。按本例 warmup 安排，后续输入能赶上末段下一轮工作，末段每增加一批再用 $1+2=3$。

某批 B 从末段返回 stage $s$，还要经过 $3-s$ 段，每段用 2。本例本地队列也恰好允许这些 B 及时开始，因此可将结束时刻写成 $6+3m+2(3-s)$。令 $E_B(s,m)$ 表示这个时刻：

$$
E_B(s,m)=12-2s+3m.
$$

最后一项 B(0,7) 结束于 33。这个式子只属于已固定的四段、八批、指定时长与本地顺序；它不是一个拿来预测非均衡设备的公式。第 11 节说明怎样用独立前驱关系检查已保存的事件结果，而不是从预期 33 倒填时间图。

### “气泡比例”有两种分母

若用理想忙时作分母：

$$
\frac{T-W}{W}=\frac{P-1}{M}.
$$

若问实际窗口中有多少时间空闲：

$$
\frac{T-W}{T}=\frac{P-1}{M+P-1}.
$$

本例分别是 $9/24=3/8$ 与 $9/33=3/11$。前者不是“实际时间中有 37.5% 在空等”；实际时间占比要用后者。Megatron 2021 的相关 bubble ratio 使用理想计算时间分母，GPipe 的相应表达采用总时间分母，引用时要把分母带过来。[Megatron 2021 第 4–5 页](https://arxiv.org/pdf/2104.04473v5)、[GPipe v5 第 4 页](https://arxiv.org/pdf/1811.06965v5)

增加 $M$ 能在这个简化式中摊薄启动排空，但还要问你怎样增加它。固定总 batch 时，microbatch 变小，矩阵乘法利用率可能下降；固定 microbatch 大小时，总 batch 变大，又改变优化与数据预算。公式不能替你消除这两个代价。

## 6. 在途数量，怎样变成一笔可核对的状态账

先约定一份简化保存状态：本 stage 的 F 开始时申请，匹配的 B 完成时释放。对 stage $s$ 的 microbatch $m$，寿命是：

$$
[F_{\mathrm{start}}(s,m),\ B_{\mathrm{end}}(s,m)).
$$

右端不包含在内，所以旧 B 结束和新 F 开始恰在同一时刻时，旧项已经释放。这个约定方便画状态账，不声称真实 autograd 在 F 的第一条指令就分配完全部保存张量。

### 只看队列，也能先推上限

fill-drain 要先做完八次 F，才开始本地任何 B。因此每段都可能同时留着八份。

1F1B 先做 $w_s$ 次 F，峰值达到 $w_s$；之后先完成一个 B、再做一个新 F，数量先减一再补一，不会超过它。最后只有 B，数量逐步归零。本例峰值为：

| stage | fill-drain 的在途峰值 | 同步 1F1B 的在途峰值 |
| ---: | ---: | ---: |
| 0 | 8 | 4 |
| 1 | 8 | 3 |
| 2 | 8 | 2 |
| 3 | 8 | 1 |

现在人为声明四段每个 microbatch 保存 64、48、32、16 B。逐段乘以自己的在途数，得到以下**指定状态载荷**：

| stage | 每批载荷 | fill-drain 峰值 | 同步 1F1B 峰值 |
| ---: | ---: | ---: | ---: |
| 0 | 64 B | 512 B | 256 B |
| 1 | 48 B | 384 B | 144 B |
| 2 | 32 B | 256 B | 64 B |
| 3 | 16 B | 128 B | 16 B |

这些不是某种模型的显存成绩。它们不含参数、参数梯度、优化器、发送/接收 buffer、输出返回、allocator 与算子暂存。真实分区还会使每批保存量随层、序长、checkpoint 方式而变。[状态生命周期](/zh-cn/course/12-training-systems/training-memory-lifecycle)仍然是完整核算的依据。

### 同一个时刻，谁还留着微批 0？ {#live-microbatches}

选“均衡 · 1F1B”，把时刻调到 11，盯住阶段 0。它手里的四份状态属于微批 0、1、2、3。向右走一格，格子总数没有变，编号变了。

<PipelineLive />

时刻 12，阶段 0 的 B0 刚结束，F4 开始。微批 0 的保存区间是 $[0,12)$，微批 4 的保存区间是 $[12,24)$。两个区间挨着，但没有相交。把时刻 12 归给两边，就会误数成五份。

保持时刻 12，改为“均衡 · 先填后排”。现在四个阶段各有八份，合计 1280 B。原先 1F1B 的同一时刻只有 480 B。两张图都到时刻 33 才结束，所以这里比较出的是保留量的差别。想沿着某次前向或反向追查它在等谁，可以看[第 11.5 节的完整时间图](#full-timeline)。

### `pop` 一个字典项，不等于张量立即消失

固定 PyTorch 实现用 `fwd_cache[microbatch_id]` 留前向输出与输入引用。反向开始时从字典 `pop` 出来，随后局部变量和 autograd 还会使用它们。因此不能把 `pop` 那一行当作设备内存已经释放的时刻。[forward 保存](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/pipelining/stage.py#L676-L742)、[backward 取回与使用](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/pipelining/stage.py#L744-L848)

最后一段还要保留输出供调用者合并。源码尝试将可原地 detach 的输出去掉 autograd 关联，view 有额外限制；这再次说明“每批一个槽”不是全部真实存储。

### 重计算与调度在改变不同的量

1F1B 减少的是同时待反向的 microbatch 数；重计算减少的是每批必须长时间保存的内部张量，两者可以配合。

例如只留一段的输入和必要状态，反向到来时重新执行其中的前向，重建所需中间结果。这样每批留得少了，但 B 周围增加重放工作，原先 F=1、B=2 的假设就可能不再成立。不能把“开启 checkpoint”只画成内存下降，时间图仍原封不动。[重计算一章](/zh-cn/course/12-training-systems/activation-recompute)

重放也要处理 dropout 随机流、可变状态和副作用。GPipe 将重计算作为容量方法的重要部分；本文四图设计没有把它混入固定耗时，也不据此复现论文全部内存结论。[GPipe v5 第 3–4 页](https://arxiv.org/pdf/1811.06965v5)

## 7. 梯度积累对了，才能在末尾更新

假设本窗口第 $m$ 个 microbatch 有 $N_m$ 个有效预测 token，它们的损失和为 $S_m(\theta)$。希望每个有效 token 权重相同，就应先定义：

$$
\begin{aligned}
N&=\sum_{m=0}^{M-1}N_m,\\
L(\theta)&=\frac{1}{N}\sum_{m=0}^{M-1}S_m(\theta).
\end{aligned}
$$

这里 $\theta$ 是本窗口保持不变的完整参数，$N$ 是整个窗口的有效 token 数，不是 microbatch 数，也不是 stage 数。于是：

$$
\nabla L(\theta)=\sum_m\frac{1}{N}\nabla S_m(\theta).
$$

只要每批反向使用自己的 $S_m/N$，参数梯度累积后就是所需贡献之和。stage 只是分开计算这些参数的不同坐标，不会凭空多出四份独立数据；不能因为有四段，就把同一份有效 token 总数再加四遍。

### 先各取 mean，再除 M，不总是这个目标

若先使用各批 $S_m/N_m$，再把八份梯度平均，得到的是“每个 microbatch 等权”。只有 $N_m$ 相等，或显式补上正确权重，才对应上述 token 等权目标。

序列条数相同也不够：padding、只对回答部分计分、不同长度，都会改变 $N_m$。零有效 token 的 microbatch 不该计算除零的本地 mean；全窗口分母必须按明确定义处理。这与 [DDP 的全局分母](/zh-cn/course/12-training-systems/data-parallel-training)是同一个目标问题；混合 DP 时，还要把其梯度平均和全局 token 数一起核对。

### PyTorch 的 schedule.step 不会替你做 optimizer.step

固定 2.8 的 `PipelineScheduleSingle.step` 清理流水线运行状态、拆数据、运行 microbatch 并合并最终输出。它没有调用优化器。它清掉接收输入叶子的梯度，也不等于已经对模型参数执行 `optimizer.zero_grad()`。[单 stage step](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/pipelining/schedules.py#L445-L552)、[状态清理](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/pipelining/stage.py#L503-L520)

此外，所选 schedule 默认 `scale_grads=True`，在所有后向后把参数梯度除以 microbatch 数。如果 loss 已经用 $S_m/N$ 归一化，就不应再无条件除一次 $M$。[梯度缩放](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/distributed/pipelining/stage.py#L567-L581)

下面只展示这一接口关系，前提是 stage、通信、输入与返回标量损失和的 `token_loss_sum` 已经正确准备；它不是一个完整多进程启动程序。这里没有 DP，`window_token_count` 是这个窗口的正有效 token 总数。

```python
from torch.distributed.pipelining.schedules import Schedule1F1B

def schedule_for_window(stage, token_loss_sum, window_token_count):
    if window_token_count <= 0:
        raise ValueError("本窗口必须有有效预测 token")

    def loss_fn(output, target):
        return token_loss_sum(output, target) / window_token_count

    return Schedule1F1B(
        stage,
        n_microbatches=8,
        loss_fn=loss_fn,
        scale_grads=False,
    )

def run_window(schedule, optimizer, stage_inputs, stage_target=None):
    optimizer.zero_grad(set_to_none=True)
    schedule.step(*stage_inputs, target=stage_target)
    # 此处所有 microbatch 的反向与该 schedule 的梯度处理已经结束。
    # 若有梯度裁剪，应按完整逻辑梯度的约定在更新前完成。
    optimizer.step()
```

只有最后一段实际从 loss 开始反向，其余段接收下游梯度；各段仍要以匹配的 microbatch 和窗口调用 schedule。一个逻辑模型更新包含各 stage 对本段参数各自做一次本地 `optimizer.step()`。

实际长期训练可以复用已初始化的 schedule，并安全更新每窗口的归一化上下文，不必照着这个结构片段每次重建对象。AMP、跨 stage 全局范数裁剪、DP 组合和容错需要各自实现，这个片段没有验证它们。

### 同步更新也有等价条件

固定参数、正确分母只是必要部分。将一批数据切开，还可能改变：

- **跨样本运算。** BatchNorm 若使用 microbatch 统计，和完整 batch 的均值、方差不同。GPipe 原文专门讨论了这个问题。仅逐 token 特征归一化的 LayerNorm 没有同样的样本批统计依赖，但仍需核实际归一化轴。
- **随机性。** dropout 改变调用大小和先后，可能改变每个逻辑 token 得到的随机 mask。给进程相同 seed 不自动保证逐坐标相同；重计算又需要恢复恰当的随机状态。
- **累加次序。** 浮点加法不满足严格结合律，梯度累积顺序与通信归约次序变化，可能留下数值差异。
- **共享参数与额外连接。** 输入 embedding 与输出头若共享权重，跨 stage 的贡献必须回到同一个逻辑参数并正确更新；非相邻 skip connection 也增加依赖和传输。

因此可以在明确条件下讨论同一个数学目标，不能无条件承诺和未切分程序逐位一致。[GPipe v5 第 3、8–9 页](https://arxiv.org/pdf/1811.06965v5)

### 日志相同，还能怎样核对两段的梯度？ {#pipeline-direction}

让两个阶段各拿一块权重。四个微批里，有效位置从左到右写成 `01 01 11 01`。最后一段可以按五个有效位置分，也可以让四个非空微批各占四分之一。前一段看不到标签，却会收到从后一段传回来的梯度。

<details class="check-question"><summary>只换前后向排程，第一段的第一项梯度会从正数变成负数吗？</summary>

在这次两进程的小实验里，按位置平均时，两种排程分别算出的第一项梯度都约为 0.013116。按微批平均时，两种排程都约为 −0.009171。换号跟着权重分配走。前两批各只有一个有效位置，第三批有两个。按位置平均时第三批合计占 $2/5$，按微批平均时它只占 $1/4$。

在[两种平均的练习](../../labs/microbatch-reduction#one-weight-two-ways)中选择“例甲”，再把下拉框换到第一段第一行第一列，就能对回这两个数。

</details>

## 8. 原始 PipeDream 的 1F1B，为什么还要保存旧权重

2018 年的 PipeDream v1 也使用 1F1B，但它追求连续推进的流水，不按本章每个同步窗口 flush 后才统一更新的规则工作。原文把数据单位叫 minibatch；不要把这个词直接替换成“我们窗口内的 microbatch”，然后默认更新次数相同。[PipeDream v1 第 7–9 页](https://arxiv.org/pdf/1806.03377v1)

问题随之改变了。某批数据在 stage 0 做前向时用的参数，等它反向回到 stage 0，可能已经被其他批次更新过。

### Weight stashing：先让本地前后向配套

假设某批前向用了这段的旧参数，并保存了中间结果。如果反向改读最新参数，一般不再是原来那次前向对应的梯度。

**Weight stashing** 的做法是留下该批前向使用的参数版本，反向时配套使用。它解决的是：同一批数据在同一个 stage 的 F/B 是否使用同版参数。

但这还没有保证跨 stage 版本相同。一批数据经过第一段后，第二段可能已更新得更多；它在不同段看到的参数片，仍可能来自不同更新时刻。

### Vertical sync：再让跨段版本身份对齐

**Vertical sync** 给这批数据携带一个统一版本身份，后续 stage 使用这个版本对应的本地参数片。这样，跨段前后向可以对应同一个旧的完整参数向量。

旧，仍然是旧。梯度算好时，当前参数可能又变了。跨段版本配套没有让梯度自动变成在最新参数处计算的梯度。

| 条件 | 处理的问题 | 没有因此得到的保证 |
| --- | --- | --- |
| 本地 weight stashing | 一批数据在一段的前后向配套 | 各段使用同一全局版本 |
| 再加 vertical sync | 各段使用同一旧版本身份 | 这个旧版本就是施加梯度时的最新版本 |
| 同步窗口末更新 | 本窗口各贡献使用固定参数，完成后统一更新 | 自动满足 loss 分母、随机性和所有算子等价条件 |

所读 v1 的默认实验只开 weight stashing，没有开 vertical sync，脚注给出其当时实验观察和元数据代价。不能写成“原始 PipeDream 默认保证全网同一版本”，也不能把后续 SOSP 2019 或其他 PipeDream 变体的行为自动补进这个版本。[PipeDream v1 第 8 页 §3.4 与脚注 4](https://arxiv.org/pdf/1806.03377v1)

<details>
<summary>深入：版本配套了，为什么还不等于同步更新</summary>

把当前参数记为 $\theta^{(k)}$，学习率为 $\eta$，第 $k$ 次更新所对应数据目标的梯度函数记为 $g_k$。同步更新使用：

$$
\theta^{(k+1)}=\theta^{(k)}-\eta g_k(\theta^{(k)}).
$$

若梯度在较早版本 $\theta^{(k-d)}$ 上计算，却施加到当前参数，就成为：

$$
\theta^{(k+1)}=\theta^{(k)}-\eta g_k(\theta^{(k-d)}).
$$

$d$ 表示这里明确定义的版本差，不是直接照抄某篇文章的 stage 数。只要梯度随参数变化，两式就不应被当成同一更新轨迹。vertical sync 能让第二式里的旧参数是一个跨 stage 一致的完整向量，却没有把括号中的旧版本换成当前版本。

只做 stashing 时，原论文还允许不同 stage 对应不同旧时刻的参数片；这又比第二式多了一层版本差异。

PipeDream v1 在相关段落使用过与 BSP 语义相同的较强措辞，同时写出的更新式仍是旧版本梯度作用于当前权重。本章采用它明确展示的版本机制，不据一句概括推出与现代同步 flush 逐次 SGD 严格相同。比较时至少要固定数据单位、batch、更新次数、梯度来源版本和施加版本。[原文第 8 页](https://arxiv.org/pdf/1806.03377v1)

保存旧版本还有容量代价：有些批次尚未反向结束，它们要用的旧参数不能立即丢。同步窗口内所有 microbatch 共用固定参数，与这种多版本保存是不同的状态账。本文的四张同步模拟图不创建旧权重，也不测试异步训练收敛。

</details>

同一行平均损失，还能对应两种梯度。[Ultra-Scale Playbook 流水线带读](../../papers/ultrascale-pipeline#logged-and-backward)对照了手册排程和 Picotron 原函数；[两进程微批实验](../../labs/microbatch-reduction#pick-the-denominator)可以改有效目标数，追踪每一份传回的梯度。

## 9. 一段变慢，会让别的设备也等着

刚才每段耗时相同，所以能写出整齐的 33。真实模型按“层数四等分”，却未必按工作量四等分。

靠前有 embedding，靠后可能有大词表输出层；不同 block 的注意力、MoE、上下文长度和 checkpoint 方式也会改变代价。边界张量很大时，通信会改变可开始时刻。没有工作的设备，可能正等最慢的一段。

实验第二组只改变一个假设：stage 1 的每次 F 从 1 变成 2，B 从 2 变成 4。其他段不变。这表示该段被分到了更多工作，不是测出某种硬件比另一种慢一倍。

此时不能继续套“所有段共同的 $t_F,t_B$”。应分别列每段忙时：

$$
W_s=M(t_{F,s}+t_{B,s}).
$$

$t_{F,s}$、$t_{B,s}$ 是第 $s$ 段的指定时间。任何这样的串行设备安排都至少需要：

$$
T\ge\max_s W_s.
$$

这只是下界：还没加上先后依赖造成的启动、排空或等待。实际 $T$ 由完整队列与依赖决定，不是把各段忙时简单平均。

如果将来得到一份完整事件记录，单设备利用率与总空闲分别为：

$$
\begin{aligned}
u_s&=\frac{W_s}{T},\\
I_{\mathrm{all}}&=PT-\sum_sW_s.
\end{aligned}
$$

$u_s$ 是设备 $s$ 的忙时比例；$I_{\mathrm{all}}$ 的单位是“设备数乘抽象时间”。不要把它当成一次更新又额外等待的墙钟时间。

分区时需要同时看计算、保存状态和边界传输。早期 PipeDream 就用层级 profile、激活大小与通信假设选择分区，甚至允许复制某些 stage；那是另一套布局与成本模型，不是只改这四张图里的一个调度按钮。[PipeDream v1 第 5–7 页](https://arxiv.org/pdf/1806.03377v1)

## 10. 再细分 stage，会换来什么

### Interleaving：每张设备不只接一段

还可以把每个设备负责的层再拆成多个小段，让同一设备按安排处理不同位置的小段。物理设备数没变，逻辑 stage 更多，这类安排常称 interleaved pipeline，交错流水。

例如四张设备各有两个模型片段时，数据走完第一轮四个片段后，还要按模型顺序进入后四个。调度要照顾这些虚拟 stage 的先后，而不能把八段同时看成八张独立设备。

Megatron 2021 分析过一种均衡情形：每张设备的原工作均匀分成 $v$ 份，单个小段更短，理想启动排空代价约变为原来的 $1/v$。若 $t_F,t_B$ 仍表示该设备原先整段的一次 F/B 工作量，则其理想 bubble 时间可写为：

$$
T_{\mathrm{bubble}}\approx
\frac{P-1}{v}(t_F+t_B).
$$

这里假设均衡分块、相应调度成立、通信可以按论文模型处理。它不是给任何一个 `v` 都保证线性改善的性能公式。更细的片段带来更多边界通信，论文相应分析里通信频次随 $v$ 增加；其具体实现还要求 microbatch 数是流水线并行度的整数倍，不能写成所有未来实现的统一限制。[Megatron 2021 第 4–5 页](https://arxiv.org/pdf/2104.04473v5)

本章实验不实现 interleaving，也不增加第五张图来暗示它已验证。读者应先把一个 stage 的依赖和状态留清楚，再决定是否需要复杂调度。

### TP 与 PP 的通信发生在不同位置

[上一章的 TP](/zh-cn/course/12-training-systems/tensor-sequence-context-parallel)在同一层内部把计算分给多张设备，需要按层交换部分结果。PP 则在模型片段之间传递边界激活与返回梯度。两者可以组合：一个 stage 内部使用 TP，多组这样的 stage 按层构成 PP。

但组合后要重新看 tensor layout。若 stage 内 TP rank 都持有同一份边界激活，让每个 rank 都完整发给下一段会产生重复传输。Megatron 2021 描述过先分散跨边界发送、在接收端再 gather 的做法，以利用不同互联的特点。这里减少某条跨节点链路上的载荷，不等于整对 stage 无需通信或每层 all-reduce 都消失了。[Megatron 2021 第 7 页](https://arxiv.org/pdf/2104.04473v5)

是否把 TP 留在节点内、PP 跨节点，要看矩阵规模、拓扑、带宽和边界大小。论文中的 Selene 集群经验提供设计理由，不是所有设备的固定部署答案。性能结论仍要接[恰当的测量边界](/zh-cn/course/12-training-systems/training-profiling)。

## 11. 生成四张时间图，再逐项检查

配套实验75按下面的固定输入生成四张时间图，并保留全部事件与检查结果。实验不创建模型，F/B只是有依赖和指定时长的事件标签；横轴是抽象时间，不能当作GPU实测秒。

### 11.1 固定输入与范围

```python
pipeline_input = {
    "stage_count": 4,
    "microbatch_count": 8,
    "schedules": ["fill_drain_fifo_backward", "synchronous_1f1b"],
    "cases": [
        {
            "id": "balanced",
            "forward_duration": [1, 1, 1, 1],
            "backward_duration": [2, 2, 2, 2],
        },
        {
            "id": "slow_stage_1",
            "forward_duration": [1, 2, 1, 1],
            "backward_duration": [2, 4, 2, 2],
        },
    ],
    "communication_duration": 0,
    "saved_activation_bytes_per_microbatch_by_stage": [64, 48, 32, 16],
}
```

两种顺序乘两组耗时，共四条时间线。每条有 $4\times8=32$ 个 F 标签和 32 个 B 标签，总预算为 256 个事件；不是 256 次神经网络调用。

没有非零网络时延、链路争用、重计算、预取、共享参数、跨样本算子、DP/TP、interleaving、异步权重、随机输入或 `sleep`。不把等待函数当 GPU 模拟计时器。

### 11.2 候选怎样推进事件

每个 stage 先由规则生成本地队列。调度器只查看队头，设备空闲且前驱全部完成才启动，不能跳过阻塞项去挑别的工作。

维护一个抽象时刻 $t$，按以下流程推进：

```text
先完成所有 end == t 的事件，释放设备与匹配 B 的保存状态
再查看各 stage 的队头，启动所有依赖满足、设备空闲的事件
若仍有工作且当前无法继续启动，跳到运行事件的最早结束时刻
若还有未完成工作，却没有任何运行事件，记录依赖阻塞并停止
64 项事件全完成、运行集合为空，才能结束这张图
```

时长严格为正，所以同一时刻刚启动的一项不会立刻完成并供另一段使用。所有结束先处理、所有开始后处理，和半开生命周期一致。

特别注意：队列被取空不等于工作已经完成。最后一个 B 仍在运行时，不能记总时长、清空状态或标记更新。

### 11.3 独立检查不再模拟四遍

候选一次生成一条图，独立检查只读这条图的事件记录。它不用候选的队列生成 helper，而用第 3、4 节的固定字面顺序重建前驱。

设 $\operatorname{Pred}(e)$ 为事件 $e$ 的必要前驱集合。对每项核：

$$
\begin{aligned}
\operatorname{start}(e)
&=\max_{p\in\operatorname{Pred}(e)}\operatorname{end}(p),\\
\operatorname{end}(e)
&=\operatorname{start}(e)+\operatorname{duration}(e).
\end{aligned}
$$

没有前驱时，第一式右侧按 0 处理。前驱必须由 stage、microbatch、phase 与固定队列独立得出，不能只信结果里自报的列表。

第一式比“开始不早于前驱结束”更严格：它还能发现没有解释的多余空等。它检查的是**固定队列下尽早开始**，不宣称这条队列在所有可能安排中最优。检查已有整数关系不再启动第二个时钟或生成第二份时间线。

还要逐项核这些对象：

| 对象 | 必须检查的关系 |
| --- | --- |
| 事件身份 | 全部 64 个合法 `(stage,microbatch,phase)` 各一次，没有重复、缺失或额外项 |
| 时间与资源 | 非负整数时刻、指定正 duration、本 stage 区间不重叠、依赖与本地顺序正确 |
| 保存状态 | 由每个 F_start/B_end 独立构造区间，核每个变化时点、逐段峰值和结束归零 |
| 逻辑版本 | 全部事件使用版本 0，所有 32 个 B 完成后只有一个版本 1 边界标记 |
| 统计 | T、逐段 W、W/T、总忙时及总空闲，分母与单位明确 |

均衡 case 的纸面预期为 T=33、每段忙 24、空闲 9；两种队列的在途峰值如第 6 节。候选必须从实际生成的事件和状态得出这些量，不能拿预期常数填回结果。

非均衡 case 不预填总时间，不能从均衡公式冒推一个“实测”数字。独立检查仍能用前驱关系检验其保存结果，并从这些结果计算统计。

### 11.4 保存、失败和展示

运行前新建结果目录，已有目录就拒绝覆盖。保存输入 JSON 原字节、源码 SHA、Python 版本、调度名字与实际计数。

每张图开始先记 attempted，再逐项保留开始/完成事件。若第三张失败，前两张的结果、第三张已走到的阶段和队列位置都要留下；不能自动重跑后只保留最后一次成功，也不能把未完成图的耗时记成零。

完整 JSON 保存事件、前驱、状态区间、统计与独立检查细项。HTML 时间图只展示这些已经保存并核对的数组，能切换四组设计、查看 stage、microbatch、F/B、依赖与抽象时间；切换页面不重新运行调度。

只读 verify 检查既有文件的身份、结构与保存关系，不导入调度器、不推进时钟、不产生新图。它与首次生成时的独立检查要分清：文件未改只能证明身份未变，不能单靠哈希证明算法正确。

预算只有四次候选事件模拟，每条一次；独立第二调度器为 0。实际模型 F/B、优化器、通信调用、GPU 时间、随机数与故障注入均为 0。这个实验能验证给定队列的依赖和状态账，不能替代真实流水线的通信、loss、权重版本或性能测试。

<span id="full-timeline"></span>

### 11.5 打开保存的图，看看等待发生在哪里

[实验源码与运行说明](https://github.com/DocJlm/llm-from-zero/tree/main/labs/75-pipeline-schedules)只需Python标准库。从仓库根目录运行，给自己使用一个不存在的新目录：

```powershell
python -B labs/75-pipeline-schedules/run_lab.py run --output labs/75-pipeline-schedules/results/my-first-run
python -B labs/75-pipeline-schedules/run_lab.py verify --result labs/75-pipeline-schedules/results/my-first-run
```

一次生成包括四图、256个事件。保存的参考结果如下；T不是实际秒，“设备空闲之和”也不是一次运行的经过时间。

| 固定耗时 | 队列 | T | 四阶段空闲时间之和 | 在途微批峰值，阶段0→3 |
|---|---|---:|---:|---|
| 均衡 | 先填满后排空 | 33 | 36 | 8,8,8,8 |
| 均衡 | 同步1F1B | 33 | 36 | 4,3,2,1 |
| 阶段1加倍 | 先填满后排空 | 57 | 108 | 8,8,8,8 |
| 阶段1加倍 | 同步1F1B | 53 | 92 | 4,3,2,1 |

先看前两行：完成时间相同，留下的在途状态却不同。再切到后两行：在这组固定的不均衡耗时下，两种队列的时间也不同。不要把这个差值推广成真实设备的固定加速率；改变通信、队列或各阶段耗时，图也可能改变。

<iframe :src="withBase('/labs/pipeline-schedules-reference-v1.html')" title="四种固定条件下的流水线调度模拟，支持键盘查看事件" loading="lazy" style="width:100%;height:820px;border:1px solid var(--vp-c-divider);border-radius:8px;"></iframe>

<a :href="withBase('/labs/pipeline-schedules-reference-v1.html')" target="_blank" rel="noopener">单独打开完整时间图</a>。可切换四种条件，悬停或聚焦一项事件查看前驱，使用左右方向键切换。下面还有全部事件、活动区间和快照表。页面读取已经保存的数组，不在切换时重新模拟。

尝试点阶段0的某个B，追到它必须等待的下游B，再看同一微批的F开始与B结束：这两个端点决定这里声明的保存区间。单看色块排得是否紧密，很容易漏掉状态什么时候才能释放。

参考包的四图各通过六组关系检查。均衡例的时间和峰值对应前文纸面推导；不均衡例的57与53来自保存事件的最后完成时刻。原始输入、事件、检查细节和来源身份在[结果目录](https://github.com/DocJlm/llm-from-zero/tree/main/labs/75-pipeline-schedules/results/reference-v1)，不是只放一张图片作为证明。

## 12. 排错时，先辨认你看到的是哪一种等待

| 现象 | 先检查 | 为什么 |
| --- | --- | --- |
| 第一段忙，后面迟迟不动 | microbatch 的边界输出与接收是否匹配 | 没有输入时，空设备不能凭空做 F |
| B 用错了缓存，但 shape 没报错 | microbatch ID 与前向版本 | 同形状不是同一次计算 |
| 图末只有 63 项完成，却出现更新 | 是否把队列取空当作全部完成 | 最后一项仍可能在运行 |
| 1F1B 峰值比预期多一份 | 同时刻释放与申请的顺序 | 半开区间要求先释放旧项 |
| loss 数量正常，梯度差固定倍数 | 全局 token 分母与 scale_grads | 可能重复除 M，或平均了不等大小的批 |
| 新窗口参数梯度越来越大 | 是否正确清参数梯度 | 清接收 buffer 的梯度不等于 optimizer.zero_grad |
| 使用 checkpoint 后时间图不再匹配 | 重放工作与随机状态是否计入 | 少存张量要付出计算与状态管理代价 |
| 同为 1F1B，训练轨迹差很多 | 更新边界、旧参数版本与数据单位 | 相同 F/B 顺序不等于相同优化过程 |
| 加 stage 后更慢 | 负载不均、边界通信与 microbatch 变小 | 设备数增加不保证关键路径按比例缩短 |

## 13. 练习

### 练习 1：在边界上丢掉梯度，会缺掉什么

模型分成前后两段，$H=f_0(X;\theta_0)$，$Z=f_1(H;\theta_1)$，损失由 $Z$ 得到。后一段已有自己的参数梯度，为什么还不能直接结束这个 microbatch？它需要发回什么，前一段用它做什么？若两批 $H$ 形状相同，可以交换它们的返回梯度吗？

<details>
<summary>展开详解</summary>

后一段的参数梯度只覆盖 $\theta_1$。前一段还需要损失对其输出 $H$ 的梯度 $\partial L/\partial H$，才能通过 $f_0$ 的链式法则求 $\nabla_{\theta_0}L$，以及可能需要的输入梯度。

发回的是边界激活的梯度，不是把后一段的全部参数梯度发送给前一段。前一段必须使用对应 microbatch 的前向状态与匹配参数版本。

两批 shape 相同也不能交换。梯度值描述的是各自前向结果改变时损失怎样变化，错配会把一个计算的上游梯度接到另一个计算上。shape 检查只能发现部分错误，microbatch 和版本身份也要保存。

</details>

### 练习 2：stage 2 的 warmup 与保存峰值

本章四段、八批，stage 2 的同步 1F1B 从 `F0 F1 B0 F2 B1…` 开始。有人说“文献 warmup 是一批，所以 F1 是多算的”，又在 B0 完成和 F2 开始的同一时刻数出三份状态。两处判断分别错在哪里？若该段每批保存 32 B，指定状态峰值是多少？

<details>
<summary>展开详解</summary>

本章按固定 2.8 实现把交替循环之前的全部 F 叫 warmup，所以 $w_2=4-2=2$。另一种命名只算一次 warmup，再把 F1 放到“先 F 再 B”的交替区间。完整顺序仍可以是 F0 F1 B0，不能只比较 phase 名称的计数。

B0 结束先释放 microbatch 0，F2 开始再申请 microbatch 2。半开区间不让旧项在结束时刻继续占一份。因此状态数从 2 降到 1，再回到 2，不是 3。

给定载荷峰值为 $2\times32=64$ B。该答案只计题设保存槽；实际设备还可能持有参数、梯度、通信 buffer 和其他张量。

</details>

### 练习 3：两个人报出的气泡比例为什么不同

均衡四段、八批，F=1、B=2。计算总时间、单段忙时、单段空闲，以及以理想忙时和实际总时间为分母的两种比例。四设备总空闲是多少？这组数字能否证明同步 1F1B 比 fill-drain 快？

<details>
<summary>展开详解</summary>

按本章指定条件，$T=(8+4-1)(1+2)=33$，$W=8(1+2)=24$，单段空闲 $33-24=9$。

相对理想忙时为 $9/24=3/8$；实际窗口中的空闲占比为 $9/33=3/11$。两者分子相同，分母不同，不是两个互相冲突的测量。

四设备总空闲为 $4\times33-4\times24=36$ 个“设备×抽象时间”单位，不能说一次更新额外花了 36 个墙钟单位。

两种所选同步顺序在这些假设下均为 33，所以不能据此宣称 1F1B 更快。它在这组对照中减少的是在途状态峰值。改变通信、分区、重计算或实际矩阵形状后，需要重新核依赖和测量条件。

</details>

### 练习 4：两个 microbatch 有不同数量的有效 token

一个独立的纸面例子中，两批有效 token 数为 2 和 6，损失和为 $S_0$、$S_1$。希望八个有效 token 等权。先对每批取 mean、再等权平均，会得到什么目标？正确目标是什么？若每批已按正确全局分母反向，随后又被 schedule 除以 2，会怎样？

<details>
<summary>展开详解</summary>

各批 mean 再平均得到：

$$
L_{\mathrm{batch}}=\frac12\left(\frac{S_0}{2}+\frac{S_1}{6}\right).
$$

第一批每个 token 的系数为 $1/4$，第二批为 $1/12$，前者权重是后者的三倍。它是 microbatch 等权，并非 token 等权。

正确目标是：

$$
L=\frac{S_0+S_1}{8}.
$$

可以分别对 $S_0/8$ 与 $S_1/8$ 反向并累积。若已经这样做，再除以 2，梯度就变成期望值的一半。所选接口应避免重复缩放；相应结构示例使用 `scale_grads=False`。

本题只是分母推导，不是另一次两批流水线实验；也不声称已运行数值梯度对照。若加入 DP，还要核它对相同参数贡献的 SUM/AVG，不能再凭设备数量添加一个除法。

</details>

### 练习 5：保留了旧权重，为什么训练还可能不同

某种连续流水中，一批数据在每个 stage 的 F/B 都使用同一份本地旧参数。它是否已经满足跨 stage 同版？若再启用 vertical sync，它是否就与本章同步 flush 的更新轨迹相同？分别解释这两个“不一定”。

<details>
<summary>展开详解</summary>

本地 F/B 配套是 weight stashing 解决的问题。第一段可能用较早的版本，第二段可能用较晚的版本；各段自己配套，仍不保证整批数据经过同一个完整参数版本。

vertical sync 再指定跨 stage 一致的旧版本身份，可以让梯度对应这个旧向量。等梯度完成时，当前参数仍可能已经改变，所以更新形如“当前参数减去旧版本梯度”。

同步 flush 则在同一窗口固定参数，积累该参数上的窗口贡献，全部完成后推进一次版本。要比较轨迹，还需相同的数据单位、batch、目标与更新次数。1F1B 只告诉我们工作交替，不能替代这些条件。

所读 2018 v1 默认未启用 vertical sync。不要用本题描述反向推断该版本已经默认满足跨段同版，也不要把后来的变体当作同一篇论文的实验。

</details>

### 练习 6：时间图看着整齐，还缺哪些证据

有人交来四张图，只报告总时间和峰值；其中非均衡图也直接填 33，末尾只要所有队列取空就写版本 1，并声称已证明真实 PP 无死锁且与单卡梯度相同。怎样按本章设计审查这份报告？

<details>
<summary>展开详解</summary>

先索取全部事件身份、开始/结束时刻、指定耗时、前驱与状态区间。独立从固定字面队列建立本地顺序，再加 F 的上游前驱、B 的本地 F 与下游 B 前驱，检查每项是否在所有前驱完成后尽早开始。不能只核总时长恰好等于某个常数。

非均衡 case 不适用共同 F/B 时长的 33 公式，应由其保存事件得出 T，再核逐段忙时和等待；可以用第 11.5 节的结果交叉核对。阶段 1 加倍后，两份记录的最后一个反向分别在 57 和 53 结束。只抄这两个终点仍然查不出中间事件是否等错了前驱。

队列取空只表示任务可能已全部发出，最后一项仍可能在运行。必须 64 项事件全完成、32 项 B 全完成、运行集合为空，才能记窗口结束和逻辑版本前进。状态峰值要按半开区间核，结束也须归零。

这份实验没有真实消息匹配、非零网络、loss、参数或梯度，因而不能证明真实 PP 无死锁或与单卡数值相同。它能支持的结论是指定队列、依赖、正耗时和保存规则下的时间与状态关系。真实通信和梯度等价需要另有固定实现及对照，本章不偷加这类运行。

</details>

刚才的排程里，知道微批走到哪一段，就知道下一段在哪里。如果这一层分成多位专家，每个词元由路由器单独派工，下一站还固定吗？下一课[跟着四个词元走一趟](./expert-parallel-training)，数一数要送出几份输入，又该怎样把结果送回原位。
