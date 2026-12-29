---
id: course-residual-normalization-ffn
title: 读完上下文以后：残差、归一化与前馈网络
description: 从三维向量手算 LayerNorm 和 RMSNorm，解释残差的梯度路径、Pre-Norm 与 Post-Norm 的区别，以及逐位置 FFN 和门控变体。
kind: course
part: 第六编 · Transformer 的形成与实现
order: 605
prerequisites:
  - id: course-positional-information
    title: 位置信息
    link: ./positional-information
  - id: course-activations-initialization
    title: 激活函数与初始化
    link: /zh-cn/course/04-neural-networks/activations-and-initialization
  - id: course-torch-autograd
    title: 自动求导
    link: /zh-cn/course/04-neural-networks/autograd
related:
  - course-decoder-block
  - course-validation-modes-regularization
  - paper-gpt-2018
  - paper-gpt-2
goals:
  - 手算每个token内部的LayerNorm与RMSNorm并选对归一化轴
  - 解释残差为何提供直接梯度路径以及它的保证边界
  - 按计算顺序区分Pre-Norm和Post-Norm
  - 核算FFN和SwiGLU的形状与参数预算
code: labs/28-transformer-block/decoder.py
sources:
  - title: Layer Normalization
    url: https://arxiv.org/pdf/1607.06450v1
    version: v1，第3节、公式3—4
  - title: Root Mean Square Layer Normalization
    url: https://arxiv.org/pdf/1910.07467v1
    version: v1，第3—4.1节；工程eps另见PyTorch实现约定
  - title: Identity Mappings in Deep Residual Networks
    url: https://arxiv.org/pdf/1603.05027v3
    version: v3，第2节、公式3—5
  - title: On Layer Normalization in the Transformer Architecture
    url: https://arxiv.org/pdf/2002.04745v1
    version: v1，图1、表1、第3.3节初始化假设
  - title: GLU Variants Improve Transformer
    url: https://arxiv.org/pdf/2002.05202v1
    version: v1，第1—3节、公式6和表1
  - title: PyTorch LayerNorm与RMSNorm
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.LayerNorm.html
    version: 2.8；方差分母、归一化轴及eps
---

# 读完上下文以后：残差、归一化与前馈网络

注意力已经把前文的信息读到了当前位置。比如“我学 AI”中“学”的向量，会混入“我”和“学”对应的值向量。接下来还有三个问题：原先的表示要不要保留？向量中的数值很大或很小时，下一步怎样处理？读到的信息又怎样组合成新的特征？

这一章把三种运算接进来：**残差连接**把修改量加回原表示，**归一化**调整送入下一段计算的数值，**前馈网络**在每个位置重新组合特征。它们都不会改变序列的长度，因而可以与注意力一起重复堆叠。

先看一条主线。设输入 $X$ 的形状为 $[B,T,C]$，分别表示批大小、位置数和每个位置的特征数。一种常见的 block 写法是：

$$
U=X+\operatorname{Attention}(\operatorname{LN}_1(X))
$$

$$
Y=U+\operatorname{FFN}(\operatorname{LN}_2(U))
$$

这里的 Attention 已包含多头拼接和输出投影；LN 是 LayerNorm 的缩写。两次加法两边都是 $[B,T,C]$。先把这些名字暂时当作函数，下面逐个打开。

## 保留原表示，再加一份修改量

假设一个位置原来的向量是 `[1, 2, 3]`，某个子网络算出 `[0.2, -0.1, 0.4]`。直接替换会得到后者；残差连接则得到 `[1.2, 1.9, 3.4]`：

$$
y=x+F(x)
$$

$F$ 是一个可训练的子网络，可以是注意力，也可以是前馈网络。这里的“修改量”只是一种理解计算的方式：训练并没有要求它永远很小。$F(x)$ 也可能抵消 $x$ 的一部分。

这次相加不拼接特征，也不增加宽度。若输入宽度为 8，子网络输出就得能与这 8 个数逐项相加。后面 FFN 可以先扩到 32 维，但在加回去之前要投影回 8 维。

残差还改变了梯度的走法。先用标量看：

