---
id: course-next-token-objective
title: 下一个 token 到底是哪一个：输入、标签与损失掩码
description: 从逐位置预测表构造语言模型训练数据，推导有效token平均交叉熵，区分padding、因果可见性和跨文档损失边界。
kind: course
part: 第五编 · 文字与语言建模
order: 504
prerequisites:
  - id: course-token-embeddings
    title: 从 token 编号到向量：Embedding 是怎样查表和学习的
    link: ./embedding
related:
  - course-loss-input-contracts
  - course-data-splits-generalization
goals:
  - 给每个输入位置列出它允许看到的前缀与正确目标
  - 构造错开一位的输入标签，保留EOS并处理空文档
  - 从条件概率乘积推导平均交叉熵和有效token分母
  - 区分损失mask、因果mask、文档隔离与输入padding
  - 用小计算检查被忽略位置的梯度和一次真实参数更新
sources:
  - title: Python 内置函数 zip
    url: https://docs.python.org/3.13/library/functions.html#zip
    version: Python 3.13，按较短序列终止和 strict 参数
  - title: Datawhale 消融作业的因果窗口数据集
    url: https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment1-basics/Assignment1_Ablations/SiLU_train.py
    version: 固定提交 3afe8d3，CausalMemmapDataset 及默认 context_length
  - title: PyTorch CrossEntropyLoss
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.CrossEntropyLoss.html
    version: PyTorch 2.8，类别索引、ignore_index、reduction与shape
  - title: PyTorch Embedding
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.Embedding.html
    version: PyTorch 2.8，padding_idx路径边界
  - title: Using the Output Embedding to Improve Language Models
    url: https://aclanthology.org/E17-2025/
    version: EACL2017，§3中的条件概率、logits与负对数似然
---

<script setup>
import ShiftedBlocksLab from '../../../.vitepress/theme/components/ShiftedBlocksLab.vue'
</script>

# 下一个 token 到底是哪一个：输入、标签与损失掩码

学习助手看到 `AI A`，分词器给出 `[258,65]`：258对应带末尾空格的 `AI `，65对应 `A`。如果要训练“根据前面的内容预测后面的内容”，第一个位置该猜什么，最后一个位置又该猜什么？

这不是训练循环里的小细节。输入和标签错开两个位置、漏掉结束符，或者把两份无关文档硬接成一个预测任务，都可能让损失正常下降，却学了另一件事。

本章先把每一对输入和目标列出来，再计算损失。所有数值仍来自原创小文本和小张量；没有下载模型权重。

## 从一条文档列出三次预测

沿用上一章扩展后的编号：BOS260表示开始，EOS256表示结束，PAD259用来补齐张量。

将文档包装为：

```text
完整序列： [BOS, 258, 65, EOS]
编号：     [260, 258, 65, 256]
```

其中BOS是 **beginning of sequence，序列起始符**。它为第一个文本token提供明确的起始条件；并不是从原文中识别出来的字符。

对这条序列，训练任务是：

| 位置 $t$ | 当前位置输入 | 允许使用的前缀 | 目标 |
|---|---|---|---|
| 0 | BOS | BOS | 258 |
| 1 | 258 | BOS、258 | 65 |
| 2 | 65 | BOS、258、65 | EOS |

输入数组是 `[260,258,65]`，标签是 `[258,65,256]`。最后的EOS要被预测，但这里不再给EOS安排一个“预测下一条文档开头”的任务。

```python
import torch

sequence = torch.tensor([260,258,65,256], dtype=torch.long)
inputs = sequence[:-1]
targets = sequence[1:]
print("输入：", inputs.tolist())
print("目标：", targets.tolist())
for t in range(len(inputs)):
    print("前缀：", inputs[:t+1].tolist(), "目标：", targets[t].item())
```

有人会把操作简称“右移输入”或“移动标签”，但最可靠的检查是：**logits的第$t$个位置，必须对应原序列的第$t+1$个token。** 看切片和这张对照表，不要只记移动方向的口号。

本章的 `CrossEntropyLoss` 不会替你移动标签。某些更高层模型接口会在内部错位；使用时必须查清合同，否则外面移一次、里面再移一次，就会跳过一个目标。

