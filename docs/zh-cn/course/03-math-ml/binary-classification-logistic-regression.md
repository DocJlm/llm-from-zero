---
id: course-binary-logistic-regression
title: 二分类与 sigmoid：从分数到概率，再到训练
description: 用原创中文提问和可手算的关键词特征完成二分类，推导二元交叉熵对 logit 的梯度，并稳定处理正负一千的极端分数。
kind: course
part: 第三编 · 数学与机器学习
order: 310
prerequisites:
  - id: course-linear-regression-gradient-descent
    title: 线性回归与梯度下降：跑完一次真正的参数训练
    link: ./linear-regression-gradient-descent
related:
  - course-logarithms-entropy-cross-entropy
  - course-chain-rule-computation-graphs
goals:
  - 区分二分类标签、logit、预测概率和决策阈值
  - 推导 sigmoid 的导数及二元交叉熵的 p-y 梯度
  - 从单条梯度得到矩阵形式的批量参数更新
  - 使用稳定 sigmoid 与 logaddexp，保留损失和梯度的一致性
  - 用固定小数据运行训练，并说明人工特征的能力边界
sources:
  - title: Datawhale thorough-pytorch — 损失函数
    url: https://github.com/datawhalechina/thorough-pytorch/blob/4fe55664dc6b37dd32d551a96e317a61ba69e83e/source/第三章/3.6%20损失函数.md
    version: 4fe55664dc6b37dd32d551a96e317a61ba69e83e
  - title: Datawhale math-for-ai — 偏导数和梯度
    url: https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/ch5/ch5_2.md
    version: 8a73d6b3c037981f575b877c77b7c7eda9ea32cc
  - title: NumPy logaddexp
    url: https://numpy.org/doc/stable/reference/generated/numpy.logaddexp.html
    version: NumPy 2.5，接口正文与示例完整核查，2026-09-19
---

# 二分类与 sigmoid：从分数到概率，再到训练

学习助手收到“给我 Python 代码”，希望把它分给代码练习入口；收到“解释 token 的含义”，则先留在其他入口。这次预测的是两个类别：**代码请求**与**其他请求**，叫作二分类。

先约定标签：代码请求为 $y=1$，其他为 $y=0$。“正类”只指我们编码为 1 的类别，没有好坏之分。程序要给出的是“在当前输入下，属于代码请求的预测概率”，不再是上一章的分钟数。

## 先让文字变成能检查的数

这一章暂不训练词向量，也不用已有语言模型。我们手工列三组关键词：

| 特征位置 | 检查哪些片段 |
|---|---|
| 0：概念线索 | 什么、解释、含义 |
| 1：数学线索 | 计算、概率、矩阵 |
| 2：代码线索 | 代码、python、报错 |

先把英文转小写，再数每组有几种片段出现在文本中。同一片段出现两次仍只算一次；这不是分词算法，也不等于词频。

表格位置 0、1、2 是代码索引，分别对应数学向量中从 1 开始编号的 $x_1,x_2,x_3$，三个特征的顺序始终不变。

例如“解释矩阵的含义”得到 $[2,1,0]$；“给我 Python 代码”得到 $[0,0,2]$。特征会丢掉词序、否定关系和不在表里的词，只适合观察一个简单分类器怎样计算。

