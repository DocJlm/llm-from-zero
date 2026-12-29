---
id: course-activations-initialization
title: 激活与初始化：信号为什么越传越小，或越传越大
description: 从链式法则和手算的对称单元出发，解释 ReLU、GELU、饱和与死单元，推导有前提的初始化尺度，并运行固定随机方向的六层小实验。
kind: course
part: 第四编 · 神经网络与 PyTorch
order: 405
prerequisites:
  - id: course-torch-modules-parameters
    title: 把权重放进模型：Module、Linear 与参数注册
    link: ./modules-and-parameters
related:
  - course-two-layer-representations
  - course-chain-rule-computation-graphs
goals:
  - 用局部导数解释梯度经过多层时的缩小与放大
  - 区分 ReLU 的零区间与平滑激活的行为
  - 在明确假设下推导 fan-in 与初始化二阶矩的关系
  - 区分 Linear 默认初始化和面向 ReLU 的 Kaiming 初始化
  - 将实际随机实验限制在它能支持的结论内
sources:
  - title: torch.nn.init
    url: https://docs.pytorch.org/docs/2.8/nn.init.html
    version: PyTorch 2.8，no_grad、gain、Xavier 与 Kaiming 小节
  - title: Linear
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.Linear.html
    version: PyTorch 2.8，初始化说明及已安装版本 reset_parameters 源码
  - title: GELU
    url: https://docs.pytorch.org/docs/2.8/generated/torch.nn.GELU.html
    version: PyTorch 2.8，公式、approximate 参数及形状说明
---

# 激活与初始化：信号为什么越传越小，或越传越大

401 里，我们专门挑了一组权重，让两层网络表达出 XOR。真正训练时，一般不知道哪组权重有效，要从一组初始数值出发，再用数据调整。

但起点也有讲究。如果第一层输出已经非常大，后续计算可能进入导数很小的区域；如果每经过一层都缩小十倍，前面层收到的梯度也可能小到难以更新。这里先不谈复杂模型，检查一次前向和一次反传发生了什么。

## 多乘几次，差别就出来了

设一条计算路径连续经过十次 `乘以 0.5`。输入变化传到末尾时，被缩小为原来的：

$$
0.5^{10}=\frac{1}{1024}.
$$

沿同一路径求导，也会乘上这十个 0.5。若每次乘以 2，则结果是 $2^{10}=1024$。这就是链式法则里连乘的直接后果。

神经网络的一层更像：

$$
z=wh+b,\qquad a=f(z).
$$

其中 $h$ 是输入，$w,b$ 是参数，$f$ 是激活函数。它对输入的局部导数为：

$$
\frac{\mathrm da}{\mathrm dh}=f'(z)w.
$$

因此不只权重的大小重要，激活函数在当前位置的斜率也重要。**梯度消失**指一些需要学习的参数收到的梯度很小；**梯度爆炸**指梯度幅度很大，可能导致更新过猛或数值溢出。

上面的十次乘法只是单一路径的示意。在多维网络里，梯度经过矩阵乘法，还有许多路径相加，不能只取每层一个数字就断言整个网络怎样变化。它足以说明为什么“多加几层”不是无代价的。

## sigmoid 的两端很平，ReLU 的负半边直接为零

二分类里用过：

$$
\begin{aligned}
\sigma(z)&=\frac{1}{1+e^{-z}},\\
\sigma'(z)&=\sigma(z)(1-\sigma(z)).
\end{aligned}
$$

$z=0$ 时导数是 0.25；$z=8$ 时输出约为 0.999665，导数只有 0.000335。输入继续增加，输出几乎不变。这种输出接近边界、导数很小的状态叫**饱和**。

这里讨论的是 sigmoid 自身的局部斜率。310 已推导过，sigmoid 与二分类交叉熵合起来，对 logit 的梯度是 $\sigma(z)-y$；当预测十分自信却预测错时，这个梯度并不小。不能只看某个局部导数，就跳过整条损失计算路径的其他因子。

另一种激活是双曲正切：