如果不加BOS而直接用 `[258,65,EOS]` 构造错位数组，那么能训练258→65和65→EOS，却没有训练第一个258的概率。它不一定是程序错误，但目标已不同。本实验采用BOS，使首token也被纳入。

### 少写一个结束标记，为什么程序还能跑？ {#last-target}

先把张量换回普通列表。读到最后一个正文编号 65 时，我们希望模型学会接下来可以结束。下面哪一行打印的配对没有给它这次机会？

~~~python
sequence = [260, 258, 65, 256]
inputs = sequence[:-1]
targets = sequence[1:]
short_targets = sequence[1:-1]

print(list(zip(inputs, targets)))
print(list(zip(inputs, short_targets)))
~~~

`sequence[1:]` 从下标 1 读到最后，包含 256。`sequence[1:-1]` 把最后一个位置当作停止处，停在它之前。第一行末尾有 `(65, 256)`，第二行只剩前两对。`zip` 默认在较短的一边用完时就停止，所以连左边多出的 65 也看不到了。

在 Python 3.10 或更新版本中，可以让 `zip` 检查两边是否同时用完。把这一行加在上面代码的末尾。

~~~python
print(list(zip(inputs, short_targets, strict=True)))
~~~

这里预期看到 `ValueError`。外层的 `list` 会尝试取完所有配对，这才让长度差暴露出来。

<details class="check-question">
<summary>把两边都截短到两项，严格检查就够了吗？</summary>

用 `list(zip(inputs[:2], short_targets, strict=True))` 试试。长度相同，程序能顺利走完，结束标记依旧没被预测。在本节这个**单篇、未补齐**的例子里，还应核对共有 `len(sequence) - 1` 对，第一个输入是 BOS，最后一个目标是 EOS，再逐项核对位置。只有 BOS 和 EOS 的空文档也应当留下一对。

</details>

## 为什么一个长序列可以变成许多分类题

令$s_0=\mathrm{BOS}$，$s_1,\ldots,s_n$是正文token，$s_{n+1}=\mathrm{EOS}$。使用**自回归（autoregressive）**方式，就是按顺序建模每个下一个token的条件概率：

$$
\begin{aligned}
&P(s_1,\ldots,s_{n+1}\mid s_0)\\
&\quad=\prod_{t=0}^{n}
P(s_{t+1}\mid s_0,\ldots,s_t).
\end{aligned}
$$

这来自条件概率的链式分解，不是说相邻token互相独立。完整模型可以利用整个允许的前缀；只看最后一个token，是稍后小实验额外施加的能力限制。

取负的自然对数，连乘变成相加：

$$
\begin{aligned}
&-\log P(\text{正文与EOS}\mid\mathrm{BOS})\\
&\quad=-\sum_{t=0}^{n}\log p_{t,s_{t+1}}.
\end{aligned}
$$

其中$p_{t,k}$表示位置$t$给候选编号$k$分配的概率。每个位置的标签只有一个正确编号，因此这一项就是已经学过的多分类交叉熵。

假设三次预测分别给正确目标0.5、0.25、0.5的概率，整条序列的条件概率是$1/16$；总负对数似然是$4\log2$，平均每目标损失是$\frac43\log2$。总和与平均都可以定义，但它们的梯度尺度不同，必须在数据批次和优化设置中保持一致。

训练时，位置1的输入来自真实文本258，而不是模型上一步猜出的编号。这种使用真实历史的方式称为**教师强制（teacher forcing）**。它让我们可以一次提供所有输入位置，但仍必须限制位置$t$看不到自己的目标$s_{t+1}$。

生成时真实未来还没有给出，模型需要把自己选出的token接回前缀。因此，训练时能够算出许多位置的损失，不代表生成时能直接偷看整段正确答案。

## 从 $(B,T,C)$ 到 $(B,T,V)$

一个位置的向量经过输出头后，得到词表中$V$个候选的logits。整批张量的轴为：