$$
\frac{dy}{dx}=1+F'(x)
$$

$$
\frac{dL}{dx}=\frac{dL}{dy}\,[1+F'(x)]
$$

$L$ 是最终损失。中括号中的 1 来自直接相加的那条路，另一个量来自 $F$。前面学过[计算图中的多路梯度相加](/zh-cn/course/04-neural-networks/autograd)，这里正是它的应用。

如果 $F'(x)=0$，这条直接路径仍能传回梯度。如果 $F'(x)=-1$，两条路却恰好抵消。所以“有残差”不等于“总梯度至少为 1”，更不等于任意深度都能稳定训练。

向量情形只是把标量导数换成描述各维依赖的矩阵：

$$
J_y=I+J_F
$$

$I$ 是单位矩阵，$J_F$ 的第 $i,j$ 项是 $F$ 的第 $i$ 个输出对第 $j$ 个输入的导数。残差给出了直接路径；子网络、初始化和优化器仍影响总梯度。[残差原论文第2节](https://arxiv.org/pdf/1603.05027v3)讨论的直接路径还要求跳过的分支为恒等映射，并注意加法后是否另接非线性。

如果保留四份旧表示，每份都能分一点给别的路，怎样检查总量有没有变？先借[两份记录的例子](/zh-cn/papers/mhc#_1-先让两份记录交换一点内容)手算一次交换，再到[有限轮归一化实验](/zh-cn/labs/mhc-mixing#_3-二十轮后检查两边的和)同时核行和、列和。只核行和，能漏掉所有输出都偏爱同一路输入的情况。

## 把一行 `[1, 2, 3]` 归一化

“归一化”首先要说清楚：拿哪些数算平均值？

在这里，每个 token 有自己的 $C$ 个特征。LayerNorm 对**这个位置内部的特征**计算均值和方差。取一行 $x=[1,2,3]$：

$$
\mu=\frac{1+2+3}{3}=2
$$

$$
\begin{aligned}
v&=\frac{(1-2)^2+(2-2)^2+(3-2)^2}{3}\\
 &=\frac23
\end{aligned}
$$

这里除以 3，不是统计样本方差中常见的 2。我们要规范化当前这三个数，PyTorch 的 LayerNorm 对应 `correction=0` 的方差。

先忽略可训练参数，标准化结果为：

$$
\hat x_i=\frac{x_i-\mu}{\sqrt{v+\epsilon}}
$$

下标 $i$ 指特征位置；$\epsilon$ 是人为设置的小正数，读作 epsilon，用来避免分母为零。在本实验里取 $10^{-5}$，得到：

```text
[-1.224735686, 0, 1.224735686]
```

`eps` 加在平方根**里面**。`sqrt(v) + eps` 是另一个公式。如果原来三个数相同，中心化后的分子全是零，加入 `eps` 后结果就是零，不会计算 `0/0`。

完整 LayerNorm 还给每个特征准备了缩放量 $\gamma_i$ 和偏移量 $\beta_i$：

$$
\operatorname{LN}(x)_i=\gamma_i\hat x_i+\beta_i
$$

它们是可训练参数，默认初始化为 1 和 0。例如第三个特征的 $\gamma_3=2,\beta_3=-1$，这一维输出约为 $1.449471372$。因此 LayerNorm 的最终输出不一定均值为零、方差为一；就算暂时没有这组仿射参数，由于 `eps`，上面的标准化方差也是约 `0.999985000`。

下面这段程序可以独立运行：

```python
import torch
from torch import nn

x = torch.tensor([1., 2., 3.], dtype=torch.float64)
eps = 1e-5
mean = x.mean()
variance = ((x - mean) ** 2).mean()
manual = (x - mean) / torch.sqrt(variance + eps)
layer = nn.LayerNorm(3, eps=eps).double()
print(manual.tolist())
torch.testing.assert_close(manual, layer(x))
```

LayerNorm 的均值和方差由当前输入计算，不是两个可训练参数。$\gamma,\beta$ 才会随优化器更新。它也不维护 BatchNorm 那样的 running mean；在参数和输入相同时，切换 `train()`、`eval()` 不会让 LayerNorm 换一套统计量。[PyTorch 2.8 的接口说明](https://docs.pytorch.org/docs/2.8/generated/torch.nn.LayerNorm.html)明确了这几项约定。

### 为什么方差会从 1 变成接近 1.5？ {#variance-divisor}

把这几行加到上一段程序末尾，一起运行。`layer` 和 `x` 都沿用上面的定义。保持刚才的三个输出不动，换一种办法查它们的方差。

```python
y = layer(x)
print(round(y.var(correction=0).item(), 6))
print(round(y.var().item(), 6))
```

第一行是 0.999985，第二行是 1.499978。第二次检查并没有动过网络参数。先问一个更小的问题，两个检查各把同一份平方和除以几？

<details class="check-question"><summary>把第二个结果乘以 2/3，能对回第一个吗？</summary>

能，记得用打印前的数。先令 $S$ 表示三个输出各自减去平均数后，平方再相加得到的总和。第一行算 $S/3$，第二行用 [`torch.var` 的默认设置](https://docs.pytorch.org/docs/2.9/generated/torch.var.html)算 $S/2$。所以第二行是第一行的 $3/2$ 倍。若这里只有六个特征，倍数就变成 $6/5$。

回头看原始输入。三个数的平方偏差和是 2，除以 3 得 $2/3$。加上 $10^{-5}$ 再开方做归一化，因此输出按三个特征计算的方差为

$$
\frac{2/3}{2/3+10^{-5}}.
$$

这说明了它为何略小于 1。第二次检查与第一次相差近一半，原因在分母。把 `eps` 调小也消不掉这个倍数。

</details>

再换成一行三个 2。使用默认的缩放和偏移，归一化后整行都是零。两种算法的方差都为零，这时不能拿它们相除来判断采用了哪种约定。

对照两份实现时，先把输入行、统计轴和分母写全。下一课[检查前馈分支](/zh-cn/course/06-transformer/decoder-block#count-dropout-calls)也会用同一个办法，沿着一个数查它实际经过了几次运算。

## 轴选错了，后文会从另一条路漏进来

对 $[B,T,C]$ 使用 `nn.LayerNorm(C)`，会为每个 $[b,t]$ 单独算一组均值和方差。同一个 token 的特征共享这组统计量；不同 token 各算各的。可训练的 $\gamma,\beta$ 则只有 $C$ 维，在所有位置与样本之间共用。

假设只有一条序列、两个位置：

```text
位置0：[1, 2, 3]
位置1：[4, 5, 6]
```

把位置 1 的最后一个数改成 60，正确的 `LayerNorm(3)` 不会改变位置 0 的结果。

如果写成 `LayerNorm((2, 3))`，统计范围就变成两个位置的全部 6 个数。位置 0 的分子或分母随位置 1 改变了。Lab 28 中，这次错误操作让位置 0 输出的最大绝对变化达到约 `0.923480767`。

先不看输出，只算位置 0 用到的均值。正确的做法两次都得到 2。跨位置统计时，六个数的和从 21 变成 75，均值从 3.5 变成 12.5。位置 0 的第一个特征明明还是 1，减去均值后却从 −2.5 变成 −11.5。到这一步就能定位泄漏，连注意力的分数都还没算。

这样的归一化接在因果注意力前，位置 0 便能通过自己的表示间接接触位置 1。注意力遮罩只限制注意力的读取范围，修复不了上游已经混进去的未来信息。检查自回归模型，必须沿着全部计算路径检查依赖。

[第四编介绍的 BatchNorm](/zh-cn/course/04-neural-networks/validation-modes-and-regularization)通常沿批次等维度统计同一通道；这里的 LayerNorm 沿当前位置的特征维统计。两者的区别主要在统计范围，不能只看名字里都有 Norm。

## RMSNorm：用均方根控制尺度

另一种常用做法省去减均值：先将一行数平方，求平均，再开平方。这就是均方根，root mean square。

$$
r=\sqrt{\frac1C\sum_{i=1}^{C}x_i^2+\epsilon}
$$

$$
\operatorname{RMSNorm}(x)_i=\gamma_i\frac{x_i}{r}
$$

对 `[1, 2, 3]`，平方和为 14，均方为 $14/3$。仍取 `eps=1e-5`、$\gamma_i=1$，结果约为：

```text
[0.462909554, 0.925819108, 1.388728662]
```

三个数仍全为正，均值也不为零。RMSNorm 做了缩放，没有中心化。

我们可以通过一次平移区分两者。把输入每个数都加 10，变成 `[11, 12, 13]`：LayerNorm 减掉新均值以后，结果保持不变；RMSNorm 则约为 `[0.914552061, 0.997693157, 1.080834254]`。这是真实的函数差异，不能把它们当成可随意交换的同一层。

常见的 RMSNorm 实现只保留 $\gamma$，没有 $\beta$。宽度为 $C$ 时，它通常有 $C$ 个参数；同时保留缩放和偏移的 LayerNorm 有 $2C$ 个。读具体架构时，还要看偏移是否关闭。

RMSNorm 的原论文从去掉中心化分析开销和不变性。本章采用带 `eps` 的工程公式：忽略 `eps` 且按正数缩放时，输入整体放大可被分母抵消；保留有限 `eps` 时通常只是近似抵消，负数缩放还会改变符号。论文中的理想化公式和代码的数值保护要分开看。[RMSNorm 原论文第4节](https://arxiv.org/pdf/1910.07467v1)

`nn.RMSNorm(3, eps=1e-5)` 能复算上面的数值。注意 [PyTorch 2.8 的 RMSNorm](https://docs.pytorch.org/docs/2.8/generated/torch.nn.RMSNorm.html)默认 `eps=None` 时取输入数据类型的机器精度，不与 LayerNorm 默认值自动相同。对照两种运算时，应显式固定 `eps`。至于省掉中心化在实际模型里能快多少，需要结合实现与硬件测量，不能由参数少了几个直接推出。

## 归一化放在相加前，还是相加后

现在回到开头的 block。**Pre-Norm** 把归一化放在子网络入口：

$$
U=X+\operatorname{Attention}(\operatorname{LN}_1(X))
$$

$$
Y=U+\operatorname{FFN}(\operatorname{LN}_2(U))
$$

在这两次残差加法中，直接传过来的 $X$ 和 $U$ 没有先被相应的 LN 改写。它们是持续传递的主表示；归一化后的版本供子网络计算修改量。

**Post-Norm** 则先算子网络、相加，再对相加结果归一化：

$$
U=\operatorname{LN}_1(X+\operatorname{Attention}(X))
$$

$$
Y=\operatorname{LN}_2(U+\operatorname{FFN}(U))
$$

这里所有通向下一层的信号都经过这次 LN。只有移动几个函数的位置，计算图已经不同。

做一个不用训练的判断：把 Attention 和 FFN 的输出都固定为零。Pre-Norm block 得到 $Y=X$；Post-Norm block 得到 $Y=\operatorname{LN}_2(\operatorname{LN}_1(X))$，一般不等于原输入。Lab 28 对一组 8 维输入实际算出的最大差异分别为 `0` 与约 `2.527518`。

这个小实验检查了两种结构的计算差异，不能据此宣布哪种训练效果更好。[Xiong 等人的研究](https://arxiv.org/pdf/2002.04745v1)进一步分析了特定初始化条件下的梯度尺度；其理论简化包含单头注意力、初始化为零的 Q/K 投影等条件。把“在该条件下更容易控制初始化梯度”推广成“Pre-Norm 总能去掉 warmup”，就超出了结论范围。

接下来实现的模型选择 Pre-Norm，并在全部 block 后再接一个最终 LayerNorm。这与被分析的 Pre-Norm 结构一致。最终归一化作用于输出端，不会让每一个 block 内的残差路径变成 Post-Norm。

## FFN 在一个位置里做什么

注意力主要在位置之间汇集信息。FFN 则拿每个位置汇集后的向量，分别通过同一套小网络：

$$
h=\phi(xW_1+b_1)
$$

$$
y=hW_2+b_2
$$

$x$ 是一个 $C$ 维行向量，$W_1$ 的形状为 $[C,M]$，得到 $M$ 维中间表示。$\phi$ 是逐元素激活函数。$W_2$ 的形状为 $[M,C]$，把宽度投回 $C$，以便接残差。$b_1,b_2$ 分别有 $M,C$ 个数。

例如 $C=8,M=32$，整批输入经历：

```text
[B,T,8] → Linear → [B,T,32] → GELU → [B,T,32]
        → Linear → [B,T,8]
```

中间宽度变大，时间维 $T$ 保持不变。位置 0 和位置 1 使用同一组 $W_1,W_2,b_1,b_2$；不是每个位置各拥有一套参数。因此无论处理 4 个位置还是 8 个位置，FFN 参数数目都是：

$$
\begin{aligned}
P_{\mathrm{FFN}}&=CM+M+MC+C\\
&=2CM+M+C
\end{aligned}
$$

代入得到 $2\times8\times32+32+8=552$。

“逐位置”指这个子层自身不读取别的位置。它收到的 $x$ 已经过注意力，包含上下文信息，所以 FFN 的输出仍可以依赖前文。假如两个位置的输入向量完全相同，在没有随机 dropout 的条件下，FFN 的输出也相同。

为什么两层线性变换之间要放激活？如果去掉 $\phi$：

$$
y=x(W_1W_2)+(b_1W_2+b_2)
$$

它仍只是一次仿射变换。非线性让中间特征的组合不必服从这个限制。这只是在分析 FFN；整个 Transformer 还有 softmax 与归一化，不能由此说“去掉 FFN 的激活，整个模型就线性了”。

原始 Transformer 使用 ReLU，本实验使用 GELU。GELU 的公式和导数已在[激活函数一章](/zh-cn/course/04-neural-networks/activations-and-initialization)推导；这里显式采用 `approximate="none"`，方便与标量公式核对。

## SwiGLU：多开一条支路，再逐项相乘

读现代模型配置时，还会遇到 SwiGLU。先忽略偏移量，写成三个小步骤：

$$
g=\operatorname{SiLU}(xW_g),\qquad u=xW_u
$$

$$
y=(g\odot u)W_d
$$

$W_g,W_u$ 都把 $C$ 维投到 $M$ 维，$W_d$ 再投回 $C$。$\odot$ 表示两个等长向量逐项相乘，不是矩阵乘法。SiLU 的定义是：

$$
\operatorname{SiLU}(z)=z\,\sigma(z),\qquad
\sigma(z)=\frac1{1+e^{-z}}
$$

门控支路 $g$ 调节另一支路 $u$ 的各项贡献。不过 $g$ 不是概率：SiLU 可以为负，也可以大于 1，不能把它简单理解成“打开多少百分比”。

三块无偏移矩阵共有 $3CM$ 个参数；两块无偏移普通 FFN 矩阵共有 $2CM$ 个。如果中间宽度完全相同，SwiGLU 的这部分参数会更多。为控制预算，可以把门控 FFN 的中间宽度设为原来的约 $2/3$。例如 $C=6$，普通 FFN 用 $M=24$，门控版本用 $M=16$，两者都是 288 个矩阵参数。

[GLU 变体论文](https://arxiv.org/pdf/2002.05202v1)就是在匹配参数与主要计算预算的条件下比较这些结构。它使用的是 T5 式去噪任务及下游微调，不是这两条中文序列的实验。它支持“门控 FFN 是值得研究的结构选择”，并没有证明每个任务上 SwiGLU 都优于其他激活。Lab 28 的完整解码器仍保留普通 GELU FFN，让第一次组装模型时容易对应每一行代码。

## 自己复算和排查

Lab 28 的 `decoder.py` 包含上述归一化算术以及下一章的完整模型。使用[第六编实验包](/labs/transformer-basics/transformer-basics.zip)和第四编的 PyTorch 环境，在解压后包含 `labs` 的目录运行：

```bash
python labs/28-transformer-block/decoder.py --out labs/28-transformer-block/runs/first
python labs/28-transformer-block/check_examples.py
```

环境安装见同目录 `README.md`。运行会写出 `report.json`。先检查三个简单事实：`layernorm` 与手算一致；`wrong_time_axis_past_difference` 明显大于零；把两个修改分支置零后，Pre-Norm block 的输出与输入相同。

若结果不合预期，先查统计轴与 `eps` 的位置，再查可训练仿射参数。对残差则查相加两边的形状，以及归一化到底包在哪一层函数外面。只在结构图上写一个“Add & Norm”，常常不足以判断实际运算顺序。

## 练习

### 1. 为什么这里不是除以 $C-1$

对 `[0, 2]`、`eps=3`、$\gamma=1,\beta=0$，手算 LayerNorm；如果把 `eps` 放在平方根外，会变成什么？

<details><summary>展开解答</summary>

均值为 1，方差按两个特征求平均，为 $[(-1)^2+1^2]/2=1$。分母是 $\sqrt{1+3}=2$，输出 `[-0.5, 0.5]`。误写成 $\sqrt1+3$ 会得到 `[-0.25, 0.25]`。LayerNorm 在规范化当前特征，不是在用样本估计另一个总体的无偏方差，因此按 $C$ 除。

</details>

### 2. 哪些量是参数，哪些量临时计算

输入形状为 `[2, 4, 8]`，采用 `LayerNorm(8)`。有多少组均值和方差、多少个可训练参数？换成 `RMSNorm(8)` 呢？

<details><summary>展开解答</summary>

LayerNorm 为 $2\times4=8$ 个位置各算一组均值与方差，合计 8 个均值和 8 个方差；默认 $\gamma,\beta$ 各 8 个，参数合计 16。每组统计量来自当前输入，不进入参数表。常见的无偏移 RMSNorm 为每个位置算一个均方根，共 8 个；只学习 8 个缩放量。批大小或长度变化会改变计算的统计量个数，不改变这两层的参数数目。

</details>

### 3. 因果遮罩为什么救不了错误归一化

注意力已经屏蔽全部未来位置，但它的输入先经过 `LayerNorm((T,C))`。这能用于正常的下一 token 预测吗？

<details><summary>展开解答</summary>

按这种写法，当前位置的归一化统计量会读取未来 token 的特征。未来内容已经进入当前向量，再屏蔽注意力中的未来列也无济于事。应对每个位置使用 `LayerNorm(C)`。可以固定前缀、修改后缀，检查此前输出是否变化；Lab 28 的错误轴反例就是这个检查。

</details>

### 4. 残差是否保证梯度不小于 1

设 $y=x+ax$，分别取 $a=0.2$ 和 $a=-1$。再想一想，把归一化放在相加外面会多经过什么导数。

<details><summary>展开解答</summary>

导数为 $1+a$，两种情况分别得到 1.2 和 0。残差提供了系数为 1 的直接项，但总导数还会受另一项影响。若在向量相加外面再接 LayerNorm，梯度还要经过 LayerNorm 的 Jacobian。不能仅凭图上存在跳线，就把整个 block 当成恒等梯度。

</details>

### 5. 一套 FFN 为什么能处理不同长度

宽度 $C=6$、中间宽度 $M=24$ 的普通 FFN，两层都带偏移。它有多少参数？把序列从 4 个 token 加长到 40 个，会怎样？

<details><summary>展开解答</summary>

矩阵参数 $2\times6\times24=288$，偏移为 $24+6=30$，共 318。不同位置复用同一套网络，参数仍为 318；要处理的位置多了十倍，这个 FFN 的前向运算量和中间激活数量也相应增加。这里没有把注意力的 $T\times T$ 分数表混进 FFN 的计数。

</details>

### 6. 怎样公平比较 SwiGLU 的预算

普通 FFN 和 SwiGLU 都无偏移，输入宽度为 6。普通版本中间宽度为 24，SwiGLU 也用 24，参数一样吗？怎样调整为一样？

<details><summary>展开解答</summary>

普通版本为 $2\times6\times24=288$，SwiGLU 为 $3\times6\times24=432$。把 SwiGLU 中间宽度改为 16，就得到 $3\times6\times16=288$。这匹配矩阵参数数量；实际运行时间还受逐项乘法、激活函数与实现影响。不能把参数相同直接写成硬件延迟也相同。

</details>
