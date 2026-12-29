---
id: course-tensor-sequence-context-parallel
title: 一层太宽，怎样拆开算同一个结果
description: 从两层MLP的矩阵切片推导TP前后向，再看SP的激活归属、CP的远端KV依赖，以及同一rank为什么参加不同通信组。
kind: course
part: 第十二编 · 训练系统与资源核算
order: 1212
prerequisites:
  - id: course-flash-attention
    title: 不用存下整张表，怎样算出同一个Attention
    link: /zh-cn/course/12-training-systems/flash-attention
  - id: course-data-parallel-training
    title: 两份数据，怎样合成同一次更新
    link: /zh-cn/course/12-training-systems/data-parallel-training
  - id: course-sharded-training-state
    title: 把训练状态分开存，怎样完成同一次更新
    link: /zh-cn/course/12-training-systems/sharded-training-state
related:
  - course-distributed-collectives
  - course-compute-and-bandwidth
  - course-training-memory-lifecycle
  - course-training-profiling
goals:
  - 按逻辑坐标解释两层MLP的列切片、行切片、bias和输入梯度
  - 区分同一输出的复制视图与重复计算的多个损失
  - 说明所选Megatron版本中SP怎样改变激活与复制参数梯度的归属
  - 从注意力前后向推导CP为什么需要远端KV和梯度汇总
  - 按固定rank映射列出TP、CP、DP和DP+CP组
  - 设计两份小例子的独立参照，说明它们能够与不能够验证什么
sources:
  - title: Megatron-LM — Training Multi-Billion Parameter Language Models Using Model Parallelism
    url: https://arxiv.org/abs/1909.08053v4
    version: 2020-03-13；层内MLP/注意力分片、f/g边界与有条件的历史实验
  - title: Megatron Core tensor parallel layers
    url: https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py
    version: core_v0.15.0固定提交；列/行线性层、初始化与SP前后向采用范围
  - title: Megatron Core tensor and sequence mappings
    url: https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/mappings.py
    version: core_v0.15.0；逻辑张量布局与自定义反向的采用范围
  - title: Megatron Core gradient finalization
    url: https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/distributed/finalize_model_grads.py
    version: core_v0.15.0；SP复制参数SUM与独立AVG标记的区别
  - title: Megatron Core Context Parallelism
    url: https://docs.nvidia.com/megatron-core/developer-guide/0.15.0/user-guide/features/context_parallel.html
    version: 0.15.0版本文档，2026-09-21研究快照；KV通信语义与后端边界
  - title: Megatron Core parallel state
    url: https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py
    version: core_v0.15.0；dense EP=1的rank映射和TP/CP/DP组采用范围
---

<script setup>
import RankGroups from '../../../.vitepress/theme/components/RankGroups.vue'
</script>

# 一层太宽，怎样拆开算同一个结果

学习助手的一层中间表示有四个数。现在只把前两个交给 rank 0，后两个交给 rank 1。每边都算得出一部分结果。

接下来是把两边拼起来，还是加起来？

这不是用哪种通信更快的问题。两边如果算的是不同坐标，应该拼接；如果算的是同一坐标的不同贡献，应该相加。选错以后，即使代码能运行、张量形状也对，得到的函数仍然变了。

前一章分开保存训练状态，需要一组完整参数时再聚齐。这一章进一步拆开层内计算：每个 rank 用自己那片参数完成一部分矩阵乘法。先把一层算对，再考虑长序列和多种并行方式怎样放在一起。

下载[第十二编训练系统实验包](/labs/training-systems/training-systems.zip)，从解压后包含 `labs` 的目录运行。Lab74 把候选布局的输出与梯度，逐项对照 CPU 上的未切分模型。

## 1. 四个中间特征，两边各算两个

先画一个很小的两层 MLP。它接收 4 个 token，每个 token 有 2 个输入特征，中间扩成 4 个特征，再输出 2 个特征。

| 对象 | 形状 | 每个维度是什么意思 |
| --- | --- | --- |
| 输入 $X$ | `[4, 2]` | 4 行 token，每行 2 个输入特征 |
| 第一层权重 $A$ | `[2, 4]` | 从 2 个输入特征映射到 4 个中间特征 |
| 第一层偏置 $a$ | `[4]` | 每个中间特征一个偏置 |
| 中间值 $U,H$ | `[4, 4]` | 4 行 token，每行 4 个中间特征 |
| 第二层权重 $B$ | `[4, 2]` | 从 4 个中间特征映射到 2 个输出特征 |
| 输出偏置 $c$ | `[2]` | 每个输出特征一个偏置 |
| 输出 $Z$ | `[4, 2]` | 每个 token 的最终两项输出 |

采用右乘写法，两个偏置都沿 token 行广播：

$$
\begin{aligned}
U&=XA+a,\\
H&=\phi(U),\\
Z&=HB+c.
\end{aligned}
$$

$\phi$ 是逐元素非线性函数，本章用 GELU。“逐元素”表示每个位置只根据这个位置的 $U$ 求值，不必读取别的 token 或别的中间特征。

### 第一层按输出列切，得到不同的特征

把 $A$ 的前两列、后两列分别给两个 rank，偏置也按同样的中间特征坐标切开：

$$
A=[A_0\ A_1],\qquad a=[a_0\ a_1].
$$

每片 $A_r$ 形状为 `[2, 2]`。两边拿到同一份逻辑输入 $X$，各自计算：

$$
U_r=XA_r+a_r,\qquad H_r=\phi(U_r).
$$

于是 $H_0$ 是完整 $H$ 的前两列，$H_1$ 是后两列。如果要恢复 $H$，应该沿特征维拼接：

$$
H=[H_0\ H_1].
$$

不能相加。相加会把第 0、2 个特征混在一起，把第 1、3 个特征混在一起，四个中间特征变成了两个。

这种切第一层输出特征的做法，叫**列并行线性层**。此时两边的计算已经是原来矩阵乘法中互不重叠的列，GELU 也可以分别完成，不必先交换结果。

### 第二层按输入行切，得到同一输出的部分和

为了接上 $H_0,H_1$，把 $B$ 沿中间特征维切成上下两块：

$$
B=\begin{bmatrix}B_0\\B_1\end{bmatrix}.
$$

$B_0$ 的两行必须对应 $H_0$ 的两列，$B_1$ 对应 $H_1$。两边分别算：

$$
Z_0=H_0B_0,\qquad Z_1=H_1B_1.
$$

这两个 $Z_r$ 都是 `[4, 2]`。它们不是不同输出列，而是同一输出坐标中，由不同中间特征产生的贡献：

$$
Z=Z_0+Z_1+c.
$$

这次需要求和，不能沿列拼成 `[4, 4]`。这种把第二层输入特征分开计算的做法，叫**行并行线性层**。

完整路径可以这样看：

