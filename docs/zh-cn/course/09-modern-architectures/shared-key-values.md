---
id: course-shared-key-values
title: 查询头不必各存一份历史：MHA、MQA与GQA
description: 用四个查询头、两个键值头算清共享关系，逐项核对投影、注意力运算和缓存，并证明平均已有头为什么通常会改变结果。
kind: course
part: 第九编 · 现代架构与规模规律
order: 903
prerequisites:
  - id: course-architecture-budgets
    title: 模型变大之前，先把预算和对照算清
    link: /zh-cn/course/09-modern-architectures/architecture-budgets
  - id: course-multi-head-attention
    title: 多个头怎样一起读：拆分、独立权重与输出投影
    link: /zh-cn/course/06-transformer/multi-head
related:
  - course-rotary-long-context
  - course-causal-attention
  - model-qwen3
  - model-gpt-oss
goals:
  - 给出每个查询头使用哪个键值头的明确映射
  - 从真实维度分别计算投影参数、attention core运算和KV缓存
  - 区分复制相同投影的严格等价与平均不同投影的有损转换
  - 解释共享参数的梯度为什么汇合，以及缓存节省不等于整体等比例加速
code: labs/43-attention-positions/attention_positions.py
sources:
  - title: Fast Transformer Decoding — One Write-Head is All You Need
    url: https://arxiv.org/abs/1911.02150v1
    version: v1；第2至4节、表1至3
  - title: GQA — Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints
    url: https://arxiv.org/abs/2305.13245v3
    version: v3；第2至3节、图1至6、附录A
---

# 查询头不必各存一份历史：MHA、MQA与GQA

中文学习助手读完一段笔记，准备继续生成。此前每个位置的 K、V 已经算过，因此我们把它们留在缓存里，新 token 只计算自己的投影，再查询这段历史。

如果有 32 个注意力头，我们此前给每个头分别存一份 K 和 V。历史越长，存储和反复读取这些内容的开销就越大。一个很具体的问题是：**能否保留 32 种查询方式，却让其中几个查询头使用同一份历史 K、V？**

可以。但要分清“查询不同”和“可供查询的表示不同”。共享 K、V 后，各头仍能产生不同注意力分布；同时，模型也少了一部分独立的表示能力。下面用四个查询头把这件事算清。

## 四个人提问，两套键值表示

先回忆单个头的计算。当前位置的查询向量为 $q$，历史位置 $j$ 的键和值为 $k_j,v_j$：

$$
s_j=\frac{q^\top k_j}{\sqrt{d_k}},\qquad
p_j=\frac{e^{s_j}}{\sum_{u\in\mathcal V}e^{s_u}}.
$$

$$
o=\sum_{j\in\mathcal V}p_jv_j.
$$

$d_k$ 是查询和键的通道数，$\mathcal V$ 是因果掩码允许看到的位置集合。这里仍然是前面学过的注意力计算。

现在让查询头数为 $H_q=4$、键值头数为 $H_{kv}=2$。头从 0 编号：

| 查询头 | 使用的键值头 | 自己的查询投影 |
|---|---|---|
| 0 | 0 | $W_Q^{(0)}$ |
| 1 | 0 | $W_Q^{(1)}$ |
| 2 | 1 | $W_Q^{(2)}$ |
| 3 | 1 | $W_Q^{(3)}$ |

查询头 0 和 1 看到相同的键和值，但它们的 $q$ 可以不同，所以打分、概率和输出都可以不同。共享并没有要求把两个查询向量平均起来。

这叫**分组查询注意力**，英文 Grouped-Query Attention，简称 **GQA**。均匀分组时要求 $H_q$ 能被 $H_{kv}$ 整除。每组查询头数为

$$
r=H_q/H_{kv}.
$$

查询头 $h$ 使用的键值头编号是

$$
g(h)=\left\lfloor\frac{h}{r}\right\rfloor.
$$

下取整表示去掉小数部分。对于 $r=2$，四个编号经过整数除法得到 `0, 0, 1, 1`：

