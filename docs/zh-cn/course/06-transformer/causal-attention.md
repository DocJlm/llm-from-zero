---
id: course-causal-attention
title: 亲手算一次因果 Attention：Q、K、V 与不能偷看的位置
description: 从三个二维向量算出查询、键、值和注意力权重，以前缀一致性、未来扰动与标签错位反例检查单头因果注意力。
kind: course
part: 第六编 · Transformer 的形成与实现
order: 602
prerequisites:
  - id: course-sequence-models
    title: 从bigram与循环状态走向Attention
    link: ./sequence-models
  - id: course-tables-vectors-matrices-tensors
    title: 向量、矩阵与张量形状
    link: /zh-cn/course/03-math-ml/tables-vectors-matrices-tensors
  - id: course-multiclass-softmax-cross-entropy
    title: 稳定softmax与交叉熵
    link: /zh-cn/course/03-math-ml/multiclass-softmax-cross-entropy
  - id: course-next-token-objective
    title: 下一个token的输入与标签
    link: /zh-cn/course/05-text-language/next-token-objective
related:
  - paper-glm
  - lab-glm-blank-infilling
  - course-autoregressive-sampling
  - course-language-model-evaluation
  - course-token-embeddings
  - model-seed-oss
goals:
  - 从输入和投影矩阵算出Q、K、V及其形状
  - 按行完成缩放、因果mask、softmax和加权求和
  - 用未来扰动与前缀一致性检查信息范围
  - 解释注意力输出、标签对齐与位置表示的边界
code: labs/25-attention/attention.py
sources:
  - title: Attention Is All You Need
    url: https://arxiv.org/pdf/1706.03762v1
    version: v1，第3.2节式1、图2及解码器mask；完整15页已读
  - title: nanoGPT CausalSelfAttention
    url: https://github.com/karpathy/nanoGPT/blob/3adf61e154c3fe3fca428ad6bc3818b27a3b8291/model.py#L29-L77
    version: 固定提交3adf61e，第29—77行完整类
  - title: PyTorch scaled_dot_product_attention
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.scaled_dot_product_attention.html
    version: 2.8文档，mask、缩放、dropout与参考计算；2026-09-19核查
---

# 亲手算一次因果 Attention：Q、K、V 与不能偷看的位置

上一章留下了一个问题：当前位置要读取前面的信息，究竟给每个位置多少权重？

这一章只用三个二维向量回答它。我们会列出中间每张表，再改动最后一个输入，检查前两个输出是否跟着变化。算完以后，你应该能指出某一行在读取谁，而不只是记住 `softmax(QKᵀ)V` 这串符号。

## 先分清两个不同的softmax

语言模型最终要在词表中预测一个 token，因此输出层的 softmax 沿着**词表候选**归一化。

Attention 中的 softmax 做另一件事：它沿着**可读取的输入位置**归一化。例如句子有三个位置，就先得到三个读取比例，再混合三个向量。混合结果仍是特征向量，之后才交给后续模块与词表输出层。

所以即使注意力某行是 `[0.2, 0.3, 0.5]`，它也不是“下一个词分别有这三个概率”。这三个数的意思是：从第 0、1、2 个位置各取多少份信息。本章位置从 0 编号，方便与 Python 列表一致。

## 三个输入先变成三种表示

输入矩阵取为：

$$
X=\begin{bmatrix}1&0\\0&1\\1&1\end{bmatrix}.
$$

它有三行，每行对应一个位置；每行两个数是输入特征。它们是手工选的向量，不声称代表某个真实汉字的语义。

对同一份输入，分别做三次线性变换：

$$
\begin{aligned}
Q&=XW_Q,\\
K&=XW_K,\\
V&=XW_V.
\end{aligned}
$$

三个名字是 **Query（查询）**、**Key（键）**、**Value（值）**。名字可以帮助理解计算分工：查询与各个键打分，分数决定如何混合各个值。它们都是数值向量，不是外部数据库中的文本问题、关键词与标准答案。

若输入有 $T$ 个位置、每行宽度为 $d_{\mathrm{in}}$，查询与键的宽度为 $d_k$，值的宽度为 $d_v$，形状是：

| 量 | 形状 |
|---|---|
| $X$ | $T\times d_{\mathrm{in}}$ |
| $W_Q,W_K$ | $d_{\mathrm{in}}\times d_k$ |
| $W_V$ | $d_{\mathrm{in}}\times d_v$ |
| $Q,K$ | $T\times d_k$ |
| $V$ | $T\times d_v$ |