```text
input_ids       (B,T)       整数编号
embedding       (B,T,C)     每个位置的输入向量
logits          (B,T,V)     每个位置对所有候选的分数
labels          (B,T)       每个位置一个目标编号
```

为了用PyTorch交叉熵，可以把前两个轴展平为$BT$，把类别轴$V$留在最后：

```text
logits.reshape(B*T, V)
labels.reshape(B*T)
```

先确认[类别轴和位置轴](../04-neural-networks/loss-input-contracts#equal-axes)。当位置数和候选数相等时，即使沿错了轴，损失也可能是个有限的数。如果选择另一种写法，也可以显式将logits转为$(B,V,T)$并配上$(B,T)$标签；两种布局应计算相同的量。

softmax只是把一个位置的候选分数归一化：

$$
p_{b,t,k}
=\frac{\exp z_{b,t,k}}
{\sum_j\exp z_{b,t,j}}.
$$

计算损失时使用稳定的log-softmax或交叉熵实现，不先把巨大指数算出来。本章实验全部使用float64 CPU便于核对；这不是大规模训练必须采用的精度。

## 短文档补齐之后，哪些位置计分

把两条文档 `AI` 与 `AI A` 放进同一个batch。第一条包装后只有三个token，第二条有四个；错位后分别有两次与三次预测：

```text
输入：
[[260,257,259],
 [260,258, 65]]

标签：
[[257,256,-100],
 [258, 65, 256]]
```

259是真正的输入PAD编号，有对应嵌入表行。-100不是输入token，而是损失函数接受的**忽略标签**。把-100拿去查Embedding会越界。

本例有六个矩形位置，只有五个有效目标。设$m_{b,t}$在有效位置为1，否则为0：

$$
N=\sum_{b,t}m_{b,t},
\qquad
L=\frac1N\sum_{b,t}m_{b,t}\ell_{b,t}.
$$

这里没有类别加权和label smoothing；$\ell_{b,t}$是相应目标的交叉熵。若改变这些设置，不能直接沿用所有分母结论。[PyTorch类别索引与ignore_index合同](https://docs.pytorch.org/docs/2.8/generated/torch.nn.CrossEntropyLoss.html)

用一个只有三个候选、三个位置的小矩阵核算：

```python
import torch
from torch.nn import functional as F

logits = torch.log(torch.tensor(
    [[[2.,1.,1.], [1.,2.,1.], [1.,1.,2.]]], dtype=torch.float64))
logits.requires_grad_()
labels = torch.tensor([[0,1,-100]], dtype=torch.long)
valid = labels != -100
count = int(valid.sum())
if count == 0:
    raise ValueError("没有有效目标，不能做平均")

each = F.cross_entropy(logits.reshape(-1,3), labels.reshape(-1),
                       ignore_index=-100, reduction="none").reshape_as(labels)
loss = each.sum() / count
loss.backward()
print("每位置损失：", each.tolist())
print("有效目标数 / 平均：", count, loss.item())
print("logits梯度：", logits.grad.tolist())
```

前三行候选概率分别是$(1/2,1/4,1/4)$、$(1/4,1/2,1/4)$和$(1/4,1/4,1/2)$。最后位置被忽略；两个有效目标概率都是$1/2$，平均损失为$\log2\approx0.693147$。

如果直接对 `each` 调用 `mean()`，会把忽略后填零的位置也算进分母，得到$\frac23\log2$。这通常不是想要的有效token平均。

对于有效位置（$m_{b,t}=1$），梯度为：

$$
\frac{\partial L}{\partial z_{b,t,k}}
=
\dfrac{p_{b,t,k}-\mathbf1[k=y_{b,t}]}{N},
$$

被忽略位置（$m_{b,t}=0$）的logits梯度为0。因此两行有效位置的梯度分别为$[-1/4,1/8,1/8]$与$[1/8,-1/4,1/8]$，最后一行全零。分母是2；不能在反传时忘掉平均，只使用$p-\mathrm{onehot}$。

如果所有位置都被忽略，$N=0$。Lab21会直接报错，让调用者选择跳过这批数据并检查来源。不能一边将分母强行改成1，一边把“没有监督信号”记录成一次成功训练。

## 忽略位置不等于删除一个类别

上面的最后位置不计损失，但前三个候选仍然构成前两个位置的softmax分母。`ignore_index` 忽略的是**目标位置**，不是把某个候选列从所有softmax中删掉。

Lab21的输出头有261列，包含PAD和BOS候选，即使这两类从不作为有效目标，它们仍参加有效位置的归一化。如果另外要禁止某些输出类别，应有明确的候选约束与实现；不能只设置输入padding_idx或忽略标签后就假设已经做完。

类似地，把一个位置的损失忽略，不代表该输入对别处的预测没有影响。比如位置0不计分，但位置1的表示用了位置0的向量，位置1的损失仍能沿这条路径向它传梯度。

这一点可以独立验证：

```python
import torch
from torch.nn import functional as F

e = torch.tensor([[1.],[2.]], dtype=torch.float64, requires_grad=True)
h = torch.stack([e[0], e[0] + e[1]])
logits = torch.cat([h, -h], dim=-1)
logits.retain_grad()
loss = F.cross_entropy(logits, torch.tensor([-100,0]), ignore_index=-100)
loss.backward()
print("被忽略位置的logits梯度：", logits.grad[0].tolist())
print("该位置输入向量的梯度：", e.grad[0].tolist())
```

第一行梯度为零，第二行却不为零。这里的求和是手工构造的上下文依赖示例，不是Attention实现。它只说明：输出位置不计分和输入位置不被使用，是两件事。

## 因果可见性与损失mask各负责什么

**mask，掩码**就是用来指明保留/排除位置的规则。名字相近，职责可以不同。

- **损失mask**：哪些目标计分，影响损失求和与分母。
- **因果可见性**：位置$t$只能使用允许的历史位置，不能看未来答案。
- **文档隔离**：独立文档打包在一起时，是否允许后一份文档使用前一份内容。
- **输入padding处理**：哪些位置只是补齐，不能冒充真实上下文。

一个位置即使有正确的下一token标签，只要它的隐藏表示提前使用了未来token，仍然存在泄漏。反过来，用了因果限制，也不会自动取消文档间并不想训练的标签。

为了看清可见性，先不实现Attention。若我们定义 `allowed[i,j]` 为“位置i能否使用位置j”，一条普通独立序列的因果规则是$j\le i$；若还要隔离打包文档，再要求两者属于同一文档。**这里True表示允许**，不是所有框架API里的布尔mask都采用同一约定，接具体接口时要核对。

## 文档拼接后多出来的一道假题

将前面两份独立文档分别包装后再拼起来：

```text
[BOS,257,EOS, BOS,258,65,EOS]
```

直接将整串错开一位，会多出一道 `EOS→下一份文档的BOS`。如果任务是把各文档独立建模，这个跨文档目标不应计分：

```text
输入： [260,257,256,260,258, 65]
标签： [257,256,-100,258, 65,256]
文档： [  0,  0,  0,  1,  1,  1]
```

同时，第二份文档的BOS所在位置只能使用本份文档允许的前缀，不能因为前文排列在同一行，就利用第一份文档。损失忽略和可见性隔离需要分别做。

有些训练方案故意把文档接成连续流，这是另一种明示的数据建模选择，不应一律叫作bug。但如果声称“每份文档独立”，就要同时检查这两条条件。

在[第五编实验包](/labs/text-language/text-language.zip)解压后能看到 `labs` 的目录运行下面的代码。保留 Lab20 和 Lab21 两个文件夹，后者会从前者导入字节分词器。使用[第四编建好的 PyTorch 环境](../04-neural-networks/torch-tensors)，可以打印这两份文档的标签和可见性矩阵。

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path("labs/21-language-objectives").resolve()))
from language_objectives import padded_batch, packed_batch

