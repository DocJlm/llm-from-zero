---
id: course-hybrid-attention
title: 每层看多远：局部、全局与真正的缓存
description: 从七个位置推导多层可达范围，核对文档隔离、滚动缓存和分块边界，再用手算理解额外的注意力sink分母。
kind: course
part: 第九编 · 现代架构与规模规律
order: 906
prerequisites:
  - id: course-latent-attention
    title: 把历史存成一份小表示：逐步拆开MLA
    link: ./latent-attention
  - id: course-rotary-long-context
    title: 旋转位置与长上下文：公式能延伸到哪里
    link: ./rotary-and-long-context
  - id: course-sequence-packing
    title: 把文档装进训练序列，边界怎样保留
    link: /zh-cn/course/08-data-pretraining/sequence-packing
related:
  - model-mimo-v2-flash
  - model-gpt-oss
  - model-gemma-3n
  - course-causal-attention
goals:
  - 逐层枚举一个输出能够依赖哪些原始输入位置
  - 同时检查因果、局部窗口和文档边界，而不是只检查最后一层
  - 区分可见范围、张量有效元素与实际缓存存储
  - 手算额外sink的概率分母，解释跨层共享与窗口裁剪分别减少什么
code: labs/44-latent-hybrid/run.py
sources:
  - title: MiMo-V2-Flash Technical Report
    url: https://arxiv.org/abs/2601.02780v2
    version: v2；第6至8页的混合注意力、sink和条件消融
  - title: gpt-oss attention_ref and cache
    url: https://github.com/openai/gpt-oss/tree/7b583341fe16729127f6d5b94a7b09ccae97e1a1/gpt_oss/triton
    version: 7b583341；attention_ref、Cache与TokenGenerator缓存创建
  - title: Gemma3 reference cache creation
    url: https://github.com/google/gemma_pytorch/blob/014acb7ac4563a5f77c76d7ff98f31b568c16508/gemma/gemma3_model.py
    version: 014acb7；mask与各层缓存初始化
  - title: Gemma3n TextAttention
    url: https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py
    version: c587bc88；共享K/V来源与attention forward
---

<script setup>
import HybridPaths from '../../../.vitepress/theme/components/HybridPaths.vue'
</script>

# 每层看多远：局部、全局与真正的缓存

学习助手已经读到一长串笔记的末尾。要接着写下一个 token，某一层真的需要重新查询所有历史位置吗？

一种设计让多数层只读取附近几个位置，少数层读取全部此前位置。这叫混合注意力：层与层之间采用不同的可见范围。它引出两个不同的问题：**某一层能直接读取多远？经过多层传递，最终输出又可能依赖多远？**

还要问第三个实际问题：程序只把旧位置遮住了，还是确实不再为它们保存缓存？下面用七个位置把三件事分开检查。

## 窗口 3 的确切含义

位置从 0 数到 6。本章的局部窗口 $w=3$ **包含当前位置**，所以查询位置 4 能读取键位置 2、3、4。可见条件是

$$
j\le t,\qquad t-j<w.
$$

$t$ 是查询位置，$j$ 是键位置。第一项防止看未来，第二项限制距离。这里窗口 3 不是“前面 3 个再加自己”；不同程序的参数约定可能不同，必须检查不等式。

用 $L$ 表示局部层，$G$ 表示全局因果层。全局仍然不能看未来，只是取消距离限制。例如：

| 查询位置 | 局部层 $L$ 可见键 | 全局层 $G$ 可见键 |
|---|---|---|
| 0 | 0 | 0 |
| 2 | 0、1、2 | 0、1、2 |
| 4 | 2、3、4 | 0、1、2、3、4 |
| 6 | 4、5、6 | 0、1、2、3、4、5、6 |

在同一套 Q、K、V 上，改变掩码一般会改变 softmax 的分母、概率和输出。它不是仅仅把一次相同运算换成更省内存的算法。

## 两层局部注意力，不是永远只能看到三个输入

看 `LL`：第一层局部，第二层也局部。第二层的位置 6 直接读取第一层的位置 4、5、6，但这些位置已经不是原始输入了：

