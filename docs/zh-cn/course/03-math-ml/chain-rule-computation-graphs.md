---
id: course-chain-rule-computation-graphs
title: 链式法则与计算图：把变化率一步步传回来
description: 从复合函数的手算进入计算图，解释链式相乘、分支相加、手动反向传递与数值梯度校验，不依赖自动求导框架。
kind: course
part: 第三编 · 数学与机器学习
order: 308
prerequisites:
  - id: course-derivatives-gradients
    title: 导数与梯度：动一点参数，结果会怎样变
    link: ./derivatives-and-gradients
related:
  - course-dot-products-linear-maps
goals:
  - 识别复合函数的中间值，并在正确位置计算局部导数
  - 用局部变化近似解释链式法则的乘法
  - 在共享输入的多条路径上累加梯度
  - 手写前向与反向计算，并用中心差分独立检查
sources:
  - title: Datawhale math-for-ai — 偏导数和梯度
    url: https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/ch5/ch5_2.md
    version: 8a73d6b3c037981f575b877c77b7c7eda9ea32cc
  - title: Stanford CS231n — Backpropagation
    url: https://cs231n.github.io/optimization-2/
    version: 课程原文，分阶段反传与分支累加相关正文，2026-09-19 核查
---

# 链式法则与计算图：把变化率一步步传回来

前面为了计算平方误差的导数，把公式展开成了多项式。只有两三个运算时，这样做很方便；如果一次预测要经过几十层计算，再把结果全部展开，就很难读，也很难维护。

程序本来就是一步步算的。我们可以保留这些步骤：先记录每一步的结果，再从最终损失往回计算“这个中间值改变一点，会让损失怎样变”。这就是反向传播所做的核心计算。

## 先把括号里的结果起个名字

考虑一个纯数学练习：

$$
L(w)=(3w+1)^2
$$

它不代表本章新增的真实训练任务，只是把两个已经会求导的运算接起来。令：

$$
u=3w+1,\qquad L=u^2
$$

从 $w$ 先得到 $u$，再把 $u$ 送进平方函数，称为函数的**复合**。

当 $w=2$，中间值 $u=7$，最终值 $L=49$。现在给 $w$ 一个很小的变化 $\Delta w$：

1. 经过第一步，$\Delta u=3\Delta w$。
2. 平方函数在 $u=7$ 附近的导数为 $2u=14$，所以 $\Delta L\approx14\Delta u$。
3. 接起来，$\Delta L\approx14\times3\Delta w=42\Delta w$。

因此 $L$ 对 $w$ 的导数是 42。一般写成：

$$
\frac{\mathrm dL}{\mathrm dw}
=\frac{\mathrm dL}{\mathrm du}\frac{\mathrm du}{\mathrm dw}
=2u\times3=6(3w+1)
$$

这叫**链式法则**：经过连续步骤的变化率沿路径相乘。写成另一种形式，若 $u=g(w)$、$L=f(u)$，则：

$$
\frac{\mathrm dL}{\mathrm dw}=f'(g(w))g'(w)
$$

外层导数 $f'$ 必须在中间值 $g(w)$ 处计算。不能因为原输入是 2，就把平方的导数直接写成 $2\times2$；平方这一步实际接收到的是 7。

公式中的 $\mathrm du$ 看起来像能约掉，适合帮助记顺序；这里仍是一个求导规则，不是允许对任何微分符号随意做普通分数运算。上面的两段局部变化说明，才解释了为什么要相乘。

## 前向保留值，反向传变化率

计算中间值与最终值，叫**前向计算**。从最终输出出发计算它对中间值和输入的导数，叫**反向计算**，也常称反向传播。

从最终标量 $L$ 自身开始：

$$
\frac{\mathrm dL}{\mathrm dL}=1
$$

因为把 $L$ 本身加一点，它就增加同样一点。这个 1 是反向过程的起点，不是每个参数的梯度都初始化为 1。

本章每段代码可分别保存为 `llm-study/chain_demo.py`。Windows 使用 `.\.venv\Scripts\python.exe -X utf8 chain_demo.py`；macOS/Linux 使用 `./.venv/bin/python -X utf8 chain_demo.py`。