查询与键要点积，所以宽度相同；值的宽度可以不同。这三个投影矩阵是训练要学习的参数。这里先固定它们，把计算看清楚：

$$
W_Q=W_K=\begin{bmatrix}1&0\\0&1\end{bmatrix},
$$

$$
W_V=\begin{bmatrix}2&0\\0&4\end{bmatrix}.
$$

于是 $Q=K=X$，而：

$$
V=\begin{bmatrix}2&0\\0&4\\2&4\end{bmatrix}.
$$

单位矩阵只是为了方便手算。实际模型通常分别学习 $W_Q$、$W_K$，不会要求 Q 与 K 相同。Q、K、V 来自同一组位置，称为**自注意力**；若查询和键值来自不同序列，则属于另一种用法，后面再讨论。

## 每个查询与每个键做一次点积

第 $i$ 个查询与第 $j$ 个键的分数为：

$$
s_{ij}=\frac{q_i\cdot k_j}{\sqrt{d_k}}.
$$

$q_i\cdot k_j$ 是对应分量相乘后求和。把所有位置一起算，就是：

$$
S=\frac{QK^\mathsf{T}}{\sqrt{d_k}}.
$$

$K^\mathsf{T}$ 是转置。$Q$ 为 $T\times d_k$，转置后的 $K$ 为 $d_k\times T$，因此 $S$ 是 $T\times T$。**行表示谁来读，列表示读谁。**

本例 $d_k=2$，所以：

$$
S=\frac{1}{\sqrt2}
\begin{bmatrix}
1&0&1\\
0&1&1\\
1&1&2
\end{bmatrix}.
$$

比如第 1 行第 0 列为 0，因为 $[0,1]\cdot[1,0]=0$；第 2 行第 2 列为 $2/\sqrt2$，因为 $[1,1]\cdot[1,1]=2$。

## 为什么要除以根号宽度

暂时假设查询和键的各分量独立、均值为 0、方差为 1。单个乘积 $q_rk_r$ 的方差为 1。若不同分量的乘积也独立，$d_k$ 项相加后有：

$$
\operatorname{Var}(q\cdot k)=d_k.
$$

因此点积的典型波动会随 $\sqrt{d_k}$ 增长；除以它以后，在这些假设下方差回到 1。

