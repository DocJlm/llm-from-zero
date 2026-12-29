---
id: course-sequence-packing
title: 把文档装进训练序列，边界怎样保留
description: 手工对齐BOS/EOS和跨文档标签，执行普通因果与文档内块因果注意力，用输入梯度和逐篇计算检查打包是否改变训练任务。
kind: course
part: 第八编 · 数据工程与预训练
order: 804
prerequisites:
  - id: course-data-mixtures
    title: 多种数据怎样混合
    link: ./data-mixtures
  - id: course-next-token-objective
    title: 下一个token的训练目标与标签构造
    link: /zh-cn/course/05-text-language/next-token-objective
  - id: course-causal-attention
    title: 因果注意力
    link: /zh-cn/course/06-transformer/causal-attention
related:
  - course-positional-information
  - course-moving-training-to-gpu
  - course-loss-input-contracts
goals:
  - 完整对齐打包前后的输入、目标、文档编号和位置编号
  - 分开处理注意力范围、位置重置和损失忽略
  - 用前向扰动和反向梯度检验文档之间是否存在依赖
  - 按全部有效目标数汇总损失与梯度，核对截断和补齐的账
code: labs/37-data-mixture-packing/mixture_packing.py
sources:
  - title: Smol Training Playbook
    url: https://huggingface.co/spaces/HuggingFaceTB/smol-training-playbook
    version: 179c71bb4a1c10c8be98768dea04fbc2cfc8e9f9；Document Masking与Data Loader相关正文
  - title: PyTorch cross_entropy
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.cross_entropy.html
    version: 2.8；类别索引、ignore_index、sum与mean
  - title: PyTorch scaled_dot_product_attention
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.scaled_dot_product_attention.html
    version: 2.8；布尔mask的True表示允许参与注意力，手写实验不依赖融合后端
---

# 把文档装进训练序列，边界怎样保留

从上一章各取一篇概念、代码和问答，分别有 8、15、20 个有效预测目标。最直接的做法是每篇占张量的一行，短行补齐到 20。三行共分配 60 个位置，其中只有 43 个位置计算损失。

能不能把短文档接到同一行里，让空位少一些？可以，但“接起来”不只改变数组形状。后一篇如果能读到前一篇、位置编号变了，或多出一次“文档结束后预测另一篇开头”的监督，训练的就不再是原来那三个独立任务。

**序列打包（sequence packing）**就是把多段材料安排进训练序列。本章检查打包时的三项约定：看哪些位置、使用什么位置编号、哪些目标算损失。

## 先只装“学”和“写码”

这里暂用一张六项小词表，方便手算：`PAD=0`、`BOS=1`、`EOS=2`、`学=3`、`写=4`、`码=5`。它与 Lab37 的正式 104 项词表分开；数字只用于这个小例子。

两个完整文档是：

```text
文档0：BOS 学 EOS
文档1：BOS 写 码 EOS
```

按下一个 token 预测，第一篇有两个有效目标“学、EOS”，第二篇有三个“写、码、EOS”，共五个。把完整序列先串接，再做一次右移：

```text
串接：BOS 学 EOS BOS 写 码 EOS
输入：BOS 学 EOS BOS 写 码
目标：学  EOS BOS 写  码 EOS
```

这比逐篇训练多出一个 `EOS→BOS` 目标。若我们希望每篇仍独立开始，就把这个跨文档目标标记为 `-100`，让它不进入损失。最后补到宽度 8：

| 位置 | 输入 | 目标 | 文档编号 | 文档内位置 |
| ---: | --- | --- | ---: | ---: |
| 0 | BOS | 学 | 0 | 0 |
| 1 | 学 | EOS | 0 | 1 |
| 2 | EOS | 忽略 | 0 | 2 |
| 3 | BOS | 写 | 1 | 0 |
| 4 | 写 | 码 | 1 | 1 |
| 5 | 码 | EOS | 1 | 2 |
| 6 | PAD | 忽略 | 无 | 0 |
| 7 | PAD | 忽略 | 无 | 0 |