- 第一层位置 4 依赖原始位置 2、3、4。
- 第一层位置 5 依赖原始位置 3、4、5。
- 第一层位置 6 依赖原始位置 4、5、6。

因此第二层位置 6 存在通往原始位置 2 至 6 的路径。直接读取三个中间向量，已经可以间接接触五个原始位置。

把这种“存在计算路径”叫作**结构可达性**。它只说明可能有信息传递，不保证模型真的利用了那条路径，也不保证中间向量保存了所有原文细节。

令 $A_\ell(t)$ 表示第 $\ell$ 层位置 $t$ 可以依赖的原始输入位置集合。输入层有 $A_0(t)=\{t\}$。若当前层允许读取集合 $\mathcal V_\ell(t)$，并保留残差，则

$$
A_\ell(t)=A_{\ell-1}(t)
\cup\bigcup_{j\in\mathcal V_\ell(t)}A_{\ell-1}(j).
$$

残差项保留当前位置上层表示的路径。连续 $m$ 层、同一个窗口 $w$，没有额外跨位置操作时，可达范围最多延伸到

$$
\max(0,t-m(w-1)),\ldots,t.
$$

因而在序列足够长且不遇文档边界时，范围大小为 $1+m(w-1)$。这里讨论的是输入位置范围，不是某层实际缓存要保存这么多个 K/V。

下面的独立程序只用集合运算，暂时没有神经网络数值：

```python
def reachable(pattern, length=7, window=3):
    previous = [{t} for t in range(length)]
    for kind in pattern:
        following = []
        for t in range(length):
            begin = 0 if kind == "G" else max(0, t - window + 1)
            result = set(previous[t])  # 残差的路径
            for j in range(begin, t + 1):
                result.update(previous[j])
            following.append(result)
        previous = following
    return sorted(previous[-1])

for pattern in ["LL", "GL", "LG", "LLL"]:
    print(pattern, reachable(pattern))
```

`LL` 输出 `[2,3,4,5,6]`，另外三种都输出 `[0,1,2,3,4,5,6]`。字符串按实际运算次序从左读到右；`GL` 是先全局、后局部。

`GL` 的第二层能读第一层位置 6，而第一层位置 6 已经接触完整历史。`LG` 则由第二层直接汇集全部第一层位置。两者在这个例子里具有相同的末位可达集合，计算过程和数值通常仍不同，不能据此说它们表达能力、训练难度或任务效果一样。

