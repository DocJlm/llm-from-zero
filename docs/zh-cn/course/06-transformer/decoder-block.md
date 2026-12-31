---
id: course-decoder-block
title: 把模块接起来：一个完整的微型解码器
description: 将词向量、位置向量、多头因果注意力、归一化、残差和FFN接成可运行的PyTorch模型，逐项检查形状、标签、参数量和因果梯度。
kind: course
part: 第六编 · Transformer 的形成与实现
order: 606
prerequisites:
  - id: course-residual-normalization-ffn
    title: 残差、归一化与前馈网络
    link: ./residual-normalization-ffn
  - id: course-next-token-objective
    title: 下一token预测与标签错位
    link: /zh-cn/course/05-text-language/next-token-objective
  - id: course-torch-modules-parameters
    title: Module与参数注册
    link: /zh-cn/course/04-neural-networks/modules-and-parameters
related:
  - course-causal-attention
  - course-multi-head-attention
  - paper-attention-all-you-need
  - course-positional-information
  - lab-count-model-parameters
  - model-gpt-early
  - lab-gpt-early
  - course-first-lm-training
goals:
  - 沿着一批token追踪完整解码器的张量形状
  - 保证输入标签只错位一次并正确计算词表交叉熵
  - 对照逐层清单核算参数并区分权重共享和复制
  - 用输入干预与梯度检查整个模型的因果依赖
code: labs/28-transformer-block/decoder.py
sources:
  - title: nanoGPT模型定义
    url: https://github.com/karpathy/nanoGPT/blob/3adf61e154c3fe3fca428ad6bc3818b27a3b8291/model.py
    version: 固定提交3adf61e；第1—204行，归一化、注意力、MLP、Block、GPT初始化与前向
  - title: On Layer Normalization in the Transformer Architecture
    url: https://arxiv.org/pdf/2002.04745v1
    version: v1，图1、表1，Pre-LN末端的最终归一化
  - title: Attention Is All You Need
    url: https://arxiv.org/pdf/1706.03762v7
    version: v7，第3.1—3.5节；原结构与本章decoder-only选择的区别
---

<script setup>
import PositionRowsLab from '../../../.vitepress/theme/components/PositionRowsLab.vue'
</script>

# 把模块接起来：一个完整的微型解码器

现在可以把之前分开计算的部件接到一起了。给模型 `[<bos>, 我, 学, AI]`，它要在四个位置各输出一行词表分数。位置 0 只知道句子开始，位置 1 知道“我”，位置 2 知道“我学”，位置 3 知道“我学 AI”。对应标签依次是 `[我, 学, AI, <eos>]`。

本章实现一套完整的前向计算，并让损失通过它反向传播。模型参数随机初始化，没有经过训练；得到的词表分数用于检查程序，不代表语言能力。怎样准备足够的数据、反复更新参数和判断模型是否学到规律，留到第七编。

## 先约定“完整”包括什么

我们做的是 **decoder-only，也就是只有解码器的自回归语言模型**。每个位置根据已经给出的前缀预测下一个 token。