`BOS`、`EOS`、`PAD` 都是词表内合法的 ID，可以作为输入。`-100` 则是损失函数的忽略标记，**不是词表中的 token**，不可以送进 embedding 查表。

表中位置 1 以 EOS 为有效目标，位置 2 又以同一个 EOS 为输入。本例保留内部文档的 EOS 输入位置，但不让这个位置预测下一篇 BOS。最后一个 EOS 只出现在目标中，因为整个输入比完整串接序列少一项。这种布局有额外边界位置，但容易核对；其他布局可以省掉它们，只要仍清楚保留每个训练目标与上下文。

下面的代码独立生成这张表，`segments` 表示每个输入属于哪一次文档出现：

```python
PAD, BOS, EOS, IGNORE = 0, 1, 2, -100
documents = [[BOS, 3, EOS], [BOS, 4, 5, EOS]]
flat, owners, positions = [], [], []
for segment, sequence in enumerate(documents):
    flat.extend(sequence)
    owners.extend([segment] * len(sequence))
    positions.extend(range(len(sequence)))

inputs = flat[:-1]
labels = [
    flat[i + 1] if owners[i] == owners[i + 1] else IGNORE
    for i in range(len(flat) - 1)
]
segments = owners[:-1]
positions = positions[:-1]
padding = 8 - len(inputs)
inputs += [PAD] * padding
labels += [IGNORE] * padding
segments += [-1] * padding
positions += [0] * padding
print(inputs)     # [1, 3, 2, 1, 4, 5, 0, 0]
print(labels)     # [3, 2, -100, 4, 5, 2, -100, -100]
print(segments)   # [0, 0, 0, 1, 1, 1, -1, -1]
print(positions)  # [0, 1, 2, 0, 1, 2, 0, 0]
print(sum(y != IGNORE for y in labels))  # 5
```

若有放回抽样把同一篇抽了两次，两次也要给不同的 `segment` 编号。稳定的来源 ID 用来追溯材料，`segment` 用来标记当前数组中的文档出现，不能用同一个字段兼任。

## EOS 不会自动挡住注意力

普通因果注意力只检查一件事：查询位置 $i$ 不能读未来的键位置 $j$，即 $j\le i$。在上表中，位置 3 的 BOS 能读位置 0、1、2、3，也就读到了前一篇“学”。

EOS 是一个输入向量，模型可能学到它的意义，但它没有修改注意力矩阵。即使把 `EOS→BOS` 的目标设为 `-100`，后面位置仍然可能通过注意力读取前文。**忽略损失，不等于隔开上下文。**

要让每篇只看自己，真实输入位置的允许条件应为：

$$
M_{ij}=1
\quad\Longleftrightarrow\quad
\begin{cases}
j\le i,\\
s_i=s_j,\\
s_i\ge0.
\end{cases}
$$

$s_i$ 是位置 $i$ 的文档编号，补齐位置用 $-1$。这里 $M=1$ 表示允许注意力，$M=0$ 表示禁止。在 softmax 之前，将禁止位置的分数换成 $-\infty$，它们的注意力概率就为 0。

忽略两个 PAD 位置，前六个位置的允许矩阵是：

$$
M=\begin{bmatrix}
1&0&0&0&0&0\\
1&1&0&0&0&0\\
1&1&1&0&0&0\\
0&0&0&1&0&0\\
0&0&0&1&1&0\\
0&0&0&1&1&1
\end{bmatrix}.
$$

它由两个互不相通的下三角块组成，所以叫**文档内块因果 mask**。不是把两个文档都设成同一个下三角，就自然有了边界。

PAD 查询也要处理。本例给每个 PAD 查询保留一个“只能读自己”的位置，避免整行都是 $-\infty$ 导致 softmax 无法归一化。PAD 的目标仍然忽略，真实查询也不允许读 PAD。这是一种明确的安全处理，不表示 PAD 成了训练目标。

```python
import torch

# shape=(batch=1, time=8)，-1表示PAD
s = torch.tensor([[0, 0, 0, 1, 1, 1, -1, -1]])
length = s.shape[1]
causal = torch.arange(length)[:, None] >= torch.arange(length)[None, :]
real = s >= 0
allowed = causal[None] & real[:, :, None] & real[:, None, :]
allowed &= s[:, :, None] == s[:, None, :]
allowed |= (~real)[:, :, None] & torch.eye(length, dtype=torch.bool)[None]
for row in allowed[0]:
    print(torch.where(row)[0].tolist())
```