把每层能直接看的位置涂色。遇到[Gemma 3 的局部层和全局层](/zh-cn/papers/gemma-3#_2-五个局部层与一个全局层怎样分工)，换层时重画一行，别把间接传过来的信息也算作直接读过的位置。再换到[GLM 的分组索引](/zh-cn/models/glm53#_4-把索引分组-省掉的是哪一步)，问一问同样远的两处历史是否一定同时入选。

### 最后一层还看得到第一条记录吗？ {#follow-attention-path}

把输出位置选到 6，先试 `LL`。顺着图从上往下追，第一排是最后一层读到的中间位置。再走一层，就知道哪些原始输入可能影响它。每个格子的数字都是位置编号。

<HybridPaths />

把 `LL` 换成 `GL`。两种情况下，最后一层都只读 4、5、6。要检查原始位置 0 能否传过来，任选一个中间位置继续追。以位置 4 为例，第一层若是局部层，它最早只能看到 2。换成全局层，就能看到 0。这样就有了从输入 0 经过中间位置 4 到输出 6 的路径。

现在保持 `GL`，把七个位置分成两篇文档。选“两层都隔离”时，输入 0 无法传给输出 6。选“全局层漏隔离”，最后一层的三个格子没有变，底下的输入 0 却又亮了。即使两种情况下最后留下的缓存字节数都相同，能影响答案的材料也可能不同。

图中格子按规则推导。图下的梯度来自 Lab44 的固定小矩阵，指输出通道之和对原始位置 0 各输入通道的导数绝对值之和。下面用具体数字核对这两种证据。

## 再用真实梯度检查路径

集合推导检查结构。还可以给定小矩阵，实际计算输出对输入的导数。

Lab44 固定七个原创输入向量，每个 4 维；每层一个查询／键值头，键和值各 2 维。各层使用事先固定的投影矩阵和层缩放系数，计算

$$
h^{(\ell)}_t=h^{(\ell-1)}_t+
O_\ell\operatorname{Attention}_\ell(h^{(\ell-1)})_t.
$$

使用普通 RoPE；为了单独观察路径，本例没有加入 FFN、归一化、dropout 或其他跨位置算子。输入的七个中文标签用于辨认位置，这些 4 维数不是模型学到的语义。

对最终位置 $t$，先把其四个输出通道相加成标量 $f_t$，再计算

$$
J_{t,j,c}=\frac{\partial f_t}{\partial x_{j,c}}.
$$

$c$ 是输入通道。报告保存完整的 `[输出位置, 输入位置, 输入通道]` 数组，以及每对位置的 $\sum_c|J_{t,j,c}|$。这不是保留每个输出通道的完整 Jacobian；先求和的口径在报告中明确写出。

固定运行的末位结果包括：

| 层排列 | 对原始位置 0 的梯度绝对值之和 | 结构解释 |
|---|---:|---|
| `LL` | 0 | 位置 0 不可达 |
| `GL` | 约 0.116855 | 全局层已建立路径 |
| `LG` | 约 0.149014 | 最后一层可汇集历史 |
| `LLL` | 约 0.001143 | 三层局部范围已覆盖位置 0 |

本次固定权重下，可达位置都观察到非零导数；禁止位置的导数为零。一般而言，零权重、通道相消等原因也会让一条结构上可达的路径呈现零梯度，所以不能把“某一次梯度是零”当作“架构禁止这条路径”的充分证明。

同样，$0.116855$ 比 $0.001143$ 大，不能解读为某种架构的真实长文理解能力更强。它们来自未训练的小矩阵，输出通道和权重缩放都会影响数值。

### 有路可走，导数也可能恰好为零 {#zero-global-projection}

把 `GL` 的第一层输出投影矩阵全部改为 0，保留原来的残差连接。第一层仍然计算全局注意力，算完后乘上零矩阵，能交给下一层的只剩当前位置的输入。第二层是局部层，末位现在只能通过 4、5、6 的原始输入得到信息。

拿位置 6 的输出求导，原来对输入 0 的梯度绝对值之和约为 0.116855，改完后正好为 0。对输入 4、5、6 的对应数值约为 0.265659、0.266329 和 4.266612。掩码没有动，按掩码推导的格子也不会变。这一组特意改了权重，图中保留的是原始运行。

## 文档边界必须约束每一层

沿用打包训练的情况，把位置 0、1、2 视为文档 A，位置 3、4、5、6 视为文档 B：

```text
序列位置： 0 1 2 | 3 4 5 6
文档编号： 0 0 0 | 1 1 1 1
文内位置： 0 1 2 | 0 1 2 3
```

文内位置用于 RoPE；序列位置用于缓存追加和窗口距离。两种编号分别承担不同职责，不能因为 RoPE 从 0 重置，就把缓存位置也误当成重新开始的一条未追加序列。

如果训练要求两个文档独立，局部层和全局层都要再满足

$$
\operatorname{doc}(j)=\operatorname{doc}(t).
$$

只在最后一层加文档掩码不够。考虑 `GL`：如果全局层忘了文档条件，第一层文档 B 的表示已经读过 A。第二层即使只读 B 的位置，也仍可能接收到已经混进来的 A 的信息。

Lab44 明确做了这个错误对照：保持局部层正确，只让全局层漏掉文档条件。正确 `GL` 的末位对 A 三个位置的输入梯度全为零；错误版本三项都非零，绝对值之和各约 0.116。这个结果展示泄漏路径，不是模型能够在实际任务中利用污染材料的成绩。

边界标签的损失忽略也不能修复这条路径。`ignore_index=-100` 影响哪些预测计入训练目标，注意力掩码决定前向能读到谁；这两个作用需要分别实现。[打包序列与标签对齐](/zh-cn/course/08-data-pretraining/sequence-packing)

## 局部可见，不等于已经节省缓存

假设七个位置都已经计算完。每层的 K、V 分别有形状 `[1,1,7,2]`，两个长度为 2 的向量使用 float64，每个数 8 字节。

如果两层都保留完整历史，缓存为

$$
2\text{层}\times7\text{位置}\times(2+2)\times8
=448\text{字节}.
$$

现在让局部层在处理完一块后只保留最后 3 个位置，全局层仍保留全部 7 个：

| 两层排列 | 保留槽数 | K 与 V 的存储 |
|---|---|---:|
| `LL` | 3、3 | 192 字节 |
| `GL` 或 `LG` | 7、3 或 3、7 | 320 字节 |
| `GG` | 7、7 | 448 字节 |

这是明确执行裁剪后的数字。只把旧位置的分数置成负无穷，原来分配的 K/V 数组不会因此缩小。固定的 gpt-oss 参考实现按上下文长度创建各层缓存，Gemma3 历史参考实现也给局部与全局层分配同样的整长缓存；模型使用局部注意力，并不能单凭这件事推断这份实现已采用滚动存储。[gpt-oss缓存创建](https://github.com/openai/gpt-oss/blob/7b583341fe16729127f6d5b94a7b09ccae97e1a1/gpt_oss/triton/model.py)、[Gemma3缓存创建](https://github.com/google/gemma_pytorch/blob/014acb7ac4563a5f77c76d7ff98f31b568c16508/gemma/gemma3_model.py)

还有一个容易漏掉的 PyTorch 细节：切片可能只是原张量的一幅视图，底层仍保留原来的存储。

```python
import torch

key = torch.arange(14, dtype=torch.float64).reshape(1, 1, 7, 2)
tail_view = key[:, :, -3:, :]
tail_copy = tail_view.clone()

for name, tensor in [("原缓存", key), ("尾部视图", tail_view), ("紧凑副本", tail_copy)]:
    logical = tensor.numel() * tensor.element_size()
    storage = tensor.untyped_storage().nbytes()
    print(name, logical, storage)
# 原缓存 112 112
# 尾部视图 48 112
# 紧凑副本 48 48
```

这段只测一份 K；加上同样大小的 V 才是该层的 K/V 账。正式 Lab 同时记录有效元素字节数和底层存储字节数，局部裁剪后使用 `clone()`。它并没有测进程峰值、分配器预留、attention 矩阵或训练反向图占用。

只保留最后 $w$ 个槽，是本例的简单约定。如果下一步每次只追加一个 token，提前保留 $w-1$ 个旧槽也足够，追加新槽后刚好能算窗口 $w$。一些实现采用后一种方式。比较数字前应说明记录的是追加前、当前计算中，还是当前块结束后的状态。

## 分块输入时，先算完，再裁掉不用的历史

前面三个位置已经处理完，缓存有 0、1、2。现在一次追加位置 3、4，仍然使用窗口 3：

```text
查询 3 需要键：1、2、3
查询 4 需要键：2、3、4
```

这块结束后只保留 2、3、4 没有问题；但如果在算查询 3 **之前**就只留下 2、3、4，便提前删掉了它需要的键 1。

正确步骤是把旧缓存和新块的 K/V 暂时接起来，为这块的每个查询分别建立可见范围，算完所有输出后再形成下一次使用的紧凑缓存。大块 prefill 和逐 token decode 都必须遵守这个顺序。

本例比较整段、`3+2+1+1`、逐 token，以及检查中的 `2+5` 分块。每一层按自己的窗口保留状态，输出在 float64 误差内一致；保存的潜在计算依赖也通过了分块梯度检查。

检查错误实现时还遇到一个有用的反例：原始固定输入中，位置 1、2、3 的值向量恰好相同。虽然错误预裁剪删了键 1，输出却正好没变。实验保留了这个零差异，再单独把位置 1 的一个输入通道增加 0.1，改变被删位置的值，错误实现便出现可复算的差异。不能用某一个恰巧相等的输出证明缓存算法正确。

把这一项改动定位到第一层的 V 投影。原来位置 1 的输入为 $[0.2,0.1,0.4,0.3]$，投影出来的值是 $[0.15,0.15]$，与位置 2、3 相同。无论三个位置怎样分权重，甚至只剩两个位置，只要权重合计为 1，加权结果都是同一个向量。把位置 1 的首个通道加 0.1 后，它的值变为 $[0.17,0.16]$。这次查询 3 的输出最大绝对差约为 0.001664，查询 4 仍然完全相同，因为位置 1 原本就在它的窗口外。这个改动也会影响键，不能把误差大小全归到 V 上。

## 额外的 sink：没有新文本，分母里却多了一项

在 MiMo-V2-Flash 和 gpt-oss 的相关实现中，还会遇到注意力 sink。这里说的是**每头一个额外的可学习分数**，不要与“保留开头几个真实 token”的同名做法混在一起。

给定真实位置分数 $s_j$ 和额外标量 $\alpha$，真实位置的权重是

$$
p_j=\frac{e^{s_j}}{e^\alpha+\sum_u e^{s_u}}.
$$

可以把额外项理解成值向量为零的虚拟槽：它参加 softmax，但不增加一个非零 V。其概率为

$$
p_{\rm sink}=\frac{e^\alpha}{e^\alpha+\sum_u e^{s_u}}.
$$

最终 $o=\sum_jp_jv_j$。真实 token 的总权重是 $1-p_{\rm sink}$，不再要求等于 1；连同 sink 才正好等于 1。[MiMo-V2-Flash式1至4](https://arxiv.org/abs/2601.02780v2)、[gpt-oss的attention_ref](https://github.com/openai/gpt-oss/blob/7b583341fe16729127f6d5b94a7b09ccae97e1a1/gpt_oss/triton/attention.py)

手算两个真实位置：分数分别为 $0,\ln2$，值分别为 $2,4$，sink 分数为 $\ln3$。指数是 1、2、3，分母为 6：

$$
p_1=\frac16,\qquad p_2=\frac26,\qquad
p_{\rm sink}=\frac36.
$$

$$
o=\frac16\times2+\frac26\times4=\frac53.
$$

不含 sink 时输出为 $10/3$。在同一组真实 logits 下，sink 相当于把原真实值加权平均乘以 $1-p_{\rm sink}$；它不会凭空补入缺失的远处内容。残差路径仍可保留原来的当前位置表示。

实现时要对所有槽一起减最大值，避免直接求 `exp(1000)`：

```python
import math

logits = [0., math.log(2.), math.log(3.)]  # 最后一项是 sink
maximum = max(logits)
weights = [math.exp(x - maximum) for x in logits]
total = math.fsum(weights)
probabilities = [x / total for x in weights]
output = probabilities[0] * 2 + probabilities[1] * 4
print([round(x, 6) for x in probabilities])  # [0.166667, 0.333333, 0.5]
print(round(output, 6))  # 1.666667
assert math.isclose(output, 5 / 3)
```

给所有真实分数和 sink 一起加同一个常数，概率不变。只给真实分数加常数，sink 的相对份额会变，结果一般也会变。原先学过的 softmax 平移不变性仍成立，前提是移动的是整组参与归一化的数。

进一步固定真实 logits 与 V，对 sink 分数求导：

$$
\frac{\partial p_j}{\partial\alpha}=-p_jp_{\rm sink},\qquad
\frac{\partial o}{\partial\alpha}=-p_{\rm sink}o.
$$

手算例子的导数为 $-5/6$。Lab 以自动求导和中心差分各检查一次，还检查了 $\pm1000$ 的极值。独立 sink 函数允许没有真实槽，此时输出为零、sink 概率为 1；完整注意力层仍要求每个查询至少有一个可见真实键，不要混淆两个接口。

这个结构是否改善某项任务，需要训练对照。MiMo 报告中的小窗口、sink 与混合比例实验有特定探索模型和训练阶段，作者也把部分解释写成假说；不能从上面的分母算式推出“所有模型加 sink 都会更好”。[模型中的具体实验条件](/zh-cn/models/mimo-v2-flash)

先按[两个真实位置的实验](/zh-cn/labs/mimo-v2-flash#_2-两个真实位置-加一个零值槽)手算第三项分走多少权重。然后对照[MiMo 报告的消融对比](/zh-cn/papers/mimo-v2-flash#第二站-sink的效果-究竟在哪个模型上测的)，圈出比较时真正改动的条件。手算解释一次输出怎样变化，整套任务上有没有收益，还得另看对照。

## 深入一步：有些层还会共用别层的 K/V

前面改变的是沿时间保存多少位置。跨层 K/V 共享则改变**哪些层需要独立产生和保存 K/V**。

用一个明确的 25 层示例：每五层按 `LLLLG` 排列，前 20 层各自产生 K/V，后 5 层读取前面最后一个同类型来源。按从 0 开始的层号，最后一个独立局部来源为 18，全局来源为 19，所以

```text
查询层 20、21、22、23 → 使用来源层 18 的 K/V
查询层 24            → 使用来源层 19 的 K/V
```

独立来源从 25 套变为 20 套，但仍有 25 层执行自己的查询和后续输出计算。这个 25 层表是用于枚举规则的教学例子；Gemma3n 的具体层数和配置另见专题。固定实现采用这种“共享起点之前、同类型的最后来源”规则。[Gemma3n TextAttention源码](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py)、[Gemma3n专题](/zh-cn/models/gemma-3n)

不要把 20/25 直接当作整机显存或运行时间比例。局部／全局来源的长度、各自头数、额外状态和实际引用方式都会影响资源。共享也不是跳过整层；Q、输出以及其他模块仍可能需要计算。

先选一组，再在组里读几个位置，会不会提前看到了组尾？沿[稀疏索引的选取过程](/zh-cn/papers/hunyuan-hy4#_3-读dsa和indexcache时-追踪位置集合)找第一次做决定的地方。再用[没读完一组时的实验](/zh-cn/labs/index-pool#_2-没读到组尾-就不能使用完整卡片)遮住后半组，观察前面的选择是否改变。这个反例检验时间边界，具体分组规则要分别查。

### 同一套参数，怎样核对跨层共享和裁剪？ {#two-cache-factors}

把上面的 25 层放进一个假想算例，每层都用本章单头的 K、V 形状。只算一条七位置的序列，float64 下每个位置占 $(2+2)\times8=32$ 字节。独立来源中每五层有四个局部和一个全局，裁剪时局部留三个位置，全局留七个。

| K、V 来源 | 每个来源都存七个位置 | 只裁剪局部来源 |
| --- | ---: | ---: |
| 各层独立 | $25\times7\times32=5600$ | $(20\times3+5\times7)\times32=3040$ |
| 后五层复用已有来源 | $20\times7\times32=4480$ | $(16\times3+4\times7)\times32=2432$ |

横着比较，独立来源数没变，每个局部来源留下的位置变少了。竖着比较，去掉了四份局部和一份全局的重复存储。右下角是块结束后只保留下一次所需缓存的条件预算。若后面的共享层还要为**当前块**的开头计算注意力，前面的来源层就不能只交给它最后三个位置。回想查询 3 还需要键 1 的例子。可以对照 [Gemma3n 取用共享状态的地方](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py#L1228-L1251)，区分当次前向传给后续层的键值和留给下一次调用的缓存。

## 复查实验，而不是猜实现名字

从[第九编 CPU 实验包](/labs/architecture-experiments/architecture-experiments.zip)解压后包含 `labs` 的目录执行以下命令。目录名自行选择新的名字，防止覆盖之前的结果。

```bash
python -X utf8 labs/44-latent-hybrid/check_examples.py
python -X utf8 labs/44-latent-hybrid/run.py --output labs/44-latent-hybrid/runs/window-check
python -X utf8 labs/44-latent-hybrid/verify_saved.py labs/44-latent-hybrid/runs/window-check/report.json
```

完整代码固定 CPU、float64、单线程。报告保留输入、各层投影、可达集合、真实导数、缓存位置及存储。独立验证器用标准库逐层复算 attention，不调用主程序的掩码和矩阵运算。

排错时先核对窗口是否包含自己、查询和键位置轴是否正确，再核对每一层是否执行同文档条件。分块出错优先检查追加编号、RoPE 编号和裁剪时机。若缓存表比预计大，检查是否只是视图、是否仍为局部层预分配整长空间；若输出正常却声称省了 GPU 显存，也应要求明确的存储或实测证据。本章只提供小规模 CPU 的存储与机制数据，没有 GPU 速度结果。

## 练习

### 1. 四层局部窗口 3，位置 12 最早能接触哪个原始位置

假设同一文档、逐层注意力加残差，没有其他跨位置算子。

<details><summary>查看解答</summary>

每层最多再向前传递 $w-1=2$ 个位置，四层共 8，最早是 $12-8=4$。可达集合为 4 至 12，共 9 个位置。这个推导不是说最后一层必须保存 9 个 K/V；它直接读到的最近 3 个中间表示已经包含此前层传来的依赖。

</details>

### 2. `GL` 与 `LG` 的末位都可达完整历史，能交换层序而保持输出吗

<details><summary>查看解答</summary>

不能一般地交换。第二层的 Q、K、V 来自第一层输出；第一层读取范围变了，这些向量和第二层 softmax 也会变。可达集合只说明路径是否存在，不包含路径上的权重、归一化和数值。即使使用同一套各层投影参数，两个复合函数通常仍不相同。

</details>

### 3. 为什么边界标签设为 `-100` 仍不能阻止跨文档泄漏

<details><summary>查看解答</summary>

`-100` 使某个目标不计入损失，却不改变隐藏状态怎样形成。全局层若读取另一文档，信息会先混入当前文档的表示，再沿后续局部层或残差继续传递。要实现独立文档计算，每层注意力都需要同文档条件，位置编号和标签边界另行对齐。

</details>

### 4. 追加位置 3、4 前，窗口 3 的旧缓存能先删掉位置 1 吗

原缓存为位置 0、1、2。请同时考虑两个新查询。

<details><summary>查看解答</summary>

不能。查询 3 的可见键为 1、2、3，查询 4 为 2、3、4。位置 1 对第二个查询无用，对第一个仍必要。可以先把无论如何都用不到的位置 0 去掉，但不能直接裁成块结束时的尾部范围。最直观的实现先合并所需旧键与新键、算完本块全部查询，再保留下一次的尾部。

</details>

### 5. 把 sink 分数从 $\ln3$ 改为 $\ln6$，输出和导数是多少

真实分数仍为 $0,\ln2$，真实值仍为 $2,4$。

<details><summary>查看解答</summary>

分母变为 $1+2+6=9$，真实权重为 $1/9,2/9$，sink 为 $6/9=2/3$。输出为 $(2+8)/9=10/9$。对 sink 分数 $\alpha$ 的导数是 $-(2/3)(10/9)=-20/27$。这是对分数求导，不是对指数项 $e^\alpha$ 求导，两者不要混淆。

</details>

### 6. 两层 `GL`、长度 10、窗口 3、batch 2，BF16 缓存多少

各层仍只有一个 K/V 头，键和值各 2 维。局部层块结束后保留 3 槽，全局层保留 10 槽。只算 K/V 有效数据，每个 BF16 数 2 字节。

<details><summary>查看解答</summary>

两层共 $10+3=13$ 个每序列槽，故为 $2\times13\times(2+2)\times2=208$ 字节。若局部层也分配整长缓存，则为 $2\times20\times4\times2=320$ 字节。它们是给定形状与精度的条件预算，不是本章 float64 实验的测量值，也不包括权重、优化器或 attention 中间量。换精度不改变结构可达性，但会改变数值误差与实现支持条件。

</details>


沿[MiniMax‑01专题](/zh-cn/models/minimax01)看70个线性层与10个softmax层怎样组合，再用[原报告带读](/zh-cn/papers/minimax01)和[Lab136](/zh-cn/labs/lightning-state)核对状态、分块与历史回答。
