---
id: course-multi-token-prediction
title: 不只学下一个词：多 token 预测的标签与共享梯度
description: 逐格构造多个未来位置的标签，区分并列head与顺序教师输入，核对文档边界、损失分母、共享输出梯度和推理时的限制。
kind: course
part: 第九编 · 现代架构与规模规律
order: 908
prerequisites:
  - id: course-mixture-of-experts
    title: 一个token找几位专家：MoE的路由、容量与参数账
    link: ./mixture-of-experts
  - id: course-next-token-objective
    title: 下一个token到底是哪一个：输入、标签与损失掩码
    link: /zh-cn/course/05-text-language/next-token-objective
  - id: course-sequence-packing
    title: 把文档装进训练序列，边界怎样保留
    link: /zh-cn/course/08-data-pretraining/sequence-packing
  - id: course-decoder-block
    title: 把模块接起来：一个完整的微型解码器
    link: /zh-cn/course/06-transformer/decoder-block
related:
  - model-deepseek-v3
  - model-mimo-7b
  - course-checkpoints-resume
goals:
  - 逐位置列出未来偏移标签和有效目标数
  - 区分并列预测与拼入真实未来token的顺序辅助结构
  - 按明确分母合并各head与不等微批量的损失
  - 验证共享梯度累加，解释额外预测不自动等于生成加速
code: labs/49-moe-mtp/run.py
sources:
  - title: Better & Faster Large Language Models via Multi-token Prediction
    url: https://arxiv.org/abs/2404.19737v1
    version: v1；29页全文，重点第2至3页、表S5与附录L/M
  - title: Official multi-token prediction model card
    url: https://huggingface.co/facebook/multi-token-prediction
    version: 2026-09-20公开页面快照；仅README技术段与公开目录，未核gated源码
  - title: DeepSeek-V3 Technical Report
    url: https://arxiv.org/abs/2412.19437v2
    version: v2；多token预测结构与目标，复用已完成专题阅读
  - title: MiMo Technical Report
    url: https://arxiv.org/abs/2505.07608v2
    version: v2；预训练MTP及推理head扩充，复用已完成专题阅读
---

<script setup>
import FutureTokens from '../../../.vitepress/theme/components/FutureTokens.vue'
</script>

# 不只学下一个词：多 token 预测的标签与共享梯度

学习助手读到“学”，普通语言模型用当前位置的表示预测“会”。它能不能同时得到另一个要求：除了下一位，再预测隔一位出现的内容？

可以，但要先问清楚：这个额外预测看到了什么输入，猜的是哪一格，猜错以后梯度流到哪里。否则，代码很容易把真实答案提前喂进去，或者把文档之外的位置也算成目标。

这种在训练中监督多个未来位置的做法叫**多 token 预测**，英文 Multi-token Prediction，简称 MTP。本章的预测 head 指产生某一偏移预测的模块，不是 attention 里拆分 Q/K/V 的“头”。一个模型可以同时有多个 attention head 和多个预测 head，两者计数不能混用。

## 先把标签写在格子里

用一份极短的原创片段做例子：

```text
位置：    0      1    2     3
输入：   BOS     学   会    EOS
```

BOS 标记文档起点，EOS 标记文档终点。token ID 仍然只是编号。第 $t$ 个位置的普通目标是 $x_{t+1}$；如果同时预测未来三位，偏移 $r=1,2,3$ 的目标就是 $x_{t+r}$。

|当前位置|偏移1|偏移2|偏移3|
|---|---|---|---|
|0：BOS|学|会|EOS|
|1：学|会|EOS|忽略|
|2：会|EOS|忽略|忽略|
|3：EOS|忽略|忽略|忽略|

“忽略”不是一个需要模型猜中的词，而是这里没有合法训练目标。EOS 可以成为正常标签；越过 EOS 之后，并不自动接上另一份文档。

同一个 EOS 在表里出现三次，是三个不同条件下的监督：从 BOS 预测三位之后，从“学”预测两位之后，从“会”预测下一位。它们不是同一项 loss 被意外复制三次。

加入另外两份短片段后，Lab49 使用下面的固定布局：

```text
第0行：[BOS, 学, 会, EOS, BOS, 写, EOS, PAD]
文档号：[  0,  0,  0,   0,   1,  1,   1,  -1]

第1行：[BOS, 查, EOS, PAD, PAD, PAD, PAD, PAD]
文档号：[  2,  2,   2,  -1,  -1,  -1,  -1,  -1]
```