八行允许读取的位置依次是 `[0]`、`[0,1]`、`[0,1,2]`、`[3]`、`[3,4]`、`[3,4,5]`、`[6]`、`[7]`。

### 把同一篇抽两次，哪里会串起来？ {#two-appearances}

把“学”和“写码”换成两份“学”。两份都来自同一条来源记录。先写出不补齐的五个输入，再看第二个 BOS 的读取范围。

| 输入下标 | 0 | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- | --- |
| 输入 | BOS | 学 | EOS | BOS | 学 |
| 出现编号 | 0 | 0 | 0 | 1 | 1 |
| 文档内位置 | 0 | 1 | 2 | 0 | 1 |
| 目标 | 学 | EOS | 忽略 | 学 | EOS |

保留上面程序的其余部分，把 `s` 换成 `torch.tensor([[0, 0, 0, 1, 1]])`。输出的第 4 行是 `[3]`，第二个 BOS 只能读自己。若拿来源编号代替出现编号，五格都填 0，第 4 行就变成 `[0, 1, 2, 3]`。两次的有效目标数都是 4，单看损失分母找不到这个错误。

不同接口的布尔 mask 语义可能不同。本例自写的 `allowed` 与 PyTorch 2.8 的 `scaled_dot_product_attention` 采用同一种含义：`True` 表示允许。调用其他接口前应核对文档，别把“True 表示遮住”的数组原样传过去。[PyTorch 2.8 注意力接口](https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.scaled_dot_product_attention.html)

## 位置也要接回每篇的开头

在逐篇处理“写码”时，它的三个输入 `BOS 写 码` 使用位置 `0 1 2`。打包后若直接使用整行下标，就会变成 `3 4 5`。

对于[绝对位置表](../06-transformer/positional-information)，输入向量是 $x_i=E[t_i]+P[r_i]$，其中 $E[t_i]$ 是 token 向量，$P[r_i]$ 是位置向量。哪怕注意力完全隔离，把 $r_i$ 从 0 换成 3，也会改变输入。

因此本例要同时做到：

1. 块因果 mask 隔开不同文档。
2. 每篇位置编号从 0 重新开始。
3. 跨文档目标和 PAD 目标不计损失。

这三项作用不同，不能用其中一项替代其他两项。某些相对位置方案对整体平移有不同性质，但也应按其实际公式和实现检验，不能把这里的绝对位置结论不加区分地推广到所有模型。

## 用真实运算检查“没有影响”

Lab37 从正式语料选 c01、k01、q01，使用一个很小的单头注意力模块：词表大小 104，隐藏维度 8，绝对位置表长度 48，CPU float64，总参数 2240。参数由固定正弦、余弦公式生成，未训练，也没有 dropout。这样可以反复核算同一组数，不把随机初始化差异混进 mask 的比较。

令输入张量 $X$ 形状为 $(1,48,8)$，它由 token 向量与位置向量相加得到。模块实际计算：

$$
\begin{aligned}
Q&=XW_Q,\\
K&=XW_K,\\
V&=XW_V.
\end{aligned}
$$

$$
\begin{aligned}
A&=\operatorname{softmax}\!\left(
\frac{QK^\top}{\sqrt8}+B_M\right),\\
Z&=(X+AV)H.
\end{aligned}
$$

$W_Q,W_K,W_V$ 都是 $8\times8$，$B_M$ 在允许位置为 0、禁止位置为 $-\infty$。注意力 $A$ 是 $(1,48,48)$，输出头 $H$ 是 $8\times104$，最终词表 logits $Z$ 是 $(1,48,104)$。这个模块保留残差相加以贴近已学结构，但没有堆成完整 Transformer。

参数数目也能核算：两张 token/输出表为 $104\times8+8\times104$，位置表为 $48\times8$，三个投影为 $3\times8\times8$，合计 2240。公式和原始输出都在实验中保留。