```text
                         同一个 X [4,2]
                          /          \
                  A 的前两列        A 的后两列
                       ↓                 ↓
                    H0 [4,2]         H1 [4,2]
                       ↓                 ↓
                  B 的前两行        B 的后两行
                       ↓                 ↓
                    Z0 [4,2]         Z1 [4,2]
                          \          /
                         同坐标相加
                              ↓
                         加一次输出偏置 c
                              ↓
                           Z [4,2]
```

第一层切列、第二层切行的配对，让完整中间矩阵 $H$ 不必先聚齐。只在最终输出处合并同坐标贡献。这就是这里的**张量并行**，简称 **TP**：参与进程共同计算一个逻辑层的不同部分。[Megatron-LM 原论文，第 4 页 §3 与图 3a](https://arxiv.org/pdf/1909.08053v4)

### 输出 bias 为什么只能加一次

若每边先加完整的 $c$，再把结果相加，会得到：

$$
(Z_0+c)+(Z_1+c)=Z_0+Z_1+2c.
$$

偏置翻倍，函数已经不同。最容易核对的安排是先合并 $Z_0,Z_1$，再给完整输出加一次偏置。

这里的“一次”说的是一个逻辑输出。在两个 rank 各保存一份相同输出的实现里，每个副本都可以在求和完成后加 $c$；它们仍是同一逻辑结果的两份副本，不是再把这两个已经加过偏置的副本相加。

### 切另一根轴，通信位置就变了

如果第一层改成按输入特征切 $A$，同时把 $X$ 的列切开，两边得到的是 $XA$ 的部分和。必须先合并乘法结果，再加一次完整偏置 $a$，才可以做 GELU。

原因是一般有：

$$
\phi(U_0+U_1)\ne\phi(U_0)+\phi(U_1).
$$

矩阵乘法的求和结构允许拆，非线性却不允许随意移过求和。因此别只背“行并行要通信、列并行不用通信”；先看当前切的是输入还是输出，得到的是不同坐标还是同坐标贡献，再看后面接什么算子。

## 2. 反向要收齐哪几份贡献

前向对上还不够。模型训练需要 $A,a,B,c$ 的梯度，也需要输入 $X$ 的梯度，把学习信号传回上一层。

设整段计算对应**一份逻辑标量损失** $L$，定义：

$$
G=\frac{\partial L}{\partial Z}.
$$

$G$ 是 `[4, 2]`，告诉我们每个输出位置的微小变化会怎样影响 loss。它已经包含损失自身的归一化系数，后面不能因为出现两个 rank 就再无理由除以 2。

### 从第二层往回走

因为 $Z=H_0B_0+H_1B_1+c$，每个部分和都收到相同的上游梯度 $G$。第 $r$ 片有：

$$
\begin{aligned}
\nabla B_r&=H_r^TG,\\
\nabla H_r&=GB_r^T,\\
\nabla U_r&=(GB_r^T)\odot\phi'(U_r).
\end{aligned}
$$

$\odot$ 表示逐位置相乘。最后一式就是 GELU 这一段的链式法则：先看 $H_r$ 对 loss 的影响，再乘这个位置上 $H_r$ 对 $U_r$ 的导数。

接着反传到第一层：

$$
\begin{aligned}
\nabla A_r&=X^T\nabla U_r,\\
\nabla a_r&=\sum_i(\nabla U_r)_{i,:}.
\end{aligned}
$$

两份 $\nabla A_r$ 对应完整 $A$ 的不同列，两份 $\nabla B_r$ 对应完整 $B$ 的不同行。它们是不同参数坐标的梯度，不需要彼此平均。

### 输入经过两条分支，dX 要相加

同一个 $X$ 同时影响两片中间特征。先分别求出两条路径的贡献：

$$
D X_r=(\nabla U_r)A_r^T.
$$

每份都是 `[4, 2]`。完整输入梯度是：

$$
\nabla X=D X_0+D X_1.
$$

这和“同一个参数被使用两次，梯度贡献相加”是同一条链式法则。两边虽然各持一份 $X$，逻辑上仍是一份输入；如果只保留其中一条贡献，上一层就收不到完整学习信号。

把反向的归属列成一张表：

| 梯度 | 每片持有什么 | 恢复完整逻辑对象时做什么 |
| --- | --- | --- |
| $\nabla B_r$ | 不同中间特征对应的权重行 | 按行拼接 |
| $\nabla A_r$ | 不同中间特征对应的权重列 | 按列拼接 |
| $\nabla a_r$ | 不同中间特征的偏置项 | 按坐标拼接 |
| $D X_r$ | 同一个输入坐标的不同路径贡献 | 求和 |
| $\nabla c$ | 一份逻辑输出的偏置梯度 | 沿 token 行求和；不额外累加重复副本 |

最后一行对应：

$$
\nabla c=\sum_iG_{i,:}.
$$

这里所有 token 行在每个 TP rank 都有逻辑对应。稍后加入 SP，token 行的所有者变了，这个偏置梯度的合并方式也要随之变。

<details>
<summary>深入一点：为什么论文把一次求和的反向写成恒等</summary>

原始 Megatron-LM 把两种布局边界称为 $f$ 和 $g$：$f$ 前向传递复制输入，反向汇总各特征片对输入的贡献；$g$ 前向求和部分输出，反向把同一份逻辑上游梯度交给各片。

在刚才的两层网络里，$g$ 对应：

$$
Z=Z_0+Z_1.
$$

对一份 loss，$\partial L/\partial Z_0$ 和 $\partial L/\partial Z_1$ 都等于 $G$。把它传给两条分支即可。不能因为每个进程上都能看见一份 $Z$，就把两个相同 loss 当成独立目标再次相加。

若实际定义成：

$$
L_{\mathrm{wrong}}=L(Z)+L(Z),
$$

那就是两倍目标，梯度也应变成两倍。通信边界的自定义反向没有权力替一个未声明的目标变换兜底。

固定源码中的 `_CopyToModelParallelRegion` 与 `_ReduceFromModelParallelRegion` 对应这套单个逻辑张量的合同：前者在 backward 求和，后者在 backward 直接返回上游梯度。它不是在宣称“任意多输出 all-reduce 算子的 Jacobian 都是恒等”。[固定映射实现](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/mappings.py#L197-L233)

阅读其他分布式 autograd 接口时也要问：这些输出是同一逻辑值的复制视图，还是参与了几个独立损失？先把目标写出来，再判断反向该求和、分发还是仅取相应片段。

</details>

## 3. 对照代码时，别把存储轴认反了

论文把第一层写成 $XA$，其中 $A$ 是 `[输入宽, 输出宽]`。PyTorch 风格的 Linear 通常把实际 `weight` 存成 `[输出宽, 输入宽]`，计算使用转置。

因此在本章固定的 Megatron Core `core_v0.15.0` 中：

| 数学里的动作 | 实际 Linear 权重布局 | 物理切轴 |
| --- | --- | --- |
| 把 $A$ 的输出列切开 | `weight = A.T`，`[输出, 输入]` | axis 0 |
| 把 $B$ 的输入行切开 | `weight = B.T`，`[输出, 输入]` | axis 1 |

“ColumnParallelLinear 切 axis 0”并不自相矛盾。列并行这个名字沿用数学乘法中的输出列；axis 0 指实际存储的第一根轴。先写清 shape，再讨论行列。[列并行实现](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py#L743-L1065)、[行并行实现](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py#L1068-L1303)

源码还可能把输出偏置单独返回，让后面的融合算子去加。此时一行线性层代码里看不到 bias 加法，不等于模型没有 bias。要沿返回值确认它最后加在什么位置、加了几次。

### 注意力可以按头分，但每个头仍要看上下文

多头注意力中，不同头有自己的投影和注意力计算。若头与相关 query groups 满足所选实现的切分条件，可以让不同 TP rank 负责不同头。

各头输出拼起来以后，还要经过输出投影。这一步与刚才的第二层类似：每个 rank 用本地头输出和相应投影权重，产生同一最终输出的部分贡献，再合并。

**按头分配，不是把每个头能看的 token 也截短。** 即使 rank 0 只负责头 0，这个头仍要处理其 query 允许访问的全部 K/V；否则就换成了另一个注意力函数。

原论文中“每个 Transformer 层四次通信”，指其注意力与 MLP 合起来前向两次、反向两次的那套布局，不是整个训练步骤只有四次通信。数据并行、embedding、初始化等还有自己的操作。[原论文图 3b、图 4](https://arxiv.org/pdf/1909.08053v4)

现代 GQA/MQA 的 query 头与 KV groups 数量可以不同。整除、复制或重排条件要看具体接口；不能只用“头数除以 TP 数”解释任何模型配置。[固定注意力构造采用范围](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/transformer/attention.py#L147-L203)

## 4. 换成两片以后，还是同一个初始模型吗

要比较完整 MLP 与 TP MLP，最清楚的办法是先确定完整 $A,a,B,c$，再按全局坐标取片。

- 分片参数：两边应该拿不同的正确坐标，例如 $A$ 的前两列与后两列。
- 复制参数：两边应该拿相同的值，例如完整输出偏置 $c$。
- 输入与损失：比较的必须是同一逻辑任务，而不是两边各换了一份随机数据。

只写“两个 rank 使用相同 seed”不够。如果两边各创建一个局部 `[2,2]` 权重，又按相同随机顺序初始化，可能得到两块相同矩阵，而你需要的原本是完整矩阵的两块不同列。

反过来，一律给每个 rank 不同 seed，也可能让本该复制一致的参数变成不同值。

固定实现区分 CPU 和 GPU 初始化：CPU 路径先创建临时的完整 FP32 矩阵，再按 rank 与切片规则取片；GPU 路径使用局部分片及 model-parallel 随机流。CPU 路径仍要求调用方进入初始化时的随机状态和调用顺序一致，这个 helper 不会自动广播修复任意不同初值。[初始化 helper](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py#L128-L188)

这里的临时完整 master 矩阵属于**初始化过程**，与混合精度优化器长期保存的 FP32 主参数不是同一个对象。固定配置文档也明确提醒，CPU 初始化与 TP 度的关系和 GPU 初始化不同，不能用同一个 seed 自动承诺跨 TP 度逐位一致。[配置说明](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/model_parallel_config.py#L69-L77)

dropout 又是另一件事。原论文区分复制区域与头内分片区域的随机流；这不能简化成“所有随机数都相同”或“所有随机数都不同”。本章的小实验去掉随机运算，以便先把坐标和梯度归属核清。

## 5. SP：中间算得分开，边界也不必一直复制

刚才的 TP MLP 中，中间激活 $H_r$ 已经按特征分片，但输入 $X$ 和最终输出 $Z$ 在两个 rank 上复制。模型里还有 LayerNorm、dropout 等区域，未必需要各 rank 一直保存全部 token 的同一份激活。

本节的 **sequence parallelism，SP**，专指所选 Megatron 实现里的方案：沿现有 TP 组，把某些区域的激活按序列位置分开保存和计算。它复用 TP 的设备轴，并不是又增加一倍 GPU。

### MLP 入口先按行分，计算前再聚齐

仍用同一个 `[4,2]` 输入。进入 MLP 之前：

```text
rank 0：token 0、1 的两行 X，形状 [2,2]
rank 1：token 2、3 的两行 X，形状 [2,2]
```

第一层的权重分片仍按中间特征分配：rank 0 管中间特征 0、1，rank 1 管 2、3。

为了让每片权重处理全部 4 个 token，先沿 token 维 all-gather 输入。每边临时拿到完整 `[4,2]` 的 $X$，然后计算自己那片 `[4,2]` 的 $H_r$。

到行并行输出处，两边各产生 `[4,2]` 的部分和。这次不必让每边最终都留下完整 $Z$；可以 **reduce-scatter**：先对同坐标贡献求和，再只把 token 0、1 的输出交给 rank 0，token 2、3 交给 rank 1。

| 位置 | 只有 TP | TP 加本节 SP |
| --- | --- | --- |
| 进入 MLP 的边界 | 两边复制完整 token 行 | 每边保留不同 token 行 |
| 第一层乘法前 | 已有完整 $X$ | AG 聚齐 token 行 |
| 中间特征 | 每边不同特征片 | 同样按特征分片 |
| 第二层输出合并 | SUM 后复制完整输出 | RS 后每边只留本地 token 行 |

SP 节省的是一些边界与逐 token 区域的重复激活。MLP 内仍可能临时聚齐完整输入，不能说开启 SP 后每个时点所有激活都除以 TP 数。[列线性层 SP 路径](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py#L470-L549)、[行线性层输出 RS 与 bias](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py#L1265-L1280)

### 反向时，token 行先回来，输入贡献再分出去

输出梯度 $G$ 此时也按 token 行分开。每个 rank 的特征片要影响所有 token，因此先 AG 把不同 token 的 $G$ 行聚齐，再计算本地权重片的梯度。

回到输入端，各特征片仍会产生完整形状的 $D X_r$ 部分贡献。将它们求和，再按 token 行交给输入的 owner，这就是相应的 RS。

```text
前向：token 分片 X → AG → 特征分片计算 → RS → token 分片 Z
反向：token 分片 G → AG → 特征分片梯度 → RS → token 分片 dX
```

这段里的求和是不同特征路径对同一输入的贡献相加，AG 则是不同 token 行的拼接。两种操作不能互换。

源码的 sequence gather 反向还会区分后续计算是否产生不同 TP 贡献：有时要 RS，有时只需取对应 token 片。沿用了什么逻辑目标，决定了到底该合并什么，不能看到函数名含 gather 就机械认定一个统一反向算子。[序列布局映射](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/mappings.py#L296-L377)

### 复制 bias 的梯度，这回真的要跨 rank 求和

设输出偏置 $c$ 在两边复制，但 rank 0 只把它加到 token 0、1，rank 1 只把它加到 token 2、3。那么每边拿到的偏置梯度是不同 token 的贡献：

$$
\begin{aligned}
D c_0&=G_{0,:}+G_{1,:},\\
D c_1&=G_{2,:}+G_{3,:},\\
\nabla c&=D c_0+D c_1.
\end{aligned}
$$

此时求和没有重复计算目标；它是在补齐被不同 token owner 分担的贡献。若误取平均，完整偏置梯度就少一半。

同样，沿每个 token 的 hidden 维计算的 LayerNorm 可以让不同 rank 分别处理不同 token，但复制的归一化参数收到不同 token 的贡献，需要合并。若某个算子统计本来跨 token，就不能不加处理直接按 token 拆开。

固定实现对带 `sequence_parallel` 标记的相关参数梯度使用 SUM；另有独立的 `average_gradients_across_tp_domain` 标记才使用 AVG。不能把所有“复制参数”笼统写成同一种平均。[梯度收尾实现](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/distributed/finalize_model_grads.py#L310-L378)

## 6. CP：query 分开以后，仍要找远处的 K/V

再换一个问题。学习助手要读很长的一段材料。把上下文前半交给 rank 0、后半交给 rank 1，是否就能让两边各算一段独立注意力？

假设整句只有四个位置，编号 0、1、2、3，因果注意力允许看见自己及之前的 token。rank 1 管位置 2、3。位置 2 的 query 应该看见哪些 key？

答案是 0、1、2。前两个在 rank 0。若 rank 1 只用自己的 key 2、3，并在本地做因果掩码，位置 2 就只能看见自己。这已经不是原来那一行注意力。

**Context parallelism，CP** 在这里指沿上下文 token 分配网络输入与激活，同时通过交换必要信息保留跨 token 的依赖。本节按 Megatron Core 0.15.0 的定义讲解，不把所有同名方案看成一个实现。

### 从一位 query owner 的公式开始

设 rank $r$ 持有自己的 query 行 $Q_r$。它需要访问的完整 K/V 分别记为 $K,V$。每个 query/key 向量宽度为 $d$：

$$
\begin{aligned}
S_r&=Q_rK^T/\sqrt d+M_r,\\
P_r&=\operatorname{softmax}(S_r),\\
O_r&=P_rV.
\end{aligned}
$$

$M_r$ 是加到分数上的掩码：允许的位置为 0，禁止的位置在数学式里记为 $-\infty$。程序保存结果时另存布尔可见性表，不把布尔值直接加到分数上。这个掩码必须按**全局位置**构造。因果条件是全局 key 位置不晚于全局 query 位置；不能把各片位置都重新从零数，再当作整句位置。

如果输入包含多个文档，还要同时遵守文档隔离。本章的固定设计只有一个文档、没有 PAD 或全空行，不借用这个简单例子承诺任意掩码都能直接复用。

这里的 $K,V$ 表示计算依赖覆盖全部合法 key，并不要求真实实现把全量 K/V 一直放在每张卡上。为了先理解函数，可以临时拼出完整 K/V；为了控制实际内存，后端也可以分块交换、边收到边计算。

前面[FlashAttention](/zh-cn/course/12-training-systems/flash-attention)已经解释怎样合并分块 softmax 的统计量。这里新增的是“块属于哪个 owner、从哪里收到、梯度最后还给谁”，不再重做一套在线 softmax 推导。

### 一个 K/V 会被不同 query 使用

前向里，位置 0 的 value 可能同时影响位置 0、1、2、3 的输出。位置 0 的 value 虽然由 rank 0 保存，它的梯度却不全来自 rank 0 的 query。

设本地输出梯度为：

$$
G_r=\frac{\partial L}{\partial O_r}.
$$

先反传到概率：

$$
D_r=G_rV^T.
$$

对每个 query 行，softmax 的反向需要减去该行按概率加权的梯度均值。把这个行标量广播到整行：

$$
\begin{aligned}
s_r&=\operatorname{rowsum}(P_r\odot D_r),\\
E_r&=P_r\odot(D_r-s_r).
\end{aligned}
$$

$E_r$ 是对注意力分数的梯度。掩码禁止的位置概率和对应 $E_r$ 都为零。

接着得到：

$$
\begin{aligned}
\nabla Q_r&=E_rK/\sqrt d,\\
D K_r&=E_r^TQ_r/\sqrt d,\\
D V_r&=P_r^TG_r.
\end{aligned}
$$

$\nabla Q_r$ 对应本地独有的 query 行。$D K_r,D V_r$ 则是**本地 query 对全局 K/V 坐标的贡献**。同一个 KV 坐标会出现在多个 query owner 的贡献里，需要相加：

$$
\nabla K=\sum_r D K_r,\qquad
\nabla V=\sum_r D V_r.
$$

求和后再按 K/V 原来的全局坐标，把各片梯度交还 owner。这是“前向取得远端值，反向把使用产生的贡献还回去”的具体含义。

不能直接把两个 $D K_r$ 按 query 行拼接。它们的行索引是 key 坐标，已经覆盖同一组位置；拼接会把不同来源的贡献误认成新的 key。

### 文档中的 AG/RS，与真实 ring 不是同一层描述

所选官方文档用前向 K/V all-gather、反向梯度 reduce-scatter 解释依赖，也介绍用点对点 ring 交换块，避免长期保留完整 K/V。反向可能重新交换所需的 K/V。[0.15.0 Context Parallelism 文档](https://docs.nvidia.com/megatron-core/developer-guide/0.15.0/user-guide/features/context_parallel.html)

本书引用的 Megatron 实现证据到 Transformer Engine 的包装层为止：它传递 CP 组、全局 rank、stream、通信类型、布局和掩码，再委托外部 attention 实现。[固定 TE attention 包装](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/extensions/transformer_engine.py#L831-L1081)

因此本章可以解释需要哪些远端信息，但不会据此编出底层 ring 的精确消息次数、重叠效率或显存峰值。官方文档与包装代码的最低依赖说明也有不同层次，具体通信类型还有额外版本条件；安装组合必须另行核对，不能只凭一个最低版本号认定整套配置已经兼容。

## 7. 一个 rank，可以同时属于几种组

到这里，TP 和 CP 已经在切不同东西：TP 切某些参数/特征计算，CP 切同一段上下文的 token。再加上处理不同样本的数据并行 DP，一个进程就有多个组身份。

先限定：密集模型，专家并行 **EP=1**，流水线并行 **PP=1**。不在这一张表里混入专家或跨层调度。

取 TP=2、CP=2、DP=2，共 8 个逻辑 rank。给每个 rank 三个坐标：

- $t$：TP 参数片编号，0 或 1。
- $c$：CP 上下文片编号，0 或 1。
- $d$：DP 样本副本编号，0 或 1。

固定映射：

$$
r=t+2c+4d.
$$

这里 $r$ 是全局 rank；它不是普遍适用的 GPU 编号规则。改变组顺序或映射，表也要跟着改。

| rank | $t$ | $c$ | $d$ |
| ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 |
| 1 | 1 | 0 | 0 |
| 2 | 0 | 1 | 0 |
| 3 | 1 | 1 | 0 |
| 4 | 0 | 0 | 1 |
| 5 | 1 | 0 | 1 |
| 6 | 0 | 1 | 1 |
| 7 | 1 | 1 | 1 |

一次只让所需坐标变化，就得到相应组：

| 组 | 成员 | 这些进程为什么交换信息 |
| --- | --- | --- |
| TP | `[0,1]`、`[2,3]`、`[4,5]`、`[6,7]` | 同一上下文片上的不同特征/参数片，共同完成层内计算 |
| CP | `[0,2]`、`[1,3]`、`[4,6]`、`[5,7]` | 同一样本、同一 TP 参数片上的不同上下文位置，交换 K/V 及贡献 |
| DP，不含 CP | `[0,4]`、`[1,5]`、`[2,6]`、`[3,7]` | 相同 TP/CP 位置处理不同样本副本 |
| DP+CP | `[0,2,4,6]`、`[1,3,5,7]` | 相同 TP 参数坐标收集不同样本、不同上下文位置的权重梯度 |

SP 在这套定义里沿现有 TP 组工作，不再给 rank 增加一个 $s$ 坐标，也不把总设备数再乘以 2。

### 固定一个进程，换四次分组 {#rank-groups}

先点 rank 5。把 5 拆成 $1+2\times0+4\times1$，得到特征片 1、上下文片 0、样本副本 1。如果只想找处理同一样本、同一段上下文、但负责另一片特征的伙伴，就只能改第一项。把 1 改成 0，编号变成 4。

<RankGroups />

保持 rank 5，依次试 CP 和 DP。只动上下文编号，伙伴是 $5+2=7$。只动样本编号，伙伴是 $5-4=1$。同时允许这两项变化，还会多出谁？

<details class="check-question">
<summary>为什么 rank 3 也在 DP+CP 组里？</summary>

从 5 出发，样本编号从 1 换到 0，再把上下文编号从 0 换到 1，得到 $5-4+2=3$。它与 5 拿的是同一片权重，但处理的材料和上下文位置都不同。只把刚才的两个二人组取并集，会漏掉这个同时改变两项的成员。

</details>

### CP 切了 token，没有直接把参数也切开

例如 rank 0 与 rank 2 的 $t$ 相同，二者持有同一片 TP 权重，区别是处理同一样本的不同上下文位置。它们对这片权重产生不同贡献，训练时需要合并。

这与 attention 内部的 K/V 激活梯度归还又是不同一层的事：前者同步模型参数梯度，后者完成注意力算子的链式法则。两项都不能因为“已经进行过 CP 通信”就省掉。

固定 Megatron 实现将 CP 成员纳入相应的数据并行梯度同步范围。具体 SUM/AVG、提前缩放与有效 token 分母要看完整目标定义；组名不能替你决定该除以什么。[CP 参数复制说明](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py#L566-L600)、[组生成采用范围](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py#L879-L971)

特别是不同 chunk 的有效 token 数不等时，先各取本地 mean、再等权平均，仍可能改变每个 token 的权重。按[DDP 一章的全局分母](/zh-cn/course/12-training-systems/data-parallel-training)处理目标，这件事不会因多了几个并行缩写而消失。

对本节限定的 dense 配置，总 rank 数可写为：

$$
N_{\mathrm{ranks}}=\mathrm{TP}\times\mathrm{CP}\times\mathrm{DP}.
$$

如果再采用独立 PP 轴，还要按对应配置加入 PP。不能直接把网页上所有并行缩写都相乘：专家并行与 dense/专家坐标的关系另有定义，本章 EP=1，不用这张表解释专家折叠。[固定 dense generator 与大小计算](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/parallel_state.py#L688-L742)

## 8. 到底省了什么，又多了什么

同样是把计算分给更多 rank，三个方案改变的状态不一样：

| 方式 | 主要分开的对象 | 仍可能复制或暂存的对象 |
| --- | --- | --- |
| TP | 某些矩阵参数、对应优化器状态、中间特征计算 | 输入/输出、部分 bias/归一化参数、通信缓冲区 |
| 本节 SP | TP 边界与部分逐 token 区域的激活 | MLP 前 AG 的完整输入、特征分片中间激活、复制参数 |
| 本节 CP | 上下文 token 及相关激活 | 同一 TP 参数片、远端 K/V 块、部分梯度与通信暂存 |

所以不能先算一张卡的总内存，再统一除以 TP×CP。应沿[状态生命周期](/zh-cn/course/12-training-systems/training-memory-lifecycle)分别列参数、梯度、优化器、激活和暂存。

### 小矩阵会让更多卡未必更划算

若输入为 `[n,h]`、中间宽 $k$、输出宽 $o$，均匀分成 $P$ 个 TP 片。只看两次矩阵乘法的主要浮点操作量，每片大约承担：

$$
\frac{2nhk}{P}+\frac{2nko}{P}.
$$

这只是把乘加按约 2 FLOPs 计的主项，没有包括非线性、通信、打包和启动开销。分片后矩阵更小，硬件利用率也可能下降；算术量除以 $P$ 不表示时间就除以 $P$。

原始 Megatron-LM 的强扩展例子固定 1.2B 模型、batch 8，TP=1/2/4/8 的速度比分别为 1/1.64/2.34/2.98。它可以说明固定任务继续切小会遇到取舍，不能用来预测另一台设备的速度。[原论文第 15 页表 8](https://arxiv.org/pdf/1909.08053v4)

原论文前面的弱扩展图则随 TP 增大了模型规模，和这个固定模型对照不是同一种问题。讨论“扩展效率”前，先确认模型和工作量有没有一起改变。

### SP 的省内存，不来自无代价地删掉通信

一个 all-reduce 在逻辑上可以拆成 reduce-scatter 和 all-gather。SP 把某些地方保留完整结果的边界移开，只让需要完整 token 的计算临时聚齐。

在很简化的条件下，输入/输出宽度相同、传输精度相同，普通 TP MLP 的前向输出和反向 dX 各做一次 all-reduce；SP 路径则对应前向 AG+RS、反向 AG+RS。用[通信原语一章的环形载荷口径](/zh-cn/course/12-training-systems/distributed-collectives)，两种安排的这部分理想发送总量可以相同。

但调用拆分、缓冲区寿命和重叠位置已经改变，复制参数梯度还有自己的小归约。不能从“总字节近似相同”直接推断实测时间相同，更不能把它推广成所有层和所有设置的完整通信总量。

固定线性层反向会尝试先启动输入梯度通信，再计算权重梯度，最后等待完成，以争取重叠。异步调用本身不能证明真正藏住了通信，仍需按[性能分析](/zh-cn/course/12-training-systems/training-profiling)的同步边界测量。[输入梯度通信与 wgrad](https://github.com/NVIDIA/Megatron-LM/blob/0d7e02bd26d3eb347ad8d1bef625002babfa6df7/megatron/core/tensor_parallel/layers.py#L435-L618)

CP 也是一样：把完整 K/V 拼在 Python 列表里可以解释依赖，却无法展示分块 ring 的真实峰值和重叠收益。机制参照与性能实现需要分别命名。

## 9. 两份小实验，把所有坐标留下来

下面用两份固定输入检查前面的推导。它们在单进程里给数组安排逻辑 owner，不创建真实 rank、通信后端或 GPU worker。完整代码见 [Lab74](https://github.com/DocJlm/llm-from-zero/tree/main/labs/74-tensor-context-parallel)，本节先解释输入与检查办法，再读已经保存的结果。

两份设计共用一个原则：完整参照使用 PyTorch float64 的密集运算与 autograd，候选使用原创标准库标量循环及解析反向。输入完全固定，参照不调用候选的矩阵或导数 helper，避免同一个错误在两条路径里互相证明。

### 9.1 同一个 MLP，比较完整、TP、TP+SP 三种布局

下列代码块只给输入常量，可以逐行对照前面的 `[4,2]→[4,4]→[4,2]` 形状：

```python
mlp_input = {
    "X": [[1, 0], [0, 1], [1, -1], [-0.5, 0.5]],
    "A": [[1, -0.5, 0.25, -1], [0.5, 1, -1, 0.75]],
    "a": [0.125, -0.25, 0.375, 0.5],
    "B": [[0.5, -1], [1, 0.25], [-0.5, 0.75], [0.25, 0.5]],
    "c": [0.25, -0.125],
    "upstream_numerator": [[1, -0.5], [0.25, 1], [-1, 0.5], [0.5, -0.25]],
}
```

将 `upstream_numerator` 记为 $R$，定义一份逻辑目标：

$$
L=\frac14\sum_{i,j}R_{ij}Z_{ij}.
$$

这是为了让上游梯度明确可查的线性探针目标，不是语言模型的交叉熵。它使真正的 $G=\partial L/\partial Z=R/4$。已经除以全局 4 行，后面不能再对 rank 数或输出宽度额外取 mean。

固定使用精确 GELU：

$$
\phi(u)=\frac{u}{2}\left[1+\operatorname{erf}\left(\frac{u}{\sqrt2}\right)\right].
$$

`erf` 是误差函数，用来表示这里的高斯累计概率；它在 Python 标准库数学模块中有对应函数。参照指定 `approximate='none'`，候选不能悄悄换成 tanh 近似。

解析反向采用：

$$
\begin{aligned}
\phi'(u)
={}&\frac12\left[1+\operatorname{erf}\left(\frac{u}{\sqrt2}\right)\right]\\
&+\frac{u}{\sqrt{2\pi}}e^{-u^2/2}.
\end{aligned}
$$

三条路径这样分工：

| 路径 | 前向 | 反向 |
| --- | --- | --- |
| 完整参照 | 完整 $X,A,a,B,c$，求一次 $L$ | 一次 autograd，保存全部输入/参数梯度 |
| TP | 两个特征片分别计算，部分输出 SUM 后加一次 $c$ | 按解析式求参数片梯度，输入贡献 SUM |
| TP+SP | 输入先按 `[0,1]`/`[2,3]` 行分配，AG 后算特征片，输出 RS | 输出梯度行 AG，输入贡献 RS，复制 bias 梯度 SUM |

模型有 22 个逻辑参数：$A$ 8 个、$a$ 4 个、$B$ 8 个、$c$ 2 个。两片物理保存的参数数值共有 24 个，因为 $c$ 复制了两份；不能把 24 当作模型的独立参数量。

每条路径还检查 $X$ 的 8 个梯度，因此比较对象是全部 30 个导数坐标，而不是只看 loss 恰好接近。前向保存 $U,H,Z,L$，候选还保留每片部分和与 owner 顺序。

SP 的 bias 是一个不用跑 GELU 就能纸面核对的点。由给定 $R/4$ 的行和可得：

$$
\begin{aligned}
D c_0&=[0.3125,\ 0.125],\\
D c_1&=[-0.125,\ 0.0625],\\
\nabla c&=[0.1875,\ 0.1875].
\end{aligned}
$$

这是事先由上游常量推导的预期关系，不是实验输出。检查已有 partial 与 SUM 的关系即可，不另跑一个“错误平均”的网络来凑对照。

这一实验不含 LayerNorm、dropout 或随机流。它检查的是所列 MLP、bias 与布局关系，不能写成已经验证所有 SP 模块。

### 9.2 同一条四 token 序列，比较完整与两位 query owner

第二份固定输入：

```python
context_input = {
    "Q": [[1, 0], [0, 1], [1, 1], [-1, 1]],
    "K": [[1, 0], [0, 1], [1, -1], [-1, 0]],
    "V": [[0, 1], [2, -1], [-1, 2], [1, 0]],
    "upstream_numerator": [[1, -1], [0.5, 1], [-1, 0.5], [1, 2]],
}
```

单头，Q/K/V 宽度都是 2；没有训练 QKV 投影矩阵，Q/K/V 本身就是待求导输入。定义：

$$
\begin{aligned}
P&=\operatorname{softmax}(QK^T/\sqrt2+M),\\
O&=PV,\\
L&=\frac14\sum_{i,j}R_{ij}O_{ij}.
\end{aligned}
$$

rank 0 持全局位置 0、1，rank 1 持 2、3。因果含自身，共有 10 个合法 query-key 位置，每行至少一个。这里只有一份文档，没有 PAD、空行、RoPE 或 dropout。

完整参照做一次密集因果 attention 和 autograd。候选按本地 query 行工作，逻辑聚齐两位 owner 的 K/V，对每行合法 key 使用减去最大值后的 softmax，再按第 6 节解析式反向。

需要留下的对象包括：

- 未加掩码的有限分数、单独的可见性 mask、完整概率 $P$、输出 $O$ 与 $L$。
- 每位 query owner 对全局 K/V 的梯度贡献，以及按坐标 SUM 后归还的结果。
- 所有 Q/K/V 输入梯度，共 24 个坐标。
- 全局行号与 owner，避免数组数值接近却对错位置。

不把负无穷直接写入严格 JSON；保存有限原始分数和 mask，就能保留掩码语义。

另从已经保存的 $P$ 中查看：rank 1 的 query 对 rank 0 合法 key 是否有正概率质量。这个观察可以说明远端 K/V 确实参与原函数，不需要额外再跑一次“每片独立 attention”。

候选临时拼出完整 K/V，是为了把依赖看清。它不是优化后的 ring，不拿其列表大小当 CP 实际显存；这个输入级 attention 也没有模型参数，不能据此声称已验证 DP+CP 的所有权重梯度同步。

### 9.3 一次运行的工作量与检查边界

| 内容 | 参照前向/反向 | 候选前向/反向 | 合计 |
| --- | --- | --- | --- |
| MLP 完整、TP、TP+SP | 1 / 1 | 2 / 2 | 3 F + 3 B |
| 完整、CP attention | 1 / 1 | 1 / 1 | 2 F + 2 B |
| 两份固定输入 | 2 / 2 | 3 / 3 | 5 F + 5 B |

其中 2 次反向使用 autograd，3 次使用标准库解析公式。“一次前向”指用完整 fixture 走一条已列路径；报告仍应列出两个逻辑 owner 各自做的局部块，不能把局部计算从记录里藏掉。

没有 SGD/Adam 更新、随机数、有限差分扫描、预热、计时或真实通信。八 rank 组表只是纸面映射，也不是第三份实验或一次八进程运行。

数值比较事先固定为先检查有限性，再检查：

$$
\begin{aligned}
e&=|x_{\mathrm{candidate}}-x_{\mathrm{reference}}|,\\
e&\le10^{-12}+10^{-10}|x_{\mathrm{reference}}|.
\end{aligned}
$$

形状、坐标覆盖、owner、复制参数一致性与因果 mask 则做精确检查。保存全数组，误差摘要不能替代这些对象。

运行实现应在计算前拒绝覆盖已有结果目录，保存输入原字节、源码身份、版本、dtype、目标与实际调用计数。每完成一条路径就保留结果，若后续失败，记录当前阶段及已完成内容；未执行不能写成误差为零。

只读验证入口只读取已存文件、核身份和保存关系，不导入 Torch，不重新调用候选、参照或解析反向。它验证的是保存记录，不能替代独立算法参照。

如果之后需要真实多卡实验，应另固定一种框架、设备与后端版本、组映射和目标，先做同一输入的正确性对照。当前两份设计不能证明通信重叠、实际内存峰值、任意 shape/mask、混合精度或分布式容错。

### 9.4 从保存结果里找三个具体关系

运行入口需要 Python 3.10 或更新版本，以及本实验固定的 PyTorch 2.8.x+cpu。依赖安装、文件职责和完整命令说明在 Lab74 的 README 中。若已有符合要求的环境，在仓库根目录执行：

```bash
python labs/74-tensor-context-parallel/run_lab.py run --output labs/74-tensor-context-parallel/results/my-run
```

`my-run` 必须是新目录，已有结果不会被覆盖。参考运行保存在同目录的 `results/reference-v1`；`input.json` 是原始输入，`report.json` 保留完整数组、梯度与比较坐标，`manifest.json` 绑定生成源码与文件身份。

这次 CPU float64 参考运行完成了上表的 5 次前向与 5 次反向，没有更新参数。207 个数值对都通过事先规定的容差：

| 对照 | 比较内容 | 数值对 | 最大绝对误差 |
| --- | --- | ---: | ---: |
| TP、TP+SP 各对完整 MLP | U、H、Z、L 和全部 30 个导数 | 142 | `2.220446049250313e-16` |
| CP 对完整 attention | 有限分数、P、O、L 和全部 24 个导数 | 65 | `5.551115123125783e-17` |

误差很小，但仍应看对了哪些东西。下面三个位置尤其值得打开：

1. **输出相同，输入梯度也要完整。** 在 `mlp_tp` 路径里，前向 `owners` 保存两份 `Z_partial`，反向 `owners` 保存两份 `dX_partial`。各自按同坐标相加，才得到完整输出贡献与完整 dX；不能把两份 shape 相同的数组当成不同坐标拼起来。
2. **SP 的复制 bias 收到了不同 token 的贡献。** `mlp_tp_sp` 的 `c_partials` 正好保存 `[0.3125, 0.125]` 与 `[-0.125, 0.0625]`，合并后是 `[0.1875, 0.1875]`，与第 9.1 节纸面行和一致。这里没有“复制参数就必须平均”的规则。
3. **后半段 query 的确在使用前半段 key。** 在 `attention_cp` 保存的 P 中，query 2 分给 key 0、1 的概率总和约为 `0.802224`；query 3 的对应总和约为 `0.526078`。这些值从同一次前向的 P 读取。去掉远端 key 再重新归一化，会改变原函数；当前实验没有为了展示这个错误而额外运行第三份 attention。

再沿 `dK_partial`、`dV_partial` 和 `kv_gradient_shards` 看一遍：query 归谁，不决定它使用的 key/value 梯度最后归谁。归还依据始终是全局 key 坐标。报告中的数值比较与 owner 检查共同支持这一点，单看最终 loss 不够。

只想核查已存包是否完整，可以运行：

```bash
python labs/74-tensor-context-parallel/run_lab.py verify --result labs/74-tensor-context-parallel/results/my-run
```

这个入口读取现有文件、源码身份和保存记录，不重算模型。参考结果支持本章两份固定输入上的布局与梯度关系；真实多卡的通信、内存峰值和速度仍需要相应后端上的实验，不能从这些误差数字推出。

## 10. 哪里不对，先看哪个边界

| 现象 | 优先检查 | 原因 |
| --- | --- | --- |
| 第一层形状对了，非线性后的结果不对 | 切的是输入还是输出，部分和是否先过了 GELU | 非线性不能随意跨过求和 |
| 输出多了一份固定偏移 | bias 加在求和前还是后 | 完整 bias 可能加了两次 |
| 输出相同，上一层训练却不同 | dX 是否收齐所有特征片贡献 | 前向吻合不保证反向完整 |
| 梯度恰好差 TP 倍 | 是否重复相加了相同 loss/复制梯度，或误平均不同贡献 | 逻辑目标与物理副本混淆 |
| SP 输出正常，复制参数逐渐分叉 | bias/归一化参数的不同 token 梯度是否合并 | 各 owner 只算了部分 token |
| CP 后只能利用本地文本 | query 是否取得合法远端 K/V，全局 mask 是否正确 | 切上下文不等于取消跨片依赖 |
| 只有远端 token 的 K/V 梯度不对 | partial dK/dV 是 SUM 还是拼接，是否归还正确 owner | 同一 KV 被多个 query owner 使用 |
| 同 seed，却与完整模型第一步就不同 | 初始化路径、全局坐标、转置轴与复制参数 | 同 seed 不保证正确切片关系 |
| 加卡后速度变差 | 小 GEMM 利用率、通信/启动、暂存和重叠 | 算术量均分不是时间均分 |

## 11. 练习

### 练习 1：名字说切列，代码为什么切第一维

$A$ 是 `[2,4]`，用右乘 $XA$。实际 Linear 的 `weight` 存成 `[4,2]`。TP=2 时，每片 `weight` 应是什么形状、沿哪根物理轴切？接下来 $B$ 是 `[4,2]`，实际存储又该怎么切？

<details>
<summary>展开详解</summary>

第一层切的是 $A$ 的输出列。转置成 `weight=A.T` 后，输出维在第一根轴，所以沿 axis 0 分，得到两片 `[2,2]`。

第二层应让 $B$ 的输入行对应本地 $H_r$ 的特征列。实际 `weight=B.T` 是 `[2,4]`，输入维在 axis 1，所以沿 axis 1 分，得到两片 `[2,2]`。

两个局部 shape 恰好相同，不表示两层沿同一物理轴切。核对时应写明全局坐标：第一层各片管不同输出特征，第二层各片管不同输入特征；shape 只是结果之一。

</details>

### 练习 2：输出偏置和输入梯度，各该怎么合

某个输出位置的两份部分和分别是 $u$、$v$，完整偏置为 $c$。两边先加偏置再 SUM 得到什么？若同一输入位置经两条特征分支的梯度贡献是 2 和 −1，完整 dX 是多少，为什么不能按两个 rank 平均？

<details>
<summary>展开详解</summary>

先加偏置再合并会得到 $u+v+2c$，正确结果是 $u+v+c$。可以先 SUM 部分和，再给逻辑输出加一次偏置。若最终输出复制在两边，两份相同副本不再相加。

输入梯度是 $2+(-1)=1$。两份是同一输入经过不同特征路径的贡献，链式法则要求相加。平均得到 $1/2$ 会减少完整梯度，和正确结果不同。

这里没有两份独立样本目标的平均问题。是否除以某个数应来自 loss 的定义，而不是来自“程序里有两个进程”。

</details>

### 练习 3：SP 的偏置梯度为什么是 SUM

使用第 9 节 MLP 的上游常量。rank 0 负责 token 0、1，rank 1 负责 2、3，逻辑目标除以全局 4 行。解释为什么两边的偏置贡献分别是 `[0.3125, 0.125]`、`[-0.125, 0.0625]`，再说出完整梯度。如果改成各自对本地两行取 mean，目标哪里变了？

<details>
<summary>展开详解</summary>

输出 bias 在每行以系数 1 加入。rank 0 的贡献是两行上游之和，再除以 4：

$$
\begin{aligned}
D c_0&=\frac{[1,-0.5]+[0.25,1]}4\\
&=[0.3125,0.125].
\end{aligned}
$$

rank 1 同理：

$$
\begin{aligned}
D c_1&=\frac{[-1,0.5]+[0.5,-0.25]}4\\
&=[-0.125,0.0625].
\end{aligned}
$$

两份来自不同 token，完整梯度是它们的和 `[0.1875, 0.1875]`。再除以 2 就会少一半。

若每边先除以本地 2 行、然后直接把两份局部 loss 相加，就把当前目标放大两倍。若另外定义恰当权重，理论上可以恢复原目标，但必须把系数写清；尤其行数不等时，不能照搬一个无条件平均。

</details>

### 练习 4：位置 2 的 query 到底能看谁

四 token 因果注意力，rank 0 管全局位置 0、1，rank 1 管 2、3。位置 2 可以访问哪些 key？计算结束后，rank 1 对 key 0 产生的梯度贡献属于谁，应该怎样合并？为什么不能把各 rank 的 dK 沿 query 行拼接？

<details>
<summary>展开详解</summary>

位置 2 可以看全局 key 0、1、2，不能看未来位置 3。因此 rank 1 需要来自 rank 0 的合法 K/V 信息。

rank 1 的 query 对 key 0 的梯度贡献仍然对应全局 key 0。它应与其他 query owner 对 key 0 的贡献 SUM，再交回保存 key 0 的 rank 0。

partial dK 的行索引是 key，不是本地 query。同一 key 会在不同 query owner 的 partial 中出现。按 query 行拼接会把应当相加的贡献错当作不同 key，改变形状或坐标含义。

相对地，dQ 的每行由相应 query owner 负责，因为每个 query 行在这份设计里只由一个 owner 计算。

</details>

### 练习 5：rank 5 在哪些组里

沿本章 $r=t+2c+4d$ 的映射，找出 rank 5 的 TP、CP、DP（不含 CP）和 DP+CP 组。TP=2、CP=2、DP=2、SP 开启、PP=EP=1，需要 8 个还是 16 个 rank？

<details>
<summary>展开详解</summary>

rank 5 对应 $(t,c,d)=(1,0,1)$。

- 固定 $c,d$，改变 $t$：TP 组 `[4,5]`。
- 固定 $t,d$，改变 $c$：CP 组 `[5,7]`。
- 固定 $t,c$，改变 $d$：DP 组 `[1,5]`。
- 固定 $t$，让 $c,d$ 变化：DP+CP 组 `[1,3,5,7]`。

共需要 8 个逻辑 rank。本节 SP 使用已有 TP 组，不再乘一个 SP 因子。

这是给定映射与 EP=PP=1 下的答案。若改变 rank order，成员表会变化；若加入专家轴或流水线轴，先核各自定义，再重新生成坐标，不能把这张表当所有训练程序的固定编号。

</details>

### 练习 6：什么样的对照才是在检查“同一个模型”

有人把完整模型和 TP 模型分别设同一个 seed，看到 loss 接近，就宣布 TP、SP、CP 都正确且会更省显存。请指出这个结论缺少哪些条件，并为本章两份设计列出最关键的比较对象。

<details>
<summary>展开详解</summary>

先确认完整参数与各片参数按同一全局坐标对应，复制参数一致，输入、掩码、逻辑 loss 及归一化一致。两条初始化路径即使用同一 seed，也可能产生不同切片；loss 接近无法单独排除这类问题。

MLP 应比较完整输出与目标，全部 22 个参数梯度及 8 个输入梯度，并核 TP 的 bias 只加一次、dX 各贡献求和、SP token owner 顺序和复制 bias 梯度 SUM。参照采用 dense/autograd，候选用独立解析布局，不能共享同一个错误寻址函数自证一致。

attention 应比较完整概率、输出、目标、24 个 Q/K/V 输入梯度，核全局因果 mask、远端合法 K/V 的参与，以及 partial dK/dV 按全局坐标求和后归还 owner。

这些固定小例子通过，也没有测真实 GPU 峰值、通信吞吐、异步重叠或任意 shape/mask；尤其临时拼完整 K/V 的候选不是 ring 优化实现。正确性证据只能支持实际检查的函数、布局和梯度，性能需另有固定环境下的测量。

</details>
