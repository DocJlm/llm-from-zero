---
id: course-linear-attention-state
title: 不逐条保存历史，怎样继续读：线性注意力与状态更新
description: 从三个位置的加权平均推导S与z状态，用同键写入反例理解有限状态，再逐步推导Delta纠错、KDA通道遗忘和带文档边界的分块恢复。
kind: course
part: 第九编 · 现代架构与规模规律
order: 909
prerequisites:
  - id: course-causal-attention
    title: 亲手算一次因果Attention
    link: /zh-cn/course/06-transformer/causal-attention
  - id: course-multi-head-attention
    title: 多个头怎样一起读
    link: /zh-cn/course/06-transformer/multi-head
  - id: course-hybrid-attention
    title: 每层看多远：局部、全局与真正的缓存
    link: ./hybrid-attention
related:
  - model-kimi-linear
  - course-sequence-packing
  - course-torch-autograd
goals:
  - 从显式加权平均推导分子矩阵与分母向量状态
  - 区分改变相似度与对同一相似度作等价计算
  - 用文档边界、padding和梯度依赖检查递推与分块实现
  - 由状态上的平方误差推导Delta与KDA，并说清有限状态的资源边界
code: labs/50-linear-state/linear_state.py
sources:
  - title: Transformers are RNNs
    url: https://arxiv.org/abs/2006.16236v3
    version: v3；§3、算法1、附录A/C；采用公式和表5另核原页图
  - title: Kimi Linear Technical Report
    url: https://github.com/MoonshotAI/Kimi-Linear/blob/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/tech_report.pdf
    version: 8c1d85eb；§2.1、§3、附录B/C；式1与UT及写入区间
  - title: FLA naive KDA reference
    url: https://github.com/fla-org/flash-linear-attention/blob/f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641/fla/ops/kda/naive.py
    version: f0de028b；两函数全文核查；本章实验为另写的CPU float64实现
---

# 不逐条保存历史，怎样继续读：线性注意力与状态更新

学习助手读过“列表可以保存多个分数”，又读到“字典可以按名字找到分数”。当它处理下一条笔记时，我们希望此前的信息还能参与计算。

已经学过的带 KV cache 的注意力会保存历史的键和值。另一个思路是：每读一条记录，就修改一份固定形状的状态；下一次只带着这份状态继续算。这样能省下随历史增长的键值存储，但必须回答两个问题：**状态里到底保存了什么？不同历史会不会被压成同一个状态？**

先用三个位置算清楚。下面的向量都是我们指定的数，不是某个真实模型对中文笔记的测量结果。

## 三条记录，先照常做加权平均

暂时只看一个注意力头。查询 $q$ 和键 $k$ 各有两个数；值 $v$ 有三个数。前两者决定“读多少”，后者决定“读到什么”。

|位置|查询 $q$|键 $k$|值 $v$|
|---|---|---|---|
|1|$(1,1)$|$(1,1)$|$(2,0,1)$|
|2|$(2,1)$|$(1,2)$|$(0,3,1)$|
|3|$(1,2)$|$(2,1)$|$(1,1,2)$|

这里用非负的点积作为相似度，再除以相似度之和。位置2读取前两个值的相似度是

$$
q_2^Tk_1=3,\qquad q_2^Tk_2=4.
$$

于是输出为

$$
o_2=\frac{3v_1+4v_2}{3+4}
=\left(\frac67,\frac{12}7,1\right).
$$

注意这里没有对点积做指数运算，也没有 softmax。这已经是另一种相似度规则。我们接下来改写的是**这套规则的计算方法**。

如果把分母忘掉，输出会变成 $(6,12,7)$。它依然包含键和值的信息，但不再是这个加权平均。分母需要和分子一起保留。

## 把求和移到查询之前

用 $C$ 表示查询和键的特征宽度，$M$ 表示值的宽度；本例 $C=2,M=3$。先把历史存成

$$
\begin{aligned}
S_t&=\sum_{j=1}^t k_jv_j^T\in\mathbb R^{C\times M},\\
z_t&=\sum_{j=1}^t k_j\in\mathbb R^C.
\end{aligned}
$$

$k_jv_j^T$ 是外积：让键的每个分量分别乘上整个值向量。第一条记录写入的是

$$
\begin{bmatrix}1\\1\end{bmatrix}
\begin{bmatrix}2&0&1\end{bmatrix}
=\begin{bmatrix}2&0&1\\2&0&1\end{bmatrix}.
$$

查询到来时计算

$$
o_t=\frac{q_t^TS_t}{q_t^Tz_t}
\in\mathbb R^M.
$$