我们做两种检查。第一种只改变第一篇文档各输入位置的向量，然后看第二篇有效位置的 logits 是否变化。第二种只计算第二篇的平均损失，用自动微分求它对第一篇输入向量的梯度。

| 设置 | 后篇logits最大变化 | 后篇损失对前篇输入向量的最大梯度绝对值 |
| --- | ---: | ---: |
| 普通因果，位置按文档重置 | 0.169769 | 0.010493 |
| 文档内块因果，位置按文档重置 | 0 | 0 |

两组使用同一参数、同一输入和同一位置编号，只改注意力范围。普通因果存在跨文档依赖；块因果将这条路径切断。这里求的是**输入位置向量**的梯度，不是共享 embedding 参数的梯度。两个文档都使用同一个字时，仍然会共同更新那个字的共享参数，这不违反上下文隔离。

再把块因果结果与三篇分别执行的结果逐一对齐，有效位置 logits 的最大差约为 $1.11\times10^{-16}$。这是 float64 计算中的舍入差。若仍用块因果，但不重置位置，本例最大差变成约 0.293668。只看 mask 形状正确，还不足以证明任务未变。

这些数证明特定计算图中的依赖与等价条件，没有测出助手能力，更没有测出 GPU 加速。正式模型有 dropout、多层结构、不同位置编码或融合算子时，还应重新核对随机数与数值误差边界。

## 损失要除以 43，不是 48，也不是三篇

三篇的有效目标分别是 8、15、20。记第 $k$ 篇总损失为 $S_k$，目标数为 $n_k$。全部目标等权的平均损失是：

$$
\begin{aligned}
L&=\frac{S_1+S_2+S_3}{43}\\
&=\sum_{k=1}^{3}\frac{n_k}{43}L_k,\\
L_k&=\frac{S_k}{n_k}.
\end{aligned}
$$

每个目标的权重应是 $1/43$。如果简单算三篇均值的平均 $\frac13\sum_k L_k$，第一篇每个目标得到 $1/(3\times8)$，第三篇每个目标只有 $1/(3\times20)$，短文档的每个目标被放大了。这不是同一个优化目标。

在参数相同、计算条件等价的前提下，梯度也按相同权重合并：

$$
\begin{aligned}
\nabla L&=\frac{8}{43}\nabla L_1
+\frac{15}{43}\nabla L_2\\
&\quad+\frac{20}{43}\nabla L_3.
\end{aligned}
$$

Lab37 的三篇均值依次约为 `4.667213 / 4.675480 / 4.649558`，正确合并后是 `4.661885`。把逐篇反传的梯度按目标数加权，和一次打包反传的梯度相比，最大差约 $1.73\times10^{-17}$；错误地各给三分之一，最大差约 0.018240。

梯度累积时，可以对每个 microbatch 的 `loss_sum / 全部有效目标数` 执行 `backward()`，最后只更新一次参数。不要每次都先 `step()`；更新之后参数已经不同，也就不再是同一次大 batch 的梯度。

下面用三个 logits 位置检查损失分母与忽略位置的梯度。每个位置四个候选且 logits 都为 0，所以有效目标各损失 $\ln4$：

```python
import math
import torch
from torch.nn import functional as F

logits = torch.zeros(1, 3, 4, dtype=torch.float64, requires_grad=True)
labels = torch.tensor([[2, -100, 1]], dtype=torch.long)
count = int((labels != -100).sum())
if count == 0:
    raise ValueError("这一批没有有效目标，不能求平均")
total = F.cross_entropy(
    logits.reshape(-1, 4), labels.reshape(-1),
    ignore_index=-100, reduction="sum",
)
loss = total / count
loss.backward()
print(count, round(loss.item(), 6))   # 2 1.386294
print(logits.grad[0, 1].tolist())     # [0.0, 0.0, 0.0, 0.0]
assert abs(loss.item() - math.log(4)) < 1e-12
```

这里采用类别索引标签、没有类别权重，也没有标签平滑。`ignore_index` 使该位置的交叉熵不贡献 logits 梯度；它不会修改其他位置的注意力。加入类别权重、不同位置权重后，应重新写分母，而不是机械套用目标个数。[PyTorch 2.8 交叉熵接口](https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.cross_entropy.html)

