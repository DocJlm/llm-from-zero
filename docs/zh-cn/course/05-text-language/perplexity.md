---
id: course-language-model-evaluation
title: 损失变成 PPL 之前：先数对 token、字节和上下文
description: 从四次预测计算有效token加权NLL与困惑度，检查分词单位、UTF-8字节口径、滑窗计分和首尾边界。
kind: course
part: 第五编 · 文字与语言建模
order: 506
prerequisites:
  - id: course-autoregressive-sampling
    title: 从logits到一句话
    link: ./sampling
  - id: course-data-splits-generalization
    title: 数据划分与泛化
    link: /zh-cn/course/03-math-ml/data-splits-and-generalization
related:
  - course-small-language-model-project
  - course-next-token-objective
  - course-tokenizers-bpe
  - course-logarithms-entropy-cross-entropy
goals:
  - 从有效token的NLL总和与数量计算PPL，而不是平均各批PPL
  - 解释PPL的单位及跨分词比较的限制
  - 在明确文本和边界条件下计算UTF-8 bits-per-byte
  - 列出滑窗的上下文、计分目标与遗漏位置
  - 区分模型原始概率、解码分布和真实任务表现
code: labs/23-language-generation/language_generation.py
sources:
  - title: Stanford CS336 Assignment 1, Basics
    url: https://github.com/stanford-cs336/assignment1-basics/blob/a158843b20107949f1a8d7df1b05cd33b9166712/cs336_assignment1_basics.pdf
    version: Spring 2026，26.0.3，第 11 页 2.6.2 节与同一版本的 GPT-2 测试词表
  - title: nanochat 的逐 token 字节计数修订
    url: https://github.com/karpathy/nanochat/commit/2ce972a3696b92b0ed1c74ed2af7b6c465b50b0d
    version: 以 CS336 Spring 2026 作业一第 11 页和 GPT-2 测试词表对照修订前后的循环
  - title: Perplexity of fixed-length models
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/docs/source/en/perplexity.md
    version: Transformers v4.57.6固定正文与代码；本章独立核对错位后的有效标签数
  - title: PyTorch CrossEntropyLoss
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.CrossEntropyLoss.html
    version: 沿用第504章已核类别索引、ignore_index与平均分母合同
  - title: ForCausalLMLoss的内部错位
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/loss/loss_utils.py#L45
    version: v4.57.6，尾部补ignore、labels[...,1:]与有效标签mean
---

<script setup>
import WindowScores from '../../../.vitepress/theme/components/WindowScores.vue'
import BatchPerplexity from '../../../.vitepress/theme/components/BatchPerplexity.vue'
</script>

# 损失变成 PPL 之前：先数对 token、字节和上下文

模型给三次正确目标的概率分别是 $1/2$、$1/4$、$1/2$。[预测目标一章](./next-token-objective)已经算过，整段指定序列的概率为 $1/16$，负对数似然总和为 $4\log2$。现在想把这段表现压缩成一个便于比较的数字，可以先按有效预测次数求平均，再取指数。

这个数字叫**困惑度，perplexity，简称 PPL**。它常见，也很容易被算错：漏数一个标签、换了分词器、改变窗口重叠方式，都可能改变结果，而模型参数一个也没变。

本章继续用能逐项复算的小例子。先明确在计分什么，再看公式。

## 给真实下一个 token 的概率打分

设第 $t$ 个有效目标为 $x_t$，模型在允许的真实前缀下，给它的概率是：

$$
p_t=P_\theta(x_t\mid x_{<t}).
$$

$\theta$ 表示模型参数，$x_{<t}$ 是真实文本中之前的 token。评测时使用这些真实前缀，不把模型抽出的另一个答案接回来。这个过程与训练数据中的教师强制相似，但在留出数据上计分，且不更新参数。

一项负对数似然，即 NLL，为：

$$
\ell_t=-\log p_t.
$$

给正确目标的概率越小，这项惩罚越大。猜出的第一名是否正确只是另一个指标：正确目标概率为0.49却输给0.51，与正确目标概率只有0.0001，虽然都没排第一，NLL会明显不同。

概率应来自原始模型分布。上一章 top-k 排除的候选，在解码分布中概率变成0，但它在模型原分布中未必是0。拿过滤后的分布评估原模型，会改变被评对象；若真实目标被删掉，还会出现无穷大的 NLL。

在实现中可以直接用稳定 log-softmax 求目标的对数概率。设 logits 为 $z_j$，最大值为 $m$，则：