PAD 只补齐张量，文档号 -1 表示无效位置。三份文档的长度分别是 4、3、3，已经包括 BOS/EOS。偏移 $r$ 的有效目标数为各文档 $\max(\text{长度}-r,0)$ 的和，因此得到

$$
N_1=7,\qquad N_2=4,\qquad N_3=1.
$$

总共有 12 个有效“当前位置—未来偏移”配对。不能用张量外形 $2\times8\times3=48$ 当有效目标数。

下面不用模型，只用独立枚举检查标签。它先找出每份连续文档，再在文档内列目标；不使用可能绕回开头的 `roll`。

```python
tokens = [[1,3,4,2,1,5,2,0], [1,6,2,0,0,0,0,0]]
docs = [[0,0,0,0,1,1,1,-1], [2,2,2,-1,-1,-1,-1,-1]]
labels = [[[-100] * 3 for _ in row] for row in tokens]
counts = [0, 0, 0]
for b, doc_row in enumerate(docs):
    start = 0
    while start < len(doc_row):
        if doc_row[start] < 0:
            start += 1
            continue
        end = start + 1
        while end < len(doc_row) and doc_row[end] == doc_row[start]:
            end += 1
        for t in range(start, end):
            for r in range(1, 4):
                if t + r < end:
                    labels[b][t][r - 1] = tokens[b][t + r]
                    counts[r - 1] += 1
        start = end
print(counts)          # [7, 4, 1]
print(labels[0][0])    # [3, 4, 2]
print(labels[0][3])    # [-100, -100, -100]
```

最后一行对应第一份文档的 EOS，不能把后面另一份文档的 BOS 当成它的下一词。本实验还检查文档号必须连续，不能把隔开的两段重新标成同一个编号后只比较两端。

### 12 个目标里，哪一个只有一次机会？ {#one-offset-three}

先找偏移 3。三份文档中，只有长度为 4 的那份能提供目标。第 0 行位置 0 是 BOS，往后数三格到达位置 3 的 EOS。把起点右移一格，虽然张量里仍有位置 4，那已经是下一份文档的 BOS 了。

等你读到后面的两种预测结构，可以回到这里做一次检查。先只看“能不能计分”，再看给预测模块的输入是否相同。图中位置按打包后的行编号，从 0 开始。并列结构只读到当前位置，顺序结构还会按深度加入真实的后续 token。

<FutureTokens />

试试第 1 行、位置 0、偏移 3。这一行的文档只有 BOS、查、EOS。顺序结构可以把“查”和 EOS 先后送给两个辅助模块，所以能算出表示。可它要预测的那一格已是 PAD。**有表示，不一定有分数要记入损失。** 再把起点移到“查”，两个辅助输入都还够用吗？

## 并列 head 共享前缀，不共享未来答案