```python
w = 2.0

# 前向：保留反向需要的中间值。
u = 3 * w + 1
loss = u ** 2

# g_u 表示最终 loss 对 u 的导数，不是 u 的值。
g_loss = 1.0
g_u = g_loss * (2 * u)
g_w = g_u * 3

print("u、loss：", u, loss)
print("loss 对 u、w 的导数：", g_u, g_w)
```

输出中前向值为 7、49，反向值为 14、42。同一个变量的“值”与“损失对它的导数”是两份不同数据，不能共用一个名字反复覆盖。

## 每个小运算需要知道什么

设中间输出是 $z$，已经知道最终损失对它的导数 $g_z=\partial L/\partial z$。运算本身给出局部导数，把两者相乘就能往前传：

| 前向运算 | 局部导数 | 传回输入的贡献 |
|---|---|---|
| $z=a+b$ | $\partial z/\partial a=1,\ \partial z/\partial b=1$ | 给 $a$ 一份 $g_z$，给 $b$ 一份 $g_z$ |
| $z=ab$ | $\partial z/\partial a=b,\ \partial z/\partial b=a$ | 给 $a$ 一份 $g_zb$，给 $b$ 一份 $g_za$ |
| $z=a^2$ | $\mathrm dz/\mathrm da=2a$ | 给 $a$ 一份 $2ag_z$ |
| $z=ca$，$c$ 固定 | $\mathrm dz/\mathrm da=c$ | 给 $a$ 一份 $cg_z$ |

乘法一行容易记反。$ab$ 对 $a$ 求偏导时，$b$ 固定，所以得到的是 $b$，不是 $a$。加法也不是把导数“一人分一半”：两个输入分别增加一点，都会完整传到输出，因此局部导数各为 1。

这里说“贡献”，是因为同一个输入可能被多个地方使用。

## 一个输入走两条路，要把贡献加起来

现在构造一个有分支的计算：

$$
a=x^2,\qquad b=3x,\qquad s=a+b,\qquad L=s^2
$$

令 $x=2$，前向值为 $a=4,b=6,s=10,L=100$。把运算依赖画成图，叫作**计算图**：

```mermaid
flowchart TD
  accTitle: 一个输入经两条分支得到平方损失
  accDescr: 输入x等于2，一条支路平方得到a等于4，另一条支路乘3得到b等于6。a与b相加得到s等于10，再平方得到L等于100。反向时L对s的导数为20，两条支路分别给x贡献80和60，累加得到140。
  X["x = 2"] --> A["a = x² = 4"]
  X --> B["b = 3x = 6"]
  A --> S["s = a + b = 10"]
  B --> S
  S --> L["L = s² = 100"]
```

从后往前逐步计算：

$$
\begin{aligned}
g_L&=1\\
g_s&=g_L(2s)=20\\
g_a&=g_s(1)=20,\qquad g_b=g_s(1)=20
\end{aligned}
$$

$x$ 经 $a=x^2$ 这条路影响损失，贡献为：

$$
g_a\frac{\mathrm da}{\mathrm dx}=20\times(2x)=80
$$

它又经 $b=3x$ 影响损失，贡献为：

$$
g_b\frac{\mathrm db}{\mathrm dx}=20\times3=60
$$

两条路同时受 $x$ 的变化影响，所以总导数为 $80+60=140$：

$$
\frac{\mathrm dL}{\mathrm dx}
=\frac{\partial L}{\partial a}\frac{\mathrm da}{\mathrm dx}
+\frac{\partial L}{\partial b}\frac{\mathrm db}{\mathrm dx}
$$

这就是多条路径版本的链式法则：**路径内相乘，汇合到同一个变量时相加。**

```python
def branch_loss_and_gradient(x):
    a = x ** 2
    b = 3 * x
    s = a + b
    loss = s ** 2

    g_s = 2 * s
    g_a = g_s
    g_b = g_s
    g_x = 0.0
    g_x += g_a * (2 * x)
    g_x += g_b * 3
    return loss, g_x


loss, gradient = branch_loss_and_gradient(2.0)
h = 1e-5
right, _ = branch_loss_and_gradient(2.0 + h)
left, _ = branch_loss_and_gradient(2.0 - h)
numerical = (right - left) / (2 * h)
print("损失：", loss)
print("手动反传：", gradient)
print("中心差分：", round(numerical, 6))
```