$$
\begin{aligned}
\tanh(z)&=\frac{e^z-e^{-z}}{e^z+e^{-z}},\\
\tanh'(z)&=1-\tanh^2(z).
\end{aligned}
$$

它的输出在 $-1$ 到 1 之间，零点导数为 1，但两端同样会变平。数学上能写这个指数公式，不等于程序应对很大的 $z$ 手写两个指数相减；实际直接使用库提供的 `torch.tanh`。

ReLU 已在 401 出现：

$$
\operatorname{ReLU}(z)=\max(0,z).
$$

正半边斜率为 1，不会因正输入越来越大而饱和。负半边输出和导数均为 0。零点数学上不可导，本书使用的 PyTorch 实现取该点反传值为 0。

这也会造成问题。假设某个单元对当前所有训练输入都得到负的 $z$，那么损失经这条激活路径传回它的梯度就全部为零。这样的情形常被称为 **ReLU 死单元**。

例如 $x$ 只有 1 和 2，$w=0,b=-1$，两条 $z$ 都是 $-1$。即使希望输出为 1，平方损失也无法通过这段 ReLU 路径给 $w,b$ 非零梯度。这里没有其他路径或外力更新这些参数；若输入范围改变、其他共享路径改变参数，状况可能不同。“这批输入全是零输出”不等于已经证明它永远不会恢复。

## GELU 不会把所有负数切成零

GELU 是高斯误差线性单元（Gaussian Error Linear Unit）的缩写，常用于神经网络中的隐藏变换。它的精确形式是：

$$
\operatorname{GELU}(z)=z\Phi(z).
$$

$\Phi(z)$ 是标准正态分布的累积分布函数，即一个均值为 0、方差为 1 的正态随机变量不超过 $z$ 的概率。这里用的是这个确定的函数值，**并没有在每次前向时随机决定保留还是丢弃输入**。

因为 $\Phi(0)=0.5$，GELU 零点附近的斜率为 0.5；当 $z=1$，输出约 0.841345；当 $z=-1$，输出约 $-0.158655$。它允许一些小的负输出。

如果把标准正态密度记为 $\phi(z)$，用乘法求导可得：

$$
\operatorname{GELU}'(z)=\Phi(z)+z\phi(z).
$$

它不是“导数永远在 0 与 1 之间”的函数：例如 $z=-1$ 时导数约 $-0.083315$，$z=1$ 时约为 1.083315。很负的输入仍可能有很小的导数，所以平滑激活也没有保证所有位置都容易训练。

把四种函数在同一组数上实际算一次：

```python
import torch
from torch import nn

values = [-8., -2., -1., 0., 1., 2., 8.]
functions = [
    ("sigmoid", torch.sigmoid),
    ("tanh", torch.tanh),
    ("relu", torch.relu),
    ("gelu", nn.GELU(approximate="none")),
]
for name, function in functions:
    z = torch.tensor(values, dtype=torch.float64, requires_grad=True)
    output = function(z)
    output.sum().backward()
    print(name)
    print("  输出：", [round(v, 6) for v in output.detach().tolist()])
    print("  导数：", [round(v, 6) for v in z.grad.tolist()])
```

每个输出只依赖同位置的输入，因此对所有输出求和再反传，得到的就是每个位置的局部导数。这里的求和是检查函数的工具，不是实际任务的训练损失。