原始 Transformer 的机器翻译模型还有一个编码器，负责处理源语言句子；其解码器中另有一段注意力，读取编码器输出。这里的任务是接着一个前缀写下去，因此只保留因果自注意力，不加入读取另一条源序列的交叉注意力。名字相近，组成并不完全相同。[原始 Transformer 第3.1节](https://arxiv.org/pdf/1706.03762v7)

要对照两种结构，可以在[原论文图 1 的短句例子](/zh-cn/papers/attention-all-you-need#three-reads)里划去左塔和右塔的交叉注意力。留下的自注意力仍然要挡住未来。

本章选择：可训练绝对位置向量、普通多头因果注意力、Pre-Norm、GELU FFN，以及全部 block 之后的最终 LayerNorm。它们都是前面已经解释过的运算。

```text
token编号 [B,T]
    ↓ 查词向量、加位置向量
隐藏表示 [B,T,C]
    ↓ block 0：归一化 → 注意力 → 残差；归一化 → FFN → 残差
隐藏表示 [B,T,C]
    ↓ block 1：另一套参数，重复同样的计算
隐藏表示 [B,T,C]
    ↓ 最终归一化 → 词表投影
logits [B,T,V]
```

这里 $B$ 是批大小，$T$ 是输入长度，$C$ 是特征宽度，$V$ 是词表大小。一个 block 是可重复堆叠的计算单元；“重复结构”并不表示两个 block 共用权重。

Lab 28 的配置很小：

| 配置 | 取值 | 在计算中控制什么 |
|---|---:|---|
| 词表大小 $V$ | 7 | 每个位置输出7个分数 |
| 最大位置数 $P$ | 8 | 位置表与因果遮罩的最大范围 |
| 特征宽度 $C$ | 8 | block输入输出的最后一维 |
| 注意力头数 $H$ | 2 | 每个头宽度为4 |
| FFN中间宽度 $M$ | 32 | 在每个位置里扩展特征 |
| block数量 $L$ | 2 | 使用两套独立的block参数 |

所有线性层都带偏移，只有最终词表投影不带偏移。LayerNorm 保留缩放与偏移，`eps=1e-5`。默认词向量和输出权重不共享，随后会单独比较共享版本。为便于算术核对，模型使用 CPU、`float64`，不加 dropout。

## 从两条小序列构造输入与标签

我们直接定义一个教学词表：

```text
0:<bos>  1:我  2:你  3:学  4:AI  5:。  6:<eos>
```

`<bos>` 表示序列开始，`<eos>` 表示序列结束。这里的 token 是人工指定的符号，没有调用真实分词器。“AI”整体占一个编号，也没有逐字节解码过程。

两条完整序列是：

```text
[<bos>, 我, 学, AI, <eos>]
[<bos>, 你, 学, AI, <eos>]
```

原始序列有 5 个 token，输入去掉最后一个，标签去掉第一个：

```python
sequences = torch.tensor([
    [0, 1, 3, 4, 6],
    [0, 2, 3, 4, 6],
], dtype=torch.long)
ids = sequences[:, :-1].clone()      # [2,4]
targets = sequences[:, 1:].clone()   # [2,4]
```

这段是 `make_batch()` 中的核心语句，前提是已导入 `torch`。两个张量的形状相同，但同一列的含义不同：输入是当前位置已知的 token，标签是它后面的 token。模型内部不再移动标签。

例如第 0 行位置 1 的输入是“我”，目标却是“学”。这个位置可以看到 `<bos>` 和“我”，却不能看到位置 2 的“学”。虽然训练时整行标签已知，前向计算的可见范围仍然由因果依赖决定。关于为什么允许注意力读取自身位置，回看[下一 token 目标](/zh-cn/course/05-text-language/next-token-objective)。

## 词向量和位置向量怎样相加

输入 `ids` 是整数编号。词向量表的形状为 `[7,8]`，查表后得到 `[2,4,8]`。位置编号 `[0,1,2,3]` 从 `[8,8]` 的位置表中取出 `[4,8]`。

```python
positions = torch.arange(time, device=ids.device)
x = token_embedding(ids) + position_embedding(positions)
```

这是 `TinyDecoder.embed()` 的核心计算。相加时 `[4,8]` 会沿批维广播，两个样本的位置 0 使用同一个位置向量。每个位置的结果仍有 8 个数。

这里没有把编号本身当作大小关系，也没有把编号 `3` 乘进词向量。编号只是查表地址。位置表的 8 行则限制了本实现能接收的位置编号范围；传入超过 8 个 token，程序会明确报错。想改变这个限制，需要处理模型结构与训练条件，不能只忽略越界错误。

## 在一个 block 里追踪张量

先看第一个残差分支。输入和 `norm1(x)` 都是 `[2,4,8]`。将 Q、K、V 三个投影放进一个 `Linear(8,24)`，得到 `[2,4,24]`，再沿最后一维切为三个 `[2,4,8]`。

每个 Q/K/V 分成两个头，并把头维移到位置维前面：

```text
[2,4,8] → [2,4,2,4] → [2,2,4,4]
  B,T,C      B,T,H,D      B,H,T,D
```

可以先在[拆头练习](./multi-head#trace-heads)里用两种排列追踪同一个数。

最后一维 $D=C/H=4$。本例中 $T$ 恰好也等于 4，两维长度一样，却承担不同职责。不能因为形状数字碰巧相同，就省略检查转置顺序。

分数 $QK^\mathsf T/\sqrt D$ 为 `[B,H,T,T]`，最后两维分别是查询位置和被读取的位置。因果遮罩将严格上三角设为负无穷，保留对角线；随后沿最后一维做 softmax。每一行至少保留当前位置，所以本实验不会出现整行全部被遮住的情况。

```python
scores = (q @ k.transpose(-2, -1)) / math.sqrt(head_width)
scores = scores.masked_fill(~allowed[:time, :time], -torch.inf)
weights = F.softmax(scores, dim=-1)
joined = (weights @ v).transpose(1, 2).contiguous()
joined = joined.reshape(batch, time, width)
```

这是 `CausalAttention.forward()` 的中间片段；`q,k,v` 已按上面的头维布局准备好。二维 `allowed` 遮罩会广播到每个样本、每个头。乘 V 后拼回 `[2,4,8]`，再通过 `Linear(8,8)` 做输出投影。

第一个残差把结果加到原来的 `x` 上。第二个分支对新表示做归一化，送入 `8 → 32 → 8` 的 FFN，再相加。完整 block 的 `forward()` 就是：

```python
def forward(self, x):
    x = x + self.attention(self.norm1(x))
    x = x + self.ffn(self.norm2(x))
    return x
```

第二行使用的是第一行更新后的 `x`。若把两条分支都接到最初的输入上，就成了另一种并行分支结构，与本章这个顺序执行的 block 不同。

`nn.ModuleList` 保存两个独立的 `DecoderBlock`。循环每经过一个 block，形状都仍为 `[2,4,8]`。这样可以增加深度，而不需要为相邻 block 编写额外的尺寸转换。

## 最后一层如何得到词表分数

两个 block 后再做 `LayerNorm(8)`。随后 `Linear(8,7,bias=False)` 把每个位置的 8 个特征变成 7 个词表分数：

$$
z_{b,t}=h_{b,t}W_{\mathrm{out}}^{\mathsf T}
$$

$h_{b,t}$ 是最后归一化后的行向量，$W_{\mathrm{out}}$ 按 PyTorch 的存储方式为 $[V,C]$，$z_{b,t}$ 有 $V$ 个数。整批 logits 形状是 `[2,4,7]`。

这不是 `[2,7]` 的整句分类。每个位置都有自己的预测任务；用最后一个位置的分数，只能评价那一个下一 token 目标。

模型返回原始 logits，交给交叉熵。在本章的标签布局中可以展平前两维：

```python
loss = F.cross_entropy(
    logits.reshape(-1, logits.shape[-1]),  # [8,7]
    targets.reshape(-1),                 # [8]
    ignore_index=-100,
)
```

词表维 7 被保留为类别维。这里不需要提前 softmax；交叉熵会完成稳定的对数归一化。如果已经看完[损失输入约定](/zh-cn/course/04-neural-networks/loss-input-contracts)，这与普通分类的接口完全相同，只是把 8 个位置当作 8 个分类项。

`language_loss()` 还检查标签形状和范围，并拒绝有效标签数为零的情况。本批数据没有 padding，8 个标签全部有效。以后把某些标签设为 `-100`，平均分母会变成剩余有效 token 数；**忽略标签只控制损失项，不会自动修改注意力遮罩**。

## 用小到可以手算的清单数参数

下表按一个 block 计算。PyTorch 的线性层权重形状为“输出宽度 × 输入宽度”。

| 部件 | 权重与偏移 | 参数数目 |
|---|---|---:|
| QKV联合投影 | $24\times8+24$ | 216 |
| 注意力输出投影 | $8\times8+8$ | 72 |
| FFN上投影 | $32\times8+32$ | 288 |
| FFN下投影 | $8\times32+8$ | 264 |
| 两个LayerNorm | $2\times(8+8)$ | 32 |
| 一个block合计 | | 872 |

两个 block 共 $1744$ 个参数。再加词向量 $7\times8=56$、位置向量 $8\times8=64$、最终 LayerNorm 的 16 个参数，以及输出投影的 $7\times8=56$ 个参数：

$$
\begin{aligned}
P_{\mathrm{total}}&=1744+56+64+16+56\\
&=1936
\end{aligned}
$$

代码中 `sum(p.numel() for p in model.parameters())` 与这个清单相符。

注意力的 `[T,T]` 因果遮罩没有可训练权重。Lab 28 用 `register_buffer(..., persistent=False)` 注册它：它是模块使用的固定张量，不是参数，也无需保存进检查点，因为能由配置重建。QK 分数、归一化时的均值等中间结果也不计入参数量。参数量与运行时内存是不同的账，后面的系统章节还会分别核算。

词向量表和输出投影权重恰好都是 `[V,C]`。如果想让它们使用同一套参数，可以在构造时写：

```python
self.head.weight = self.token_embedding.weight
```

这叫**权重共享**。它不是复制相同数值，而是让两个位置引用同一个 `Parameter`。输入查表和输出打分带来的梯度会汇总到它上面，更新也只更新这一份。

启用 `Config(tie_weights=True)` 后，唯一参数数目减少 56，变为 1880。共享会限制模型可以选择的参数组合；它不是“保证行为相同的省内存开关”。本章默认不共享，只是为了让第一次计数时每一项更直接。

## 因果性要检查整个模型

在注意力矩阵上画一个三角形，还不足以保证整个模型正确。上一章已经见过时间轴归一化造成的泄漏。这里做两种互补检查。

**第一种：直接修改未来输入。** 固定第 0 行前 3 个 token，把最后一个 token 从“AI”改成“。”。两次前向结果应满足：

$$
z^{\mathrm{before}}_{0,t}=z^{\mathrm{after}}_{0,t},
\qquad t<3
$$

位置 3 本身可以改变，另一条样本也应保持独立。默认实验实际得到：

| 检查项 | 最大绝对差异 |
|---|---:|
| 被修改位置之前的全部logits | 0 |
| 被修改位置自己的logits | 约0.420033376 |
| 只输入前3个token，与完整输入的前3位置比较 | 约 $1.11\times10^{-16}$ |

最后一个小差异在双精度浮点舍入量级。缩短输入时位置编号仍从 0 开始，所以能这样比较。若改变了位置编号、开启随机 dropout 或换了掩码规则，必须相应修改检查条件。

**第二种：查看隐藏表示的梯度依赖。** 把加完位置向量后的输入当成可求导变量 $X$，选出第 0 条样本、位置 1、词表类别 4 的一个 logit：

$$
s=z_{0,1,4}
$$

只对这一个标量求导：

$$
\frac{\partial s}{\partial X_{0,j,:}}=0,
\qquad j>1
$$

位置 1 不能读取未来，因此对应位置 2、3 的输入梯度应为零。另一条样本的输入梯度也应为零。实验实际得到了这两个零值；允许读取的前两个位置梯度范数约为 `1.091496260`。

为什么要对中间输入求导，而不是拿词向量表某行的梯度判断“未来泄漏”？因为相同 token 可能在过去和未来多次出现，它们复用词表中的同一行。共享参数的梯度来源会混在一起，不适合直接定位某个出现位置的依赖。

这类检查可以抓住特定实现错误，还不是对任意模型的形式证明。这里每层的因果性也能逐段分析：位置查表独立；LayerNorm 和 FFN 逐位置；注意力只向左读取；残差逐项相加。堆叠这些操作后，过去输出仍不依赖未来输入。

## 跑完前向和反向，不等于已经训练

解压[第六编实验包](/labs/transformer-basics/transformer-basics.zip)。进入包含 `labs` 的目录，使用[第四编的 Python 3.12 环境](../04-neural-networks/torch-tensors)运行：

```bash
python -m pip install -r labs/28-transformer-block/requirements.txt
python labs/28-transformer-block/decoder.py --out labs/28-transformer-block/runs/first
python labs/28-transformer-block/check_examples.py
```

完整源码在 `labs/28-transformer-block/decoder.py`，说明在同目录 `README.md`。默认 CPU 参考环境为 Python 3.12.10、PyTorch 2.8.0+cpu，随机种子为 20260920，单线程并启用确定性算法。线性层和两张嵌入表使用标准差为 0.1 的随机正态初始化，偏移为零；这是这份小算术实验的配置，不是大规模训练配方。

运行会输出结构、归一化数值、损失、参数清单、因果检查以及参数梯度范数，并保存到指定目录下的 `report.json`。默认模型的 8 个有效 token 平均 NLL 约为 `2.190277530` nats。若每个词都预测成均匀概率 $1/7$，平均 NLL 应为：

$$
-\ln(1/7)=\ln7\approx1.945910149
$$

随机模型比这个基线差并不奇怪。这两条序列只是检查输入输出约定的小数据，不是能代表真实语言能力的验证集。

程序还执行一次 `loss.backward()`，但没有创建优化器，也没有 `optimizer.step()`。报告里的 `backward_left_parameters_unchanged` 应为 `true`：梯度已经算出，参数数值还没有更新。检查代码另选 FFN 的一个权重，用正负微小扰动做有限差分，与完整模型反向传播结果对照。

固定种子用于减少运行内的随机变化。跨 PyTorch 版本、不同计算后端或不同初始化语句顺序，末尾数字仍可能不同；更应关注形状、因果依赖、参数计数与数值容差是否符合约定。

### 用一行分数找出错位的标签 {#trace-first-label}

前面从 `make_batch` 到权重共享的六段代码是拆开的源码片段，依赖类里的变量。要一次跑通，在解压后和 `labs` 同级的位置新建 `trace_first.py`，把下面整段放进去，运行 `python trace_first.py`。

```python
from pathlib import Path
import sys
import torch

lab = Path(__file__).resolve().parent / "labs" / "28-transformer-block"
sys.path.insert(0, str(lab))
import decoder

decoder.configure_cpu()
model = decoder.TinyDecoder().eval()
ids, targets = decoder.make_batch()
with torch.no_grad():
    logits = model(ids)
    log_probs = logits.log_softmax(dim=-1)
    losses = -log_probs.gather(-1, targets.unsqueeze(-1)).squeeze(-1)
    print(ids[0].tolist(), targets[0].tolist())
    print(losses[0, 0].item(), losses[1, 0].item())
    print(losses.mean().item())
    torch.testing.assert_close(losses.mean(), decoder.language_loss(logits, targets))
```

两条样本的第一个输入都是 `<bos>`，位置都是 0。此处的七个分数应当一样。`targets.unsqueeze(-1)` 给每个位置放一个列号，`gather` 就取出该列的对数概率。去掉末尾大小为 1 的轴，得到两行、每行四个损失。这里八项都参加评分。

第一条样本要读第 1 列“我”，第二条要读第 2 列“你”，列号从 0 开始。两项损失分别约为 **1.920814** 和 **2.051093**。先拿报告里 `batch.first_position_logits` 的这两列相减，再把两项损失反过来相减。两次都是约 **0.130279**，因为它们减去的对数归一化项相同。若你两次都读到了第 3 列“学”，回到构造标签的地方找找，是谁又往后移了一次。

### 位置表里没查过的行，为什么也变了？ {#unused-position-rows}

[第 504 课的两份代码](/zh-cn/course/05-text-language/next-token-objective#window-holes)都只查位置 0 至 3。每行有 256 个数，查完都拿到 `[4,256]`。可一份预先建了 4 行，另一份建了 1,024 行。后者多存了 $(1024-4)\times256=261120$ 个参数。只看查表结果的形状，看不出这笔差额。

现在用 Lab28 做一组对照。把模型的位置表从 8 行缩到 4 行，逐项复制前四行和其余参数，让两版的因果遮罩在共同范围内相同。所有样本都从位置 0 开始，最长四个输入，两个模型算出的词表分数完全相同。参数数目却从 1,936 降到 1,904。试着再送入第五个位置，只有大表那一版能接住。

**先猜再点。** 看大表里编号 6 的行。为了方便看变化，事先把它的第一个数写成了 8。输入四个位置时，编号 6 连一次都没查过。下面单独给整张位置表做一次 AdamW 更新。把权重衰减打开，这个 8 会动吗？

<PositionRowsLab />

<details><summary>第 6 号行的梯度是 0，为什么 8 变成了 7.75？</summary>

这次损失只通过前四行依赖位置表。反向传播为整张表算出了一张同样大的梯度表，后四行全为 0。优化器刚创建，没有过去的更新积累，这几行从梯度得到的改变量也都是 0。

但我们还让 AdamW 对整张表做[权重衰减](/zh-cn/course/04-neural-networks/optimizers-and-learning-rate)。学习率取 $1/8$，衰减系数取 $1/4$。这两个数特意放大，便于手算。每个参数先乘 $1-(1/8)\times(1/4)=31/32$。所以第 6 号行的第一个数变成 $8\times31/32=7.75$。关掉衰减再从同一起点试一次，它就停在 8。

换到第 3 号行，来回切换输入长度 3 和 4。长度为 4 时，它也被查到了。此时还要看梯度，单靠乘 $31/32$ 算不出更新后的数值。

</details>

这里用的是一整张可训练的表。若这个参数的梯度字段整项为 `None`，本例的 PyTorch 优化器会跳过它。也有训练程序把位置表放进不衰减的参数组。读代码时可以从 [nanoGPT 的参数分组](https://github.com/karpathy/nanoGPT/blob/3adf61e154c3fe3fca428ad6bc3818b27a3b8291/model.py#L238-L258)查起，再看 [AdamW 怎样启用解耦衰减](https://github.com/pytorch/pytorch/blob/v2.9.1/torch/optim/adamw.py#L34-L55)、[怎样选出有梯度的参数](https://github.com/pytorch/pytorch/blob/v2.9.1/torch/optim/adam.py#L134-L154)和[哪一步乘了衰减因子](https://github.com/pytorch/pytorch/blob/v2.9.1/torch/optim/adam.py#L375-L393)。

要复算，使用带有 PyTorch 的环境，在仓库根目录执行 `python -I -B research/first-edition-review/position-rows-20261231.py`。它读取 Lab28 的模型定义和两条短句，逐个检查长度 1 到 4 的分数、梯度和更新结果。这个附加实验单独创建优化器，原来的 Lab28 前向示例仍然不更新参数。

## 怎样对应到 nanoGPT 的真实代码

再打开[固定提交的 nanoGPT `model.py`](https://github.com/karpathy/nanoGPT/blob/3adf61e154c3fe3fca428ad6bc3818b27a3b8291/model.py)，这些名字应该不再陌生：

| 本章模块 | nanoGPT中的位置 | 阅读时核对 |
|---|---|---|
| 因果多头注意力 | `CausalSelfAttention`，第29—77行 | 融合QKV、头维变换、遮罩与输出投影 |
| 逐位置前馈网络 | `MLP`，第78—92行 | 宽度扩4倍、GELU、投回原宽度 |
| 两次残差 | `Block`，第94—106行 | `x + attn(ln_1(x))`与后续MLP |
| 词表和位置表 | `GPT.__init__`，第118—152行 | 独立位置表、多个block、最终归一化与共享权重 |
| 完整前向 | `GPT.forward`，第170—193行 | 标签是否已经错位、何时只计算最后位置 |

nanoGPT 这份实现默认共享词向量和输出权重；训练时调用者传入已错位的标签，`forward` 直接计算交叉熵。没有标签时，它只对最后一个位置做输出投影以减少生成时的计算。本章返回所有位置的 logits，方便逐位置检查。

另外，nanoGPT 使用了不同的初始化与残差投影缩放，也有 dropout 和高效注意力调用分支。Lab 28 采用显式分数矩阵与简单初始化，所以对照的是模块职责与数据流，不应期待两者的随机输出数字相同。

读固定源码时也要留意注释的时代背景。这个 nanoGPT 提交的自定义 LayerNorm 注释提到 PyTorch 当时不支持简单地设置 `bias=False`；本章使用的 PyTorch 2.8 已有该参数。以实际版本的接口为准，不能把旧注释直接当作今天的库限制。

### 只定义一次 Dropout，会不会丢两次？ {#count-dropout-calls}

假设残差这条路送来 5，前馈网络算出的修改量是 81。直接相加得到 86。训练时，给修改量用一次丢弃率为 0.1 的 [Dropout](https://docs.pytorch.org/docs/2.9/generated/torch.nn.Dropout.html)，只要保留下来，81 就要除以 0.9，变成 90。加上原路送来的 5，这次得到 95。

现在有人把 Dropout 放在前馈模块的最后，调用它的外层又做了一次。沿同一个数往回追，它必须两次都保留才能走到加号。假设两次独立，存活概率是 $0.9\times0.9=0.81$。这时修改量要连除两次，得到 100。

| 修改量经过几次 Dropout | 只剩原路的 5 | 修改量通过后，两路相加 | 相加后的期望 |
| --- | --- | --- | --- |
| 一次 | 10% | 90% 得到 95 | 86 |
| 两次 | 19% | 81% 得到 105 | 86 |

一个容易漏掉的细节是，同一个模块可以被调用两次。下面这段程序只有一个 Dropout 对象。每次都让它处理一大批相同的数，便于数清有多少项被置零。

```python
import torch
from torch import nn

torch.manual_seed(605)
drop = nn.Dropout(0.1)
values = torch.full((100_000,), 81.0, dtype=torch.float64)
once = drop(values)
twice = drop(once)

for change in (once, twice):
    print((change == 0).sum().item(), (5 + change).mean().item())

drop.eval()
print((5 + drop(drop(values)))[0].item())
```

前两行分别数一次和两次之后的零，并计算加上残差后的平均值。预计零的数量约为 10,000 和 19,000。具体次数会波动。最后一行在评估模式下得到 86。这里只把同一份修改量连续处理两次，没有在中间插入新的线性层。

<details class="check-question"><summary>平均值都接近 86，能断定两段训练代码一样吗？</summary>

不能。第二种写法更常只剩下 5，另一些时候却能到 105。只查平均值或只在评估模式下试一次，都容易漏掉训练时的区别。如果故意让两次使用完全同一张保留名单，也不能再把两个 0.9 相乘。

回到[这一版 nanoGPT 的 MLP 和 Block](https://github.com/karpathy/nanoGPT/blob/3adf61e154c3fe3fca428ad6bc3818b27a3b8291/model.py#L78-L106)。前馈模块在第二次线性变换后调用一次 Dropout，外层直接把结果加回。这里数的是前馈分支的调用位置，实际丢弃率还要看配置。Lab28 的这条路径没有 Dropout。两边的张量形状仍然可以完全一样。

</details>

[上一课的方差检查](/zh-cn/course/06-transformer/residual-normalization-ffn#variance-divisor)改的是检查时的分母。这里改的是前向计算本身。先找到数值第一次分开的地方，再判断该改检查程序还是模型。

## 练习

### 1. 为什么 logits 要有三个维度

输入为 `[2,4]`，词表大小为 7。`[2,4,7]` 中每一维是什么意思？能否直接把它变成 `[2,28]`，拿两个标签算损失？

<details><summary>展开解答</summary>

第一维是两条样本，第二维是每条样本的四个预测位置，第三维是每个位置的七个词表分数。正常任务有八个标签，应该展平成 `[8,7]` 配 `[8]`。变为 `[2,28]` 会把位置与类别混在一起，变成“每条序列在28个类别中选一个”的另一种任务，与下一 token 目标不符。

</details>

### 2. 标签多移一次会发生什么

完整序列为 `[<bos>, 我, 学, AI, <eos>]`。调用者已经构造 `ids=[<bos>,我,学,AI]` 和 `targets=[我,学,AI,<eos>]`。若损失又用 `logits[:,:-1]` 配 `targets[:,1:]`，位置 0 学的是什么？

<details><summary>展开解答</summary>

位置 0 本应根据 `<bos>` 预测“我”，重复错位后却被要求预测“学”。同时最后一个位置的整行 logits 被丢弃。程序可能仍能算出一个标量损失，训练目标却悄悄变成了跨两个位置预测。必须约定错位发生在数据构造处还是模型内部，并只做一次。

</details>

### 3. block 数增加，参数怎样变化

保留词表、位置表、宽度等配置，把两个 block 改成三个，且仍不共享输入输出权重。新的参数总量是多少？处理长度从 4 改到 6 又会怎样？

<details><summary>展开解答</summary>

新增一个独立 block 增加872个参数，总量为 $1936+872=2808$。长度从4变成6仍在最大8位置范围内，复用已有参数，参数总量不变；激活与注意力分数表会增大。增加深度和增加当前序列长度对参数账的影响不同。

</details>

### 4. 共用数值与共用参数有什么区别

构造两个同形状权重，然后把输入嵌入的数值复制给输出投影；这能把参数从 1936 减为 1880 吗？

<details><summary>展开解答</summary>

不能。数值相同的两个独立 `Parameter` 仍需分别计数，训练时也可能收到不同梯度而分开变化。只有让两处引用同一个参数对象，才在这个模型中减少56个唯一参数。Lab 28 除了数目，还检查 `model.head.weight is model.token_embedding.weight`，确认是真正共享。

</details>

### 5. 怎样定位未来信息从哪里进来

改动位置 3 后，位置 0 的 logit 发生明显变化。你已经确认注意力严格上三角全被屏蔽，下一步查什么？

<details><summary>展开解答</summary>

先检查注意力前的表示是否已混入未来：归一化轴是否包含时间维，位置构造是否错误依赖整段内容，是否有横跨位置的非因果卷积或其他预处理。再查头维和时间维是否转置错误、评测时是否还开着随机 dropout。可逐层记录位置0的表示，找到首次因后缀变化而改变的模块，而不是只重新画一遍注意力遮罩。

</details>

### 6. 已经有非零梯度，模型为何仍没学到

程序执行了前向、损失和 `backward()`，输出层梯度范数非零；再次输入相同数据却得到同样 logits，这是错误吗？

<details><summary>展开解答</summary>

不是。本实验没有执行参数更新。反向传播把“如果调整参数，损失怎样变化”写进梯度字段，不会直接改写参数。只有按某种更新规则应用这些梯度，参数才改变。下一编会在这个完整数据流上加入训练循环、验证与保存；本章先保证组成、依赖与梯度计算正确。

</details>