除最后的[两句对照](#identical-features)要接在训练程序后面，本章各段代码都可以分别保存为 `llm-study/binary_demo.py`。Windows 使用 `.\.venv\Scripts\python.exe -X utf8 binary_demo.py`；macOS/Linux 使用 `./.venv/bin/python -X utf8 binary_demo.py`。NumPy 环境沿用前章。

```python
import numpy as np

groups = [("什么", "解释", "含义"),
          ("计算", "概率", "矩阵"),
          ("代码", "python", "报错")]
texts = ["解释矩阵的含义", "给我 Python 代码", "代码代码"]
X = np.array([
    [sum(word in text.lower() for word in group) for group in groups]
    for text in texts
], dtype=np.float64)
print(X)
print("形状：", X.shape)
```

三行为 `[2,1,0]`、`[0,0,2]`、`[0,0,1]`，形状是 `(3,3)`：三条文本，每条三个特征。

## 同一份小数据，先解决两个类别

以下文本与标签全部由本书编写。保留“概念、数学、代码”三类人工标注，当前先把前两类合成“其他”，下一章再区分三类。

| 编号 | 文本 | 原类别 | 当前 y |
|---|---|---|---:|
| t1 | 解释 token 的含义 | 概念 | 0 |
| t2 | 什么是训练 | 概念 | 0 |
| t3 | 解释矩阵的含义 | 概念 | 0 |
| t4 | 计算两个概率的和 | 数学 | 0 |
| t5 | 计算矩阵乘积 | 数学 | 0 |
| t6 | 请计算结果并解释步骤 | 数学 | 0 |
| t7 | 给我 Python 代码 | 代码 | 1 |
| t8 | 这段代码报错了 | 代码 | 1 |
| t9 | 用代码计算概率 | 代码 | 1 |

训练固定使用这九条。另留三条验证文本，顺序固定为：

1. “这个 token 有什么含义”：概念，当前标签 0。
2. “请解释怎么计算概率”：数学，当前标签 0。
3. “请用 Python 解释这段代码”：代码，当前标签 1。

关键词表是事先定义的规则，训练只调整分类权重。验证文本不参与梯度更新。它们与训练文本的表达非常接近，部分手工特征也相同，因此验证分数只能说明这份小例子的行为，不能代表复杂提问上的能力。

## 线性分数不能直接叫概率

给特征 $x=[x_1,x_2,x_3]$ 一组权重 $w$ 和偏置 $b$：

$$
z=x^\top w+b
$$

$z$ 可以是任意实数，叫作 **logit**。它是分类分数，不是概率；不能把 −2 当“负的概率”，也不能把 3 当“300% 的概率”。

用 **sigmoid 函数**把它映射到 0 与 1 之间：

$$
p=\sigma(z)=\frac1{1+e^{-z}}
$$

当 $z=0$，$p=0.5$；$z$ 越大，$p$ 越接近 1；$z$ 越小，$p$ 越接近 0。对有限实数 $z$，数学结果严格处于两端之间，浮点表示却可能舍入成 0 或 1。

这个选择还有一个关系：

$$
\frac p{1-p}=e^z,\qquad
\ln\frac p{1-p}=z
$$

$p/(1-p)$ 叫作赔率，这里的 logit 也就是对数赔率。线性分数经过 sigmoid 预测二分类概率的模型，通常叫作**逻辑回归**（logistic regression）；名字里有“回归”，实际常用于分类。

概率还不是最终类别。本章使用阈值 0.5：$p\ge0.5$ 预测为 1，否则为 0。改变阈值会改变决策，不会重新训练出另一组概率。阈值该怎样选择，还要看错判两类分别有什么代价。

## 正负一千时，公式怎样写才不溢出

直接计算 `1 / (1 + np.exp(-z))`，当 $z=-1000$ 时要先算 $e^{1000}$，会溢出。把负数这一侧改写成：

$$
\sigma(z)=\frac{e^z}{1+e^z}
$$

对非负 $z$ 使用原式，对负 $z$ 使用改写式；两边算指数时，指数都不大于零：

```python
import numpy as np


def sigmoid(z):
    z = np.asarray(z, dtype=np.float64)
    out = np.empty_like(z)
    positive = z >= 0
    out[positive] = 1 / (1 + np.exp(-z[positive]))
    exp_z = np.exp(z[~positive])
    out[~positive] = exp_z / (1 + exp_z)
    return out


z = np.array([-1000.0, -2.0, 0.0, 2.0, 1000.0])
print(np.round(sigmoid(z), 6))
```

得到 `[0., 0.119203, 0.5, 0.880797, 1.]`。两端的 0 与 1 是浮点效果，不表示数学上已得到无穷 logit。

这里先用布尔索引选出一侧，再计算指数。若改成 `np.where(condition, expression_a, expression_b)`，Python 通常会先求出两边表达式；没被选中的一边也可能已经溢出。

## 二元交叉熵给实际类别评分

单条记录的**二元交叉熵**（Binary Cross-Entropy，BCE）为：

$$
\ell(p,y)=-y\ln p-(1-y)\ln(1-p)
$$

当 $y=1$，只剩 $-\ln p$；当 $y=0$，只剩 $-\ln(1-p)$。这正是前面交叉熵的两类情形，始终给实际类别评分。

例如实际为代码请求，$p=0.8$ 的损失约为 0.2231，$p=0.2$ 的损失约为 1.6094。若实际不是代码请求，两者角色交换。当前全部使用自然对数，单条单位为 nat。

![上图是 sigmoid 随分数增大而接近 1，下图分别画出真实标签为 1 和 0 时的交叉熵。两条损失曲线在分数零处相交。](/images/math/sigmoid-and-label-loss.png)

上图的概率只由分数决定；下图还要知道真实标签。同一个正分数，如果真实标签为 1，损失较小；如果真实标签为 0，损失较大。这两幅图直接由公式计算，用来说明对应关系，还没有训练模型。

批量损失取平均：

$$
L=\frac1n\sum_{i=1}^{n}\ell(p_i,y_i)
$$

每条输入有自己的 $p_i$，不能只用整批“代码请求占三分之一”替代每条预测。

## 从损失求到 logit，梯度为何只剩 p-y

先补两个会用到的求导规则。自然指数满足 $\mathrm d e^z/\mathrm dz=e^z$；自然对数是它的反函数，对 $\exp(\ln p)=p$ 用链式法则，可以得到 $\mathrm d\ln p/\mathrm dp=1/p$。后一个式子要求 $p>0$。

对于倒数，差商为：

$$
\frac{1/(u+h)-1/u}{h}
=-\frac1{u(u+h)}
$$

令 $h$ 趋近零，得到 $\mathrm d(1/u)/\mathrm du=-1/u^2$。把这些规则接到 sigmoid：

$$
\begin{aligned}
\frac{\mathrm dp}{\mathrm dz}
&=\frac{e^{-z}}{(1+e^{-z})^2}\\
&=p(1-p)
\end{aligned}
$$

再对 BCE 中的 $p$ 求导：

$$
\begin{aligned}
\frac{\partial\ell}{\partial p}
&=-\frac yp+\frac{1-y}{1-p}\\
&=\frac{p-y}{p(1-p)}
\end{aligned}
$$

沿计算链相乘，得到：

$$
\frac{\partial\ell}{\partial z}
=\frac{\partial\ell}{\partial p}
\frac{\mathrm dp}{\mathrm dz}
=p-y
$$

这是数学化简，不要求代码先算两个可能非常大或很小的因子再相乘。当 $y=1$ 且 $p<1$，梯度为负，梯度下降会倾向增大 $z$；当 $y=0$，梯度为正，会倾向减小 $z$。

例如一条代码请求的 $x=[0,0,2]$，初始 $w=0,b=0$，得到 $z=0,p=0.5$。单条损失对 logit 的梯度是 −0.5；对权重的梯度是 $[-0,-0,-1]$，对偏置是 −0.5。学习率为 0.3 时，更新为 $w=[0,0,0.3],b=0.15$，新 logit 是 0.75，代码概率约为 0.6792。这个手算只用一条记录；整批训练要平均所有记录的贡献。

## 直接从 logit 计算损失

即使 sigmoid 不溢出，先把它舍入成 0，再计算 `log(0)` 仍会出问题。把 $p=\sigma(z)$ 代入 BCE 并整理：

$$
\ell(z,y)=\ln(1+e^z)-yz
$$

$\ln(1+e^z)$ 常称 softplus。NumPy 的 `logaddexp(a,b)` 稳定计算 $\ln(e^a+e^b)$，因此可以用 `np.logaddexp(0,z)` 计算它。[官方接口](https://numpy.org/doc/stable/reference/generated/numpy.logaddexp.html)说明了这种对数域计算的用途。

对于这里严格为 0 或 1 的标签，还可以把式子写得更稳一些：

$$
s=1-2y,\qquad
\ell(z,y)=\ln(1+e^{sz})
$$

$y=0$ 时 $s=1$；$y=1$ 时 $s=-1$。这样不必在 $y=1,z$ 很大时，把两个接近的大数相减。对应梯度写成 $s\sigma(sz)$，数学上仍等于 $\sigma(z)-y$，但高置信度正确预测时避免了浮点数 `1-1` 的抵消。

```python
import numpy as np

z = np.array([1000.0, -1000.0, 1000.0, -1000.0, 50.0])
y = np.array([0, 1, 1, 0, 1], dtype=np.int64)
sign = 1 - 2 * y
losses = np.logaddexp(0.0, sign * z)
print("逐条损失：", losses)
print("全部有限：", np.isfinite(losses).all())
```

前两条自信地猜错，损失都是 1000；接下来两条自信地猜对，损失在 float64 中趋近到 0；最后一条约为 $1.9287\times10^{-22}$。这些结果都有限。

没有把概率截到 `[0.000001,0.999999]`。截断会修改损失，若反向仍用未经修改的 $p-y$，两者可能不再对应。本章从公式改写解决数值问题，不用 `clip`、删 NaN 或加小数掩盖它。

## 批量矩阵梯度与完整训练

设 $X$ 为 `(n,d)`，权重 $w$ 为 `(d,)`，偏置 $b$ 为标量。当前 $n=9,d=3$：

$$
z=Xw+b,\qquad p=\sigma(z)
$$

平均损失的 logit 梯度 $g=(p-y)/n$ 是 `(n,)`。共享参数接收所有记录的贡献：

$$
\frac{\partial L}{\partial w}=X^\top g,
\qquad
\frac{\partial L}{\partial b}=\sum_i g_i
$$

矩阵乘法尺寸为 `(d,n) @ (n,) → (d,)`。分母 $n$ 只除一次；不能在 $g$ 中平均后，对权重梯度再取一次均值。

下面完整运行 400 次更新。训练数据对应前面的九条文本；验证目标只用于显示分数：

```python
import numpy as np


def sigmoid(z):
    out = np.empty_like(z)
    positive = z >= 0
    out[positive] = 1 / (1 + np.exp(-z[positive]))
    exp_z = np.exp(z[~positive])
    out[~positive] = exp_z / (1 + exp_z)
    return out


groups = [("什么", "解释", "含义"),
          ("计算", "概率", "矩阵"),
          ("代码", "python", "报错")]


def encode(texts):
    return np.array([
        [sum(word in text.lower() for word in group) for group in groups]
        for text in texts
    ], dtype=np.float64)


train = ["解释 token 的含义", "什么是训练", "解释矩阵的含义",
         "计算两个概率的和", "计算矩阵乘积", "请计算结果并解释步骤",
         "给我 Python 代码", "这段代码报错了", "用代码计算概率"]
valid = ["这个 token 有什么含义", "请解释怎么计算概率", "请用 Python 解释这段代码"]
X, Xv = encode(train), encode(valid)
y = np.array([0, 0, 0, 0, 0, 0, 1, 1, 1], dtype=np.int64)
yv = np.array([0, 0, 1], dtype=np.int64)
w = np.zeros(3)
b = 0.0

for step in range(401):
    z = X @ w + b
    sign = 1 - 2 * y
    loss = float(np.logaddexp(0.0, sign * z).mean())
    if step in (0, 1, 100, 400):
        zv = Xv @ w + b
        valid_loss = float(np.logaddexp(0.0, (1-2*yv) * zv).mean())
        accuracy = float(np.mean((sigmoid(zv) >= 0.5) == yv))
        print(step, round(loss, 6), round(valid_loss, 6), accuracy)
    if step == 400:
        break
    g = sign * sigmoid(sign * z) / len(y)
    g_w = X.T @ g
    g_b = g.sum()
    w -= 0.3 * g_w
    b -= 0.3 * g_b

print("验证代码概率：", np.round(sigmoid(Xv @ w + b), 6))
```

输出各列是更新次数、训练 BCE、验证 BCE、验证准确率：

```text
0   0.693147 0.693147 0.3333333333333333
1   0.618182 0.607423 1.0
100 0.094055 0.036083 1.0
400 0.033777 0.003927 1.0
验证代码概率： [0.001764 0.005487 0.995496]
```

**准确率**是预测标签与目标相同的比例。第 1 步之后三条验证记录已全对，后续 BCE 仍在下降，因为模型给这些目标的概率还在变化。准确率与概率置信程度不是同一个量。

一个可核对基线是始终输出训练代码比例 $3/9=1/3$。按阈值 0.5，它永远预测其他，验证准确率为 $2/3$，验证 BCE 约为 0.636514。比基线好是这份小数据上的观察，不是全面能力证明。

## 成功分开九条文本，还没有解决什么

“请用 Python 代码解释计算过程”和“请解释不用 Python 代码计算的原因”都编码为 $[1,1,2]$。前者可标为代码请求，后者可能只是在问原因；这个模型对相同特征只能给出同一概率，训练再久也无法找回已经丢掉的信息。

### 给相反的要求打同一个分 {#identical-features}

保留上面的 400 步训练程序，把下面四行接在文件末尾，再从头运行。第二句明确要求省掉代码。

```python
pair = ["请用 Python 代码解释计算过程", "请解释计算过程，不用 Python 代码"]
features = encode(pair)
print(features)
print(np.round(sigmoid(features @ w + b), 6))
```

::: details 两次都得到约 0.991076，该先改哪一步？
“解释”“计算”“python”“代码”在两句里都出现了。出现的先后和“不用”都没进入向量，所以两行都是 `[1., 1., 2.]`。同样的权重和偏置只能给两句相同的分数。

不论把全局阈值调到哪里，两句都会被送往同一个入口。先试着让表示保留“不用代码”这样的意图，再拿没参加改动的新句子检查。单加一个“不”字也未必够用，比如“代码不运行”仍然可能是代码请求。
:::

样本如果在这些特征上可完全分开，没有正则项时，继续扩大参数可能让交叉熵越来越小，而不是收敛到一个有限的“完美置信度”。本章固定 400 步检查计算流程，不用低损失断言概率已经校准。校准要看相近预测概率在独立数据上是否对应相近发生频率。

排错时先核标签确实是 0/1、`z` 与 `y` 都为 `(n,)`、损失只平均一次。不要把标签改成 `(n,1)` 后让广播算出 `(n,n)`。分类阈值也不应放进求导链：先用连续概率损失训练，再用阈值决定类别。

## 练习：从一个 logit 检查整条链

**1.** $z=0$，实际类别为 1。概率、单条 BCE 和对 logit 的梯度是多少？

<details>
<summary>查看答案</summary>

$p=0.5$，损失为 $-\ln0.5=\ln2\approx0.693147$，梯度为 $p-y=-0.5$。梯度下降倾向增加 $z$。

</details>

**2.** 实际类别为 0，模型给出代码概率 0.9。损失要算 $-\ln0.9$ 还是 $-\ln0.1$？梯度是什么？

<details>
<summary>查看答案</summary>

应取实际“其他”类别的概率 0.1，损失约为 2.302585；对 logit 的梯度为 $0.9-0=0.9$。不能只给模型最自信的类别评分。

</details>

**3.** 两条记录的 logit 都为零，标签为 $[0,1]$。平均 BCE 对两个 logit 的梯度是多少？

<details>
<summary>查看答案</summary>

未平均时为 $[0.5,-0.5]$；平均两条后为 $[0.25,-0.25]$。若改为损失总和，就不除以 2。这个分母还会影响权重梯度。

</details>

**4.** 为什么 $z=-1000,y=1$ 不能先算出舍入为零的概率，再直接取对数？

<details>
<summary>查看答案</summary>

数学损失约为 1000，有限；概率先下溢为零后再取对数会丢掉这个有限值。直接计算 `np.logaddexp(0,-z)` 可保留正确的 logit 损失。

</details>

**5.** 把阈值从 0.5 改成 0.8，会改变 BCE 和训练参数吗？

<details>
<summary>查看答案</summary>

只改变预测标签时，不会改变已有概率、BCE 或参数。本章训练目标未使用阈值。准确率可能变化，但不能由此说模型重新学过了。

</details>

**6.** 两句文本得到相同的三个特征，却需要不同标签。继续增加训练步数能保证分开吗？

<details>
<summary>查看答案</summary>

不能。这个确定性模型对同一个特征向量给出同一个 logit。需要重新考虑保留了什么信息、任务标签是否合理，而不是只调步数。用更好的表示也仍需独立评测。

</details>

当“其他”里还要区分概念与数学，我们就需要同时给出三个类别的分布。下一章[多分类与稳定 softmax](./multiclass-softmax-cross-entropy)会把一个 logit 扩展成一行 logits，并让三项概率共同归一化。