分数差很大时，softmax 会接近把全部权重压在一项上。它对分数的导数里有 $a(1-a)$ 这样的因子，当 $a$ 很接近 0 或 1 时会很小。因此让初始分数尺度较温和，有助于避免过早进入这种区域。原论文采用这一缩放，并讨论大点积下 softmax 梯度的问题。[原论文第 3.2.1 节](https://arxiv.org/pdf/1706.03762v1)

上面的方差计算是教学推导，假设并不保证在训练后的所有向量上成立。我们的手算例子里甚至有 $Q=K$，并不满足查询与键独立。仍然按同一公式除以 $\sqrt2$，是为了实现规定的算法，而不是声称这三个向量恰好满足统计假设。

## 哪些格子必须挡住

假如第 0 个位置能读到第 1 个输入，而它的任务正是预测第 1 个 token，那么答案已经进入输入。训练损失可能很好看，生成时却没有这个未来 token 可读。

所以对下一 token 预测，第 $i$ 个输入位置只能读取 $j\le i$ 的位置。先把不允许的分数替换成负无穷：

$$
\widetilde{s}_{ij}=
\begin{cases}
s_{ij},&j\le i,\\
-\infty,&j>i.
\end{cases}
$$

这个限制叫**因果掩码**，causal mask。本例遮挡后是：

$$
\widetilde S=
\begin{bmatrix}
1/\sqrt2&-\infty&-\infty\\
0&1/\sqrt2&-\infty\\
1/\sqrt2&1/\sqrt2&2/\sqrt2
\end{bmatrix}.
$$

为什么对角线还保留？因为第 $i$ 个输入 token 已经出现了，它用来预测第 $i+1$ 个 token。允许看当前输入，并不等于允许看当前预测的答案。把关系写成表就清楚了：

| 输出所在位置 | 已给定的输入 | 预测标签 |
|---|---|---|
| 0 | A | B |
| 1 | A B | C |

因果 mask 必须和[输入、标签错开一位](/zh-cn/course/05-text-language/next-token-objective)配合。原论文解码器也同时使用右移的输出嵌入与掩码。[原论文第 3.1 节、第 3.2.3 节](https://arxiv.org/pdf/1706.03762v1)

## 每一行归一化，再读取值

对每一行做 softmax：

$$
a_{ij}=\frac{\exp(\widetilde{s}_{ij})}
{\sum_{m=0}^{T-1}\exp(\widetilde{s}_{im})}.
$$

分母里的 $m$ 遍历候选位置。因为 $\exp(-\infty)=0$，被挡住的位置权重为 0。三行近似为：

$$
A\approx
\small
\begin{bmatrix}
1&0&0\\
0.330238&0.669762&0\\
0.248255&0.248255&0.503490
\end{bmatrix}.
$$

第 0 行只有一个允许的位置，归一化后权重必为 1。第 1 行可以单独复算：

$$
\begin{aligned}
a_{10}&=\frac{1}{1+\exp(1/\sqrt2)},\\
a_{11}&=1-a_{10}.
\end{aligned}
$$

最后做加权求和：

$$
O=AV,\qquad o_i=\sum_j a_{ij}v_j.
$$

比如第 1 行输出为：

$$
o_1\approx0.330238[2,0]+0.669762[0,4]
$$

$$
\approx[0.660477,\ 2.679046].
$$

全部结果约为：

$$
O\approx
\begin{bmatrix}
2&0\\
0.660477&2.679046\\
1.503490&3.006980
\end{bmatrix}.
$$

$A$ 是 $T\times T$，$V$ 是 $T\times d_v$，所以输出 $O$ 是 $T\times d_v$。本例第 1 行第二个数甚至大于 1，它显然不是两类别概率。把“特征混合”和“词表预测”分开后，形状就不容易混乱。

## 用最少代码复算第二行

下面这段可以独立运行。它只计算允许的两个位置，等价于把其他位置设为负无穷后再归一化。

```python
import math

scores = [0.0, 1.0 / math.sqrt(2.0)]
maximum = max(scores)
masses = [math.exp(s - maximum) for s in scores]
weights = [m / sum(masses) for m in masses]
values = [[2.0, 0.0], [0.0, 4.0]]
output = [
    sum(weights[j] * values[j][d] for j in range(2))
    for d in range(2)
]
print(weights)
print(output)
```

减去最大值是稳定 softmax 的常用做法，不改变比例。完整实现放在 `labs/25-attention/attention.py`：`self_attention` 做三个投影，`attend` 构造分数、允许矩阵和权重，`matmul` 完成乘法。所有矩阵都先检查形状，代码没有藏在框架调用里。

这里有两个常见错误，值得亲自试一次：

- **把被挡分数设为 0。** $\exp(0)=1$，它仍然参与 softmax，得不到零权重。本例第 0 行错误地变成 `[1/√2, 0, 0]`，两个未来位置都拿到非零比例。
- **先对整行softmax，再直接把未来权重清零。** 剩下的权重和通常小于 1，输出也被额外缩小。若在清零后对剩下项重新归一化，在数学上可以得到正确结果；直接在分数阶段遮挡更清楚，也避免了未来大分数先令合法项下溢的问题。

若整行都被挡住，分母为 0，没有合法分布。本实验会明确报错，不输出一串 NaN。当前的方形因果 mask 保留对角线，因此不会产生空行；以后与 padding mask 组合时，需要重新检查这个条件。

## 检查因果性，直接改动未来输入

解压[第六编实验包](/labs/transformer-basics/transformer-basics.zip)，在包含 `labs` 的目录执行：

```bash
python -X utf8 labs/25-attention/attention.py --out labs/25-attention/runs/first
python -X utf8 labs/25-attention/check_examples.py
```

报告先给出刚才的 Q、K、V、分数、权重和输出。然后只把第 2 个输入从 `[1, 1]` 改成 `[10, -5]`。

若因果计算正确，第 0、1 行输出应保持不变：它们尚不允许读取第 2 行。第 2 行的输出则可以变化。删掉掩码再做同一改动，前面的输出也会变化。这是有实际数值的正反对照，不是凭矩阵看起来像三角形作判断。

检查还比较两种运行：一次计算三个位置，然后取前两行；只输入前两个位置再计算。对这个确定性的因果模块，两者的前两行应相同，称为**前缀一致性**。这段纯 Python 计算没有随机丢弃（dropout）。

再做一个更局部的检查：给未来输入中的一个数字加减一个很小的量，估计前面输出对它的导数。实验得到因果版本为 0，不加掩码的版本非零。导数估计只是数值检查；真正的原因仍然是合法输出没有通向未来输入的计算路径。

## 有掩码，仍然可能学到错误任务

第一种情况发生在 Attention **之前**。如果前处理做了：

$$
x'_i=x_i+x_{i+1},
$$

那么第 $i$ 行本身已经包含未来输入。后面即使严格只读取第 $i$ 行及更早位置，也无法把已经混进来的答案抹掉。

实验的 `mix_future` 故意制造这个错误。同样只改原始第 2 行，因果注意力的第 1 行输出这次会变化。错误不在三角形 mask，而在它上游的输入表示。以后把卷积、归一化、预处理等模块接进模型时，要检查这些模块是否跨过了允许的信息边界。

第二种情况发生在**标签**。输入 ID 为 `[0, 1]`，本来应该预测 `[1, 2]`。若误把标签也设成 `[0, 1]`，模型只需把当前输入复制出来。

我们手工制造这个复制策略：每行把当前输入类别的 logit 设为 10，其余两类为 0。错误标签的平均 NLL 约为 $0.0000908$；正确下一位置标签的平均 NLL 却约为 $10.0000908$。二者相差整整 10。

这并不是模型训练突然变好了，而是评分任务换成了几乎直接提供答案的复制任务。这组算术没有训练任何模型，作用是说明：排查异常低损失时，要先确认模型到底在预测什么。

<AttentionLab />

## 因果掩码没有提供完整的位置表示

再交换本例前两个输入，保留最后一个输入不动。在这个只有一层、没有任何位置表示的实验里，最后一行输出不变。

原因可以直接从公式看出：最后一个查询没变；前两个键值只是成对交换顺序。两个分数和它们的权重随之交换，最终相加还是同一个结果。这个查询能知道“有这两份内容”，却无法仅凭这次加权求和区分它们谁先谁后。

因果 mask 的确规定了谁能读取谁，所以并非整个计算完全不含顺序约束。这里得到的不变性只针对**当前这个单层、无位置输入、末查询不变、可见前缀成对重排**的实验，不能推广为所有多层因果网络都无法区分顺序。

接下来需要更明确的位置表示，也需要让不同组表示学会不同的读取方式。这会引出位置编码和多头注意力；先把本章的一头算准，再把模块扩展。

## 对照源码时找这几步

[nanoGPT 的固定版本](https://github.com/karpathy/nanoGPT/blob/3adf61e154c3fe3fca428ad6bc3818b27a3b8291/model.py#L29-L77)在 `CausalSelfAttention` 中把 Q、K、V 三次投影合成一次较宽的线性变换，再切成三份。它的手写分支依次做点积、缩放、`masked_fill(-inf)`、沿最后一维 softmax、乘 V；顺序与本章一致。完整类还包含多头拆分、dropout和输出投影，属于后续要补齐的部分。

其另一个分支调用 PyTorch 的 `scaled_dot_product_attention`。官方文档列出的参考计算正好可以对照这些步骤。这个 API 的布尔 mask 中 `True` 表示允许参与；不同 API 的 mask 约定未必相同，迁移代码前要读文档。[PyTorch 2.8 SDPA 文档](https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.scaled_dot_product_attention.html)

### 只算最后一行，行号应该从几开始？ {#last-query}

把上面的三个键都留下，只重算最后一个查询。它在小表里是第 0 行，在原句中却位于位置 2。先把三个分数都设成 0，给三个位置各放一个值 10、20、30。

| 用来比较的查询位置 | 可以读的键 | 输出 |
| --- | --- | ---: |
| 原句位置 2 | 0、1、2 | 20 |
| 小表行号 0 | 0 | 10 |

分数相等时，每个合法位置分到相同的比例。第二种写法没读到未来，却漏掉了两个合法位置。只检查“未来不能改变过去”抓不到它。把单行结果与完整计算的末行对照，才能发现这次遗漏。

用 [PyTorch 2.8 的 SDPA](https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.scaled_dot_product_attention.html) 时，`is_causal=True` 对长方形分数表按左上角对齐。若新查询接在两个缓存位置后，可显式比较 `key_position <= query_position`，把结果作为布尔 `attn_mask` 传入，保留 `is_causal=False`。这里的 `True` 表示允许读取。还要按实际缓存去掉无效槽。

进一步看[MSA带读](/zh-cn/papers/minimax-msa)与[Lab140](/zh-cn/labs/sparse-blocks)：选历史块之前也要遮住未来，当前块仍须遵守token级因果性。

[Lab145缓存实验](/zh-cn/labs/expert-cache#cache-contract)继续检查注意力之外的路由是否也保持因果性；[Large带读](/zh-cn/papers/hunyuan-large#source-and-storage)区分KV来源、变换与实际存储。

[Dense显式头维交互](/zh-cn/models/hunyuan-dense#position-boundary)检查Q投影与KV形状为何不总由隐藏宽度均分；[Lab146](/zh-cn/labs/mode-boundaries#training-recovery)继续验证请求绑定与缓存恢复。

在[Hy4选址交互](/zh-cn/models/hunyuan-hy4)中，只读有效因果位置，并把没有值向量的sink放回softmax分母；[Lab149](/zh-cn/labs/index-reuse#model-contract)给出完整小模型合同。

## 练习

### 1. Q、K、V分别有多大？

输入有 5 个位置，输入宽度 4，查询和键宽度 2，值宽度 3。写出三种投影、分数表和输出的形状。

<details><summary>展开解答</summary>

$W_Q,W_K$ 为 $4\times2$，$W_V$ 为 $4\times3$；Q、K 为 $5\times2$，V 为 $5\times3$。$QK^\mathsf{T}$ 为 $5\times5$，每行对五个键位置打分。权重乘 V 后，输出为 $5\times3$。查询与键宽度要匹配点积，值宽度不必等于它们。

</details>

### 2. 第一行为什么不是原始分数？

本例第 0 行允许的分数为 $1/\sqrt2$。为什么它的权重和输出分别是 1 与 `[2, 0]`？

<details><summary>展开解答</summary>

因为这一行只有一个允许的位置，softmax分子与分母相同，权重就是1。输出为 $1v_0=[2,0]$。若仅有一个候选，原始分数本身再大也不会令它的权重超过1。这个输出是值向量，不要求各分量和为1。

</details>

### 3. 0能否表示禁止读取？

某行分数为 `[2, 0]`，第二个位置应被挡住。直接保留这个 0，会给第二项多大权重？

<details><summary>展开解答</summary>

权重为 $1/(e^2+1)\approx0.119203$，不为0。要让它不参与，应在softmax前将分数设为负无穷，或只对允许的候选计算归一化。把“分数为0”当作“概率为0”混淆了指数变换前后的量。

</details>

### 4. 怎样发现掩码之前的泄漏？

在注意力之前，把所有输入求平均，再把这个均值加到每个位置。后面保留严格的因果 mask，这样可以用于下一 token 预测吗？

<details><summary>展开解答</summary>

如果平均包含尚未出现的位置，就不可以。未来输入通过全序列均值流入了每个位置。测试时只改未来输入，前面的输出若变化，就揭示了这条路径。可以改为只用合法前缀计算相应统计量，但仍需核对整个计算图与生成时的实现是否一致。

</details>

### 5. 标签没有错位时低损失说明什么？

三类logits为 `[10, 0, 0]`。标签0的NLL几乎为0，标签1的NLL约为10。如果输入本身就是类别0，应该先检查什么？

<details><summary>展开解答</summary>

先检查任务要求预测当前输入还是下一token，以及标签是否已经在调用方或模型内部错位。若任务是下一token、真正标签为1，却错误用0评分，低损失只是复制输入得到的捷径。因果mask允许看当前输入，因此不能替标签对齐负责；也要避免调用方和模型各错位一次。

</details>

### 6. 最后一个查询能分清前缀顺序吗？

在本章的一层无位置实验中，仅交换前两个键及其对应的值，最后一个查询不变。为什么最后输出相同？这能证明所有因果Transformer都不理解顺序吗？

<details><summary>展开解答</summary>

分数、softmax权重和对应值一起交换，有限项求和的结果不变。这个结论依赖单层计算、无位置特征、最后查询及可见集合不变。它不能推广到带位置表示、不同可见前缀或多层更新后的整个网络。实验指出的是这一模块需要补充的信息，并非所有模型的能力结论。

</details>


## 延伸：问题和原文都已给全时

抽取式问答给定整段材料，一次圈出答案的两端。BERT 让问题和正文位置在每层都能互相读取，再给每个位置分别打起点分和终点分。[读图 1 并手算四个位置](/zh-cn/papers/bert)

## 延伸：只让一段历史进入注意力

[Mistral7B带读](/zh-cn/papers/mistral-7b)把本章的因果mask改成局部窗口，再逐层推导可达范围。用[窗口与槽位交互](/zh-cn/papers/mistral-7b#mistral-window)观察直接读取与间接传递的区别，接着在[抽屉标签实验](/zh-cn/labs/label-window)构造窗口之外的反事实。