为什么成立？逐项展开分子：

$$
\begin{aligned}
q_t^TS_t
&=q_t^T\sum_{j=1}^t k_jv_j^T\\
&=\sum_{j=1}^t(q_t^Tk_j)v_j^T.
\end{aligned}
$$

这就是原来各个值的相似度加权和。只是先把与当前查询无关的部分加起来了。为了方便书写，最后把行向量的输出看成长度为 $M$ 的向量，代码也是如此。

更有用的是，状态可以一步步更新：

$$
\begin{aligned}
S_t&=S_{t-1}+k_tv_t^T,\\
z_t&=z_{t-1}+k_t.
\end{aligned}
$$

初态全零。**先写入当前位置，再读取**，因此位置 $t$ 可以看到自己，不能看到未来。这与此前的因果注意力约定一致。

三个位置结束后：

$$
\begin{aligned}
S_1&=\begin{bmatrix}2&0&1\\2&0&1\end{bmatrix},
&z_1&=\begin{bmatrix}1\\1\end{bmatrix},\\
S_2&=\begin{bmatrix}2&3&2\\2&6&3\end{bmatrix},
&z_2&=\begin{bmatrix}2\\3\end{bmatrix},\\
S_3&=\begin{bmatrix}4&5&6\\3&7&5\end{bmatrix},
&z_3&=\begin{bmatrix}4\\4\end{bmatrix}.
\end{aligned}
$$

第三个查询的分子是 $(10,19,16)$，分母是12，输出就是 $(10/12,19/12,16/12)$。

这段代码可以独立运行，输出三次读出和末态：

```python
import torch

Q = torch.tensor([[1, 1], [2, 1], [1, 2]], dtype=torch.float64)
K = torch.tensor([[1, 1], [1, 2], [2, 1]], dtype=torch.float64)
V = torch.tensor([[2, 0, 1], [0, 3, 1], [1, 1, 2]], dtype=torch.float64)
S = torch.zeros(2, 3, dtype=torch.float64)
z = torch.zeros(2, dtype=torch.float64)
outputs = []
for q, k, v in zip(Q, K, V):
    S = S + torch.outer(k, v)
    z = z + k
    denominator = q @ z
    if denominator <= 0:
        raise ValueError("当前查询没有正的相似度分母")
    outputs.append(q @ S / denominator)
print(torch.stack(outputs))  # shape: [3, 3]
print(S, z)
```

## “线性”说的是哪件事

原始查询和键可能带负数，直接点积不适合当这里的非负权重。一种做法是先映射到非负特征，再计算内积：

$$
\operatorname{sim}(q,k)=\phi(q)^T\phi(k).
$$

$\phi$ 读作“特征映射”。例如原始《Transformers are RNNs》采用逐元素的 $\mathrm{ELU}(x)+1$，也就是

$$
\phi(x)=
\begin{cases}
x+1,&x\ge0,\\
e^x,&x<0.
\end{cases}
$$

对于这样的映射，将前面所有 $q,k$ 换成 $\phi(q),\phi(k)$，推导照常成立。映射本身可以是非线性的；“线性注意力”主要指固定特征宽度后，处理长度为 $T$ 的序列所需的核心算术量随 $T$ 线性增长。

逐条更新 $C\times M$ 的状态，每条的核心量级是 $O(CM)$，总共 $O(TCM)$。如果仍然显式构造所有位置对的矩阵，就没有用上这个计算优势。