## 空位少了多少，要把额外边界也算进去

本例采用“整篇优先”的简单规则：按给定顺序放文档，当前窗口放不下就另开一行，单篇太长则报错。它不会偷偷把文档尾巴丢掉，也不承诺找到空位最少的全局排列。

三篇完整序列的长度是 9、16、21，总长 46；右移后有 45 个输入位置。其中 43 个有效目标，2 个是内部 `EOS→BOS` 的忽略目标。窗口宽度为 48，还需要补 3 个 PAD。

| 布局 | 张量槽位 | 有效目标 | 边界忽略 | PAD忽略 |
| --- | ---: | ---: | ---: | ---: |
| 三篇各一行，宽度20 | 60 | 43 | 0 | 17 |
| 三篇同一行，宽度48 | 48 | 43 | 2 | 3 |

有效目标占槽位的比例从 $43/60\approx71.67\%$ 变为 $43/48\approx89.58\%$。这是数组计数，不是运行速度。实际 kernel 是否能跳过不允许的注意力、矩阵尺寸是否高效、数据加载是否成为瓶颈，都可能影响吞吐。手写的密集 $48\times48$ 注意力还会创建完整分数矩阵，设置零概率不会自动省下全部计算。

也不是每次打包都会改善这个比例。前面的“学”和“写码”若分别补到宽度 3，只占 6 个槽位，含 5 个有效目标；打包到宽度 8 反而占更多。窗口选择、长度分布、边界布局要一起记账。