```python
query_heads = 4
for kv_heads in [1, 2, 4]:
    group_size = query_heads // kv_heads
    mapping = [h // group_size for h in range(query_heads)]
    print(kv_heads, mapping)
```

三个输出依次是 `[0,0,0,0]`、`[0,0,1,1]`、`[0,1,2,3]`。它们对应同一套记号的三个情况：

- **多查询注意力 MQA**（Multi-Query Attention）：$H_{kv}=1$，所有查询头共享一套 K、V。
- **GQA**：取中间数量的键值头，例如这里的 2。
- **多头注意力 MHA**（Multi-Head Attention）：$H_{kv}=H_q$，每个查询头有自己的 K、V。

有些资料用“GQA-8”表示 **8 个键值组**，不表示每组 8 个查询头。看配置时先找清楚字段含义。

## 投影维度怎样变化

用一个可以完整打印的配置：输入 $X$ 的形状为 `[B,T,d]`，取 $B=2,T=7,d=6$；四个查询头，每头 $d_k=4$，值向量每头 $d_v=3$，两个键值头。

这里故意让 $H_qd_k\ne d$。头的总通道数不必总等于输入宽度，只要相应线性层的形状一致。

按 PyTorch `Linear` 的 `[输出通道, 输入通道]` 权重布局，无偏置投影是：

| 权重 | 一般形状 | 本例形状 | 参数数 |
|---|---|---|---:|
| $W_Q$ | $[H_qd_k,d]$ | `[16,6]` | 96 |
| $W_K$ | $[H_{kv}d_k,d]$ | `[8,6]` | 48 |
| $W_V$ | $[H_{kv}d_v,d]$ | `[6,6]` | 36 |
| $W_O$ | $[d,H_qd_v]$ | `[6,12]` | 72 |

总计 $96+48+36+72=252$ 个参数。这是**一层注意力的四个投影**，没有把 FFN、归一化、Embedding 算进来。

投影后把通道拆成头，再交换时间轴和头轴：

$$
\begin{aligned}
Q&:[2,4,7,4],\\
K&:[2,2,7,4],\\
V&:[2,2,7,3].
\end{aligned}
$$

一般写作 `[batch, heads, time, channels]`。每个查询头先取它所属组的 K、V：

$$
O_h=\operatorname{softmax}\!\left(
\frac{Q_hK_{g(h)}^\top}{\sqrt{d_k}}+M
\right)V_{g(h)}.
$$

$M$ 在可见位置是 0，在未来位置是负无穷。每个 $O_h$ 仍有 $d_v$ 个通道。四个输出拼接为 `[2,7,12]`，最后经过 $W_O$ 回到 `[2,7,6]`。

下面的代码独立实现这次计算，暂不加位置旋转，好让头的对应关系保持清楚：

```python
import math
import torch

g = torch.Generator().manual_seed(20260920)
B, T, d, Hq, Hkv, dk, dv = 2, 7, 6, 4, 2, 4, 3

def random(*shape):
    return torch.randn(*shape, generator=g, dtype=torch.float64) * 0.4

x = random(B, T, d)
wq, wk = random(Hq * dk, d), random(Hkv * dk, d)
wv, wo = random(Hkv * dv, d), random(d, Hq * dv)
q = (x @ wq.T).reshape(B, T, Hq, dk).transpose(1, 2)
k = (x @ wk.T).reshape(B, T, Hkv, dk).transpose(1, 2)
v = (x @ wv.T).reshape(B, T, Hkv, dv).transpose(1, 2)
mapping = torch.arange(Hq) // (Hq // Hkv)
keys = k.index_select(1, mapping)
values = v.index_select(1, mapping)
scores = q @ keys.transpose(-1, -2) / math.sqrt(dk)
future = torch.triu(torch.ones(T, T, dtype=torch.bool), diagonal=1)
probs = scores.masked_fill(future, -torch.inf).softmax(dim=-1)
heads = probs @ values
merged = heads.transpose(1, 2).reshape(B, T, Hq * dv)
output = merged @ wo.T
print(q.shape, k.shape, v.shape, output.shape)
assert output.shape == (2, 7, 6)
assert torch.allclose(probs.sum(-1), torch.ones(B, Hq, T, dtype=torch.float64))
```