2024 年的《Better & Faster Large Language Models via Multi-token Prediction》采用一种直接结构：共享的因果 Transformer 主干，即 trunk，上面接多个并列的 Transformer 层作为预测 head。默认各 head 共用输出投影矩阵。[原文第2页](https://arxiv.org/pdf/2404.19737v1#page=2)

用 $K=3$ 表示预测偏移个数，结构为

$$
\begin{aligned}
H&=\operatorname{Trunk}(X),\\
Z^{(r)}&=\operatorname{Head}_r(H),\\
\ell^{(r)}&=Z^{(r)}W_U,\qquad r=1,2,3.
\end{aligned}
$$

其中 $H,Z^{(r)}$ 都是 `[B,T,d]`，共享的 $W_U$ 为 `[d,V]`，$V$ 是词表大小。每个 head 的 logits 是 `[B,T,V]`，三个合起来可记为 `[B,T,K,V]`。

**并列不表示三个 head 的所有参数都独立。** 它们有各自的 Transformer 层，却共享主干和 $W_U$。默认结构也不能无条件推广到论文的每一项实验：字节级模型另用了复制输出矩阵的变体。

还有一种不同的共享方式叫输入输出绑权：令输出投影等于输入 embedding 的转置。它与“多个 head 共用输出矩阵”不是同一句话。Lab49 的各 head 共用 $W_U$，但输入 embedding 和 $W_U$ 是两份独立参数。

在位置 $t$，所有并列 head 都只能读取原始前缀 $x_{\le t}$。第二个 head 猜 $x_{t+2}$，并没有先得到真实的 $x_{t+1}$。整段训练张量虽然存着未来内容，主干和每个 head 的 attention 都必须保持因果；如果用的是文档打包，还要遵守文档隔离。

只在最后的 loss 里忽略未来标签，不能阻止中间 attention 偷看未来。前者规定哪些回答计分，后者规定模型能看什么，是两层不同约束。

## 哪一项 loss 除以哪个数

对偏移 $r$，用 $M_{b,t,r}$ 表示有效目标：合法时为 1，否则为 0。令

$$
\begin{aligned}
S_r&=\sum_{b,t}M_{b,t,r}
\operatorname{CE}(\ell^{(r)}_{b,t},x_{b,t+r}),\\
N_r&=\sum_{b,t}M_{b,t,r}.
\end{aligned}
$$

CE 是交叉熵：先对 logits 做 softmax，再取目标类别概率的负对数。实际程序使用稳定的 `cross_entropy`，不需要自己先算 softmax 再取 log。

$S_r$ 是总和，$S_r/N_r$ 才是这一偏移的有效位置均值。因为 $N_1,N_2,N_3$ 不一样，“把所有 head 的 loss 加起来”还没有完整说明训练目标。

Lab49 明确采用

$$
\begin{gathered}
L=\frac{S_1}{N_1}
+\frac{\lambda}{2}
\left(\frac{S_2}{N_2}+\frac{S_3}{N_3}\right),\\
\lambda=0.2.
\end{gathered}
$$

第一项是普通下一 token 目标；后两项平均后乘辅助权重。这里辅助 head 数 $D=2$，所以除以 2。某个辅助偏移完全没有标签时，该项取零，仍保持固定的 $D=2$；不偷偷改为“除以当前活跃 head 数”。如果连主目标都没有，程序明确报错，不计算 $0/0$。

这是一项**教学实验的明确选择**。2024 论文印出的目标是对位置和偏移求和，没有在可核材料中给出完整 padding、跨文档与训练 reduction 实现；DeepSeek-V3 印出的 MTP 目标又有其固定 $T$ 分母。不能把本例的有效目标平均改写成“所有官方实现都这样算”。

本例每一项主目标的系数是 $1/7$，偏移 2 的每项是 $.1/4=.025$，偏移 3 的唯一一项是 $.1$。同一位置的 logits 梯度为

$$
\frac{\partial L}{\partial\ell_j}
=w_r\big(p_j-\mathbf1[j=y]\big),
$$

$w_r$ 就是对应偏移的单项目标系数，$y$ 是标签；被忽略位置的整行 logits 梯度应为零。Lab49 直接按这个公式核对所有位置。

为了看清分母差别，假设三个偏移的 CE 均值分别是 1、2、5。此处是假设值，不是实验输出。我们的目标是 $1+.1\times2+.1\times5=1.7$，所有有效配对的平均则是

$$
\frac{7\times1+4\times2+1\times5}{12}
=\frac53.
$$

两者甚至给各项不同权重，不只是把整个目标统一乘一个常数。

## 分成两次反传，分母仍属于完整批次

第一行有 `[5,3,1]` 个目标，第二行有 `[2,1,0]` 个。若一次处理不了两行，可以分成两个微批量，但每个偏移仍按完整批次的 `[7,4,1]` 来缩放自己的 loss sum。

例如第一行贡献

$$
\frac{S_{1,\text{行0}}}{7}
+.025S_{2,\text{行0}}
+.1S_{3,\text{行0}},
$$

第二行使用相同系数，第三项的 sum 为 0。两次梯度相加，才能恢复完整目标的梯度。

如果先对每一行各自求均值，再平均两行的 loss，两个主目标数不同，远期 head 的存在情况也不同，目标已经变了。

Lab49 在两种结构上都检查了这种区别。按完整偏移分母累加时，全参数梯度与大 batch 的最大差异小于 $3\times10^{-17}$；错误地平均局部均值时，最大差异分别约为 0.055919 和 0.059379。这是同一固定例子的实际计算，说明分母会改变梯度与参数更新，不能推广成任意任务的误差大小。

### 从两行小计复原一次损失 {#restore-offset-loss}

下面用 Lab49 并列结构的实际输出。先对每一行的每种偏移分别把交叉熵相加，保留六位小数。

| 行 | 偏移 1 总和 | 偏移 2 总和 | 偏移 3 总和 |
| --- | ---: | ---: | ---: |
| 0 | 10.293845 | 6.248850 | 2.052536 |
| 1 | 4.281144 | 2.096126 | 0 |

把这张表代入程序。这里给每行的是完整批次的分母，最后只相加。

```python
rows = [(10.293845, 6.248850, 2.052536),
        (4.281144, 2.096126, 0.0)]
contributions = [a / 7 + 0.1 * b / 4 + 0.1 * c for a, b, c in rows]
print([round(x, 6) for x in contributions])
print(round(sum(contributions), 6))
```

两行贡献约为 1.832024 和 0.663995，合起来是 2.496019。第二行没有偏移 3 的目标，对应总和本来就为零。若把第 0 行那唯一一项的贡献也除以两行，就会无故丢掉一半。

## 多个 head 怎样共同训练一个主干

记主干参数为 $\theta$。多个 head 共用 $H(\theta)$，链式法则给出

$$
\frac{\partial L}{\partial\theta}
=\sum_r
\frac{\partial L_r}{\partial H}
\frac{\partial H}{\partial\theta}.
$$

共享输出矩阵也收到多个贡献：

$$
\frac{\partial L}{\partial W_U}
=\sum_r\frac{\partial L_r}{\partial W_U}.
$$

最直观的程序一次建立所有 head 的计算图，把 loss 加起来后反传。这样同时保留很多 logits。论文还提出一种顺序：

1. 只做一次主干前向，保留它的图与输出 $H$。
2. 建一个与 $H$ 数值相同、但断开上游图的可求导叶子 $D$。
3. 逐个计算 head 的 loss 并反传，累积 $D$ 的梯度，以及各 head 和共享 $W_U$ 的梯度。
4. 全部 head 结束后，把累积的 $D.grad$ 一次传给原 $H$，让主干反传。

关键不是“调用了 detach 就省内存”，而是切断的位置最后有一座正确的梯度桥。如果只 detach 却不做第 4 步，主干就收不到这些目标的梯度。

下面暂用两个线性 head，只检查这条梯度桥。它不是论文完整 Transformer head 的实现；Lab49 才把两条路径接到完整小型因果块上。

```python
import torch
import torch.nn.functional as F

torch.set_num_threads(1)
g = torch.Generator().manual_seed(4901)
dtype = torch.float64
x = torch.tensor([[1., 2.], [-1., .5]], dtype=dtype)
shapes = {"trunk": (2, 3), "head0": (3, 3),
          "head1": (3, 3), "output": (3, 4)}
initial = {k: .1 * torch.randn(s, generator=g, dtype=dtype)
           for k, s in shapes.items()}
targets = [torch.tensor([1, 2]), torch.tensor([2, 3])]
weights = [1., .2]

def calculate(serial):
    p = {k: v.clone().requires_grad_() for k, v in initial.items()}
    h = x @ p["trunk"]
    boundary = h.detach().requires_grad_() if serial else h
    losses = []
    for k in range(2):
        logits = boundary @ p[f"head{k}"] @ p["output"]
        loss = weights[k] * F.cross_entropy(logits, targets[k])
        if serial:
            loss.backward()  # output.grad也要保留，不能在两次之间清空
        else:
            losses.append(loss)
    if serial:
        h.backward(boundary.grad)
    else:
        sum(losses).backward()
    return {k: v.grad for k, v in p.items()}

one_graph = calculate(False)
one_head_at_a_time = calculate(True)
print(all(torch.allclose(one_graph[k], one_head_at_a_time[k],
                         atol=1e-12, rtol=0) for k in one_graph))
```

输出为 `True`。中途不能更新参数，也不能把共享输出矩阵的梯度清掉。如果加入 dropout，还必须让两条对照使用相同随机样本；否则差异可能来自随机前向。本例不使用随机层。

Lab49 的并列模型包含 544 个参数。完整小因果块的顺序反传与一次总反传最大梯度差异小于 $3\times10^{-17}$，共享输出矩阵也核对相符。故意在每个 head 前清空输出矩阵的梯度，会得到约 0.098913 的最大差异。

这里没有输入输出绑权。若把输入 embedding 和输出矩阵绑成同一参数，还要保留该参数在两条位置上的全部贡献，不能不检查就把最小程序当通用训练器。

## 顺序拼入真实 token，是另一种结构

DeepSeek-V3 的辅助深度不像上面的并列 head。用 $h_t^{(0)}$ 表示基础模型当前位置的隐藏向量，第 $k$ 个辅助深度先构造

$$
\begin{aligned}
c_t^{(k)}={}&\operatorname{concat}\big(
\operatorname{RMSNorm}(h_t^{(k-1)}),\\
&\qquad\operatorname{RMSNorm}(E(x_{t+k}))\big),\\
a_t^{(k)}={}&c_t^{(k)}W_k,\\
h^{(k)}={}&\operatorname{Block}_k(a^{(k)}).
\end{aligned}
$$

$E$ 是共享输入 embedding 表。两份宽度为 $d$ 的向量拼成 $2d$，所以这里按行向量约定 $W_k$ 为 `[2d,d]`；之后的块重新输出 `[B,T,d]`。第 $k$ 深度预测的是 $x_{t+k+1}$。

因此：

- 主目标：已有 $h_t^{(0)}$，预测 $x_{t+1}$。
- 深度 1：加入真实 $E(x_{t+1})$，预测 $x_{t+2}$。
- 深度 2：沿用上一深度的表示，再加入真实 $E(x_{t+2})$，预测 $x_{t+3}$。

这是一种**教师输入**：训练语料中的真实 token 已知，可以用作辅助模块输入。并列 MTP 的第二个 head 不能照抄这一步，否则它看到的信息和原设计就不同了。

归一化不能随便挪到拼接外面。分别计算两个 $d$ 维向量的均方，再拼接，与把整个 $2d$ 向量统一归一化通常不等价。Lab49 保留了两份独立、非单位初始化的可学习 gain，并核对它们的梯度。

### 输入有效，不一定还有目标

对长度为 4 的 `[BOS,学,会,EOS]`，深度 1 的教师输入需要 $x_{t+1}$，因此 $t=0,1,2$ 都还能构造隐藏向量；但其目标是 $x_{t+2}$，只有 $t=0,1$ 能计分。

|位置范围|主表示|深度1表示|深度2表示|
|---|---|---|---|
|能构造输入的位置|0、1、2、3|0、1、2|0、1|
|有合法目标的位置|0、1、2|0、1|0|

实际打包时，每个深度的 query 和 key 都要使用自己的有效范围，不能把无效的偏移输入当真实键参加 attention。对于有效 query，仍只读取同文档内不晚于自己的 anchor；第 $k$ 深度最终最多依赖原始位置 $t+k$，不能再多偷看一位。

全部遮住的一行 softmax 可能产生 NaN。程序对无效 query 提供一个只看自身的有限占位行，然后把它的输出归零，并确保有效 query 永远不读取这些占位。它不是偷偷把 PAD 当真实内容，而是让没有监督的占位运算保持数值有定义。

Lab49 将打包运行与每份文档单独运行对照，输出和全部参数梯度一致。同时对每一个输出词表通道求输入导数：并列结构不得依赖 $t$ 之后，顺序深度 $k$ 不得依赖 $t+k$ 之后，跨文档导数也必须为零。两种结构共检查了 45,312 个被禁止的导数项，实际最大绝对值为 0。

这些导数对逐位置的连续 embedding 输入求导。若直接对词表参数求导，同一个 token 在两个文档里共用参数，不能把这种参数共享误判为跨文档读取。

MiMo 后来扩充辅助 head 的方式还要看它自己的连接关系：多个 head 基于同一基础表示并列计算，不应仅因同叫 MTP 就画成上述递归链。[MiMo 专题](/zh-cn/models/mimo-7b)中保留了训练阶段与实现边界。

### 只改“会”的输入，哪一组分数会动？ {#perturb-teacher-input}

回到[第一行的标签格子](#one-offset-three)，选位置 0 的 BOS。它的三个目标依次为“学”“会”和 EOS。为了分辨哪些信息真的进了预测模块，可以把一个位置的输入向量改动一点点，再看 BOS 处三个预测模块的输出。

这里直接取 Lab49 的固定模型，给指定位置的输入向量第一个通道加 0.25。每次从原输入开始，标签、词表参数和文档编号不动。只比较 BOS 处每个偏移的 8 个词表分数，取变化绝对值的最大值。下表列出顺序结构的结果。

| 改动第 0 行的哪一格 | 猜“学” | 猜“会” | 猜 EOS |
| --- | ---: | ---: | ---: |
| 位置 1，“学” | 0 | 0.076966 | 0.027518 |
| 位置 2，“会” | 0 | 0 | 0.145946 |
| 位置 3，EOS | 0 | 0 | 0 |
| 位置 4，下一篇的 BOS | 0 | 0 | 0 |

第二行最关键。猜“会”时还看不到“会”；到了猜 EOS 时，真实的“会”已经作为第二次教师输入出现。对于并列结构，四次改动对应的十二个数都是零。它的三个模块在位置 0 都只读到 BOS。这是一次固定输入的对照，更完整的依赖检查还要逐位置、逐通道求导。

## 训练里知道未来，生成时仍然不知道

MTP 增加的是训练监督，不让模型在真实生成时提前拿到答案。最简单的生成仍只用下一 token 的 head，一步写一个 token，再把已生成内容加入前缀。

即使多个并列 head 一次各给出一个最大概率 token，拼起来也不一定等于正常的逐步 greedy 结果。看一个完全人工给定的二步联合分布：

|两步内容|概率|
|---|---|
|AA|0.21|
|AB|0.39|
|BA|0.39|
|BB|0.01|

第一位为 A 的概率是 0.6，第二位的边缘概率也偏 A，独立选择得到 AA。正常逐步 greedy 先选 A，再看“A 后面”的条件概率：

$$
P(B\mid A)=\frac{0.39}{0.6}=0.65,
$$

于是得到 AB。多个边缘预测可以用来提草稿，但直接输出草稿会改变原本的自回归行为。要保持指定生成行为，还需要验证候选、处理分歧和正确维护缓存；随机采样还另有分布条件。这里不把这些步骤省略成“多几个 head，所以必快几倍”。

论文报告的约 3 倍 code greedy 加速有明确模型、训练量、前缀/生成长度、batch 和单 head 基线条件。它不是 Lab49 的 CPU 测量，也不是任意模型的保证。

## 额外目标可能有用，也可能没有

2024 论文中较大的代码模型得到一些收益，小模型、部分自然语言选择题和后加 MTP 的继续训练也出现负结果。它的等参数对照通常会增加预测 head 层，同时从 trunk 删掉对应层数；不能写成在完整原模型上免费加层。

存储多个 logits 的代价也要按形状看。Lab49 的 `[2,8,3,8]` logits 有 384 个 float64 元素，占 3072 字节；一次只保留一个 head 的 logits 为 1024 字节。这只算这一类张量，没算主干激活、head 内部 attention、权重、梯度、优化器或临时缓冲。

论文借顺序反传减少这部分同时存活的张量，并不能据此宣布总训练时间为零开销。[原文表 S5](https://arxiv.org/pdf/2404.19737v1#page=15)把同规模单头训练时间记成 1。3B 的双头一栏为 1.02，0.3B 的四头一栏为 1.22，分别多用 2% 和 22% 的训练时间。作者讨论了分头反传时通信与计算的重叠机会减少。质量收益、局部存储量和真实运行时间是不同证据。

论文还用选择点计数、熵与交叉熵恒等式解释可能的作用。这些推导有具体分布与结构条件；两个独立 head 的边缘概率不能自动拼成与另一个自回归模型一致的联合分布。它们可以帮助提出假设，不能单凭公式就证明模型学会了规划。

## 复查本章的实际计算

解压[第九编 CPU 实验包](/labs/architecture-experiments/architecture-experiments.zip)，在包含 `labs` 的目录运行。

```bash
python -X utf8 labs/49-moe-mtp/check_examples.py
python -X utf8 labs/49-moe-mtp/run.py
python -X utf8 labs/49-moe-mtp/verify_saved.py
```

正式固定输入下，并列结构的各偏移 loss sum 约为 `[14.574989,8.344976,2.052536]`，教学目标约为 2.496019。顺序结构的对应 sum 约为 `[14.701898,8.192396,2.088480]`，目标约为 2.513929。

这两个随机初始化的小网络既没有相同结构，也没有接受训练，这些数不用于排名。它们用来核对目标、分母、标签和反传。标准库独立程序按文档逐步算 attention，并对并列结构 544 个、顺序结构 504 个参数坐标逐一做中心差分；最大梯度差小于 $4.7\times10^{-11}$。

如果遇到错误，先逐格打印目标表：`t+r` 有没有写成 `t+r-1`；最后一格有没有绕回开头；EOS 后是否意外接了新文档；loss 的 mask 是否也被误用成所有层通用的 attention mask。然后再看共享参数是否中途清零、微批量分母是否仍是完整目标的分母。只有这些检查清楚，训练 loss 的变化才有可解释的含义。

[Hy3专题](/zh-cn/models/hunyuan-hy3)区分单层辅助预测与多个推测步；[Lab148](/zh-cn/labs/rule-drafts#model-contract)给出完整小模型、消费位置与共享梯度检查。

## 练习

### 1. 共有多少个未来目标

三份文档长度为 4、3、3，均含 BOS/EOS。预测未来三位，按文档隔离。计算各偏移目标数，并解释为什么不是 $10\times3$。

<details>
<summary>查看解答</summary>

偏移 1 为 $3+2+2=7$；偏移 2 为 $2+1+1=4$；偏移 3 为 $1+0+0=1$，共 12。每份文档靠后的若干位置没有足够远的合法目标。EOS 可以被预测，但不能越过它去预测下一份文档的 BOS；也不能把 padding 当答案。

</details>

### 2. 三种均值是否相同

三个偏移的有效 CE 均值为 1、2、5，目标数为 7、4、1。计算本章 $\lambda=.2$ 的目标、所有有效配对平均，以及三个 head 均值的简单平均。

<details>
<summary>查看解答</summary>

本章目标为 $1+.1\times2+.1\times5=1.7$；配对平均为 $(7+8+5)/12=5/3$；head 均值的简单平均为 $(1+2+5)/3=8/3$。

三种定义给偏移和单项目标不同权重。报告 loss 时必须说明是哪一种，否则数值大小和梯度尺度都无法比较。

</details>

### 3. 两个微批量怎样缩放

第一行目标数 `[5,3,1]`，第二行 `[2,1,0]`。在本章目标下，每一行的三个 loss sum 应乘什么系数？

<details>
<summary>查看解答</summary>

两行都使用完整目标的系数 `[1/7,.025,.1]`，先缩放各自的 sum 再反传。第二行第三项的 sum 为零，不需要计算局部 $0/0$。

若先按各行自己的 5/2、3/1 等分母求均值，再把两行平均，主目标和辅助目标的单项权重都会变。它不能恢复这里的一次大 batch 更新。

</details>

### 4. 两种第二辅助模块看见什么

比较并列结构预测偏移 3 的 head，与顺序结构深度 2。两者在 anchor $t$ 的目标是什么？允许依赖的真实 token 最远到哪一位？

<details>
<summary>查看解答</summary>

目标都是 $x_{t+3}$。并列结构只看到同一个前缀 $x_{\le t}$，不能额外读取 $x_{t+1},x_{t+2}$。顺序结构深度 1 已接入真实 $x_{t+1}$ 的 embedding，深度 2 再接入真实 $x_{t+2}$，因此允许依赖到 $t+2$，仍不能读取目标 $x_{t+3}$。

“目标位置相同”不意味着条件信息相同。训练中使用教师输入的辅助模块不能原样假定推理时未来输入已知。

</details>

### 5. 怎样检查共享梯度没丢

逐个 head 反传时，把共享输出矩阵的 `.grad` 清零会怎样？把 $\lambda$ 设为 0，又应得到什么对照结果？

<details>
<summary>查看解答</summary>

中途清零会丢掉更早 head 对共享输出矩阵的贡献，最后只留下之后累计的部分。正确做法是在完整这一次更新开始前清零，然后跨 head 累加；主干边界叶子的梯度也要累计，最后传回原主干图。

$\lambda=0$ 时，各自结构的主干、输入 embedding、主预测路径和共享输出梯度应与“只计算该结构主目标”相同；辅助模块梯度为零或未使用。不能跨两个不同架构要求它们的主目标梯度也相同。

</details>

### 6. 为什么两个 A 不等于正确 greedy 草稿

二步联合分布为 `AA=.21,AB=.39,BA=.39,BB=.01`。分别按两个边缘 argmax 与逐步 greedy 生成，结果是什么？这说明了哪一步不能省？

<details>
<summary>查看解答</summary>

两步各自的 A 边缘概率都是 .6，所以独立组合是 AA。逐步 greedy 先选 A，再在这个前缀下比较条件概率：B 为 $.39/.6=.65$，A 为 $.21/.6=.35$，所以结果 AB。

独立未来预测可以提供草稿，但不能省掉基于真实候选前缀的验证就声称保持原生成行为。此表是人工反例，不是论文模型的实际输出，也没有给出任何运行加速倍数。

</details>