标准 softmax 注意力使用指数点积核。对任意实数输入，它一般不能由这里这样固定、有限维的特征映射精确表示。换成 ELU+1 后，**显式核计算和状态递推彼此相等；它们与原 softmax 注意力不必相等**。需要重新训练和评测模型，才能讨论能力变化。[原论文§3.2–3.3](https://arxiv.org/pdf/2006.16236v3)

实现还常把分母写成 $q^Tz+\varepsilon$。这个小正数会改变输出，所以对照程序必须使用相同的 $\varepsilon$。Lab50分别检查 $\varepsilon=0$ 和 $10^{-6}$，没有一边加、一边不加。

浮点运算也有边界。数学里的 $e^{-1000}$ 为正，浮点计算却可能下溢成0；用 `ELU(-1000)+1` 也可能舍入成0。实验会拒绝有效查询的零分母，不能因为加了一个小数就把“没有合法权重”当成正常读出。

### 把同一行分数交给三种算法 {#three-readouts}

回到位置 2。先不改打分，第一种算法显式计算两个相似度 3 和 4，第二种只拿 $S_2,z_2$ 读一次。两者第一通道都会得到 $6/7$。

第三种算法把 3、4 原样送入 softmax，暂时不做额外缩放，单独观察指数的影响。相减后相当于把 −1、0 送进去。第一条记录的权重从 $3/7$ 变成 $1/(1+e)$。这两条记录在第一通道写的是 2 和 0，读出就变成 $2/(1+e)$，约 0.537883。

```python
import math

explicit = (3 * 2 + 4 * 0) / (3 + 4)
state = (2 * 2 + 1 * 2) / (2 * 2 + 1 * 3)
exponential = 2 / (1 + math.exp(1))
assert explicit == state
print(round(explicit, 6), round(exponential, 6))
```

前两种交换了求和顺序，第三种改了权重规则。如果程序与参考结果不符，先看归一化前究竟用了 3、4，还是两个指数。

## 连续状态要记住当前是哪篇文档

现在把上述三个有效位置放到物理位置0、1、3，位置2留作 padding。再在4、5放入另一篇文档：

```text
物理位置：  0   1    2   3   4   5
文档编号： 10  10   -1  10  11  11
有效位置： 是  是   否  是  是  是
```

padding 是填充位置，不是第三条记录。处理它时输出零，$S,z$ 不变，文档内有效位置计数也不变。位置3仍接着文档10计算，因此它的输出仍是 $(10/12,19/12,16/12)$。

到位置4时，文档11开始。先清零状态，再写入文档11的第一条记录；否则它会读到文档10的内容。这正是[文档打包](../08-data-pretraining/sequence-packing)里要隔离的跨文档依赖，只是这里通过重置状态实现。

若在物理位置2处理完后暂停，下次从3继续，单独保存矩阵并不够。还需要知道：下一物理位置是3，当前文档是10，这篇文档已经写入了两个有效位置。Lab50还会保存固定输入文件、特征映射、精度和 $\varepsilon$ 等配置身份，加载时逐项对照，再核状态形状和文档位置。标准入口从这份固定输入建立张量；保存函数本身不检查调用者此前有没有改过张量。状态是否与前缀计算一致，由独立验证器重新算一遍确认。

程序允许 padding 夹在同一文档内部；新文档开始后，旧文档编号不能再次出现。本章的接口没有管理多篇交错文档各自的状态。如果需要交错服务多个请求，应为每个请求分别保存状态，不能只让编号来回切换。

在内存里分段调用时，保留计算图可以检查完整梯度。写成 JSON 再读回来，只恢复数值状态和后续前向输出，**不会恢复保存之前的自动求导图**。推理续算与训练时跨段反传要分别设计。

一段操作先加一，后一段先减半再减一。把两段各自从零算起再相加，能得到顺次执行的结果吗？按[混元 TurboS 图 4 的分段算例](/zh-cn/papers/hunyuan-turbos#_3-图4里的箭头如何变成算式)核一遍。第二段除了带来自己的改动，也会缩小第一段传来的数。

### 一次恢复，为什么要检查紧接着的第一格？ {#first-after-resume}

用 Lab50 第一行做对照。处理完物理位置 2 后，矩阵还是 $S_2$，分母向量还是 $(2,3)$。把这时的记录分成两份。第一份原样接着算，第二份保留文档编号和进度，却把矩阵和分母向量清零。

| 接着读的位置 | 正常恢复 | 误清零后恢复 |
| --- | --- | --- |
| 3，文档 10 的第三条 | $(10/12,19/12,16/12)$ | $(1,1,2)$ |
| 4，文档 11 的第一条 | $(1,-1,2)$ | $(1,-1,2)$ |
| 5，文档 11 的第二条 | $(15/7,5/7,6/7)$ | $(15/7,5/7,6/7)$ |

位置 3 的错误分支只剩刚写进去的一条记录，归一化后读到的恰好是它自己的值。到了位置 4，两种算法都按规则开始新文档，差异被抹去了。只看位置 5 或最终状态，就会误以为恢复完全正确。

下面一段在解压后的 `labs/50-linear-state` 目录运行。先把检查点写成一段 JSON 文本，再从同一段文本各自还原一份。这里没有写入磁盘。两次都解码很重要，因为 `stream` 会更新传入的状态，文档编号和计数列表不能让两组实验共用。

```python
import json
import linear_state as lab

fixture = lab.read_fixture()
x = lab.inputs(fixture)
args = (x, fixture["doc"], fixture["valid"])
_, prefix = lab.stream(*args, stop=3)
saved = json.dumps(lab.checkpoint(prefix, "linear"))

def resume(clear):
    s = lab.load_checkpoint(json.loads(saved), fixture, "linear")
    if clear:
        s["S"][0].zero_()
        s["z"][0].zero_()
    return lab.stream(*args, state=s)[0][0]

a, b = resume(False), resume(True)
print([round(v, 6) for v in (a - b).abs().amax(dim=1).tolist()])
```

输出是 `[0.666667, 0.0, 0.0]`。这是三个位置分别取三个通道中最大的绝对差。对照只改了数值状态，正常恢复时不要做那两次清零。

## 固定形状也意味着信息会混合

把特征和值都缩到一个数。两个键都取1，查询也取1，依次写入值2和6。最后 $S=8,z=2$，读出4。交换写入顺序，末态依然是 $S=8,z=2$，读出仍是4。

这两段历史在当前状态表示里无法区分。如果任务要求“只记住最后一次修改”，简单平均就不适合这个规则。

这里没有引入额外位置表示，比较的是已经给定的键和值。真实网络可以通过位置、前层表示或不同状态更新编码顺序，因此不能由这个反例断言所有线性注意力模型都不认识顺序。它说明的是：**当两段历史已经落到同一份状态，后续只看这份状态的同一个读出函数无法再区分它们。**

## Delta：先看记忆里写错了多少

还用矩阵 $S\in\mathbb R^{C\times M}$，把它看成一张从键到值的临时映射。给定键 $k$，它当前读出的值是 $S^Tk$。

如果新记录希望这个键对应 $v$，可以先计算平方误差：

$$
\mathcal L(S)=\frac12\|S^Tk-v\|^2.
$$

这里对**上下文状态**求梯度，不是重新训练生成 $q,k,v$ 的投影参数。写出状态第 $a$ 行、第 $b$ 列的偏导：

$$
\begin{aligned}
\frac{\partial\mathcal L}{\partial S_{ab}}
&=k_a\left(\sum_c S_{cb}k_c-v_b\right),\\
\nabla_S\mathcal L
&=k(S^Tk-v)^T.
\end{aligned}
$$

用步长 $\beta$ 更新这张临时映射：

$$
\begin{aligned}
S_{\mathrm{new}}
&=S-\beta k(S^Tk-v)^T\\
&=S+\beta k(v-S^Tk)^T.
\end{aligned}
$$

这个误差修正规则叫 **Delta rule**。它只补上当前预测与目标之间的差，不是每次都把整个 $kv^T$ 无条件加进去。

若 $\|k\|=1$ 且 $\beta=1$，代回去可得

$$
S_{\mathrm{new}}^Tk
=S^Tk+(v-S^Tk)(k^Tk)=v.
$$

这个键方向立即读出新值。对任意与 $k$ 正交的方向 $r$，由于 $k^Tr=0$，有 $S_{\mathrm{new}}^Tr=S^Tr$，该方向不受这次更新影响。非单位键或其他 $\beta$ 下则不能直接说“一次完全覆盖”。

回到一维同键例子，$k=1,\beta=1$：先写2再写6，末态为6；反过来则为2。更新规则换了，顺序开始改变末态。这仍是构造算术，不能直接证明它解决了真实语言模型中的全部记忆问题。

如果一句话分两次读，中途究竟要带回什么？[Qwen 门控状态的三步手算](../../models/qwen-hybrid-state#carry-one-number)先只留一个数，再用真实检查点的门参数做四次断点续算。

## KDA：先分通道遗忘，再修正

一张映射会混入陈旧信息。Kimi Delta Attention（KDA）在纠错之前，先让键特征的各个通道衰减。设

$$
\alpha\in(0,1]^C,\qquad D_\alpha=\operatorname{diag}(\alpha).
$$

`diag` 把向量放到方阵对角线。$D_\alpha S$ 会缩放 $S$ 的每一行，也就是键的通道；不是缩放值的列。

一次更新分成四件事：

$$
\begin{aligned}
\widetilde S_t&=D_{\alpha_t}S_{t-1},\\
e_t&=v_t-\widetilde S_t^Tk_t,\\
S_t&=\widetilde S_t+\beta_tk_te_t^T,\\
o_t&=S_t^Tq_t.
\end{aligned}
$$

因此转移形式是

$$
S_t=(I-\beta_tk_tk_t^T)D_{\alpha_t}S_{t-1}
+\beta_tk_tv_t^T.
$$

$I$ 是 $C\times C$ 的单位矩阵。这个读出没有前面的 $z$ 和归一化分母；KDA不是简单平均公式的另一种数值实现。[Kimi报告§2–3](https://github.com/MoonshotAI/Kimi-Linear/blob/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/tech_report.pdf)

用两行两列的状态做一次手算：

$$
\begin{gathered}
S=\begin{bmatrix}2&-1\\1&3\end{bmatrix},\\
k=\begin{bmatrix}0.6\\0.8\end{bmatrix},\qquad
v=\begin{bmatrix}-1\\2\end{bmatrix}.
\end{gathered}
$$

再取 $\alpha=(0.4,0.9),\beta=0.7$。先衰减得到

$$
\widetilde S=\begin{bmatrix}0.8&-0.4\\0.9&2.7\end{bmatrix}.
$$

旧读出是 $(1.2,1.92)$，所以误差是 $(-2.2,0.08)$。修正以后

$$
S_{\mathrm{new}}
=\begin{bmatrix}-0.124&-0.3664\\-0.332&2.7448\end{bmatrix}.
$$

下面同时计算等价的转移矩阵形式，以及一个调错顺序的形式：

```python
import torch

d = torch.float64
S = torch.tensor([[2, -1], [1, 3]], dtype=d)
k = torch.tensor([0.6, 0.8], dtype=d)
v = torch.tensor([-1, 2], dtype=d)
alpha = torch.tensor([0.4, 0.9], dtype=d)
beta = 0.7
D = torch.diag(alpha)
A = torch.eye(2, dtype=d) - beta * torch.outer(k, k)
decayed = D @ S
correct = decayed + beta * torch.outer(k, v - k @ decayed)
transition = A @ D @ S + beta * torch.outer(k, v)
wrong = D @ A @ S + beta * torch.outer(k, v)
assert torch.allclose(correct, transition, atol=1e-14, rtol=0)
print(correct)
print((correct - wrong).abs().max().item())  # 约0.504
```

不能先用未衰减的状态算误差，再随意把遗忘挪到后面。一般情况下，两个矩阵相乘的顺序不能交换。

当所有通道的 $\alpha$ 都相同，$D_\alpha=aI$，两个**线性状态算子**可以交换。这对应标量遗忘的 Gated DeltaNet 特例。比较时加法写入项 $\beta kv^T$ 保持相同；它不意味着把“纠错并写入”这个完整操作放到衰减前后都一样。后者可能连新写入也一起衰减。

还要区分三个“门”：$\alpha$ 控制旧状态各行保留多少，$\beta$ 控制误差修正量，完整网络里的输出门控制读出之后的信号。Lab50只实现前两者及核心读出，不含短卷积、输出门或混合MLA层；[Kimi Linear专题](/zh-cn/models/kimi-linear)才讨论完整架构。

## 分块算，为什么还能接上同一状态

逐个位置递推容易理解。训练时也可以把一段的计算整理成矩阵运算，但结果必须等于同一更新规则。Lab50 的随包报告列出整段、`1+2+3`、`2+4` 和六个单步。进一步把五个间隙各自选为切开或不断开，共有 32 种切法。对固定输入的四组线性注意力设置和三种 KDA 算法，逐一比较输出、末态和梯度，224 组对照的最大绝对差小于 $2\times10^{-16}$。

块内出现新文档，要拆成独立段；padding 跳过写入。不能因为一个物理块共用一次矩阵乘法，就让其中两篇文档混在同一个状态里。

<details>
<summary>深入：从误差递推得到一个下三角求解</summary>

只看同一文档的连续 $L$ 个有效位置，段初状态为 $S_0$。把每个位置的键按行排成 $K\in\mathbb R^{L\times C}$，值排成 $V\in\mathbb R^{L\times M}$。

定义累计衰减，乘法逐通道进行：

$$
\Gamma_r=\prod_{s=1}^{r}\alpha_s.
$$

位置 $i$ 写入的信息，传播到位置 $r$ 时只经过 **$i$ 之后** 的衰减：

$$
\prod_{s=i+1}^{r}\alpha_s
=\frac{\Gamma_r}{\Gamma_i}.
$$

当 $i=r$，乘积为空，等于1；不能把本位置的写入再衰减一次。本段直接按这个区间定义计算，避免混淆原文不同记号的端点。

令 $B_\beta=\operatorname{diag}(\beta_1,\ldots,\beta_L)$，并令

$$
K^+=\Gamma\odot K,\qquad K^-=K/\Gamma.
$$

$\odot$ 和除法都是逐元素操作。把前面误差对后面误差的影响整理出来，得到

$$
\begin{aligned}
R={}&I\\
&+\operatorname{StrictTril}\!\left(B_\beta K^+(K^-)^T\right).
\end{aligned}
$$

`StrictTril` 只保留严格下三角：行 $r$ 只依赖 $i<r$ 的旧写入。$R$ 的对角线全为1，因此可以从第一行到最后一行依次求解

$$
RA=B_\beta.
$$

不需要真的求出一个一般矩阵的逆。随后计算

$$
\begin{aligned}
W&=AK^+,\qquad U=AV,\\
E&=U-WS_0.
\end{aligned}
$$

$W$ 的形状为 $L\times C$，$U,E$ 为 $L\times M$。$E$ 汇总了每个位置的实际误差写入贡献。查询排成 $Q\in\mathbb R^{L\times C}$，所有输出为

$$
\begin{aligned}
O={}&(\Gamma\odot Q)S_0\\
&+\operatorname{Tril}
\left((\Gamma\odot Q)(K^-)^T\right)E.
\end{aligned}
$$

这里 `Tril` **包含对角线**，因为输出可以读到自己刚写入的值。末态为

$$
\begin{aligned}
S_L={}&\operatorname{diag}(\Gamma_L)S_0\\
&+\left((\Gamma_L/\Gamma)\odot K\right)^TE.
\end{aligned}
$$

Lab50用 `torch.linalg.solve_triangular` 实现，并比较每一个输入、初态和门参数的梯度。这是温和衰减下的教学实现。长序列中，分别算出两个极小的 $\Gamma$ 再相除可能出现 $0/0$；生产算法需要更仔细地分块和处理对数差，不能从小例等价推出任意长度稳定。

</details>

一个可独立运行的下溢反例：

```python
import math

top, bottom = math.exp(-1001), math.exp(-1000)
print(top, bottom)          # 0.0 0.0
if bottom == 0:
    print("先分别指数再相除，分母已经变成0")
print(math.exp(-1001 - (-1000)))  # 0.36787944117144233
```

把六个位置分成两块，只保留第一块结束时的状态。按[块内输出和块末状态的区分](/zh-cn/papers/kimi-linear#整块输出与块末状态)列出两张表，再用[从中间接着算的实验](/zh-cn/labs/kimi-linear#实验五-状态续算与因果性)复查后半段。只比较最后一个位置，可能漏掉块内前几步的错误。

## 反向检查不能只看前向末态

两个错误实现也可能给出相同末态，却在中间读出、文档边界或梯度上不同。Lab50同时检查每个位置的每个输出通道。

对于加法状态的**未归一化分子** $\bar o_t=q_t^TS_t$，设来自后面的梯度为 $g_t\in\mathbb R^M$。查询只作用于当前输出，所以

$$
\nabla_{q_t}\mathcal L=S_tg_t.
$$

键和值会影响同文档此后的输出。可以反向累计

$$
A_t=\sum_{r\ge t}q_rg_r^T,
$$

然后计算

$$
\nabla_{k_t}\mathcal L=A_tv_t,
\qquad
\nabla_{v_t}\mathcal L=A_t^Tk_t.
$$

真正的输出还有一次除法。暂时省略位置下标，记向量分子为 $n=q^TS$、标量分母为 $d=q^Tz+\varepsilon$，则 $o=n/d$。若后续传回向量梯度 $g=\partial L/\partial o$，除法把它分成两条支路：

$$
\frac{\partial L}{\partial n}=\frac{g}{d},
\qquad
\frac{\partial L}{\partial d}=-\frac{g\cdot n}{d^2}.
$$

第二条支路还要传回查询 $q$ 和累计键 $z$。例如只有一个值 $v$ 且 $\varepsilon=0$ 时，输出 $(q^Tk)v/(q^Tk)=v$ 不随查询改变；分子支路和分母支路对查询的影响正好抵消。若只算分子，就会错过这个抵消。

这解释了原论文算法1为什么前向累计一次、反向累计一次。它只算分子的反向；真正归一化输出还要经过除法和分母的链式法则。Lab50另外核完整输出梯度，不把二者混称。[原论文算法1与附录A](https://arxiv.org/pdf/2006.16236v3)

实验的标量目标只是数值探针：十个有效输出，每个三通道，平方误差之和乘 $1/2$ 后除以30。它用于校验导数，不表示模型学会了笔记任务。

真实CPU结果包括：

|检查|结果|
|---|---|
|正特征/ELU+1，各自两种epsilon|显式式与递推输出、状态和梯度一致至浮点误差|
|KDA逐步、转移、分块，四种切法|输出、末态、梯度最大差约 $1.11\times10^{-16}$|
|独立标准库468坐标中心差分|KDA最大差约 $1.85\times10^{-11}$；ELU零点附近最大约 $1.37\times10^{-8}$|
|未来、其他文档、padding的禁路径|2694项线性检查和两组各3828项KDA检查全为0|
|合法依赖路径|有非零对照，避免全零输出蒙混过关|
|真实JSON保存到位置3，再继续至6|输出及末态与连续计算一致|

ELU在零点的一阶导数连续，但两侧二阶导数不同。本例原始输入恰有零，固定差分步长 $10^{-6}$ 下误差较大；这组使用单独记录的容差，不把全部检查都放宽。原始输入、输出和检查结果在Lab50中保留。

从[第九编 CPU 实验包](/labs/architecture-experiments/architecture-experiments.zip)解压后包含 `labs` 的目录运行：

```bash
python -X utf8 labs/50-linear-state/linear_state.py
python -X utf8 labs/50-linear-state/check_examples.py
python -X utf8 labs/50-linear-state/verify_saved.py
```

第一条默认只输出摘要，不写文件。要保存自己的结果，增加 `--output-dir` 并给一个尚不存在的目录。现有正式报告位于 `labs/50-linear-state/runs/cpu-fixed-v2`，不会被默认命令覆盖。完整步骤见[Lab50 README](https://github.com/DocJlm/llm-from-zero/tree/main/labs/50-linear-state)。

## 缓存变小，不等于整套训练都恒定内存

单头归一化线性注意力保存 $CM+C$ 个状态数；KDA核心保存 $CM$ 个。取 $C=2,M=3$：前者8个，后者6个；float64每数8字节，分别是64和48字节。批次两个成员则乘2。

推广到 $B$ 个成员、$H$ 个同宽头，数值状态分别为

$$
BH(CM+C),\qquad BHCM.
$$

这不包含权重、请求身份、输出缓冲和自动求导中间量。普通逐步PyTorch反向会保留计算图；原论文的固定形状累加器也不代表整网的输入、输出和所有激活都不随序列增长。

混合模型如果还含全局注意力层，这些层的KV仍可能随长度增长。状态更新层减少的资源，要和那些层分别核算。单个Python循环的耗时也无法代表融合GPU内核或完整服务。

读历史速度表同样要对齐条件。原始线性注意力论文表5(b)在CIFAR-10单图生成、batch=1的GPU列里，缓存softmax为70.4秒、linear为61.3秒，比值约1.15。它和不同batch吞吐比较回答的问题不同，不能取一个大倍率放到所有今天的语言模型上。[原论文附录C、表5](https://arxiv.org/pdf/2006.16236v3)

## 出错时先沿信息流找原因

如果分块后和整段不同，先检查断点是否落在文档中间、有没有丢掉文档身份、是否重复写入边界位置。如果新文档的首个输出受旧文档影响，检查清零是否发生在写入之前。

如果前向接近但梯度不一致，检查是否在分块边界 `detach` 了状态、是否遗漏归一化分母的导数、UT里是否把严格下三角和含对角线下三角混用。磁盘恢复后没有保存前的梯度是本实验定义的边界，不是前向恢复失败。

如果KDA输出异常，先检查 $\alpha$ 是按状态的行衰减，还是误按列；误差是否由衰减后的状态算出；输入给的是 $\log\alpha$ 还是 $\alpha$。Lab50的字段名是 `logalpha`，核心内部再取指数。

如果只在长块出错，不能先断言递推公式不成立。先检查衰减下溢和比值计算，再检查分块边界。机制正确、数值稳定和实际更快是三种不同的验证。

继续用[两格记忆交互](/zh-cn/models/hunyuan-turbos)观察遗漏局部历史的后果，再到[Lab147](/zh-cn/labs/state-budget)核完整矩阵状态与注意力缓存。

## 练习

### 1. 状态里为什么不是只有一个矩阵

一个批次有3个成员、4个头，$C=8,M=6$。归一化线性注意力和KDA核心各保存多少状态数？以float32计多少字节？如果前者不保存 $z$，会丢掉什么？

<details>
<summary>查看解答</summary>

归一化线性注意力每头 $8\times6+8=56$ 个数，总数 $3\times4\times56=672$，float32为2688字节。KDA每头48个，总数576，2304字节。

$z$ 保存键特征的累计和，用于当前查询的相似度分母 $q^Tz$。只存 $S$ 可以计算加权和，无法一般地恢复原来的归一化平均。上述字节只计数值状态，没有把整个模型或训练内存算进去。

</details>

### 2. 手算第三个位置，并改变epsilon

利用本章的 $S_3,z_3,q_3$ 计算输出。如果为了容易手算，暂取 $\varepsilon=1$，输出怎样变化？这还是原来的加权平均吗？

<details>
<summary>查看解答</summary>

$q_3=(1,2)$，因此分子是第一行加两倍第二行，即 $(10,19,16)$。分母为 $1\times4+2\times4=12$，输出 $(5/6,19/12,4/3)$。

加 $\varepsilon=1$ 后分母13，输出 $(10/13,19/13,16/13)$。它不再是原权重和为1的那次平均，而是整个原输出乘 $12/13$。实际实现常用远小于1的epsilon，但比较等价实现时仍须对齐它。

</details>

### 3. padding和新文档分别做什么

文档编号为 `[10,10,-1,10,11,11]`，有效掩码为 `[1,1,0,1,1,1]`。处理前三个物理位置后保存。恢复时应该从哪里继续，文档内已经写了几次？如果恢复时直接将 $S,z$ 清零会怎样？

<details>
<summary>查看解答</summary>

下一物理位置为3，当前文档10已经写入两次。位置2是padding，不增加有效计数，也不结束文档。

位置3应在已有两次写入上继续；清零会丢掉这篇文档前半部。只有进入位置4的文档11时才先清零。保存还需要绑定输入、映射、epsilon和状态形状，否则数值能加载也不代表在继续同一计算。JSON恢复不重建保存前的自动求导图。

</details>

### 4. 平均和纠错会怎样处理重复键

一维查询和键都为1，先写2再写6。分别用归一化相加和 $\beta=1$ 的Delta规则计算末态与输出，再交换顺序。由此能否断言所有线性模型都不认识顺序？

<details>
<summary>查看解答</summary>

相加规则两种顺序都得到 $S=8,z=2$，输出4。Delta从零出发，先写2得到状态2，再更新 $S\leftarrow S+(6-S)$ 得到6；反序最后得到2。

两者是不同的状态更新，不应要求输出相等。这个例子只证明给定键值且没有额外位置表示时，加法末态发生碰撞。真实网络可能改变键值表示或更新规则，所以不能推广成对所有线性模型的顺序能力结论。

</details>

### 5. 一次KDA手算，并找出不能交换的地方

使用本章的二维反例，算出衰减后的状态、误差和更新。为什么把 $\alpha$ 换成 $(0.6,0.6)$ 时，两个线性状态算子能交换，却仍不能随意把完整写入放到衰减之前？

<details>
<summary>查看解答</summary>

衰减状态是 $[[0.8,-0.4],[0.9,2.7]]$，键读出 $(1.2,1.92)$，误差 $(-2.2,0.08)$。$\beta k=(0.42,0.56)$，其与误差的外积为 $[[-0.924,0.0336],[-1.232,0.0448]]$。相加得到 $[[-0.124,-0.3664],[-0.332,2.7448]]$。

非标量对角矩阵与 $I-\beta kk^T$ 一般不交换；实验反序后的最大元素差为0.504。标量情形是 $0.6I$，它与任意同形矩阵交换。但这只涉及作用在旧状态上的线性部分。如果先完成含 $\beta kv^T$ 的新写入，再整体乘0.6，新写入也会被缩小；这与保持写入项不变的原公式不同。

</details>

### 6. 怎样判断“固定状态”的资源结论

有人看到本章KDA只存一个固定形状的 $S$，就说“任意长输入的整个模型训练和推理都只占相同内存，而且一定比softmax快”。请指出至少三项还缺的条件，并说明本章实验到底验证了什么。

<details>
<summary>查看解答</summary>

首先，只数了这一类层的核心状态，未数权重、输出和可能存在的全局注意力KV。其次，训练自动求导还可能保存每步激活和计算图，不能把推理状态账当完整训练内存。再次，实际速度取决于批次、序列长度、硬件、精度、kernel和是否已有KV缓存；小CPU机制循环不提供GPU性能结论。

本章验证了固定输入和规则下，显式计算、递推、分块得到一致的输出/末态/梯度；文档和因果禁路径不泄漏；前向检查点恢复可接续同一输入。它没有训练语言模型，也没有证明长上下文质量、生产数值稳定性或通用速度排名。

</details>


沿[MiniMax‑01专题](/zh-cn/models/minimax01)看70个线性层与10个softmax层怎样组合，再用[原报告带读](/zh-cn/papers/minimax01)和[Lab136](/zh-cn/labs/lightning-state)核对状态、分块与历史回答。