$$
\ell_t=(m-z_{x_t})
+\log\sum_j e^{z_j-m}.
$$

这样避免先得到极小、可能下溢为0的概率，再对它取对数。Lab23 的 `nll_from_logits` 采用这一写法。

### 同一个「你」，两张概率表 {#before-filter}

沿用[句号后的抽签](./sampling#after-period)。这次不抽签，要给已写好的「我学AI。你用AI。」打分。来到第一个句号后，参考文本要求下一个词符是「你」。

Lab23 给「你」的原始概率是 0.03，给 EOS 的是 0.90。这一项损失为 $-\ln(0.03)\approx3.506558$。如果生成时只留第一名，「你」已经没有机会被选中，过滤后的概率为 0。若用这张新表评分，光这一项就让总损失变成正无穷。模型原来给的 0.03 并没有消失。下面计分始终用过滤以前的概率。

## PPL 是平均 NLL 的指数

设有效目标集合为 $S$，其数量为 $N=|S|$。填充和被 mask 忽略的位置不在集合内：

$$
L=\frac1N\sum_{t\in S}\ell_t,
\qquad
\mathrm{PPL}=e^L.
$$

本章采用自然对数、普通未加权交叉熵，没有 label smoothing。若更换损失权重或目标定义，应另行说明，不能自动把任意训练 loss 的指数都叫作同一种 PPL。

三个概率 $1/2$、$1/4$、$1/2$ 的例子得到：

$$
L=\frac43\log2,
$$

$$
\mathrm{PPL}=2^{4/3}\approx2.519842.
$$

也可以从另一种形式理解它：

$$
\mathrm{PPL}
=\left(\prod_{t\in S}\frac1{p_t}\right)^{1/N}.
$$

它是正确目标概率倒数的**几何平均**。若每一步真的都在 $K$ 个候选上均匀预测，则 $p_t=1/K$，PPL恰好为 $K$。一般情况下，2.52只是这种平均预测难度的表达，不意味着模型词表有2.52项，更不等于正确率为 $1/2.52$。[固定版本 PPL 定义](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/docs/source/en/perplexity.md)

## 两个 batch 不能各占一半，除非你明确想这样计分

假设第一份短文档只有一次有效预测，正确目标概率为0.5；第二份文档有三次有效预测，每次概率均为0.25。

| 文档 | 有效目标数 | NLL总和 | 文档PPL |
|---|---:|---:|---:|
| 短文档 | 1 | $\log2$ | 2 |
| 长文档 | 3 | $3\log4$ | 4 |

整个集合有四次预测，因此：

$$
L=\frac{\log2+3\log4}{4}
=\frac74\log2,
$$

$$
\mathrm{PPL}=2^{7/4}\approx3.363586.
$$

直接平均文档 PPL 得到3，不是这个指标；先平均两份文档的平均 NLL，再取指数，则得到约2.828427，也不同。它们给文档而非 token 等权，改变了口径。

跨 batch 汇总时，保留两个量就够了：**NLL总和、有效目标数**。如果某个接口只返回平均损失，先乘上它实际平均的目标数，恢复总和；最后把所有总和相加，再除以全部有效目标数。

下面是一段独立可运行的核算：

```python
import math

batches = [(math.log(2), 1), (math.log(4), 3)]
nll_sum = sum(mean * count for mean, count in batches)
valid_tokens = sum(count for _, count in batches)
print(nll_sum, valid_tokens)
print(math.exp(nll_sum / valid_tokens))
```

若一个 batch 没有任何有效目标，应明确跳过并记录原因，或者报错检查数据。把分母强改成1、记录损失0，会把“没有被评估”伪装成“完美预测”。

### 把难样本放在最后，模型的名次会变吗？ {#last-batch-rank}

两位同学拿到完全一样的 65 条验证样本。一个人算出甲比乙好，另一个人却说乙赢了。他们甚至用的是同一份打分程序。差别只有一处。第一位把最难的那条排在开头，第二位把它移到了末尾。

来复现这件事。每条样本有 128 个要预测的位置，全部计分。我们用两张固定的概率表代替复杂模型。甲、乙每次都按下面的概率预测下一个符号。

| 模型 | 符号 0 | 符号 1 | 符号 2 |
| --- | ---: | ---: | ---: |
| 甲 | 16/32 | 1/32 | 15/32 |
| 乙 | 1/3 | 1/3 | 1/3 |

其中 64 条的目标全是 0，剩下一条的目标全是 1。这一条对甲最难。乙的 PPL 始终是 3，正好可以当作一条比较线。

先保留每批 16 条，点“最前”，再点“最后”。每根短线代表一条样本，空隙分开各批，最高的那根是难样本。只移动这一整条，里面的输入和目标都没变。看看哪种算法会让甲越过乙的虚线。

<BatchPerplexity />

**为什么最后一条能改变名次？** 65 条分成五批，分别有 16、16、16、16、1 条。先算每批的平均损失，再把五个数平均，每批都分到五分之一的权重。排在最前时，难样本只能分到第一批的十六分之一，合起来是 $1/80$。排在最后时，它独占一批，分到 $1/5$。同一条样本，权重放大了 16 倍。

甲（A）在普通位置的损失是 $\ln 2$，在难样本上是 $\ln 32=5\ln 2$。把难样本的权重记作 $w$，先求平均损失再取指数，得到

$$
\mathrm{PPL}_{\mathrm{A}}=\exp\big((1-w)\ln 2+w\ln 32\big)=2^{1+4w}.
$$

代入 $1/80$ 和 $1/5$，结果分别约为 2.071 和 3.482。按全部有效目标计算，难样本占 $128/8320=1/65$，无论排在哪里，甲的 PPL 都约为 2.087，低于乙。

<details class="check-question"><summary>把每批改为 8 条，两种算法都判甲更好，能说明代码算对了吗？</summary>

不能。把难样本放在最后。现在共九批，末批仍只有一条。各批等权时它占 $1/9$，甲的 PPL 约为 2.722。名次碰巧没变，分数却变了。再把每批改为 5 条，恰好分满 13 批。这里每条样本的有效目标数相同，两个结果才会一致。

换成有补齐位置的真实数据，即使每批行数相同，有效目标数也可能不同。更可靠的检查是把同一批已经打好分的样本重新分组，看按目标汇总的分数是否保持一致。不要为了让结果一致就丢掉末批，那会换掉评测集。

</details>

在[这份固定的训练作业](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/train.py#L262-L267)里，验证时会保留不满的一批。[验证循环](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/train.py#L397-L410)先保存每批的平均损失，再让每批等权。要报告逐目标的 PPL，可以像上面那段 Python 一样，按各批实际计分的目标数还原损失总和。面板里的概率是为检验算法设定的。第九编还会追问，[训练记录里的每个点用的是什么损失？](/zh-cn/course/09-modern-architectures/scaling-laws#one-size-many-points)

## 分词变了，一个 token 就不再是同一个单位

对同一段文本 `AI`，做一个人为设定的比较：

- 方案一编码为 `A、I`，两次目标概率都是0.5。
- 方案二编码为单个 `AI`，一次目标概率为0.25。

两条指定编码路径的概率都为0.25，总 NLL 都为 $2\log2$。但方案一除以两个 token，PPL为2；方案二除以一个 token，PPL为4。

不能据此宣布方案一模型更好。两者对这段指定文本路径给的总分一样，只是分母单位不同。现实中，中文、多语言和代码在不同分词器下的 token 数可能差很多，PPL不能脱离分词器直接横比。

如果目标是比较每单位原文的预测代价，可以改用统一字节分母。将自然对数 NLL 除以 $\log2$，变成 bits，再除以原文 UTF-8 字节数 $B$：

$$
\mathrm{BPB}
=\frac{\text{NLL总和}}{B\log2}.
$$

BPB 是 **bits per byte，每字节多少 bit**。`AI` 占两个 UTF-8 字节，两个方案的 BPB 都是 $2/2=1$。注意 bit 和 byte 不是同一单位：一个 byte 是8 bit，但模型的理想编码代价可以少于8 bit/原文字节。

对 `中A`，Python 字符长度为2，UTF-8字节数却为4：

```python
text = "中A"
print(len(text))                 # 2个Unicode码点
print(len(text.encode("utf-8"))) # 4字节
```

这里有几个必须同时保存的条件：两模型评分的是同一份原文；空格、换行和 Unicode 规范化规则一致；没有只评分一部分 token 却除以整份文本字节数；BOS/EOS及文档边界处理一致；上下文限制也说明清楚。更换分母能统一计量单位，却不能消除不同上下文和预处理带来的差异。

Lab23 只在**全文覆盖、正文目标计分且不含EOS**的例子中报告 BPB。若某次漏掉了切块开头或把EOS纳入NLL，它会省略BPB并给出原因。包含EOS的另一套口径也可以定义，但需要保持同一套边界约定，不能与正文口径混用。

<details>
<summary>再想一步：指定编码路径等于严格的文本概率吗？</summary>

常见评测先用固定分词器得到一条规范 token 路径，再计算该路径的概率。若模型还允许其他 token 序列解码为相同文本，严格的文本概率需要对这些路径求和。通常的 token PPL 没做这一步。因此，跨分词的 BPB 是在说明编码、文本覆盖和边界条件后可用的比较量，不应把换单位解释成消除了全部表示差异。

</details>

### 一个“书”字为什么会被计成六个字节？ {#pieces-before-text}

“书”的 UTF-8 编码是三个字节。在 CS336 作业一附带的 GPT-2 测试词表中，它占两个 token。编号 20046 装着前两个字节 `e4 b9`，编号 99 装着最后一个字节 `a6`。一个 token 可以在汉字中间结束。现在有两种数法，先猜哪一种能回到原来的三个字节，再运行这段 Python。

```python
pieces = [bytes.fromhex("e4 b9"), bytes.fromhex("a6")]
joined = b"".join(pieces)
print(joined.decode("utf-8"), len(joined))  # 书 3

for piece in pieces:
    shown = piece.decode("utf-8", errors="replace")
    print(piece.hex(), shown, len(shown.encode("utf-8")))
# e4b9 � 3
# a6 � 3
```

两个片段单独解码时，一个缺结尾，另一个缺开头。Python 各显示一个替换字符 `�`，而这个字符自己的 UTF-8 编码占三个字节。把这两次显示的长度相加就得到了六。作业一第 2.6.2 节要求先拼字节，再把完整串解码。nanochat 的一次修订则在生成评测用的长度表时直接取普通 token 的原始字节，并把特殊 token 的计分长度设为零。[CS336 作业一，第 11 页](https://github.com/stanford-cs336/assignment1-basics/blob/a158843b20107949f1a8d7df1b05cd33b9166712/cs336_assignment1_basics.pdf#page=11) · [nanochat 字节表修订](https://github.com/karpathy/nanochat/commit/2ce972a3696b92b0ed1c74ed2af7b6c465b50b0d)

**自己核一次分数。** 给一个有 50,257 项的词表，每项相同的预测概率。给“书A”计分两次，每次有三个普通目标，分别是“书”的两个片段和字母 A。六次预测的总代价为 $6\log_2(50257)$ 比特。旧数法每次计 $3+3+1=7$ 字节，两次共 14；按原始片段每次计 $2+1+1=4$ 字节，两次共 8。同一份预测的 BPB 因此从 6.693016 变成 11.712778。若遇到只报告一个 BPB 的训练日志，还需要知道评测实际覆盖了哪些目标。[到第 702 节核对评测预算](../07-first-training/reading-training-results#whole-eval-steps)

## 首 token、EOS和窗口开头，都可能改变分母

[第 504 课](./next-token-objective#last-target)用 BOS 预测正文第一个 token。若不加 BOS，直接把 `[我,学,AI,。]` 在内部错开一位，只得到“我→学、学→AI、AI→。”，没有给第一个“我”计分。

这不一定是错误，但两种协议不能混作同一个结果。每条文档首位置是否评分、是否给起始条件，都应写出来。EOS也是额外的预测目标。容易预测的EOS加入平均后，PPL甚至可能下降，而正文预测没有改变。

Lab23 的固定八词符例子，正文有8次预测；加入EOS后变成9次，PPL由约2.531810变为2.310413。这个下降来自新增目标及分母，不是模型刚刚获得了更强能力。去掉BOS则遗漏正文第一项，只剩7次预测。

长文本还会产生更多窗口开头。假设一个评测窗口装4个序列 token，标签在窗口内错开一位。那么其中最多能评分3个目标；窗口首 token 没有前一个位置为它输出 logits。这是本实验的窗口内错位协议，不是说任何模型只能使用“最大上下文减一”。若用最后输入位置预测窗口外另一个目标，那是另一种标签安排，也要单独核对。

## 滑窗重用上下文，却不要重复计分

使用下面的序列，位置0为起始条件：

```text
位置： 0    1  2  3   4  5  6  7   8
内容： BOS  我 学 AI  。 你 用 AI  。
```

窗口大小为4，步长为1时，第一窗 `[0,4)` 评分位置1、2、3。第二窗 `[1,5)` 已经看过位置1、2、3，因此只给新目标位置4计分；它可以利用位置1、2、3作为上下文。

| 窗口 | 可用序列位置 | 本次新计分目标 |
|---|---|---|
| 第一窗 | 0、1、2、3 | 1、2、3 |
| 第二窗 | 1、2、3、4 | 4 |
| 第三窗 | 2、3、4、5 | 5 |
| 继续滑动 | 保留重叠历史 | 每个新目标只计一次 |

步长为3时，第二窗从位置3开始，包含3、4、5、6。位置4的目标还是句号，但它只能看到位置3的“AI”，而不是“我、学、AI”。目标集合没变，可用上下文变了。

Lab23 的手写规则刚好能验证这一点：历史以“AI”结尾时，若末尾最多三个词符（含“AI”本身）中有“我”，句号概率为0.9；否则为0.4。因此这一个位置的 NLL 从 $-\log0.9$ 变为 $-\log0.4$。没有模型训练或随机抽样参与这次评测变化。

### 移动窗口，找出漏计的位置 {#score-windows}

先选位置 4 的句号，把步长从 1 换成 2、3、4。每次先看它还在不在计分范围内，再看能用的前文里有没有「我」。下方的八个位置对应正文，起始条件 BOS 的位置为 0。计算使用 Lab23 的固定示例，只给正文计分。

<WindowScores />

<details><summary>步长为 4 时，漏计的句号还能用来预测「你」吗？</summary>

可以。选位置 5。这一窗从位置 4 开始，开头没有更早的输入给句号本身打分，句号却是预测「你」时已经读到的前文。位置 5 仍计入 $-\ln(0.03)$。能当作前文和自己能否计分，正是[输入与损失掩码](./next-token-objective#shifted-windows)要分开看的两件事。

</details>

把同一组结果按步长抄在一起。

| 步长 | 正文有效目标 | PPL | 解释 |
|---|---:|---:|---|
| 1 | 8 | 2.531810 | 逐步滑窗，位置4有三个历史词符 |
| 2 | 8 | 2.801909 | 位置 4 能看到「学、AI」 |
| 3 | 8 | 2.801909 | 位置 4 只看到「AI」 |
| 4 | 6 | 2.910440 | 无重叠，位置4、8没有被评分 |

步长 2 和 3 得到同一个 PPL，窗口却不同。两次在位置 4 都看不到「我」，句号的概率同为 0.4。这份手写条件表在其余七个目标上也给出相同概率。步长 4 连目标覆盖都变了，不能把差额只归因于上下文。若每个新块重新添加BOS，也能给块首评分，但会把它当成新的开头，仍是另一种条件。

更多上下文通常有助于已训练模型利用信息，却不是任意模型上必然降低损失的数学定理。这里的数值来自公开写出的条件表。真实模型还需固定窗口大小、步长、位置编号、文档隔离和目标集合再比较。[固定版本滑窗说明](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/docs/source/en/perplexity.md)

## 错位后，直接数有效标签

窗口重叠时，一些标签先被设为忽略值，再进入模型内部的错位。不能只看原矩形有多少位置。

比较两种标签：

```text
无前缀忽略： [0,1,2,3]        → 错位后 [1,2,3]        → 3项
忽略重叠：   [-100,-100,2,3]  → 错位后 [-100,2,3]     → 2项
```

第二行原本就只有两个有效标签。若再机械地减去“每条序列一个首位置”，会错误得到1，因为被移掉的首位置原来已经被忽略。

最稳妥的计数是按损失实际接收的错位标签计算。以下代码独立可运行：

```python
labels = [[0,1,2,3], [-100,-100,2,3]]
count = sum(label != -100 for row in labels for label in row[1:])
print(count)  # 3+2=5
```

本章核对的 Transformers v4.57.6 PPL 示例，对每个窗口使用“原有效标签数减batch大小”。在上面第二种重叠条件下，这个简化会少计。同版本[实际损失源码](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/loss/loss_utils.py#L45)先在尾部补一个忽略标签，再取右移后的标签；新补的忽略项不增加有效数。本实验直接使用错位后的集合，并用反例检查。这也说明：官方示例值得读，但自己的掩码、标签移动和分母仍要逐项核算。

## 留出数据与语言能力，还隔着哪些检查

似然评测通常在留出集上进行：这些文本不用于参数更新，也不应因为反复挑选超参数而变成事实上的训练目标。把验证集与最终测试集分开，记录数据清洗与去重规则，才能减少“模型记住了这段文本”被误当作泛化。

至少一起保存这些信息：模型与分词器版本、数据版本与划分、预处理、BOS/EOS政策、有效目标数、NLL总和、上下文窗口和步长；报告BPB时再加原文UTF-8字节数与评分覆盖。一个PPL小数无法代替这些条件。

PPL衡量对参考文本的预测，它不是事实正确率、数学解题率或对话帮助性。某个模型更擅长模仿测试文本的写法，可能降低PPL，却未必更会给学习者讲清一道题。完整评测还要结合实际任务、错误类型与人工检查。

使用[第五编实验包](/labs/text-language/text-language.zip)。解压后在包含 `labs` 的目录执行下面的命令，可以逐项查看窗口、有效目标数和 NLL：

```text
python -X utf8 labs/23-language-generation/language_generation.py --out labs/runs/evaluation-first
python -X utf8 labs/23-language-generation/check_examples.py
```

查看报告中的 `aggregation`、`tokenization_units`、`shift_boundary`、`windows`、`no_bos` 与 `with_eos`。默认报告列出步长 1、3、4。要补算交互里的步长 2，可以在同一目录单独运行下面这段程序。

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path("labs/23-language-generation").resolve()))
from language_generation import evaluate_windows

words = ["我", "学", "AI", "。", "你", "用", "AI", "。"]
for stride in (2, 3):
    result = evaluate_windows(words, window_size=4, stride=stride)
    row = next(r for r in result["rows"] if r["position"] == 4)
    print(stride, row["context"], round(result["stats"]["perplexity"], 6))
```

23项检查包含已知联合概率、正确分母、每目标只计一次、上下文的具体变化与输出保护。这个实验没有训练模型，所以其文本也不承担真实泛化基准的角色。

## 练习

### 1. 算一次PPL

两次正确目标概率为$1/4$与$1/16$，平均NLL与PPL分别是什么？

<details>
<summary>展开解答</summary>

总NLL为$\log4+\log16=6\log2$，平均为$3\log2$，PPL为8。它是4和16的几何平均，不是算术平均10，也不是两个目标中最高的困惑度16。

</details>

### 2. 跨批有效目标加权

第一批2个有效目标，平均NLL为1；第二批6个，平均NLL为2。整个集合的PPL是多少？

<details>
<summary>展开解答</summary>

总NLL为$2\times1+6\times2=14$，有效目标8，平均为1.75，PPL为$e^{1.75}\approx5.754603$。不能直接平均两个batch的平均损失，否则两项短批与六项长批获得相同权重。

</details>

### 3. 同文本、不同分词

文本`AI`在两种编码中总NLL均为$2\log2$，一个分成两项，一个分成一项。怎样同时报告token PPL与正文BPB？

<details>
<summary>展开解答</summary>

两项编码PPL为2，一项编码PPL为4。原文UTF-8均为2字节，在相同正文计分与边界条件下，BPB均为1。需要把编码与条件一起说明，不能据不同单位的PPL数字给模型排优劣。

</details>

### 4. 重叠窗口到底有几个有效目标

标签为`[-100,-100,7,8,9]`，内部丢掉第一个标签后，有效数是多少？

<details>
<summary>展开解答</summary>

错位后为`[-100,7,8,9]`，有效数仍为3。原标签有效数3再减1会错算成2，因为被丢掉的是一个原本不计分的标签。应直接数最终标签集合。

</details>

### 5. EOS让PPL下降，说明正文变好吗

原本八项正文已计分；加一项很容易预测的EOS后，平均NLL下降。模型参数和正文概率都没变，结论应怎样写？

<details>
<summary>展开解答</summary>

应写成评分目标与分母发生变化，新增的EOS损失低于原平均值，因此拉低平均。它没有证明正文预测改善。比较两模型或两次实验时，应先统一是否计EOS。

</details>

### 6. PPL变好之前先查什么

你把滑窗步长从1改为窗口大小，PPL意外降低，能直接说切块评测更准吗？

<details>
<summary>展开解答</summary>

先查每个原始目标是否仍被恰好计一次，尤其新块首token；再查上下文长度、文档边界、BOS和有效分母。如果难预测目标被漏掉，PPL可能降低但评测覆盖变了。即使目标相同，某个模型在更短上下文下偶然分数更好也只是该条件下结果，不是所有模型的普遍结论。

</details>
