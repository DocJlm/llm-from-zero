---
id: course-architecture-budgets
title: 模型变大之前，先把预算和对照算清
description: 从一份只有684个参数的完整小配置开始，分别计算参数、矩阵运算、KV缓存和整次训练预算，解释为什么同参数量不等于同成本。
kind: course
part: 第九编 · 现代架构与规模规律
order: 901
prerequisites:
  - id: course-decoder-block
    title: 把模块接起来：一个完整的微型解码器
    link: /zh-cn/course/06-transformer/decoder-block
  - id: course-training-controlled-experiments
    title: 改进之前先设计对照
    link: /zh-cn/course/07-first-training/designing-controlled-experiments
  - id: course-continued-pretraining
    title: 换一批材料接着训练
    link: /zh-cn/course/08-data-pretraining/continued-pretraining
related:
  - course-scaling-laws
  - course-multi-head-attention
  - course-residual-normalization-ffn
  - model-qwen3
  - model-gpt-oss
goals:
  - 根据真实投影维度和共享关系逐项计算独立参数
  - 区分一次前向、训练主要矩阵运算和6ND粗估
  - 分开计算权重、KV缓存和训练状态，列出未计入的内存
  - 在扩大模型前说明对照固定的预算和评价条件
code: labs/41-architecture-scaling/budgets.py
sources:
  - title: Datawhale diy-llm 缩放规律作业的模型定义
    url: https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/model.py
    version: 固定提交，输入嵌入、独立输出头、逐模块形状与 get_num_params
  - title: Scaling Laws for Neural Language Models
    url: https://arxiv.org/abs/2001.08361v1
    version: v1；第2.1节、表1与附录B/C
  - title: Training Compute-Optimal Large Language Models
    url: https://arxiv.org/abs/2203.15556v1
    version: v1；附录F运算量计算、附录A表A9实际维度
  - title: Scaling Data-Constrained Language Models
    url: https://arxiv.org/abs/2305.16264v5
    version: v5；附录S公式23与表15参数口径
---

# 模型变大之前，先把预算和对照算清

学习助手已经能读一批笔记，完成前向、反向和参数更新。接下来，你可能想把隐藏向量加宽一倍，或者让每次输入从32个位置变成128个位置。

这两种修改增加的成本不同。加宽会扩大许多权重矩阵；加长输入通常不改这些权重，却会让一个位置与更多位置比较。到了逐个生成token的时候，还需要保存历史的键和值。

因此，先把问题分成四项：模型要保存多少独立参数，一次计算做多少工作，要留下多少历史状态，计划把这些工作重复多少次。算清这些数，才知道应当减少模型、缩短输入、调整batch，还是重新安排数据预算。

## 先数一个能逐项核对的小模型

下面是Lab41的原创小配置。它只用来检查形状和算术，没有训练成学习助手。沿用已经学过的解码器结构，但把投影拆开，方便数清每块矩阵。

| 记号 | 含义 | 本例 |
| --- | --- | ---: |
| $V$ | 词表中可用的token ID数 | 11 |
| $d$ | 每个位置的隐藏向量宽度 | 6 |
| $L$ | 解码器层数 | 2 |
| $h_q$ | 查询头数 | 2 |
| $h_{kv}$ | 保存键和值的头数 | 1 |
| $d_k,d_v$ | 每个键、每个值的宽度 | 4、3 |
| $m$ | 前馈网络的中间宽度 | 12 |
| $T_{max}$ | 学习式位置表的行数 | 8 |

本例所有线性投影都没有bias；每层有两个只学习缩放向量的RMSNorm，最后还有一个RMSNorm；输入Embedding与输出头共享同一张表。改变这些约定，参数账也要随之改变。

这里出现了“查询头数”和“键值头数”两个数。先只需理解：两个查询头可以读取同一份键和值，但仍各自算注意力权重。把它们分开计数，就能检查保存历史的开销。不同共享方式的完整实现会在本编继续展开。

### 一张矩阵有多少参数

对于输入宽度$a$、输出宽度$b$的无bias线性层，权重是$b\times a$的表，共$ab$个参数。PyTorch的`Linear(a, b)`按`[输出宽度, 输入宽度]`保存这张表。