records = [{"id":"a","text":"AI"}, {"id":"b","text":"AI A"}]
padded = padded_batch(records)
packed = packed_batch(records)
print("补齐输入：", padded["x"].tolist())
print("补齐标签：", padded["y"].tolist())
print("打包标签：", packed["y"].tolist())
print("允许使用的位置：")
print(packed["allowed_context"].int())
```

Lab21仅构造并检查这张矩阵，没有把它传入尚未实现的Attention层。现在先明确规则，后续更复杂的上下文网络才能遵守同一数据合同。

## 空文档、截断与最后一个位置

空字符串编码后没有正文token，但在本实验协议下仍是 `[BOS,EOS]`，形成一项BOS→EOS监督。是否保留空文档应由数据规则决定，不能在batch代码里悄悄当成“没有任何目标”。

EOS也不能随便补在每个截断片段后。若只是因为长度预算把完整文档切断，末尾未必是真正结束；强行添加EOS是在教模型“这里应该停”。本实验不做截断：先保留完整短文档，再构造目标。处理长文档时，应明确切块、边界、重叠上下文和哪一段目标计分。

同样，一个输入窗口有$T$个位置，要为每个位置提供下一个目标，原始连续数据通常需要$T+1$个token。只拿到$T$个却还给最后一位硬造标签，是常见的差一位错误。

## 同样计 13 道题，每一道看到的前文都一样吗？ {#shifted-windows}

把 Lab21 的三篇短文连起来，连同各自的 BOS 和 EOS，共有 16 个编号。从位置 0 猜位置 1，一直到位置 14 猜位置 15，一共能组成 15 对。位置 2 和位置 6 都是文档末尾的 EOS，它们右边是下一篇的 BOS。屏蔽这两道跨文档的题，剩下 13 道。

现在每块只处理四个新输入。第一块的输入位置为 0–3，标签取 1–4；第二块从位置 4 接起。三个满块覆盖 12 对，减去那两道跨文档的题，实际计 10 道。位置 12–14 各有一个真实的右邻，因此可以另开一个短块，再计三道。原文已经给出了这些标签，无需往块末尾另添结束符。

<ShiftedBlocksLab />

从图里的位置 12 开始看。这时要猜位置 13 的编号。只把尾块单独送入模型，位置 12 能读到的同篇输入只有自己。把“向前多带的位置数”从 0 改为 2，位置 10、11 也能作为上下文进入。计分的仍是位置 13 那一个目标。整条流保留尾块时，两种设置都计 13 道题，但看不全同篇前文的题数从 9 道降为 3 道。这里的块宽指**新增位置数**；允许补回上下文时，一次送入的总输入可能更长。

::: details 怎样检查最后一个满块有没有被漏掉？
若编号流长度为 $n\ge1$，块宽为 $T$，从零起算的最后一个输入必须留得出右邻。可用的右移对数是 $n-1$，满块数就是 $\lfloor(n-1)/T\rfloor$。把图中块宽设为 5，15 对恰好分成三个满块；设为 16，一个满块也凑不出。此时关掉“保留尾块”，计分数为 0。

这项边界检查在实际作业里也能用到。一份固定的消融数据有 3,441,740 个 int32 编号。块宽 128 时能组成 26,888 个满块，余 75 对。作业源码先从长度减去块宽、再减 1 然后整除，得到 26,887，少取了一个满块。直接从位置 3,441,536 切最后一个满输入，再从后一个位置切同长度标签，两段都能取满。[固定数据集的窗口实现](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment1-basics/Assignment1_Ablations/SiLU_train.py)
:::

从[第五编实验包](/labs/text-language/text-language.zip)解压后，在有 `labs` 文件夹的目录运行以下命令。两次输出中寻找 `input_position` 为 12 的那条记录，对照 `target_position`、`visible` 和 `missing_same_document`。等到[第 506 节](./perplexity)计算困惑度时，分母要数清这些实际计分的位置，计算概率时还要说明每个位置得到了哪些上下文。

```text
python -X utf8 labs/21-language-objectives/shifted_blocks.py --width 4 --keep-tail
python -X utf8 labs/21-language-objectives/shifted_blocks.py --width 4 --keep-tail --lookback 2
```

### 两批都计八次，哪个位置漏算了？ {#window-holes}

只接一篇短文，把十个位置依次写成 0 到 9。每个窗口取四个输入，右移一格取四个标签。一个批次装两个窗口，先按起点排好，不打乱。**步长**是相邻窗口的起点相差几个位置。

第一条都用 0、1、2、3 预测 1、2、3、4。第二条从哪里开始？

| 步长 | 第二条的输入位置 | 第二条的目标位置 | 整批漏掉的目标位置 |
| --- | --- | --- | --- |
| 4 | 4、5、6、7 | 5、6、7、8 | 9 |
| 5 | 5、6、7、8 | 6、7、8、9 | 5 |

两批的标签形状都是 `[2,4]`。步长从 4 增到 5，原来那道“看到位置 4，猜位置 5”的题换成了“看到位置 8，猜位置 9”。位置 5 虽然还出现在输入里，却没再当过目标。这里换掉的是一个**计分位置**。另外三个共同目标看到的前文也变了。比如猜位置 6 时，第一种能看位置 4、5，第二种只能看位置 5。

<details><summary>现在去掉位置 9，哪种步长还能凑满一批？</summary>

只剩步长 4。步长 5 的第二个窗口仍能读到四个输入，但最后一个输入 8 已经没有右邻。若数据集只保留完整窗口，第二条就没了。若加载器还要求每批必须满两条，剩下的第一条也交不出去。看见零个批次时，要分两步查，先数完整窗口，再看是否丢弃了最后一个不满的批次。

</details>

对照一份[章节代码](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch02/01_main-chapter-code/ch02.ipynb)和它的[精简入口](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch02/01_main-chapter-code/dataloader.ipynb)。找到最后一次调用 `create_dataloader_v1` 的地方。前者步长为 5，按顺序取。后者步长为 4，还会按默认设置打乱。两处都把八个窗口装成一批，最后都显示 `[8,4,256]`，连用来记录位置的表也不一样大。到[第 606 课](/zh-cn/course/06-transformer/decoder-block#unused-position-rows)可以亲手查查，表里有几行真正参加了这次预测。

## 先复算一次更新 {#verify-step}

Lab21把三条文档 `AI`、`AI A`、`我学AI` 放在同一批中，形状为$(3,8)$，有效目标数为$2+3+8=13$。

小模型为：

```text
当前token → Embedding(261,3) → Linear(3,261,无偏置) → logits
```

它只有当前token的信息，没有把前缀汇总进隐藏状态。所以它是一个受限的下一token模型：相同当前token总会给出相同分布，不能理解两段不同前文。这个限制与一般自回归目标并不矛盾，而是模型表达能力较弱。

在前面运行打包示例的同一个目录执行：

```text
python -X utf8 labs/21-language-objectives/language_objectives.py
python -X utf8 labs/21-language-objectives/check_examples.py
python -X utf8 labs/21-language-objectives/language_objectives.py --output labs/runs/language-objectives-first
```

第三条命令把这一次计算写到新目录里。如果之前已经照包里的 `START.txt` 运行过，可以直接复算已有报告，也可以换个新目录重新运行。接着运行下方命令，读回你自己的 `report.json`。如果上一步换了目录名，这里也要改成同一个名字。

```text
python -X utf8 labs/21-language-objectives/verify_step.py labs/runs/language-objectives-first/report.json
```

实验在 CPU 上使用 float64，学习率为 0.1，做一次普通 SGD 更新。复算程序按规则重建输入、目标与初始权重，再用 NumPy 逐个位置算损失和梯度，不调用训练程序。先在输出里找四个数。

| 字段 | 应看到的值 | 怎么核对 |
| --- | ---: | --- |
| `valid_targets` | 13 | 只数标签中没有被忽略的位置 |
| `parameter_count` | 1566 | 输入表和输出头没有绑定，各有 261 × 3 个数 |
| `loss_before` | 约 5.604626 | 按初始参数算每个有效目标的负对数概率，再求平均 |
| `loss_after` | 约 5.601323 | 用更新后的两张表重新算一遍 |

<details><summary>为什么输入编号 260 出现三次，报告却只给它一行梯度？</summary>

检查 `input_bos_count` 和 `input_bos_gradient`。三篇文档都从 BOS 开始，分别要预测 257、258、230。它们查的是[同一张嵌入表的同一行](./embedding)，传回来的三份贡献要相加。这一行有三个分量，合计约为 `[0.004861, -0.028119, -0.052309]`。

再试一次。把报告复制成 `wrong.json`，只把副本里 `one_step` 下的 `count` 从 13 改成 12。最后一条命令改为读同目录的 `wrong.json`。即使两个损失小数一字没动，程序仍应指出 `one_step.count` 对不上。保留原报告，可以回到上一步复核。

</details>

词表有261类，均匀预测的每目标损失是$\log261\approx5.564520$。这次更新后的损失仍比这个基线高。记录损失变化是为了核对计算，不是把一次更新包装成模型已经有用；本实验没有做验证集选择或声称泛化能力。

默认只打印，不写文件；指定输出目录后要求目录不存在，避免覆盖已有记录。BPE配置固定来自Lab20，本批没有用这三条文档重新训练分词器。

## 练习

### 1. 逐位置列标签

完整序列是 `[BOS,10,20,30,EOS]`。写出输入、标签和有效目标数。

<details>
<summary>展开解答</summary>

输入为 `[BOS,10,20,30]`，标签为 `[10,20,30,EOS]`，有效目标数4。目标是每个输入位置右边的一个token，而不是该位置本身；首token由BOS预测，EOS也计分。

</details>

### 2. 两个长度不同的文档怎样平均

一份文档有2个有效目标、损失总和4；另一份有8个、损失总和8。按有效token平均是多少？直接平均两份文档的平均损失呢？

<details>
<summary>展开解答</summary>

有效token平均为$(4+8)/(2+8)=1.2$。两份文档各自平均为2和1，再平均是1.5，它对应每份文档等权，而不是每个token等权。两种口径可分别定义，但不能混着累计或比较。

</details>

### 3. 被忽略的位置与候选类别

三候选任务里把某位置标签设为-100，是否意味着其他位置计算softmax时只有两个候选？

<details>
<summary>展开解答</summary>

不是。只忽略这一个目标位置，其他有效位置仍对三个候选归一化。移除候选类别是另一种输出约束；ignore_index不会删掉某一列logit。

</details>

### 4. 跨文档目标在哪里

两条包装后的文档是 `[BOS,11,EOS]` 与 `[BOS,22,EOS]`。打包后哪些目标保留，哪个目标屏蔽？

<details>
<summary>展开解答</summary>

保留两份文档各自的BOS→正文和正文→EOS，共4个。直接连续错位产生的“第一份EOS→第二份BOS”被屏蔽。此外还应在上下文访问规则中隔离两份文档；只屏蔽这一项损失并不能保证独立建模。

</details>

### 5. 首位置不计分，还能有输入梯度吗

某位置的logits梯度为零，能否推出该位置的Embedding输出梯度也为零？

<details>
<summary>展开解答</summary>

不能。其输入表示可能被其他有监督的位置使用，梯度从其他路径回来。只有明确所有损失到该输入的路径都不产生贡献，才能得出相应结论。损失mask不会自动切断上下文依赖。

</details>

### 6. 反算概率与交叉熵

三个有效目标分别获得$1/2$、$1/4$、$1/2$的概率。请算序列概率、负对数似然总和与平均；再说明这几个概率来自哪里。

<details>
<summary>展开解答</summary>

序列条件概率为$1/16$，总负对数似然为$4\log2$，平均为$\frac43\log2\approx0.924196$。每个数都应是模型在该位置允许的真实前缀条件下，给正确下一个token分配的概率；不能拿含未来答案的表示计算，再当成合法自回归概率。

</details>

到这里，每个编号对应哪行参数、每个位置对应哪个标签、哪些位置计分，都可以逐项核对。接下来的模型结构可以变化，但这些数据与损失约定仍要一致。

还能把要猜的代码片段挪到序列末尾，保持同样的标签右移，让模型在预测前看到光标右侧的文字。[FIM 论文带读](/zh-cn/papers/fill-in-middle) · [库存函数补全实验](/zh-cn/labs/stock-infilling)
