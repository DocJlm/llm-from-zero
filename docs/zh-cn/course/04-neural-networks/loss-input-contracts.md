---
id: course-loss-input-contracts
title: 损失函数：分数、标签与平均分母
description: 将手算交叉熵接到 PyTorch，核对类别索引和软标签、BCEWithLogitsLoss、序列类别维度及有效位置的损失分母。
kind: course
part: 第四编 · 神经网络与 PyTorch
order: 408
prerequisites:
  - id: course-data-and-batches
    title: 数据怎样分批：Dataset、DataLoader 与最后一小批
    link: ./data-and-batches
related:
  - course-binary-logistic-regression
  - course-multiclass-softmax-cross-entropy
  - course-logarithms-entropy-cross-entropy
goals:
  - 根据任务明确 logits、标签的形状和类型
  - 用手算核对 CE 索引标签与软标签
  - 在极端 logits 下使用稳定的二分类损失
  - 分清样本、类别、有效 token 与 mask 的平均口径
sources:
  - title: CrossEntropyLoss
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.CrossEntropyLoss.html
    version: PyTorch 2.8，完整 API 正文与输入形状、加权和忽略规则
  - title: BCEWithLogitsLoss
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.BCEWithLogitsLoss.html
    version: PyTorch 2.8，完整 API 正文与稳定计算、reduction 规则
---

# 损失函数：分数、标签与平均分母

假设学习助手把一条请求分成“解释概念、写代码、检查答案”三类。模型输出三个数之后，可以直接交给损失函数吗？这三个数是原始分数还是概率？标签是一个类别编号，还是三个目标概率？

这些约定不一致时，程序可能直接报错，也可能安静地优化另一个目标。我们已经在310、311推导过二分类和多分类损失；这一章检查它们接到PyTorch接口后，是否还是同一件事。

## 三类选择：输入原始分数，标签给正确类别的位置

先规定类别顺序：

| 索引 | 含义 |
|---:|---|
| 0 | 解释概念 |
| 1 | 写代码 |
| 2 | 检查答案 |

取两条人工构造的模型分数：

$$
Z=
\begin{bmatrix}
\ln2&0&0\\
0&\ln2&0
\end{bmatrix}.
$$

这些是 **logits（未经归一化的类别分数）**，不是概率。指数分别为 $[2,1,1]$ 和 $[1,2,1]$，因此softmax概率恰好为：

$$
P=
\begin{bmatrix}
0.5&0.25&0.25\\
0.25&0.5&0.25
\end{bmatrix}.
$$

设正确类别索引为 $[0,2]$，两条交叉熵分别为 $-\ln0.5=\ln2$、$-\ln0.25=\ln4$，平均为：

$$
L=\frac{\ln2+\ln4}{2}
=1.5\ln2\approx1.039721.
$$

这里PyTorch的对应接口是 `CrossEntropyLoss`，常简称 **CE**。它接收原始logits，内部完成稳定的log-softmax与目标交叉熵计算，不要求你先把分数变成概率。

```python
import math
import torch
from torch.nn import functional as F

logits = torch.tensor([[math.log(2), 0., 0.],
                       [0., math.log(2), 0.]],
                      dtype=torch.float64, requires_grad=True)
targets = torch.tensor([0, 2], dtype=torch.int64)
losses = F.cross_entropy(logits, targets, reduction="none")
loss = losses.mean()
loss.backward()
print("逐条损失：", losses.detach().tolist())
print("平均损失：", round(loss.item(), 6))
print("梯度：", logits.grad.tolist())
print("仅用于查看的概率：", logits.detach().softmax(dim=1).tolist())
```

`torch.nn.functional` 中的函数调用与本章相应 `nn.CrossEntropyLoss` 模块采用相同的损失规则。`dim=1` 表示在每一行的类别维上查看概率。这里的softmax只用于最后打印，没有提前喂给CE。

311已推导，一条索引标签的logit梯度为 $p-\operatorname{onehot}(y)$。本次两条取平均，每条再除以2，因此梯度是：