Smol Training Playbook 把文档 mask 与数据加载放在实际训练设计中讨论。它提醒我们同时检查数据顺序：即使文档已打乱，一个很长的文档切出的连续块仍可能填满同一批。打包、文档随机化、训练块随机化各解决不同问题，不能仅凭文件名里有 `shuffle` 就假定已经混合充分。[Smol Training Playbook](https://huggingface.co/spaces/HuggingFaceTB/smol-training-playbook)

## 太长、太短和末尾不足一行

文档 c01 有 8 个有效目标。若显式只保留前 5 个输入—目标对，就是：

```text
输入：BOS 向 量 是 一
目标：向  量 是 一 组
```

剩余“数、。、EOS”三个目标被丢弃，EOS 目标并未出现。这项截断必须记录为 `原有8 / 保留5 / 丢弃3 / EOS未保留`。把最后一个目标“组”改成 EOS 会教模型提前结束，是另一种训练定义。

Lab37 的正式打包器拒绝超长文档；另有 `explicit_prefix` 函数专门展示上述截断账，不把它悄悄用于正式三篇对照。若要切成多块，需要再决定后块保留多少前文、位置从哪里算起、相邻块的目标是否重叠，以及最后不足一块是保留还是丢弃。这些决定会改变上一章的有效预算，不能在 loader 里隐身。

空字符串若允许进入语料，可以定义成 `BOS→EOS`，有一个结束目标。只有 PAD 的一行则没有有效目标，不能拿 0 当正常分母继续求平均。数据过滤和空批次检查应分别完成。

## 自己运行并查出接错的位置

在[第八编 CPU 实验包](/labs/data-pretraining/data-pretraining.zip)解压后包含 `labs` 的目录运行。Lab37 的 `README.md` 说明了依赖和保存方式。

```bash
python -X utf8 labs/37-data-mixture-packing/mixture_packing.py
python -X utf8 labs/37-data-mixture-packing/check_examples.py
python -X utf8 labs/37-data-mixture-packing/verify_saved.py
```

第一条打印真实计数和梯度差，默认不写文件。用新的 `--output` 路径可保存每个采样事件、完整标签、mask、logits 和梯度。复算器不导入主程序，而是从原始文档重新构造行、逐查询选择合法键、直接计算交叉熵，再核对正式输出。

如果打包后 loss 变了，先按有效位置对比 logits：未来位置没被遮住，要查因果方向；后篇受前篇扰动，要查文档编号；块 mask 正确仍不一致，要查位置编号和随机层；logits 一致而 loss 不同，要查边界标签与分母。逐项定位比只盯最终平均数更容易找到接错的一格。

## 练习

### 1. 少算和多算的目标

两篇正文分别为“甲乙”和“丙”，都加 BOS、EOS。本章的打包布局总共有几个有效目标、几个跨文档忽略目标、几个补齐前输入位置？

<details>
<summary>查看解答</summary>

第一篇有效目标是“甲、乙、EOS”，共 3 个；第二篇是“丙、EOS”，共 2 个，总共 5 个。完整串接长度为 $4+3=7$，右移后有 6 个输入位置，其中多出的一个是第一篇 EOS 预测第二篇 BOS，需要忽略。不能把第一个 BOS 当目标，也不能漏掉两篇各自的 EOS 目标。

</details>

### 2. 只改 loss mask 足够吗

同学把所有 `EOS→BOS` 标签都设为 `-100`，却仍用普通因果注意力。他说这样与逐篇训练相同，哪里不成立？

<details>
<summary>查看解答</summary>

`-100` 只去掉对应位置的交叉熵，后篇有效位置仍能把前篇当作键和值。后篇预测内容和梯度可能依赖前篇。本章普通因果实测就出现了非零扰动与输入梯度。若要匹配逐篇任务，还要隔开文档的注意力，并让位置编号、参数和随机层等条件一致。

</details>

### 3. 同一篇被抽到两次

两段来源 ID 都是 `c01`。直接用来源 ID 判断 `s_i=s_j`，可能产生什么问题？应该怎样保存两个编号？

<details>
<summary>查看解答</summary>

后一段会把前一段识别成“同一文档”，从而通过因果 mask 读取它，破坏两次独立出现的上下文边界。应保留 `source_id=c01` 用于追溯，同时给这次数组中的两次出现分别分配 `segment=0` 和 `segment=1`。同一来源可以重复出现，但不能因此共享当前序列的段编号。

</details>

### 4. microbatch 的平均应怎样合并

两个 microbatch 分别有 2、6 个有效目标，平均损失是 3、1。总体平均损失是多少？若第一批梯度向量为 $(2,0)$、第二批为 $(0,4)$，合并梯度是多少？

<details>
<summary>查看解答</summary>

总损失是 $2\times3+6\times1=12$，除以 8 得 1.5。各批均值直接平均会得到 2，改变目标权重。正确梯度为 $\frac28(2,0)+\frac68(0,4)=(0.5,3)$；错误等权平均则是 $(1,2)$。前提是两个梯度在同一参数状态、相同每目标损失定义下计算，中间没有执行参数更新。

</details>

### 5. 截断时能不能补一个 EOS

完整序列为 `BOS 甲 乙 丙 EOS`。只保留两个输入—目标对时，它们是什么？丢掉几个有效目标？把第二个目标改成 EOS 有什么变化？

<details>
<summary>查看解答</summary>

保留 `BOS→甲`、`甲→乙`。完整原有 4 个目标，保留 2 个，丢弃“丙、EOS”两个目标，不能说保留了结束预测。把 `甲→乙` 改成 `甲→EOS`，就从“保留原任务前缀”变成“在甲之后结束”的新监督；这不是无损裁剪。

</details>

### 6. 利用率能证明速度吗

同一批 43 个有效目标，从 60 个槽位变成 48 个槽位，能否报告 GPU 速度提高了 25%？还需要测什么？

<details>
<summary>查看解答</summary>

不能。$60/48=1.25$ 只是两种布局的槽位比；本例只做了 CPU 数值计算。需要在明确设备、精度、模型、优化器、序列长度和有效目标口径下实际测每秒有效目标数、耗时与显存，并说明预热和同步方式。还要检查块 mask 是否走到合适的算子，以及打包和数据加载自身的开销。即使速度改善，也应先通过标签、位置、mask 与梯度对照，确认没有为了变快悄悄少算目标。

</details>

打包顺序还会改变模型能否看见填空所需的后缀。若先把一整篇文档重排，再按长度切窗，三个片段可能落入不同窗口。[FIM 中的文档与上下文对照](/zh-cn/papers/fill-in-middle)