代码明确选 `approximate="none"`。PyTorch 也提供 `"tanh"` 近似形式；两种实现的公式不同，复现模型配置时应照实指定。定义及选项见 [GELU 官方文档](https://docs.pytorch.org/docs/2.8/generated/torch.nn.GELU.html)。

## 为什么不能把一排隐藏单元都设成相同的值

看两个完全相同的隐藏单元。都接收 $x=1$，都设 $w=1,b=0$，激活为 ReLU，输出层给它们的权重也都为 1，输出层不带偏置：

$$
\hat y=\operatorname{ReLU}(1)+\operatorname{ReLU}(1)=2.
$$

若目标为 0，损失 $L=(\hat y-0)^2=4$。每个隐藏权重的梯度都是：

$$
\frac{\partial L}{\partial w_j}
=2\hat y\times1\times1\times x=4.
$$

两个单元收到相同更新，下一步仍然一样。只把它们各自的输入权重按学习率 0.1 改一下，两者都从 1 变成 0.6。完整对称网络里，其余对应参数的梯度也相同；在相同确定性更新下，这种对称关系会保持。

本来想让两个单元学不同特征，结果它们一直做同一件事。**随机初始化的一项作用是打破这样的对称性**。重点是不同单元不应拥有完全相同、又得到完全相同更新的配置，不是“用了随机数就一定能学好”。

偏置初始化为零通常可以：当不同单元的权重已经不同，并不因此恢复全部对称。一个没有隐藏层的线性回归也可以从 $w=b=0$ 开始，正如 309 中所做。问题来自具体网络的重复结构，不能把“所有参数不能为零”当成无条件口令。

## 一个输出加了多少项：fan-in 的含义

假设一层某个输出在激活前为：

$$
z=\sum_{j=1}^{n}w_jh_j.
$$

这里没有偏置。$n$ 是接到这个输出上的输入数，称为 **fan-in（扇入数）**。例如 `Linear(64, 32)` 的每个输出汇总 64 个输入，所以 fan-in 是 64，fan-out（扇出数）是 32。

先明确这段初始化推导的假设：

- 新层的随机权重相互独立，均值为零，方差同为 $s^2$。
- 这些权重与送进这一层的 $h$ 独立；这是初始化时考虑随机新权重的假设。
- 每个输入分量的二阶矩相同，记为 $q=\mathbb E[h_j^2]$。

符号 $\mathbb E$ 表示对所考虑的随机分布取平均。二阶矩是“先平方再平均”。它与方差的关系为：

$$
\operatorname{Var}(h)=\mathbb E[h^2]-(\mathbb E[h])^2.
$$

只有均值为零时，两者才相同。ReLU 输出通常是非负且均值大于零，不能把它的二阶矩直接当方差。

展开 $z^2$，既有每项自己的平方，也有不同项相乘：

$$
\begin{aligned}
\mathbb E[z^2]
&=\sum_j\mathbb E[w_j^2h_j^2]\\
&\quad+\sum_{j\ne k}\mathbb E[w_jw_kh_jh_k].
\end{aligned}
$$

独立零均值权重使交叉项为零；权重与输入独立使同一项可以拆开。于是：

$$
\begin{aligned}
\mathbb E[z]&=0,\\
\mathbb E[z^2]
&=\sum_{j=1}^{n}\mathbb E[w_j^2]\mathbb E[h_j^2]\\
&=ns^2q.
\end{aligned}
$$

这一步不需要声称所有 $h_j$ 都彼此独立，但需要上述新权重之间、权重与输入之间的条件；训练后这些条件通常不再严格成立。

若没有激活，希望输入输出尺度相近，一个出发点是 $s^2=1/n$。输入项越多，每项权重的典型幅度就应更小，而不是无论有 2 项还是 2 万项都抽同样大的权重。

## ReLU 为什么多出一个 2

再假设 $z$ 的分布关于零对称。把负半边截成零，平方的平均值会保留一半：

$$
\begin{aligned}
a&=\operatorname{ReLU}(z),\\
\mathbb E[a^2]&=\frac12\mathbb E[z^2]\\
&=\frac12ns^2q.
\end{aligned}
$$

希望这一层的输出二阶矩接近输入的 $q$，便得到：

$$
s^2=\frac{2}{n},\qquad s=\sqrt{\frac{2}{n}}.
$$

这里 $s$ 是权重分布的标准差，不是均值，也不是每个权重都等于它。用零均值正态分布按这个标准差抽样，是面向 ReLU 的一种 **Kaiming（也称 He）初始化**。

PyTorch 提供 `nn.init.kaiming_normal_(weight, mode="fan_in", nonlinearity="relu")`。对于 `Linear` 的“输出 × 输入”权重布局，它会按相应 fan-in 计算尺度。若你自己保存的是 `X @ W` 的“输入 × 输出”权重，不能不检查方向就传进去。初始化 API 还区分了以输入数或输出数为依据的模式。[官方初始化文档](https://docs.pytorch.org/docs/2.8/nn.init.html#torch.nn.init.kaiming_normal_)给出了公式和方向约定。

这个推导保持的是初始化分布下的平均尺度，不是保证每个单元、每层样本、每条反向路径都一样大。网络宽度变化、输入分布、相关性、偏置、激活种类和训练过程，都会改变实际状况。GELU 也不能原封不动套用“正好截掉半边”的等式。

<details><summary>深入一点：前向与反向为什么不总能同时照顾</summary>

前向的一个输出汇总 fan-in 项；反向传到一个输入时，则要汇总 fan-out 个输出方向的贡献。即使先不加激活，用相似的独立假设推导，前向保持尺度希望权重方差约为 $1/\mathrm{fan\_in}$，反向则约为 $1/\mathrm{fan\_out}$。

输入、输出宽度不同时，两者不相同。Xavier/Glorot 初始化采用的一种折中是：

$$
\operatorname{Var}(w)=
\frac{2}{\mathrm{fan\_in}+\mathrm{fan\_out}}
$$

这里写的是 gain 为 1 的形式。相应均匀分布上下界为 $\pm\sqrt{6/(\mathrm{fan\_in}+\mathrm{fan\_out})}$，因为 $\mathcal U(-a,a)$ 的方差为 $a^2/3$。它与 ReLU 的 Kaiming 公式出发点相关，但不能因名字都叫“初始化”就互换。[Xavier 接口](https://docs.pytorch.org/docs/2.8/nn.init.html#torch.nn.init.xavier_uniform_)允许再乘明确的 gain。

这里没有证明哪种初始化在所有深度网络上最好；我们只是看清公式试图照顾的尺度。

</details>

## Linear 默认初始化，不等于 ReLU 的上述选择

PyTorch 2.8 的 `Linear` 默认把权重从以下均匀分布抽取：

$$
\mathcal U\left(-\frac1{\sqrt n},\frac1{\sqrt n}\right).
$$

因此权重分布的方差为 $1/(3n)$，不是 $2/n$。例如输入数 $n=4$ 时，默认上下界是 $\pm0.5$、方差是 $1/12$；ReLU Kaiming 的目标方差则是 $1/2$。这是**分布的方差**，实际只抽几个数时，它们的样本方差不会刚好等于该值。

已安装 2.8 版本的 `Linear.reset_parameters` 内部确实调用了 `kaiming_uniform_`，但传入 `a=sqrt(5)`，得到的恰好是上述默认均匀分布。看到函数名含有 Kaiming，不等于它按“ReLU、gain 为 $\sqrt2$”进行初始化。

下面比较的是同一个层重设前后的权重，不进行训练：

```python
import math
import torch
from torch import nn

torch.manual_seed(20260919)
layer = nn.Linear(4, 3, dtype=torch.float64)
print("默认绝对值最大值：", round(layer.weight.detach().abs().max().item(), 6))
print("默认理论上界：", 1 / math.sqrt(4))
generator = torch.Generator().manual_seed(20260919)
nn.init.kaiming_normal_(layer.weight, mode="fan_in",
                       nonlinearity="relu", generator=generator)
nn.init.zeros_(layer.bias)
print("ReLU 正态目标标准差：", math.sqrt(2 / 4))
print("重设后的形状：", tuple(layer.weight.shape), tuple(layer.bias.shape))
```

初始化函数内部已经在不记录求导的模式下工作。这次把偏置设为零是我们的实验选择，不代表 `Linear` 构造函数默认就把偏置设为零；2.8 默认偏置也按相应的均匀分布抽样。

## 固定随机方向，只改幅度，连续过六层

用 128 条、每条 64 维的人工随机输入做一次小实验。它不是文本数据，也没有分类标签；它只用于检查数值传播。六层都为 64→64，偏置为零，层后使用 ReLU。

三组实验共享输入和每层的随机方向。相对 $\sqrt{2/64}$ 的权重标准差，只改变倍数：0.25、1、2。每一层记录所有元素的平方平均值；末尾取输出均值作为一个标量，检查它对输入的梯度。

```python
import math
import torch

torch.set_num_threads(1)
generator = torch.Generator().manual_seed(20260919)
base_x = torch.randn(128, 64, dtype=torch.float64, generator=generator)
directions = [
    torch.randn(64, 64, dtype=torch.float64, generator=generator)
    for _ in range(6)
]

for scale in [0.25, 1., 2.]:
    x = base_x.clone().requires_grad_()
    h = x
    moments = [h.detach().square().mean().item()]
    for direction in directions:
        weight = direction * (scale * math.sqrt(2 / 64))
        h = torch.relu(h @ weight.T)
        moments.append(h.detach().square().mean().item())
    h.mean().backward()
    gradient_rms = x.grad.square().mean().sqrt().item()
    print("幅度倍数：", scale)
    print("各层二阶矩：", [f"{q:.6g}" for q in moments])
    print("输入梯度 RMS：", f"{gradient_rms:.6g}")
```

**RMS（均方根）**就是先平方、求平均、再开平方。这里将它用于梯度，避免正负梯度相加抵消后看不出幅度。

固定上述代码和版本得到以下结果，保留适当位数：

| 幅度倍数 | 输入二阶矩 | 六层后二阶矩 | 输入梯度 RMS |
|---:|---:|---:|---:|
| 0.25 | 0.990231 | $5.82293\times10^{-8}$ | $4.83895\times10^{-8}$ |
| 1 | 0.990231 | 0.976926 | 0.000198203 |
| 2 | 0.990231 | 4001.49 | 0.0126850 |

这是实际运行的一次初始化观测，**不是训练损失曲线**。中间组六层后的尺度接近输入，但途中也有波动，不能据此断言它在别的种子、宽度、深度或任务上都稳定。

![三组初始化从相同输入出发，六层后平方平均值分别明显缩小、基本保持和明显增大](/images/neural-networks/initialization-signal.png)

图中横轴是已经经过的层数，0 表示输入；纵轴用对数刻度，每上升一个相同距离表示乘上同一倍数。点来自上述程序保存的 21 个实际观测，不是训练步数或训练损失。三组共享输入和权重方向，只改变初始化的幅度。

这组对照还可以精确解释：零偏置、正的缩放系数和 ReLU 满足 $\operatorname{ReLU}(cz)=c\operatorname{ReLU}(z)$。每层权重都乘 $c$，六层输出便乘 $c^6$，二阶矩乘 $c^{12}$；这里选用的输出均值对输入的梯度也乘 $c^6$。例如放大两倍，末尾二阶矩放大 $2^{12}=4096$ 倍。

所以实验不只是“恰好抽到好看的随机数”。它在受控条件下检验了明确的缩放关系。但对真实任务的平方损失、交叉熵或带偏置网络，这个特定比例不应直接照搬。

### 第六层的二阶矩回来了，方差也回来了吗？ {#variance-vs-moment}

把下面这行加在循环内 `h = torch.relu(h @ weight.T)` 的下一行，和它对齐。每经过一层就看一次该层所有元素的均值与方差。

```text
print(h.detach().mean().item(), h.detach().var(correction=0).item())
```

这里把所有元素看成手头要描述的整组数。`correction=0` 让分母等于元素总数，便于用二阶矩减去均值的平方来核对。也可以直接用[下一课保存的实验报告](./training-step#read-regression-log)，在 `signals` 中找 `scale` 为 1 的那一组，逐层查看 `mean` 和 `second_moment`。

<details><summary>核对第一层和第六层</summary>

| 位置 | 均值 | 二阶矩 | 方差 |
| --- | ---: | ---: | ---: |
| 输入 | −0.007221 | 0.990231 | 0.990179 |
| 第一层 | 0.551015 | 0.974698 | 0.671080 |
| 第六层 | 0.499947 | 0.976926 | 0.726979 |

最后一层的二阶矩与输入接近。可它的均值已从接近 0 移到接近 0.5，算方差要扣掉约 0.25。若只看图上的二阶矩，就看不到这部分变化。表中每列都用未舍入的数计算后再显示六位小数。

</details>

## 数值异常时怎样查

输出几乎全为零时，先检查激活前的值，区分“负区间被截断”和“正数也已经很小”。梯度为零时，还要排除断图、没有清楚选择求导对象等原因，不能一律归罪于激活函数。

输出或梯度很大时，检查输入是否有远超预期的量级、fan-in 方向是否写反、每层初始化是否重复叠加了缩放。随机种子固定只保证实验较容易复核，不替你保证数值合适。

如果输入 `float64`、层却是默认 `float32`，先统一类型。这个错误与梯度消失无关。检查神经网络时，形状、类型、参数登记仍比更换激活函数更靠前。

## 六个练习

### 1. 连乘的梯度

一条标量路径连续经过五次乘以 0.2，其末尾对最初输入的导数是多少？这能证明一个有许多分支的网络所有梯度都这么小吗？

<details><summary>展开解答</summary>

导数是 $0.2^5=0.00032$。这只描述指定路径；多分支还有贡献相加，多维还要考虑矩阵方向，不能据单条路径断言整个网络。

</details>

### 2. 死单元的梯度

本章 $x=[1,2],w=0,b=-1$，输出经过 ReLU，目标均为 1。采用平均平方损失时，$w$ 和 $b$ 的梯度是多少？

<details><summary>展开解答</summary>

两条激活前输入均为 $-1$，ReLU 局部导数为 0。无论平方损失对输出的导数多大，链式法则都要乘这个零，所以两个梯度均为 0。结论限定为这个计算图和这批输入。

</details>

### 3. ReLU 初始化尺度

fan-in 为 50，用本章 ReLU 正态初始化公式，权重方差和标准差各是多少？是把每个权重填成这个标准差吗？

<details><summary>展开解答</summary>

方差 $2/50=0.04$，标准差 $0.2$。应从均值零、标准差 0.2 的分布抽不同值，不是把所有权重填成 0.2；后者既没有零均值，也可能保留单元对称性。

</details>

### 4. 二阶矩等于方差吗

某组激活均值为 0.6，平方平均值为 1。按这组值的总体口径，它的方差是多少？

<details><summary>展开解答</summary>

方差为 $1-0.6^2=0.64$。这里用同一组值按元素总数作平均，没有采用无偏样本方差的 $N-1$ 分母。把平方平均值 1 直接标成方差会出错。

</details>

### 5. 函数名能说明全部吗

看到 `Linear.reset_parameters` 内部调用 `kaiming_uniform_`，能否说它默认按 ReLU 的 $2/n$ 方差初始化？

<details><summary>展开解答</summary>

不能，还要看参数。PyTorch 2.8 的 `Linear` 使用 `a=sqrt(5)`，对应均匀上下界 $\pm1/\sqrt n$，方差是 $1/(3n)$。对 ReLU 显式初始化时要照自己的布局与激活指定参数。

</details>

### 6. 解释实验的倍数

零偏置六层 ReLU 实验里，所有层权重都从基准乘以 2。末尾输出、二阶矩和本文探针的输入梯度分别放大多少？

<details><summary>展开解答</summary>

输出放大 $2^6=64$ 倍，二阶矩放大 $64^2=4096$ 倍。探针是末尾输出均值，其输入梯度也放大 64 倍。这个结论依赖每层都以同一正倍数缩放、零偏置和 ReLU 的正齐次性质；换成 sigmoid、加入非零偏置或更换探针后需要重新推导。

</details>

有了可检查的参数和合理起点，接下来可以把求导与更新真正接起来。下一章用一组已知答案的回归数据，对照每一步到底改变了什么。