$$
\frac{\partial L}{\partial Z}=
\begin{bmatrix}
-0.25&0.125&0.125\\
0.125&0.25&-0.375
\end{bmatrix}.
$$

这不代表输入文本本身经过了模型训练。分数与标签是为了核对接口而指定的数值。

## 先softmax再交给CE，会发生什么

CE收到概率时，不会识别出“你已经处理过了”。它仍把这些数当成logits，再执行一次内部归一化。于是原来第一行 $[0.5,0.25,0.25]$ 又被拿去求指数并归一化，概率已经变了。

本例原始CE为约1.039721，先softmax再CE会得到约1.064070。两个都是有限数字，但不是同一个目标，反传的路径也不同。

正确率需要选类别时，直接对logits取 `argmax` 即可；softmax不改变最大值的位置。需要看概率才显式转换，训练CE仍保留原始分数。[CrossEntropyLoss 文档](https://docs.pytorch.org/docs/2.8/generated/torch.nn.CrossEntropyLoss.html)写明输入应为未归一化logits。

对普通二维分类，接口对应关系是：

| 内容 | 形状 | 类型/含义 |
|---|---|---|
| logits | `(B,C)` | 浮点数，每条C个分数 |
| 索引标签 | `(B,)` | `torch.int64`，每条一个0到C−1的索引 |
| `reduction="none"` | `(B,)` | 每条记录的一个损失 |

标签索引不是概率，也不需要 `requires_grad`。如果原始标签出现2.7，不应为了满足接口直接 `long()` 截断成2；应先查数据为什么不是合法类别。

## 软标签：每条给一整行目标分布

有时目标不是一个唯一类别，而是一个分布，例如教学实验指定：

$$
T=
\begin{bmatrix}
0.5&0.25&0.25\\
0.1&0.7&0.2
\end{bmatrix}.
$$

这称为**软标签**。每个值应在0到1之间，每行之和为1。它可以来自混合目标等设计；本例只是人为指定的分布，不把它当成真实标注者或模型的置信度测量。

一条记录的损失为：

$$
\ell_i=-\sum_{c=1}^{C}t_{ic}\ln p_{ic}.
$$

第一行目标恰好等于模型概率，损失为 $1.5\ln2$，并不为零。第二行损失为 $1.3\ln2$；两条平均为 $1.4\ln2\approx0.970406$。

为什么目标完全一样时损失仍不为零？因为交叉熵包含目标分布自身的不确定性。此时对logits的梯度为零，表示这条目标已匹配，而不是要求损失数值一定归零。

```python
import math
import torch
from torch.nn import functional as F

logits = torch.tensor([[math.log(2), 0., 0.], [0., math.log(2), 0.]],
                      dtype=torch.float64, requires_grad=True)
targets = torch.tensor([[.5, .25, .25], [.1, .7, .2]], dtype=torch.float64)
if not torch.isfinite(targets).all() or (targets < 0).any() or (targets > 1).any():
    raise ValueError("软标签必须有限且在0到1之间")
if not torch.allclose(targets.sum(dim=1), torch.ones(2, dtype=torch.float64)):
    raise ValueError("每行软标签的和必须为1")
loss = F.cross_entropy(logits, targets)
loss.backward()
print("平均损失：", round(loss.item(), 6))
print("梯度：", [[round(v, 6) for v in row] for row in logits.grad.tolist()])
```

软标签的形状与logits同为 `(B,C)`，类型为浮点。没有类别权重时，平均损失的梯度为 $(p-t)/B$。本例第一行全零，第二行为 $[0.075,-0.1,0.025]$。

不要依靠原生CE替你检查所有概率约束。本实验确认：给它一行和不为1的浮点目标，也可能得到一个有限损失。因此“运行成功”不能代替数据检查。实验代码里专门检查有限值、范围和逐行和。

## 二分类与多标签：一个位置对应一个是/否问题

如果每条请求只判断“是否包含代码需求”，可输出一个logit $z$，目标 $y\in\{0,1\}$。使用 `BCEWithLogitsLoss`，名称中的 **BCE** 指二元交叉熵（Binary Cross Entropy），`WithLogits` 表示直接接收logit。

无额外权重时，它计算的是310已推导的稳定形式：

$$
\ell(z,y)=\operatorname{softplus}(z)-yz,
$$

其中 $\operatorname{softplus}(z)=\ln(1+e^z)$。这个数学表达式不要求程序直接计算巨大的 $e^z$；接口使用稳定计算方式。

```python
import math
import torch
from torch.nn import functional as F

logits = torch.tensor([1000., -1000., 0., math.log(3)],
                      dtype=torch.float64, requires_grad=True)
targets = torch.tensor([0., 1., 1., 1.], dtype=torch.float64)
losses = F.binary_cross_entropy_with_logits(logits, targets, reduction="none")
loss = losses.mean()
loss.backward()
print("逐元素损失：", losses.detach().tolist())
print("全部有限：", torch.isfinite(losses).all().item())
print("梯度：", logits.grad.tolist())
```

前两个预测自信且错误，损失分别约1000；另外两项为 $\ln2$ 和 $\ln(4/3)$。平均后的梯度为：

$$
[0.25,-0.25,-0.125,-0.0625].
$$

没有溢出，没有先sigmoid，也没有用clip强行修改概率。大损失在这里表达的是错误预测，而不是数值故障。

与索引CE不同，BCE的目标是**同形状的浮点值**：输入 `(B,1)`，目标也应是 `(B,1)`；输入 `(B,)`，目标就是 `(B,)`。本章用0或1，也允许有意义的0到1软目标。

如果一条请求可以同时属于“需要代码”“需要公式”等多个标签，可输出 `(B,K)` 个各自判断是/否的分数，BCE逐位置计算。这与“C个互斥类别只能选一个”的CE不同：多标签各项概率不要求加起来等于1。分别计算损失，不要求现实中的标签互不相关；“需要代码”和“需要公式”当然可以经常一起出现。[BCEWithLogitsLoss 文档](https://docs.pytorch.org/docs/2.8/generated/torch.nn.BCEWithLogitsLoss.html)给出了输入形状和多标签形式。

## mask后，要除以有效位置数

**mask（有效位置标记）**通常是与目标对应的布尔张量：真表示要计算，假表示忽略。例如两条记录各有两个二元标签，但其中一个标签没有标注：

$$
M=\begin{bmatrix}1&0\\1&1\end{bmatrix}.
$$

若三个有效位置的loss都为 $\ln2$，有效均值应为 $\ln2$。把无效位置loss置零再对四个位置取mean，会变成 $3\ln2/4$，分母错了。

本例先选择有效元素再计算：

```python
import torch
from torch.nn import functional as F

logits = torch.zeros(2, 2, dtype=torch.float64, requires_grad=True)
targets = torch.tensor([[1., 0.], [0., 1.]], dtype=torch.float64)
mask = torch.tensor([[True, False], [True, True]])
if mask.shape != targets.shape or mask.dtype != torch.bool:
    raise ValueError("mask必须与目标同形状，且为布尔类型")
if not mask.any():
    raise ValueError("这一批没有有效标签")
loss = F.binary_cross_entropy_with_logits(logits[mask], targets[mask], reduction="mean")
loss.backward()
print("有效位置数：", mask.sum().item())
print("平均损失：", round(loss.item(), 6))
print("梯度：", logits.grad.tolist())
```

有效位置数为3，损失约0.693147。三个有效梯度分别为 $-1/6,1/6,-1/6$，无效位置梯度为0。

不要把缺失标签记为0后直接参与损失：0表示“确定不是”，与“没有标注”不同。也不要先算出NaN损失再乘零，`NaN * 0` 仍然是NaN。提前选择有效元素可以避免把无效填充值送进损失，但若上游网络计算本身已经产生NaN，不能期待末端mask自动修好整张计算图。

全空mask没有合法的平均分母。本书例子明确报错，让调用者决定是否跳过该批、修复数据或终止；不会把它悄悄当成一次正常的零损失更新。

## 句子里每个位置都分类：别弄错类别维

语言模型会为一句话里的许多位置分别输出词表分数。先只看形状，暂不引入语言建模标签的具体构造。

如果模型输出是 `(B,T,C)`，其中 $B$ 为句子数、$T$ 为位置数、$C$ 为候选类别数，而索引标签为 `(B,T)`，可以把前两维合并：

$$
\begin{aligned}
(B,T,C)&\rightarrow(BT,C),\\
(B,T)&\rightarrow(BT).
\end{aligned}
$$

PyTorch的多维CE默认把输入的第1维（从0开始计数）视作类别维，形式是 `(B,C,...)`，不能直接把 `(B,T,C)` 当成它要求的布局。另一个合法办法是先转成 `(B,C,T)`。

对于类别索引标签，`ignore_index=-100` 可标出不计损失的位置。−100只是一个忽略标记，不是新增的词表类别，也不是把某一列候选从softmax分母中删掉。

```python
import math
import torch
from torch.nn import functional as F

logits = torch.tensor([
    [[math.log(2), 0., 0.], [0., math.log(2), 0.]],
    [[1., 2., 3.], [0., math.log(2), 0.]],
], dtype=torch.float64, requires_grad=True)
targets = torch.tensor([[0, 2], [-100, 1]], dtype=torch.int64)
valid = targets != -100
if not valid.any():
    raise ValueError("没有有效的类别目标")
flat_loss = F.cross_entropy(logits.reshape(-1, 3), targets.reshape(-1),
                            ignore_index=-100)
axis_loss = F.cross_entropy(logits.transpose(1, 2), targets, ignore_index=-100)
flat_loss.backward()
print("有效位置：", valid.sum().item())
print("平均损失：", round(flat_loss.item(), 6))
print("两种布局一致：", torch.allclose(flat_loss, axis_loss))
print("被忽略位置梯度：", logits.grad[1, 0].tolist())
```

三个有效损失是 $\ln2,\ln4,\ln2$，所以结果为 $4\ln2/3\approx0.924196$。被忽略位置的三类梯度全为0。这里没有类别权重，分母就是有效位置数3。

若先在每条句子内取平均，再让两句各占一半，则结果是 $1.25\ln2$。这不是同一个目标：有效位置多的句子，在“每位置等权”的定义中应贡献更多。两种目标都有可能被有意采用，训练记录必须说明选了哪一种，不能在代码里无意换掉。

`ignore_index` 只适用于索引标签。软标签需要自己定义有效位置mask，然后用相应有效损失总和与分母计算。

<details><summary>深入一点：带类别权重的mean，分母还会变</summary>

索引CE若设置类别权重 $w_c$，无label smoothing时的mean为：

$$
L=
\frac{\sum_{i\in V}w_{y_i}(-\ln p_{i,y_i})}
{\sum_{i\in V}w_{y_i}},
$$

$V$ 是有效记录集合。分母不再只是记录数。对本章最初两条、权重 $[1,2,3]$，分子是 $\ln2+3\ln4=7\ln2$，分母是 $1+3=4$。

但把目标改成浮点软标签时，原生CE的mean是先对类别加权求和，再按有效输入位置的数量平均；它不会自动除以“目标概率乘类别权重”的总和。即使软标签碰巧是one-hot，启用非均匀类别权重后，也不能只凭“数学上等价的标签表达”推断两条API路径的mean相同。

不带额外权重时两者会一致。本章实验也核对了上述区别。需要自定义归一化时，先写出目标函数，再用 `reduction="none"` 或 `"sum"` 明确组装分子与分母，避免重复除平均。类别权重为零且分母也变为零时，仍须显式处理。

</details>

### 位置数恰好等于类别数时 {#equal-axes}

只看一条句子，两个位置各有两个候选。两个位置都把第 0 类当成正确答案，模型也都给它更高的分数。把下面的代码保存为 `axes.py`，先猜两次计算会不会报错。

```python
import math
import torch
from torch.nn import functional as F

z = torch.tensor([[[math.log(3), 0.], [math.log(3), 0.]]], dtype=torch.float64)
y = torch.tensor([[0, 0]])
for scores in (z.transpose(1, 2), z):
    print(tuple(scores.shape), round(F.cross_entropy(scores, y).item(), 6))
```

<details><summary>两个形状都是 (1,2,2)，为什么损失不同？</summary>

原表每行对应一个位置。第一种写法把类别转到第 1 维，比较的是同一行的两个分数。正确类概率为 3/4，两处的损失都是 $\ln(4/3)$，约 0.287682。

直接传原表，接口会把同一列的两个位置当成两个类别。第一列是两个 $\ln 3$，第二列是两个 0，每次都平分成 1/2，损失约 0.693147。两次都能执行。调试时可以故意让位置数和类别数不同，再对照一条记录手算。

</details>

## 在模型外先检查这张表

| 任务 | 模型最后输出 | 目标 | 常见损失 |
|---|---|---|---|
| 每条一个连续数 | 浮点 `(B,1)` | 同形状连续数 | MSE |
| 每条一个是/否 | 浮点logit `(B,1)` | 同形状0/1浮点 | BCEWithLogits |
| C类互斥选择 | logits `(B,C)` | int64 `(B,)` | CE |
| C类目标分布 | logits `(B,C)` | 浮点 `(B,C)`，逐行和1 | CE |
| K个可同时成立的标签 | logits `(B,K)` | 同形状0/1或软目标 | BCEWithLogits |

最后再问一句：这个mean平均的是样本、输出元素、有效位置，还是目标类别权重？如果回答不清楚，先不要调学习率来掩盖损失尺度的变化。

[OCR1.5带读](/zh-cn/papers/hunyuan-ocr15)给出过滤后仍需检查分母的例子；[Lab150](/zh-cn/labs/faithful-cells)分别核有效token与衰减草稿权重。

## 六个练习

### 1. 形状选择

8条请求做5类互斥分类，使用索引标签。logits和标签分别是什么形状、什么类型？

<details><summary>展开解答</summary>

logits为浮点 `(8,5)`，标签为 `torch.int64` 的 `(8,)`，数值在0到4之间。不要把标签写成 `(8,1)`，也不需要先对logits做softmax。

</details>

### 2. 第一条梯度

本章第一行概率为[.5,.25,.25]，目标类别0。若只用这一条记录计算CE，梯度是多少？为什么正文是另一组数？

<details><summary>展开解答</summary>

单条梯度为[-.5,.25,.25]。正文两条取mean，第一条贡献再除以2，所以是[-.25,.125,.125]。不是softmax公式改变了，而是损失外面的平均不同。

</details>

### 3. 软标签匹配时的损失

目标与预测均为[.5,.25,.25]，交叉熵是否为0，梯度是否为0？

<details><summary>展开解答</summary>

交叉熵为 $1.5\ln2$，因为目标本身不是只集中在一类。对logits的梯度为p−t=0。损失不为零不代表还能把这个目标继续匹配得更好。

</details>

### 4. mask平均

10个位置只有6个有效，有效位置损失总和为12。按有效位置平均是多少？将无效损失置零后直接对10个位置取mean会得到多少？

<details><summary>展开解答</summary>

正确有效均值是12/6=2；后者是12/10=1.2。mask没有自动修改mean的分母，必须让分母与目标定义一致。

</details>

### 5. 忽略索引的作用

三类logits中，把某一条标签设为−100，会从其他记录的softmax中删除一类吗？

<details><summary>展开解答</summary>

不会。它只表示这条目标位置不计入损失与相应梯度，不删除任何候选类别列。其他有效位置仍在全部三类中归一化。也不能把−100写进浮点软标签并期待同样的忽略行为。

</details>

### 6. 三个候选与三个可同时成立的标签

“解释、写代码、检查答案”强制三选一，与“需要代码、需要公式、需要引用”可以同时成立，能否因为都输出三个数就使用同一标签规则？

<details><summary>展开解答</summary>

不能。前者是互斥分类，通常使用三类logits与一个类别索引的CE；后者分别判断三个是/否目标，通常使用三个logits和三个0/1值的BCEWithLogits。任务关系决定目标，不是输出数字的个数决定目标。

</details>
