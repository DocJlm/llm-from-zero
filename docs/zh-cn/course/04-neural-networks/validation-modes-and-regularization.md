---
id: course-validation-modes-regularization
title: 验证时模型会变吗：train、eval、Dropout 与 BatchNorm
description: 用具体数字区分模块模式和梯度记录，手算 Dropout 缩放与 BatchNorm 两种方差，再检查验证是否改变训练状态。
kind: course
part: 第四编 · 神经网络与 PyTorch
order: 410
prerequisites:
  - id: course-optimizers-learning-rate
    title: 梯度之后怎样走：优化器、学习率与梯度累积
    link: ./optimizers-and-learning-rate
related:
  - course-regularization-early-stopping
goals:
  - 分清 train/eval 与 no_grad 分别控制什么
  - 手算 Dropout 的保留概率与训练缩放
  - 区分 BatchNorm 前向方差、running variance 与 momentum
  - 让验证过程保持模型状态和训练随机序列
sources:
  - title: Dropout
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.Dropout.html
    version: PyTorch 2.8，API 主体与本地 forward
  - title: BatchNorm1d
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.BatchNorm1d.html
    version: PyTorch 2.8，统计约定与本地 forward
  - title: Autograd mechanics
    url: https://docs.pytorch.org/docs/2.8/notes/autograd.html
    version: PyTorch 2.8，Grad Modes 与 Evaluation Mode 小节
---

# 验证时模型会变吗：train、eval、Dropout 与 BatchNorm

前面的回归模型输入同一组题数，只要参数没更新，就会给出相同预测。现在往隐藏层加一个 `Dropout`，再把同一批数据输入两次，结果却可能不同。

这不一定是程序写错了。有些层在训练时故意引入随机性；有些层还会在前向计算时更新统计量。如果验证时只记得“不调用优化器”，验证数据仍可能影响模型之后的行为。

先把两个开关分开：

| 写法 | 控制什么 | 不自动完成什么 |
|---|---|---|
| `model.train()` | 将模块设为训练行为 | 不计算损失、不反传、不更新参数 |
| `model.eval()` | 将模块设为评估行为 | 不关闭梯度记录、不冻结参数 |
| `with torch.no_grad():` | 这段运算不建立反向图 | 不把模块切成评估行为 |