输出为 100、140、约 140。如果两次 `+=` 都写成 `=`，第二条分支会把第一条覆盖掉，只剩 60。程序照样能运行，却算错了导数。[CS231n 的分阶段反传说明](https://cs231n.github.io/optimization-2/)也特别指出这种分支累加。

还可以展开原式独立检查：$L=(x^2+3x)^2=x^4+6x^3+9x^2$，导数为 $4x^3+18x^2+18x$，代入 2 得到 $32+72+36=140$。

如果平方写成 `a = x * x`，乘法的两个输入都来自同一个 $x$。每个位置各贡献一份 $x$，加起来才是 $2x$。同一个变量在表达式里出现两次，不等于两份互不相关的参数。

## 把学习助手的平方误差拆开

回到一条构造记录：输入题数 $x=2$，目标用时 $y=6$。参数仍为每题系数 $w$ 和偏置 $b$：

$$
p=wx,\qquad \hat y=p+b,\qquad r=\hat y-y,\qquad L=r^2
$$

$r$ 是预测减目标，叫作**残差**。当 $w=2,b=1$，前向为 $p=4,\hat y=5,r=-1,L=1$。

反向从平方开始：

$$
\frac{\partial L}{\partial r}=2r=-2
$$

减去固定目标 $y$ 不改变对预测的局部导数，所以：

$$
\frac{\partial L}{\partial\hat y}=-2,\qquad
\frac{\partial L}{\partial p}=-2,\qquad
\frac{\partial L}{\partial b}=-2
$$

经过乘法 $p=wx$，得到：

$$
\frac{\partial L}{\partial w}=(-2)x=-4,\qquad
\frac{\partial L}{\partial x}=(-2)w=-4
$$

数学上可以对输入求导，但当前训练任务给定 $x,y$，我们只调整 $w,b$。能计算某个量的导数，不代表训练时就应该修改它；把目标时间也一起改掉，会改变我们要解决的问题。

```python
import numpy as np


def loss_and_gradient(theta):
    w, b = theta
    x, target = 2.0, 6.0
    product = w * x
    prediction = product + b
    residual = prediction - target
    loss = residual ** 2

    g_residual = 2 * residual
    g_prediction = g_residual
    g_product = g_prediction
    g_b = g_prediction
    g_w = g_product * x
    return loss, np.array([g_w, g_b])


loss, gradient = loss_and_gradient(np.array([2.0, 1.0]))
print("损失：", loss)
print("按 w、b 排列的梯度：", gradient)
```

结果是 `1.0` 与 `[-4., -2.]`，与上一章展开多项式的结果一致。这次不需要展开整个函数。

## 每个参数单独扰动，检查整个结果

解析推导和手动反传可能一起写错，因此再用只依赖前向公式的中心差分检查。对于参数向量，依次只改变一个位置：

$$
\frac{\partial L}{\partial\theta_j}
\approx\frac{L(\theta+he_j)-L(\theta-he_j)}{2h}
$$

$e_j$ 表示第 $j$ 个位置为 1、其他位置为 0 的向量；乘 $h$ 后，只给这个参数加减步长。两次计算中的数据和其他参数必须相同。

```python
import numpy as np


def numerical_gradient(function, theta, h=1e-5):
    # 此处输入约定为非空一维浮点参数；每次保留原参数。
    gradient = np.zeros_like(theta, dtype=np.float64)
    for j in range(theta.size):
        plus = theta.copy()
        minus = theta.copy()
        plus[j] += h
        minus[j] -= h
        gradient[j] = (function(plus) - function(minus)) / (2 * h)
    return gradient


def loss(theta):
    w, b = theta
    return (2 * w + b - 6) ** 2


theta = np.array([2.0, 1.0], dtype=np.float64)
analytic = np.array([-4.0, -2.0])
numerical = numerical_gradient(loss, theta)
print("数值梯度：", numerical)
print("绝对差：", np.abs(analytic - numerical))
print("检查通过：",
      np.allclose(analytic, numerical, rtol=1e-6, atol=1e-8))
print("原参数仍为：", theta)
```

数值梯度应接近 `[-4., -2.]`，检查结果为 `True`，原参数仍为 `[2., 1.]`。`copy()` 很关键：否则改变用于检查的数组时，可能连原参数也一起改掉。

两个误差参数含义不同：`atol` 是绝对容许差，`rtol` 会随被比较数值的大小缩放。不能为了让错误公式通过检查而一味放宽阈值。也应尝试不同参数位置和几档差分步长；只检查一次“恰好对上”不够。

## 这为什么适合大一点的程序

若有 $d$ 个参数，逐个中心差分通常需要大约 $2d$ 次完整前向计算。反向传播利用已经保存的中间值，在同一张图上把局部贡献传回来；对于一个标量损失，通常能以与前向同数量级的运算得到所有参数梯度。

代价是要保存或重新计算反向需要的值。例如平方需要输入，乘法需要另一侧输入。它并没有通过试错猜导数，而是在当前实际执行的计算路径上应用求导规则。

本章代码仍由人写出每一步反向公式。自动求导框架会记录操作依赖并安排这项工作；它不是把中心差分循环藏起来，也不等于自动决定该优化什么目标。

排错时先检查四件事：有没有漏掉外层传来的导数；乘法是否用了另一侧的前向值；共享变量是否累加；前向与反向是否使用同一份尚未修改的参数。反向算完之前就改参数，可能把两次不同计算混在一起。

## 练习：沿路径算，不靠形状猜

**1.** $u=2w-1,L=u^3$，在 $w=2$ 处求 $\mathrm dL/\mathrm dw$。

<details>
<summary>查看答案</summary>

先算 $u=3$。外层导数为 $3u^2=27$，内层导数为 2，相乘得到 54。不能把 $u$ 的位置误代成原输入 $w=2$。

</details>

**2.** $L=a+b$，外面传回的 $\partial F/\partial L=6$。传给 $a$ 与 $b$ 的贡献分别是多少？

<details>
<summary>查看答案</summary>

各为 6，因为加法对两个输入的局部偏导各为 1。不是每人分得 3；这是分别问每个输入改变时，最终输出怎样变化。

</details>

**3.** $L=ab$，当前 $a=2,b=-3$，并且最终目标对 $L$ 的导数为 4。传给 $a,b$ 的贡献是多少？

<details>
<summary>查看答案</summary>

给 $a$ 的贡献为 $4b=-12$；给 $b$ 的贡献为 $4a=8$。局部偏导可能为负，不能取绝对值。

</details>

**4.** 本章 $L=(x^2+3x)^2$ 在 $x=2$ 处，漏掉 $x^2$ 分支会得到多少？漏掉 $3x$ 分支呢？

<details>
<summary>查看答案</summary>

只保留 $3x$ 分支得到 60；只保留 $x^2$ 分支得到 80。完整结果为 140。分支贡献应相加，不能只选较大值，也不能取平均。

</details>

**5.** 一条记录的预测为 $wx+b$，残差为 0 时，平方误差对 $w,b$ 的梯度是多少？是否保证整个数据集都拟合好了？

<details>
<summary>查看答案</summary>

两项都是 0，因为平方误差向前传回 $2r=0$。它只说明这一条记录没有平方误差；其他记录可能还有误差，必须对整个目标函数计算。

</details>

**6.** 数值梯度检查时，先改第一个参数，再在这个已改变的数组上检查第二个参数，有什么问题？

<details>
<summary>查看答案</summary>

两个分量可能对应不同的参数位置，不再是同一点的梯度。每次从相同原参数复制，分别做正负扰动；数据、随机状态与其他设置也要一致。检查结束后原参数不应变化。

</details>

下一章[线性回归与梯度下降](./linear-regression-gradient-descent)把多条记录的误差平均起来。每条记录都使用同一组 $w,b$，因此它们对共享参数的贡献也要相加，再按平均损失的定义除以记录数。