设输入形状为`[B,T,d]`，其中$B$是batch里的序列数，$T$是每条序列的长度。注意力的四个投影如下：

| 投影 | 输出最后一维 | 权重形状 | 参数数 |
| --- | --- | --- | ---: |
| Q | $h_qd_k=8$ | $8\times6$ | 48 |
| K | $h_{kv}d_k=4$ | $4\times6$ | 24 |
| V | $h_{kv}d_v=3$ | $3\times6$ | 18 |
| O | $d=6$ | $6\times(h_qd_v)=6\times6$ | 36 |

每层注意力投影合计$48+24+18+36=126$个参数。写成一般形式是：

$$
\begin{aligned}
N_{\mathrm{attn}}={}&dh_qd_k+dh_{kv}d_k\\
&+dh_{kv}d_v+h_qd_vd.
\end{aligned}
$$

注意，本例$d=6$，但$h_qd_k=8$。投影可以把6维变成8维，再拆成两个4维查询头。不能看到两个头就强行把`head_dim`写成$6/2=3$。

第六编的小解码器恰好采用$h_qd_k=d$。那是一份具体配置的约定，不是所有模型必须满足的等式。真实配置应分别读取隐藏宽度、头数和每头维度；[Qwen3专题](/zh-cn/models/qwen3)里也有需要这样计算的型号。

### 前馈层、归一化和词表也要加上

普通前馈网络先把$d$维变成$m$维，再变回$d$维。没有bias时，参数数是：

$$
N_{\mathrm{FFN}}=dm+md=2dm.
$$

本例为$2\times6\times12=144$。两个RMSNorm各保存6个缩放参数，共12个。因此一个解码器层共有：

$$
126+144+12=282.
$$

把层外的参数补齐：

| 部分 | 算法 | 参数数 |
| --- | --- | ---: |
| token Embedding | $11\times6$ | 66 |
| 位置表 | $8\times6$ | 48 |
| 两个解码器层 | $2\times282$ | 564 |
| 最后一个RMSNorm | $6$ | 6 |
| 额外输出表 | 已与Embedding绑权 | 0 |
| 合计 | $66+48+564+6$ | **684** |

以下代码独立计算这张账：

```python
V, d, layers, positions = 11, 6, 2, 8
hq, hkv, dk, dv, hidden = 2, 1, 4, 3, 12
attention = d * hq * dk + d * hkv * dk
attention += d * hkv * dv + hq * dv * d
ffn = 2 * d * hidden
per_layer = attention + ffn + 2 * d
total = V * d + positions * d + layers * per_layer + d
print(attention, ffn, per_layer, total)
assert (attention, ffn, per_layer, total) == (126, 144, 282, 684)
```

Lab41还实际创建了这份PyTorch小模型，用`sum(p.numel() for p in model.parameters())`核对684。输入`[2,3]`个token ID，输出logits形状为`[2,3,11]`。形状能接上、参数能数对，仍不表示它学到了语言。

### 绑权省了存储，输出计算仍然存在

取消绑权，需要再保存$Vd=66$个参数，总数变为750。绑权时，输出仍然要把每个6维隐藏向量与11行输出权重相乘。复用一张表，并没有取消这个运算。

这也解释了两个计数为什么可能不同：

- **独立参数数**按实际独立保存、独立更新的参数对象计数；共享对象只数一次。
- **参数使用次数**要看一次计算中用了哪些矩阵；同一张矩阵在不同地方使用，计算可能发生多次。

不要对`state_dict`里每个名字对应的张量简单求和，就断言是独立参数数。两个名字可能引用同一份权重；量化模型还可能把逻辑权重打包成整数和缩放因子，存储张量元素数也不再直接等于原逻辑参数数。

本实验另外算了两个修改：把普通FFN换成同中间宽度的门控FFN，增加第三个$d\times m$矩阵，总数684→828；把KV头数1改为2，总数684→768。它们改动的部分不同，不能拿“都增加了参数”就当作相同的实验条件。

### 配置名里的 70M 能直接填进预算表吗？ {#count-output-head}