`eval()` 等价于 `train(False)`。这些模式会递归传给子模块，但只有读取 `self.training` 的层才会因此改变行为。普通 `Linear` 的矩阵乘法不会因为 `eval()` 自动换公式。[官方对这两个开关的说明](https://docs.pytorch.org/docs/2.8/notes/autograd.html#evaluation-mode-nn-module-eval)

## 一次随机丢弃，为什么留下的数要变大

假设隐藏层有四个激活值：

$$
h=[2,\;4,\;6,\;8].
$$

激活是上一层算出的中间结果，不是模型参数。令丢弃概率 $p=0.5$：每个位置独立地以一半概率变成 0。一次可能抽到“保留第一个和第三个”，另一次可能保留其他位置。

如果保留时原样输出，单看激活 2，多次抽样的平均输出会是：

$$
0.5\times0+0.5\times2=1.
$$

平均量级减半了。PyTorch 的 `nn.Dropout` 在训练时把保留值除以 $1-p$。对激活 2，保留时输出 4，于是：

$$
0.5\times0+0.5\times4=2.
$$

用 $m$ 表示是否保留：保留为 1，丢弃为 0。对于 $0\le p<1$，

$$
\tilde h=\frac{m}{1-p}h,
\qquad P(m=1)=1-p.
$$

固定 $h$，对随机掩码求平均，有 $\mathbb E[\tilde h]=h$。$\mathbb E$ 表示期望，可以理解为重复很多次时的理论平均。$p=0$ 时没有丢弃；上式不用于 $p=1$，此时 PyTorch 的训练输出直接全零，不能手写成除以 0。

这种做法常叫**反向缩放 Dropout**（inverted dropout）：训练时处理缩放，评估时直接返回原激活。评估不再随机丢弃，也不再乘一个 $1-p$。[Dropout 的接口约定](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Dropout.html)

这里匹配的是单个激活的期望。经过后面的非线性运算之后，“评估输出”一般不等于“所有随机网络输出的平均”，更不意味着两种模式下的损失必然相同。

下面一段可以独立运行：

```python
import torch
from torch import nn

torch.manual_seed(11)
x = torch.tensor([2., 4., 6., 8.], dtype=torch.float64,
                 requires_grad=True)
dropout = nn.Dropout(p=0.5)

train_y = dropout(x)
print("训练输出：", train_y.detach().tolist())
assert all(out in (0., 2 * value)
           for out, value in zip(train_y.detach().tolist(), x.detach().tolist()))

dropout.eval()
eval_y = dropout(x)
eval_y.sum().backward()
print("评估输出：", eval_y.detach().tolist())
print("输入梯度：", x.grad.tolist())
assert torch.equal(eval_y, x)
assert torch.equal(x.grad, torch.ones_like(x))

dropout.train()
with torch.no_grad():
    another_y = dropout(x)
print("没有建图，但仍是训练模式：", dropout.training)
print("requires_grad：", another_y.requires_grad)
```

固定实验环境里，第一次训练输出为 `[4,0,0,0]`；别把某次掩码的具体位置当成接口保证。跨版本不承诺同一个 seed 抽到相同位置。应该稳定检查的是：每个数不是 0，就是原值的两倍；评估输出等于输入。

评估输出求和后，输入梯度是四个 1。这直接说明 `eval()` 仍可以求导。反过来，最后的 `no_grad()` 不建图，但 Dropout 仍在训练模式、仍会抽随机数。

## Dropout 正则化了什么

训练时某个隐藏特征会暂时缺席，其他路径也要承担一部分预测任务。它改变的是训练过程中反复看到的网络计算，因此可能减少对少数隐藏单元的依赖。这是正则化的一种做法，不是像 L2 那样直接在损失上加 $\lambda\|w\|^2$。

对本次被丢弃的位置，沿该激活传回的梯度为 0；保留位置的局部导数为 $1/(1-p)$。下一次前向会重新抽掩码，某个单元并非永久删除，参数形状也没有变小。

丢弃太多可能使信息不足、训练困难；模型本来就欠拟合时也可能变差。是否采用、放在哪里、设多大的 $p$，要保持数据划分和评价方式一致，用验证集比较。不能因为训练损失变高，就直接宣布正则化成功。

## BatchNorm：每列减去哪个平均数

现在看另一种会随模式改变行为的层：**批归一化**（Batch Normalization，简称 BN）。先只考虑 `BatchNorm1d` 接收二维张量 `(N,C)`：$N$ 是 batch 大小，$C$ 是每个样本的特征数。

给它两个样本、每个样本两个特征：

$$
X=
\begin{bmatrix}1&2\\3&6\end{bmatrix},
\qquad \operatorname{shape}(X)=(2,2).
$$

本例**分别沿每列**计算统计量，不把同一行的两个特征混起来。第一列平均值为 2，第二列为 4：

$$
\mu=[2,\;4].
$$

训练前向所用的方差除以样本数 $N=2$：

$$
v_1=\frac{(1-2)^2+(3-2)^2}{2}=1,
$$

$$
v_2=\frac{(2-4)^2+(6-4)^2}{2}=4.
$$

这叫有偏方差估计（biased variance），这里“有偏”不是程序出错，而是在说方差估计使用哪个分母。减去平均数，再除以标准差，得到标准化后的量：

$$
\hat x_{n,c}
=\frac{x_{n,c}-\mu_c}{\sqrt{v_c+\epsilon}}.
$$

$n$ 指样本，$c$ 指特征；$\epsilon$ 是防止分母为零的小正数，本章用默认 $10^{-5}$。如果暂时忽略这个小量，两行结果分别是 $[-1,-1]$ 和 $[1,1]$。

BN 还提供每个特征自己的可训练缩放 $\gamma_c$ 和平移 $\beta_c$：

$$
y_{n,c}=\gamma_c\hat x_{n,c}+\beta_c.
$$

默认 $\gamma=[1,1]$、$\beta=[0,0]$，因此刚开始不额外改变标准化结果。这两个长度为 $C$ 的向量是参数，梯度下降可以更新；统计量的更新则是另一套规则。

## 评估不能靠同批的其他人临时定尺度

若评估也总用当前 batch 的均值和方差，同一个样本和谁放在一批里，就可能改变它的输出。默认的 BN 会在训练中维护两份缓冲区：

- `running_mean`：逐步更新的均值。
- `running_var`：逐步更新的方差。

它们在 `state_dict()` 里，却不是通过梯度下降优化的参数。默认初始化分别是 0 和 1。评估时使用这些已经保存的统计量，不用当前验证 batch 重估，也不更新它们。

设 BN 的 `momentum=0.25`。对均值，本次更新为：

$$
\mu_{\rm run,new}
=0.75\mu_{\rm run,old}+0.25\mu_{\rm batch}.
$$

于是从 $[0,0]$ 更新到 $[0.5,1]$。这个 momentum 表示**新批统计量占多大权重**；它不是上一章优化器保存梯度方向的动量。

方差还有一个容易写错的细节：PyTorch 训练前向使用除以 $N$ 的方差，但用于更新 `running_var` 的当前批方差除以 $N-1$。本例无偏方差（unbiased variance）为：

$$
v_{\rm unbiased}
=\frac{N}{N-1}v=[2,\;8].
$$

所以运行方差更新为：

$$
\begin{aligned}
v_{\rm run,new}
&=0.75[1,1]+0.25[2,8]\\
&=[1.25,\;2.75].
\end{aligned}
$$

**不要把 $[1,4]$ 直接代入这个更新。** 前向与缓冲区采用的方差口径不同，这是 [PyTorch 2.8 明确规定的行为](https://docs.pytorch.org/docs/2.8/generated/torch.nn.BatchNorm1d.html)。移动平均也不等于“到目前为止全部样本的精确总体方差”。

现在立刻切到评估模式，第一个样本 $[1,2]$ 的输出约为：

$$
\begin{aligned}
y_1&=\frac{1-0.5}{\sqrt{1.25+10^{-5}}}\approx0.4472,\\
y_2&=\frac{2-1}{\sqrt{2.75+10^{-5}}}\approx0.6030.
\end{aligned}
$$

它与刚才训练输出约 $[-1,-1]$ 不同。只看过一批时，运行统计量还远没有充分积累，这不是拿两种输出比较模型好坏的实验。

```python
import torch
from torch import nn

x = torch.tensor([[1., 2.], [3., 6.]], dtype=torch.float64)
bn = nn.BatchNorm1d(2, eps=1e-5, momentum=0.25,
                    dtype=torch.float64)
with torch.no_grad():
    train_y = bn(x)
print("训练输出：", train_y.tolist())
print("运行均值：", bn.running_mean.tolist())
print("运行方差：", bn.running_var.tolist())
print("累计 batch 数：", bn.num_batches_tracked.item())
torch.testing.assert_close(bn.running_mean,
                           torch.tensor([.5, 1.], dtype=torch.float64))
torch.testing.assert_close(bn.running_var,
                           torch.tensor([1.25, 2.75], dtype=torch.float64))

before = {k: v.clone() for k, v in bn.state_dict().items()}
bn.eval()
with torch.no_grad():
    eval_y = bn(x)
print("评估输出：", eval_y.tolist())
assert all(torch.equal(value, bn.state_dict()[key])
           for key, value in before.items())
```

训练前向也放在 `no_grad()` 里，运行均值仍更新，累计 batch 数仍变成 1。可见“不建反向图”并不意味着“没有任何状态变化”。

这个二维例子每列需要不止一个数，才能形成训练用的有效 batch 统计。如果输入只有 `(1,C)`，PyTorch 的训练 BN 会报错；最后一个不足 batch 可能在这里暴露问题。不能为消除报错就随意丢掉验证样本或偷偷切换模式，应先检查数据组织和模型选择。

`BatchNorm1d` 也可以接收 `(N,C,L)`，此时每个特征的统计跨 $N$ 和 $L$ 两个维度计算。若明确设置 `track_running_stats=False`，它不维护这两份运行统计，评估仍使用当前 batch 统计；前面的“评估用缓冲区”结论以默认开启跟踪为前提。

## 换掉同批的邻居，第一条请求会变吗？ {#change-neighbor}

取两条请求组成一批，每行三列依次记录概念、数学、代码关键词的命中数。固定第一条 t1 为 $[2,0,0]$。先让它和 t2 的 $[1,0,0]$ 同批，再把邻居换成 t3 的 $[2,1,0]$。训练模式下的 BatchNorm 沿每一列看同批样本。第一批的首列均值为 1.5，除以样本数求出的方差为 0.25。固定 $\epsilon=10^{-5}$，不加可学习缩放和偏移，t1 第一列的输出约为 $0.5/\sqrt{0.25+\epsilon}=0.99998$。换成 t3 后，首列两个数都是 2，t1 减去均值得到 0。

如果每个请求都沿自己的三列算均值和方差，同伴就无法影响这一行。这样的 **LayerNorm（层归一化）** 在 t1 上用的均值是 $2/3$，方差是 $8/9$。无论选哪位同伴，第一列输出都约为 1.4142。这里计算的位置只有一个；到 Transformer 里，一段文字有多个位置，每个位置都可以这样单独算一行。

在[第四编实验包](/labs/neural-networks/neural-networks-v1.zip)里运行 `python -X utf8 labs/17-training-diagnostics/norm_groups.py`。找两份输出中的 `ln`、`hidden` 和 `delta`。程序先把归一化的三列投影成两列，经过 ReLU，再用第二个投影变回三列。此时可以把三列改变量逐项加到原来的三列，得到 `residual`。若改变量全是零，原输入便原样通过。这种给原表示留一条直接通路的加法叫**残差连接**。接着读[第六编的逐位置前馈网络](../06-transformer/residual-normalization-ffn)，能把归一化、改变量和相加的顺序对应到解码器里。

::: details 为什么不能跳过第二个投影，直接把两列隐藏值加回三列？
两列隐藏坐标属于变换的中间空间。输出要给原来的每一列一个改变量，此例需要从两列映射到三列。第一批和第二批的 t1 都用相同的两个投影，逐行算时，最后相加的结果也相同。
:::

## 一次验证，应该留下什么

验证应留下指标和你主动保存的记录。对于这里的标准层与确定性输入，它不该改变参数、运行统计、下一批训练要用的随机序列，也不该把整个模型一直留在评估模式。

下面临时使用 `eval()+no_grad()`，结束时恢复模式。为避免某个子模块原来就被单独设为评估模式，保存的是**所有子模块**的标记：

```python
import torch
from torch import nn

torch.manual_seed(3)
model = nn.Sequential(
    nn.Linear(1, 4, dtype=torch.float64),
    nn.ReLU(), nn.Dropout(0.25),
    nn.Linear(4, 1, dtype=torch.float64),
)
x = torch.tensor([[.6], [1.2]], dtype=torch.float64)
y = torch.tensor([[.65], [1.25]], dtype=torch.float64)

def validation_mse(model, x, y):
    flags = [(module, module.training) for module in model.modules()]
    try:
        model.eval()
        with torch.no_grad():
            return ((model(x) - y) ** 2).mean().item()
    finally:
        for module, flag in flags:
            module.training = flag

model.train()
rng_before = torch.get_rng_state().clone()
value = validation_mse(model, x, y)
print("验证 MSE：", value)
assert model.training
assert torch.equal(rng_before, torch.get_rng_state())
assert all(parameter.grad is None for parameter in model.parameters())
```

`try/finally` 保证即使验证中途报错，也执行模式恢复。这里直接恢复保存的标记，是针对这些标准模块；自定义模块若在重写的 `train()` 中做额外工作，也需要遵循它自己的模式切换约定。

这个函数不清空已经存在的梯度，而是避免生成新梯度。实际训练中仍由训练循环决定何时 `zero_grad()`。若验证数据加载包含随机增强，或者自定义前向主动写缓存，光有这两行也不能保证验证毫无副作用，需要继续核对相应状态。

假设一段录音有 397 帧，每次只读其中连续的 128 帧。从 0 给帧编号，两次取样分别从编号 74 和 96 开始，送进模型的内容就变了。即使固定取样位置，同伴更长时增加的补行也可能改变结果。排查时先把样本编号、裁切起点和有效长度一起记下，再按[两帧换同伴的实验](/zh-cn/course/16-multimodal/audio-inputs#same-two-frames)分别改变批次宽度和同伴内容。最后数一遍实际评测的编号，别漏掉凑不满一批的样本。

### 连顺序都没打乱，为什么下一次随机数变了？ {#loader-seed}

刚才验证直接收到了两个 Tensor。现在让相同的两条记录先经过加载器。既不打乱数据，也不启动额外进程，只创建迭代器，先别取第一条。

```python
import torch
from torch.utils.data import DataLoader

for separate in (False, True):
    torch.manual_seed(7)
    g = torch.Generator().manual_seed(7) if separate else None
    loader = DataLoader([10, 20], batch_size=2, shuffle=False,
                        num_workers=0, generator=g)
    before = torch.get_rng_state().clone()
    stream = iter(loader)
    print(separate, torch.equal(before, torch.get_rng_state()), next(stream).tolist())
```

<details><summary>两次都读到 [10, 20]，中间一列会相同吗？</summary>

第一行是 `False False [10, 20]`，第二行是 `True True [10, 20]`。第一个布尔值表示有没有另给加载器一台随机数生成器，第二个表示创建迭代器前后，默认生成器的状态是否相同。

在[本课版本的迭代器初始化代码](https://github.com/pytorch/pytorch/blob/v2.8.0/torch/utils/data/dataloader.py#L651-L657)中，找 `_base_seed` 和 `generator=loader.generator`。加载器要抽一个内部种子。没有指定专用生成器时，这次抽取占用了默认随机序列里的位置。训练中下一次 Dropout 也许会因此换一张掩码。

这两轮重设相同种子，只为让试验从同一点出发。训练中途要保留的是[生成器走到的位置](./checkpoints-and-resume#resume-randomness)。

</details>

## 别把两种模式的 loss 硬比

加入 Dropout 后，训练 loss 含随机掩码；验证时掩码关闭。加入 BN 后，两者还可能使用不同统计。训练日志若只记当前 batch，而验证记全部验证样本，数据范围又不同。

因此，“验证 loss 比训练 loss 小”不自动说明数据泄漏，“训练 loss 更大”也不证明正则化改善泛化。想比较拟合差距，可以在相同参数快照下，把训练集和验证集都按 `eval()+no_grad()` 计算，并保持损失分母一致。训练集仍是训练集，换评估模式不会改变数据划分。

判断过拟合要看连续记录：训练集表现继续改善，验证表现是否开始变差，结果对划分和随机种子是否敏感。训练长度、Dropout 概率、L2 系数都应通过验证选择；一再据验证调方案也会适应验证集，测试集仍留给方案确定后的评价。最佳与最后快照的区别见[正则化与早停](../03-math-ml/regularization-and-early-stopping)。

配套 `labs/16-validation-checkpoints` 刻意只跑六步，用来核对状态；不把六个下降的验证数值称为正则化有效的证据。

## 练习

### 1. 保留后变成多少

激活 $h=6$，丢弃概率 $p=0.25$。训练时输出可能是多少？评估时呢？

<details>
<summary>展开解答</summary>

训练时以 0.25 的概率输出 0，以 0.75 的概率输出 $6/0.75=8$。期望为 $0.25\times0+0.75\times8=6$。评估输出 6。不是训练保留时输出 6、评估再乘 0.75。

</details>

### 2. eval 下还能更新参数吗

执行 `model.eval()` 后正常计算 loss、`backward()` 和 `optimizer.step()`。参数会更新吗？Dropout 又怎样？

<details>
<summary>展开解答</summary>

参数可能更新。比如标量权重为 1，当前梯度为 8，交给没有动量和衰减的 SGD，学习率 0.1 时会变成 0.2。即使保留同一条求导路径，把学习率改成 0，权重也会停在 1。还要检查优化器是否管理这个参数。标准 Dropout 在评估模式下直接传回输入，既不随机丢弃，也不阻止求导。可以接着做[第 412 课的排错练习](./debugging-a-training-loop#which-weight)。

</details>

### 3. 两种方差的分母

一个特征的 batch 值为 $[2,4,6]$。求均值、BN 前向方差、用于更新 running_var 的本批方差。

<details>
<summary>展开解答</summary>

均值为 4，离差平方和为 $4+0+4=8$。前向方差除以 $N=3$，得到 $8/3$；运行统计使用的本批无偏方差除以 $N-1=2$，得到 4。两者来自同一批数据，区别是估计口径。

</details>

### 4. 再更新一次运行均值

旧运行均值为 2，新批均值为 10，BN momentum 为 0.1。新值是多少？设为 1 呢？

<details>
<summary>展开解答</summary>

新值为 $0.9\times2+0.1\times10=2.8$。设为 1 时完全使用当前批均值 10，不保留旧均值。BN 的 momentum 越大，单个新批影响越大；不能套用 SGD 梯度动量的解释。

</details>

### 5. 不反传，为什么模型还变了

验证只写 `with torch.no_grad(): prediction = model(x)`。模型含训练模式的 Dropout 与默认 BN。哪些东西仍可能改变？

<details>
<summary>展开解答</summary>

Dropout 仍抽掩码，推进 RNG 状态；BN 仍更新运行均值、方差与计数。参数不会因此接受梯度更新，但预测行为和未来轨迹仍可能受影响。应按验证目的切换 eval，再关闭梯度记录，最后恢复原模式；随机数据变换也需单独检查。

</details>

### 6. 训练 loss 更高就代表泛化更好吗

训练 batch loss 为 0.8，验证集 loss 为 0.5；训练开启 Dropout。能据此证明没过拟合吗？

<details>
<summary>展开解答</summary>

不能。数据不同，训练有掩码，参数时点也可能不同。应在相同快照、相同 eval 模式和平均口径下分别评价训练集与验证集，并看多次记录。即使这时两者接近，也不能靠两个数证明所有未来输入都能泛化。

</details>