`index_select` 按头编号选取 K、V。这份便于教学的实现会创建扩展后的临时张量；实际缓存仍可以只保留两个头。高效内核可以直接按组访问，从而避免显式复制。本段代码的意义是核对计算关系，不是演示最快的实现。

用[MiMo 的投影行数](/zh-cn/models/mimo-v2-5-6#read-qkv-shape)做一次反推。先盖住头数，从矩阵形状猜有几组键和值，再打开[文件核对实验](/zh-cn/labs/mimo-evidence-ledger#cache-cases)检查自己抄到的是哪一层。如果不同层采用不同分组，只看第一层就乘总层数会漏掉差异。

### 把 1 号头和 2 号头换个座位 {#move-query-heads}

假设一段代码按 `h % 2` 取组号，得到 `[0,1,0,1]`。能不能让它读原来按 `[0,0,1,1]` 训练的权重？先在纸上给每个查询头写上它原来的组号，再把两个中间的头互换。

| 新座位 | 搬来的原查询头 | 它需要的原键值头 |
| ---: | ---: | ---: |
| 0 | 0 | 0 |
| 1 | 2 | 1 |
| 2 | 1 | 0 |
| 3 | 3 | 1 |

每个查询头占 $W_Q$ 的 4 行，所以交换的是第 4 至 7 行与第 8 至 11 行，行号从 0 开始。各头输出还有自己的去处。1 号头原来的 3 个输出通道搬到 2 号座位，接收它们的 $W_O$ 也要交换相应的列，也就是第 3 至 5 列与第 6 至 8 列。K、V 两组的顺序始终没动。

用 Lab43 的固定输入和位置旋转做对照，比较两条序列共 84 个输出元素。只换分组规则，最大绝对差约 0.873580。把 Q 的头轴和输出投影的列块一起重排，差约为 $1.1\times10^{-16}$。这解释了为什么检查形状还不够，连哪三列接收同一个头的输出也得查。

## 省了什么，没有省什么

先按乘法和加法各一次 FLOP 计数；只计矩阵乘法，暂不计 softmax、掩码、位置旋转、数据搬运和反向传播。

四个投影的参数数为

$$
\begin{aligned}
P_{\mathrm{attn}}
&=dH_qd_k+dH_{kv}(d_k+d_v)\\
&\quad+dH_qd_v.
\end{aligned}
$$

按[第 901 课的乘加口径](./architecture-budgets#trace-dense-products)，一次 $B\times T$ 输入的投影运算量估为 $2BTP_{\mathrm{attn}}$。减少 $H_{kv}$ 会减少 K、V 投影，但 Q 和输出投影不变。

接着看 attention core，也就是投影以后算 $QK^\top$、再用概率加权 V 的部分。若像上面代码那样计算完整的 $T\times T$ 矩阵，主要矩阵运算为

$$
F_{\mathrm{core}}=2BH_qT^2(d_k+d_v).
$$

这个式子里没有 $H_{kv}$。每个查询头仍要产生自己的 $T\times T$ 分数，以及自己的值向量加权和。因果掩码不等于代码自动跳过了未来位置的矩阵乘法；若内核确实只计算下三角，则可把 $T^2$ 换成 $T(T+1)/2$。

固定其余维度，本例的账如下：

| 键值头 | 投影参数 | 投影 FLOPs | 完整 core FLOPs | BF16 KV 字节 |
|---:|---:|---:|---:|---:|
| 1 | 210 | 5880 | 5488 | 196 |
| 2 | 252 | 7056 | 5488 | 392 |
| 4 | 336 | 9408 | 5488 | 784 |

缓存存的是每个历史位置的 K、V。若 $L$ 层的维度都相同、已有 $T$ 个位置、每个缓存元素占 $s$ 字节，**逻辑有效内容**需要

$$
M_{\mathrm{KV}}=LBTH_{kv}(d_k+d_v)s.
$$

例如，设一个假想模型有 32 层，$B=1,T=8192,H_q=32$，$d_k=d_v=128$，BF16 每元素 2 字节。那么 MHA 的有效 KV 为 4 GiB；$H_{kv}=8$ 时为 1 GiB；MQA 为 128 MiB。三者的查询头都还是 32 个。

这些数字不包含权重、激活、临时分数、分配器余量和缓存预留空间。实现若预分配 32768 个位置，在实际只读了 8192 个位置时，分配量仍可能按前者计算。GQA 也不能自动免除分页、并行复制等额外开销。

生成一个新 token 时，新查询会反复读取历史 K、V。MQA/GQA 减少需要读取的键值数据，在受内存带宽限制的解码中尤其有用；prefill 的矩阵计算占比、内核、batch、权重读取情况不同，收益也会不同。**KV 缩小四倍，不等于整个模型快四倍。**

共享键值和缩短窗口分别改哪一个乘数？对照[Mistral 的缓存算例](/zh-cn/models/mistral-early#_3-gqa省下的是哪些东西)，先固定保存的位置数只改头数，再把头数改回去，只留最近一半的位置。两次算出的字节数可以相同，可查询的历史范围却不同。

## 把已有头平均起来，会发生什么

一种转换方法是把几个 MHA 头的 K/V 投影平均，作为 GQA 投影的初始值。线性投影确实满足

$$
\frac{W_1x+W_2x}{2}
=\left(\frac{W_1+W_2}{2}\right)x.
$$

但注意力中间还有 softmax，这一步是非线性的。投影的平均不等于最终输出保持原样。

只看最后一个查询位置，它可以看见两个 token。设两个头的查询都为 1，键的通道数也为 1：

| 头 | 两个键 | 两个值 |
|---|---|---|
| 0 | `[0,2]` | `[0,1]` |
| 1 | `[2,0]` | `[0,1]` |

头 0 的输出是 $e^2/(1+e^2)\approx0.880797$；头 1 的输出是 $1/(1+e^2)\approx0.119203$。把键平均后，两头都拿到 `[1,1]`，输出都变成 0.5。若输出投影是恒等映射，最终向量从 `[0.880797,0.119203]` 变成 `[0.5,0.5]`。

```python
import math

def weighted_value(keys):
    top = max(keys)
    exp_scores = [math.exp(k - top) for k in keys]
    p = [e / sum(exp_scores) for e in exp_scores]
    return p[0] * 0 + p[1] * 1

before = [weighted_value([0, 2]), weighted_value([2, 0])]
after = [weighted_value([1, 1])] * 2
print(before)
print(after)
assert abs(before[0] - after[0]) > 0.3
```

因此，平均投影是一种**需要评估与适配的初始化方案**。GQA 原论文把这种转换和继续训练结合起来；它在 T5 编码器—解码器模型的解码侧做实验，以原预训练步数的一部分继续训练，再分别微调下游任务。论文中的 5% 是其采用的继续训练比例，不是“平均后只损失 5% 能力”。相关对照还显示了初始化方式和继续训练量的影响。[GQA，第2至3节](https://arxiv.org/abs/2305.13245v3)

MQA 原论文的质量对照则通过加宽 FFN 补偿减少的注意力参数，让若干模型总参数量保持相近。因此它回答的是这种重新分配参数的方案如何表现，并非只改一个字段、其他权重原封不动的无损压缩实验。[MQA，第4节](https://arxiv.org/abs/1911.02150v1)

### 哪种情况可以严格一致

反过来，先有一个 GQA 模型，把某组 K/V 权重原样复制到组内所有查询头，就能构造一个对应的 MHA 模型。两者的每次查询用到相同 Q/K/V，softmax 和输出投影也相同，因此输出相同，浮点计算顺序可能带来末位误差。

这不是证明任意 MHA 都可压缩，而是一个很有用的实现检查：如果连这个受控例子都不一致，很可能是头映射、reshape 顺序或输出拼接写错了。

训练时，共享的键值权重会收到组内多个查询头传回的梯度。若把它先复制成两份独立权重分别求导，再把两份梯度相加，就应得到共享参数的梯度。原因仍是[计算图中的分支贡献相加](/zh-cn/course/03-math-ml/chain-rule-computation-graphs)，不是把梯度再平均一次。

### 两条梯度究竟怎样合并？ {#sum-head-gradients}

取所有输出元素的平方和作为目标。把 Lab43 第 0 组的 K、V 分别复制给查询头 0 和 1，让两份权重各自求梯度。每个投影只拿出第 0 行第 0 列来看，下面是这次 CPU 计算的结果，保留六位小数。

| 梯度来自哪里 | K 投影 | V 投影 |
| --- | ---: | ---: |
| 头 0 这一份 | 0.010604 | −1.264922 |
| 头 1 这一份 | 0.095021 | −1.254055 |
| 用同一份共享权重直接求导 | 0.105625 | −2.518977 |

若共享参数增加一个小量，两条路径的参数会同时增加同一个小量，所以两份贡献都要留下。用未舍入的数相加，再与共享版本比较，全部 K、V 权重梯度的最大绝对差小于 $3\times10^{-15}$。若先把两数平均，表中 V 的结果只有约 −1.259488。这与把整个训练目标从“求和”改为“求平均”是两次不同的操作。

还可以打开下一课的[第二块回放](./rotary-and-long-context#second-block-probabilities)，在位置 3 切换查询头 0 和 1。观察两头使用哪一个键值头，再看它们给“学习”分配的权重是否相同。

## 运行与核对

Lab43 用固定种子生成输入和投影；七个位置的标签是 `<bos>、我、学习、注意力、记录、完成、<eos>`。这些标签帮助观察位置，随机向量没有经过语言模型训练。实验同时包含下一章的旋转位置；头共享的两条路径使用完全相同的位置设置。

在[第九编 CPU 实验包](/labs/architecture-experiments/architecture-experiments.zip)解压后包含 `labs` 的目录运行：

```bash
python -X utf8 labs/43-attention-positions/attention_positions.py
python -X utf8 labs/43-attention-positions/check_examples.py
python -X utf8 labs/43-attention-positions/verify_saved.py
```

默认只打印结果。要保存自己的一次结果，用 `--output` 指定一个不存在的新目录，例如 `labs/43-attention-positions/runs/my-first-run`；已有目录会拒绝覆盖。

固定正式结果中，共享 K/V 的版本与原样复制权重的 MHA 输出最大差约为 $1.1\times10^{-16}$；另一项单独构造的平均反例是 0.880797/0.119203 对 0.5/0.5。实验还用不依赖 PyTorch 的标量循环逐项复算投影、旋转、softmax 和输出，避免两个相似的张量实现共享同一个错误。

最小配置只需要 CPU。若想进一步缩小，先把 batch 从 2 改为 1，保留七个位置。若另改长度，除了位置标签和分块长度的和，还要修改实验中取位置 3、5 做检查的固定索引；不能把 `Hq=4,Hkv=3` 当成当前均匀分组实现的合法配置。改变配置得到的是新的实验结果，应保存到新目录。不要拿这几个随机位置的误差报告评价真实模型的回答能力。

## 常见错误怎样定位

- **输出形状对，数值却不同**：先打印头映射。`[0,1,0,1]` 与本章连续分组的 `[0,0,1,1]` 是不同分组，投影权重必须与之匹配。
- **把输出通道缩成 $H_{kv}d_v$**：仍有 $H_q$ 个查询头输出，拼接后应是 $H_qd_v$。
- **缓存没有缩小**：检查是不是把重复后的 K/V 存了下来。教学代码扩展 K/V 用于计算，但存储应保留紧凑的键值头轴。
- **预计计算量也随 KV 头数等比例下降**：检查是否漏算全部查询头的分数矩阵与加权求和。
- **平均转换后误差很大**：这通常不违反公式。先跑“相同权重复制”的严格等价检查，再单独评价平均转换和后续训练。

## 练习

### 1．六个查询头，两个键值头

列出每个查询头对应的键值头。若有人使用 `h % 2`，会得到相同映射吗？

<details><summary>展开解答</summary>

每组有 $6/2=3$ 个查询头，`h // 3` 得到 `[0,0,0,1,1,1]`。`h % 2` 得到 `[0,1,0,1,0,1]`，两者分组不同。交错分组本身可以定义，但要相应重排查询投影和输出投影的头通道，不能只换这一行就声称兼容同一组权重。

</details>

### 2．把本例改成 MHA

保持 $d=6,H_q=4,d_k=4,d_v=3$，只把 $H_{kv}$ 从 2 改成 4，四个投影分别有多少参数？

<details><summary>展开解答</summary>

Q 为 $16\times6=96$，K 为 $16\times6=96$，V 为 $12\times6=72$，O 为 $6\times12=72$，合计 336。相比 GQA 的 252 多 84，但 Q/O 没有变化。不能把整层参数简单乘二。

</details>

### 3．实际 float64 缓存多大

本例只有一层，$B=2,T=7,H_{kv}=2,d_k=4,d_v=3$。若缓存使用每元素 8 字节的 float64，K、V 合计多少字节？

<details><summary>展开解答</summary>

元素数为 $2\times7\times2\times(4+3)=196$，需要 1568 字节。表格中的 392 是按每元素 2 字节算的条件预算。本实验实际 float64 张量不能拿 BF16 的预算当实测占用；此外还存在输出和临时张量。

</details>

### 4．长度翻倍，哪些账翻几倍

其余条件不变，把 $T$ 从 7 改成 14。投影计算、有效缓存和完整方形 attention core 各怎样变化？

<details><summary>展开解答</summary>

投影计算和有效缓存随 $T$ 线性增长，都翻倍；完整方形 core 随 $T^2$ 增长，变成四倍。若计算的是理想因果下三角，有效位置对从 $7\times8/2=28$ 变为 $14\times15/2=105$，比例为 3.75，有限长度下不恰好是 4。

</details>

### 5．平均反例里，查询仍能不同吗

共享键 `[1,1]` 后，若两个查询标量分别为 1 和 2，是否会恢复原来的两个输出？

<details><summary>展开解答</summary>

不会。两头的分数分别是 `[1,1]` 和 `[2,2]`，每行 softmax 都是 `[0.5,0.5]`，所以输出都为 0.5。查询不同通常可以产生不同分布，但这个例子里的两个键完全相同，没有可供查询区分的键方向。

</details>

### 6．哪一个实验能证明什么

A：复制同组的 K/V 权重后，GQA 与 MHA 输出一致。B：把真实模型不同头平均后，在验证集上有损失变化。C：同一设备上完整解码测得耗时下降。三者分别支持什么结论？

<details><summary>展开解答</summary>

A 支持本实现满足指定共享权重条件下的计算等价，不证明任意模型可以无损压缩。B 衡量转换对该数据和模型的影响；若继续训练，需同时记录训练预算和评价条件。C 支持该硬件、内核、batch、长度等设置下的实际性能变化，不能直接由 A/B 推出，也不能推广成固定四倍加速。

</details>

下一章把位置放回 Q/K，检查同一段笔记一次读完与分几块读完为什么应当一致：[旋转位置与长上下文](/zh-cn/course/09-modern-architectures/rotary-and-long-context)。

Minitron 8B 的 48 个查询头和 8 个键值头怎样接到一条 4096 维残差上？可以沿查询投影和输出投影分别算一次。[从真实投影读出头数](/zh-cn/models/minitron)