一份缩放规律作业把三个配置写成“约 70M、130M、300M”。拿第一档来算：它有 24 层，隐藏宽度为 384，每层有 6 个注意力头。词表有 50,257 项，输入词表矩阵就有 50,257 × 384 = 19,298,688 个参数。这个实现使用 128 个可学习的位置向量，另有 49,152 个参数。输出头与输入词表矩阵形状相同，两份权重独立保存。[固定配置](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/%E9%85%8D%E7%BD%AE.text) · [模型构造与计数方法](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/model.py#L36-L63)

<div class="model-comparison compact-numbers">

| 第一档的参数属于哪里 | 元素数 |
| --- | ---: |
| 输入词表矩阵 | 19,298,688 |
| 位置向量 | 49,152 |
| 24 个 Transformer 块（含其中的偏置和归一化参数） | 42,531,840 |
| 最后一层归一化 | 384 |
| 输出头 | 19,298,688 |
| 合计 | **81,178,752** |

</div>

<details>
<summary>源码打印“非嵌入参数”时，为什么还能数到输出头？</summary>

计数函数从总数里减去输入词表和位置向量。因此它返回 81,178,752 − 19,298,688 − 49,152 = **61,830,912**。输出头把隐藏状态投影成各个词的分数，函数没有减去它。也可以从另一头加回来：42,531,840 + 384 + 19,298,688，结果相同。

</details>

配置说明开头还把“12 × 层数 × 隐藏宽度的平方”标成了嵌入参数。代入这组数得 42,467,328；它近似计算各层投影和前馈矩阵的主项，连词表大小都没用到。用这份作业估算训练量时，先看训练程序实际传入哪种参数数目，再记处理过的 token 数。上表只需要按形状数元素，不需要训练模型。[训练程序取数的位置](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/train.py#L294-L307)

拿[Gemma 的前馈层算例](/zh-cn/papers/gemma-1#_3-ffn宽度和-7b-都需要核口径)核一次宽度。若输入投影有两条分支，数参数时两份权重都得计入。再看[可伸缩的中间层](/zh-cn/papers/gemma-3n#_2-matformer-切片为什么不只是剪掉一半)，用[裁掉部分通道的实验](/zh-cn/labs/gemma-3n#_2-先确认切掉的究竟是哪部分)指出，前一层少了哪些行，后一层对应少了哪些列。

## 一次矩阵乘法，到底算多少次

下面算两个矩阵相乘：

$$
\begin{bmatrix}1&2&3\\4&5&6\end{bmatrix}
\begin{bmatrix}1&2\\0&1\\2&0\end{bmatrix}
=\begin{bmatrix}7&4\\16&13\end{bmatrix}.
$$

每个输出元素是3个乘积相加，所以需要3次乘法、2次加法。4个输出共12次乘法和8次加法，合计20次基本算术操作。

一般的$(a\times b)(b\times c)$矩阵乘法需要$abc$次乘法与$ac(b-1)$次加法。但工程估算常把一次“乘后累加”记为2次浮点运算，写成：

$$
\mathrm{FLOPs}\approx2abc.
$$

**FLOPs**指浮点运算次数。硬件的融合乘加指令可以一次完成乘与加，按这个口径仍算2 FLOPs。上面的小例子估成24，而精确数是20；大内维度下边界差异通常很小。这是计数约定，不是测出了24条机器指令。

还要分清运算次数与运算速度：$10^{12}$ FLOPs是工作量，$10^{12}$ FLOPs/s才是每秒做多少工作。参数数、工作量、秒数不能互换。

## 为什么常听到一次训练约等于6ND

先看一层$Y=XW$。忽略其他操作，只计矩阵乘法：

1. 前向计算$XW$。
2. 反向计算权重梯度$X^\top G$。
3. 反向计算输入梯度$GW^\top$。

其中$G$是损失对$Y$的梯度。在这些矩阵都需要梯度、尺寸对应一致时，反向的两个主要矩阵乘法约为前向的两倍，因此前向加反向约为前向的三倍。优化器更新参数的计算还在这三项之外。

若一个dense模型的大部分参数每个token都参与一次线性变换，前向主要投影约为$2N$ FLOPs/token。训练总共处理$D$个token，便得到常用粗估：

$$
C\approx6ND.
$$

这里$N$是所采用口径下的模型参数数，$D$是**实际处理的token呈现次数**，$C$是近似训练运算量。读同一批数据4轮，计算不能只收1轮的账。

这个公式需要列出适用条件：

- 主要权重是反复应用的dense矩阵。词表查表、绑权、参数复用和部分冻结需要另查。
- 每个token与其他位置比较的注意力运算不能无限忽略，尤其是长上下文。
- 没有把激活重计算、优化器、通信、数据搬运和运行时开销完整计入。
- $D$要和算量口径一致。若实际跑了含PAD的整块矩阵，只按非PAD目标数估算可能低估工作量。

Kaplan论文计算$N$时排除了词和位置Embedding；Chinchilla把Embedding计入参数，并在附录F另做较细的运算估算。两篇报告的$N$不能只换一个名字就视为完全相同。[Kaplan v1，第2.1节与附录B](https://arxiv.org/abs/2001.08361v1)、[Chinchilla v1，附录F](https://arxiv.org/abs/2203.15556v1)。

例如，假定$N=10^9$、$D=20\times10^9$，按这份粗估：

$$
\begin{aligned}
C&\approx6\times10^9\times20\times10^9\\
&=1.2\times10^{20}\ \mathrm{FLOPs}.
\end{aligned}
$$

这没有给出需要几张卡或多少小时。换算时间还需要有效吞吐，它取决于精度、batch、长度、内存、通信、kernel与数据供给。用硬件峰值除一下只能得到理想化下界，不能写成训练实测时间。

## 注意力还有一项随长度平方增长

投影矩阵按每个位置处理一次，长度$T$翻倍时，这部分运算大致翻倍。但每个查询位置还会与$T$个键比较。

对一个batch、一层注意力，按完整$T\times T$矩阵计算：

$$
\begin{aligned}
QK^\top &: 2Bh_qT^2d_k,\\
AV &: 2Bh_qT^2d_v.
\end{aligned}
$$

$A$是softmax后的注意力权重，不是可训练参数。两项合计$2Bh_qT^2(d_k+d_v)$；$L$层再乘$L$。这里还没计softmax、缩放、归一化等运算。

即使多个查询头共享KV，各查询头的注意力权重仍需分别计算。所以减少KV头数能减少K/V投影与缓存，却不意味着这两项按相同比例减少。

因果掩码只允许当前位置看自己和左侧，有效位置对是$T(T+1)/2$。但如果代码先算完整`Q @ K.T`，再把上三角遮住，前面的矩阵乘法已经发生了。只有具体实现确实跳过某些计算，才能把它算作执行层面的节省。

在本例中，$B=2,T=8,L=2$：

- 每个token的主要投影矩阵使用量是$2(126+144)+66=606$，输出头即使绑权也要算。
- 投影前向约$2\times2\times8\times606=19\,392$ FLOPs。
- 注意力核心约$2\times2\times2\times8^2\times2\times(4+3)=7\,168$ FLOPs。
- 主要矩阵前向合计26,560；按前反向3倍、训练100步估算，共7,968,000 FLOPs。

若直接套$6N D$，用独立参数$N=684$、$D=2\times8\times100=1600$，得到6,566,400。两个数不同是可解释的：参数口径与矩阵使用量不同，后者还显式加入了注意力长度项。前一个也不是完整程序的精确FLOPs。

```python
B, T, layers = 2, 8, 2
hq, dk, dv = 2, 4, 3
matrix_uses = 606
projection = 2 * B * T * matrix_uses
attention_core = 2 * B * layers * T**2 * hq * (dk + dv)
forward = projection + attention_core
train_100_steps = 3 * forward * 100
print(projection, attention_core, forward, train_100_steps)
assert (projection, attention_core, forward) == (19392, 7168, 26560)
assert train_100_steps == 7968000
```

## 内存：权重与历史缓存是两份东西

若$N$个独立参数每个用$s$字节存储，纯权重空间是$Ns$字节。BF16每个标量2字节，FP32每个4字节。但实际推理还要存输入、中间结果、缓存和运行时工作空间。

逐token生成时，普通全历史注意力可保存每一层过去位置的K/V。若实际紧凑保存$h_{kv}$个头，且所有层都保留同样长度，缓存字节数为：

$$
M_{KV}=BLT h_{kv}(d_k+d_v)s.
$$

这里的$T$是已缓存的位置数。它不是参数量：请求结束后可以释放，下一个请求会产生另一份历史。

本例$B=2,L=2,T=8,h_{kv}=1,d_k=4,d_v=3,s=2$，KV为448字节，纯BF16权重为$684\times2=1368$字节。把batch翻倍，KV翻倍，模型权重无需复制一份；如果实际采用模型副本或分布式复制，要再另计。

```python
B, layers, cached, hkv, dk, dv, bytes_per = 2, 2, 8, 1, 4, 3, 2
kv_bytes = B * layers * cached * hkv * (dk + dv) * bytes_per
weight_bytes = 684 * bytes_per
print(kv_bytes, weight_bytes)
assert (kv_bytes, weight_bytes) == (448, 1368)

# 另一份仅用于缓存估算的条件，不是上面684参数模型的配置。
larger_kv = 1 * 12 * 2048 * 4 * (64 + 64) * 2
print(larger_kv / 2**20, "MiB")
assert larger_kv / 2**20 == 24
```

最后一行的24 MiB只是给定层数、缓存长度、KV头和精度下的缓存账，不能据此说“24 MiB就能运行模型”。GB采用$10^9$字节，GiB采用$2^{30}$字节；比较数值时先统一单位。

训练通常不按逐token推理那样保存一份可复用KV缓存，而是为反向传播保留所需激活。若使用FP32参数、FP32梯度以及Adam的两个FP32矩状态，四组大张量先占$16N$字节。它还没计激活、临时张量、优化器少量其他状态和分配器开销，不能当成峰值显存。

采用混合精度、主权重副本、状态分片或量化时，应该分别列每份张量的精度与复制数。不要记住一个“每参数永远多少字节”的常数后套所有训练方法。

## “每个token激活多少参数”又是哪一本账

有些模型为每个token选择部分专家网络。假设共享部分有1000个参数，8个专家各有200,000个参数，每个token选2个专家：

$$
\begin{aligned}
N_{\mathrm{total}}&=1000+8\times200\,000\\
&=1\,601\,000,\\
N_{\mathrm{selected}}&=1000+2\times200\,000\\
&=401\,000.
\end{aligned}
$$

这里假定1000已包括这份示例的共享与路由参数。一次选择只调用部分专家，但未选专家仍是模型的一部分；后续token、同batch里的其他token可能选它们。除非使用另有条件的卸载或分布，否则不能只为401,000个参数准备权重存储。

把激活参数塞进$6ND$最多得到某些主要运算的粗近似，还没有处理路由、专家负载不均和通信。更完整的专家实现会继续拆解；现在先避免把“算了多少”与“必须存多少”混在一起。[gpt-oss专题](/zh-cn/models/gpt-oss)提供了总权重与激活路径需要分别核算的实际例子。

先按[混元的公共部分和专家部分](/zh-cn/papers/hunyuan-a13b#_2-先把专家部分和公共部分分开)分别记总数和一次用量，再用[另一张尺寸表](/zh-cn/papers/hunyuan-hy3#_3-一张尺寸表-要读成几张矩阵)重做一次。若把同一套公共层也乘上专家数，哪一列会先露出问题？两代的数字各用各的配置核算。

## 扩模型前，写下一张对照表

对于中文学习助手，至少先决定：两份配置是否使用同一词表、同一训练/开发划分、相同目标mask和相同指标；固定的是参数量、训练token呈现量，还是整次训练运算预算。

固定$D$后增大$N$，一般会增加训练算量；固定$C$后增大$N$，往往必须减少$D$。这两种实验都可以做，但回答的问题不同。若还换了分词，两个模型的平均每token损失或PPL不能直接按大小排名。

容量与成本之间也不是只有“层数”一个旋钮。宽度改变多个矩阵的两条边；深度增加计算经过的层数；上下文长度改变注意力范围；词表改变输入表与输出分类大小。每次先明确改动，再检查其他条件有没有跟着变。

在[第九编 CPU 实验包](/labs/architecture-experiments/architecture-experiments.zip)解压后包含 `labs` 的目录运行本章实验：

```bash
python -X utf8 labs/41-architecture-scaling/budgets.py
python -X utf8 labs/41-architecture-scaling/check_examples.py
```

第一条默认只打印结果，不保存文件。需要保留完整账目时，使用一个不存在的新目录：

```bash
python -X utf8 labs/41-architecture-scaling/budgets.py --out labs/41-architecture-scaling/runs/my-budget
python -X utf8 labs/41-architecture-scaling/verify_saved.py labs/41-architecture-scaling/runs/my-budget
```

四份配置的独立参数数应依次是684、750、828、768。完整报告还包含后文的理论曲面，字段会明确它是预设函数。程序不会加载大模型、运行训练或测GPU速度。

如果参数数对不上，先核bias、norm、位置表、绑权和头维度；如果长度不被接受，检查位置表与输入上限，别只扩大缓存账；如果“显存够了”却仍内存不足，检查激活与临时分配，而不是反复改写纯权重公式。保存路径已经存在时，请换新名字，程序会拒绝覆盖。

## 练习：把改动落到数上

### 1. 绑权之后少了多少

本章小模型的词表为11、宽度为6。取消Embedding与输出头绑权，独立参数数增加多少？输出矩阵乘法是否新增了一整次原本没有的计算？

<details>
<summary>展开解答</summary>

增加$11\times6=66$个独立参数，684→750。绑权时输出乘法本来就存在，所以取消绑权主要改变所用权重是否独立，并没有从无到有增加这次输出乘法。实际访存行为可能变化，但不能由参数差直接得到延迟差。
</details>

### 2. 不能硬除隐藏宽度

输入宽度6、查询头2、键宽4、KV头1、值宽3。Q与O投影分别有多少参数？如果错把键宽写成3，会少算多少Q参数？

<details>
<summary>展开解答</summary>

Q为$6\times2\times4=48$；O接拼接后的两个3维值头，为$(2\times3)\times6=36$。错写键宽3会算成36，少12。隐藏宽度与查询总宽度之间由投影连接，无须强行相等。
</details>

### 3. 换门控FFN怎样保持矩阵预算

普通无bias FFN用$d=6,m=12$，参数144。门控FFN有三个投影，想维持同样矩阵参数预算，中间宽度应是多少？

<details>
<summary>展开解答</summary>

令$3\times6\times m'=144$，得$m'=8$。如果保持$m=12$，每层会多72个参数，两层多144。预算相等仍不保证激活分布、训练效果和运行时间相同，只是让参数这一项更可比。
</details>

### 4. 变长输入到底多算多少

保持模型、batch和步数不变，长度从4变8。投影和完整注意力核心各增长几倍？“因果有效位置约一半”能否直接再把实测时间除以2？

<details>
<summary>展开解答</summary>

投影与长度成正比，增为2倍；完整注意力核心与长度平方成正比，增为4倍。因果有效格数为$T(T+1)/2$，但是否跳过被mask的位置由实现决定，时间还包含其他操作，所以不能直接除以2。
</details>

### 5. batch与缓存

本章小模型BF16纯权重1368字节，$B=2,T=8$的KV缓存448字节。模型本身不复制，batch变4后两项各是多少？如果只保存最近4个位置，是否只改一行长度就保证与全历史输出相同？

<details>
<summary>展开解答</summary>

权重仍1368字节，KV变896字节。限制最近4个位置改变可读历史；除非模型/注意力条件本来允许这样做，不能保证与全历史输出相同。还要区分数学上需要保留多少位置与程序实际分配了多少槽位。
</details>

### 6. 同一训练预算怎样换配置

用$6ND$粗估，方案A是50M参数读200M tokens；方案B是100M参数。保持估算训练算量相同，B应该读多少tokens？如果B有更长上下文，这个答案还够用吗？

<details>
<summary>展开解答</summary>

A的$ND=10^{16}$，B的$D=10^{16}/10^8=10^8$，即100M tokens，粗估算量同为$6\times10^{16}$ FLOPs。若B的上下文更长，注意力长度项可能增大；还须核参数口径、目标mask、重计算等，不能只凭$ND$相等宣称完整训练成本相同。
</details>

下一章在这些约定上继续：给定一笔训练预算，如何比较“较大模型少读一些”和“较小模型多读一些”，以及论文中的规模规律能帮助到哪一步。

预算还决定哪些候选有资格参加比较。[MiniPuzzle 原文带读](/zh-cn/papers/nemotron-h)追踪从约 400 个方案到 3 个候选的筛选；[纸带工序实验](/zh-cn/labs/strip-block-search)可以在 24 套长度与预算下逐项核算。
