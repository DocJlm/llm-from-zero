---
id: course-linear-regression-gradient-descent
title: 线性回归与梯度下降：跑完一次真正的参数训练
description: 用原创练习用时数据推导平均平方误差的梯度，写出完整 NumPy 训练循环，比较学习率、特征尺度、训练与验证，并用最小二乘核对。
kind: course
part: 第三编 · 数学与机器学习
order: 309
prerequisites:
  - id: course-chain-rule-computation-graphs
    title: 链式法则与计算图：把变化率一步步传回来
    link: ./chain-rule-computation-graphs
related:
  - course-numpy-shapes-axes-broadcasting
  - course-random-variables-distributions
goals:
  - 给连续目标定义预测、残差和平均平方损失
  - 从单条误差推导共享参数的批量梯度
  - 执行前向、求梯度、更新与验证的完整循环
  - 解释大步长、尺度、数据泄漏和验证集的边界
  - 用最小二乘独立核对小模型的拟合结果
sources:
  - title: Boyd 与 Vandenberghe — Gradient descent method
    url: https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf#page=483
    version: 第 9.3.2 节二维二次函数例，本文在自己的四条训练记录上核算
  - title: Datawhale math-for-ai — 线性回归
    url: https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/ch9/ch9.md
    version: 8a73d6b3c037981f575b877c77b7c7eda9ea32cc
  - title: Datawhale math-for-ai — 参数估计与最小二乘
    url: https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/ch9/ch9_2.md
    version: 8a73d6b3c037981f575b877c77b7c7eda9ea32cc
  - title: Datawhale thorough-pytorch — 训练与评估
    url: https://github.com/datawhalechina/thorough-pytorch/blob/4fe55664dc6b37dd32d551a96e317a61ba69e83e/source/第三章/3.7%20训练与评估.md
    version: 4fe55664dc6b37dd32d551a96e317a61ba69e83e
  - title: NumPy linalg.lstsq
    url: https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html
    version: NumPy 2.5 文档，2026-09-19 核查
---

# 线性回归与梯度下降：跑完一次真正的参数训练

现在给学习助手增加一个练习用的小功能：输入这次有几道题，预测大约需要几分钟。用时是一个连续数值，这类预测叫作**回归**。它与预测“属于哪一类”的分类任务不同。

只靠题数当然不足以了解一个人的实际用时。题目难度、熟悉程度、中途暂停都会影响结果。我们先用一小份原创数据，把训练的计算过程跑完整；这些数字不用于提供真实学习计划。

## 先确定输入、目标和划分

沿用练习记录的题数含义，增加 `duration_minutes` 字段作为用时目标。以下六条全部是本书构造的数值：

<div class="compact-numbers">

| 编号 | 题数 | 分钟 | 用途 |
|---|---:|---:|---|
| t1 | 1 | 3 | 训练 |
| t2 | 2 | 5 | 训练 |
| t3 | 4 | 8 | 训练 |
| t4 | 5 | 11 | 训练 |
| v1 | 3 | 6 | 验证 |
| v2 | 6 | 12 | 验证 |

</div>

**训练集**的目标值参与参数更新。**验证集**用来观察训练以外的记录表现，本例不让它进入梯度计算。先确定这个划分，再开始算参数。

这里的两条验证记录很少，且 6 道题超出了训练题数的 1–5 范围；它们只用于展示流程，不能代表任何真实人群或任务。

用 $x$ 表示题数，$y$ 表示实际分钟数。预测规则为：

$$
\hat y=wx+b
$$

$w$ 表示题数每增加 1，直线预测增加几分钟；$b$ 是直线在 $x=0$ 时的截距，单位为分钟。它可以被解释为这个模型中的固定项，但不能只看拟合结果就认定它测出了真实准备时间。

这是最简单的**线性回归模型**。它对参数 $w,b$ 是线性的；从输入到输出，含非零截距的式子严格说是仿射映射，名称仍习惯叫线性回归。

## 误差先逐条平方，再取平均

第 $i$ 条记录的预测和残差为：

$$
\hat y_i=wx_i+b,\qquad r_i=\hat y_i-y_i
$$

下标 $i$ 表示记录编号，$n$ 表示训练记录总数。使用**均方误差**（Mean Squared Error，MSE）：

$$
L(w,b)=\frac1n\sum_{i=1}^{n}r_i^2
$$

这里每条记录权重相同。不能先把残差平均再平方：正负误差可能抵消。若残差分别为 −1 与 1，均方误差为 1，平均残差的平方却为 0。

损失的单位是“分钟的平方”。开平方得到**均方根误差**（RMSE），单位回到分钟，方便解释误差尺度；优化时本章继续使用 MSE。

从 $w=0,b=0$ 开始，四条训练预测都是 0，残差为 $[-3,-5,-8,-11]$，因此：

$$
L(0,0)=\frac{9+25+64+121}{4}=54.75
$$

这只是起点，不是一个有用的预测器。

## 从一条残差推到整批梯度

上一章已经求过一条平方误差：平方传回 $2r_i$，预测对 $w$ 的局部导数为 $x_i$，对 $b$ 为 1。因此：

$$
\frac{\partial r_i^2}{\partial w}=2r_ix_i,
\qquad
\frac{\partial r_i^2}{\partial b}=2r_i
$$

每条记录使用同一组 $w,b$，所以贡献先相加，再乘损失外面的 $1/n$：

$$
\begin{aligned}
\frac{\partial L}{\partial w}
&=\frac2n\sum_{i=1}^{n}r_ix_i\\
\frac{\partial L}{\partial b}
&=\frac2n\sum_{i=1}^{n}r_i
\end{aligned}
$$

在起点，题数为 $[1,2,4,5]$：

$$
\begin{aligned}
\frac{\partial L}{\partial w}
&=\frac24[-3(1)-5(2)-8(4)-11(5)]\\
&=-50\\
\frac{\partial L}{\partial b}
&=\frac24(-3-5-8-11)=-13.5
\end{aligned}
$$

两项都为负，说明在起点附近，分别增加 $w$ 或 $b$ 会降低损失。

本章代码分别保存为 `llm-study/regression_demo.py`。Windows 使用 `.\.venv\Scripts\python.exe -X utf8 regression_demo.py`；macOS/Linux 使用 `./.venv/bin/python -X utf8 regression_demo.py`。每段都包含自己需要的数据和导入，可替换全部内容后单独运行。

```python
import numpy as np

x = np.array([1, 2, 4, 5], dtype=np.float64)
y = np.array([3, 5, 8, 11], dtype=np.float64)
w, b = 0.0, 0.0

prediction = w * x + b
residual = prediction - y
loss = np.mean(residual ** 2)
g_w = 2 * np.mean(residual * x)
g_b = 2 * np.mean(residual)
print("预测形状：", prediction.shape)
print("MSE：", loss)
print("w、b 的梯度：", g_w, g_b)
```

输出形状为 `(4,)`，损失 54.75，梯度 −50、−13.5。`x`、`y`、预测和残差都保持 `(4,)`；若把其中一项无意改成 `(4,1)`，广播可能产生 `(4,4)`，计算的就不再是逐条误差。

## 朝负梯度走一小步

用正数 $\eta$ 控制步长，称为**学习率**，读作“伊塔”。梯度下降的更新为：

$$
\begin{aligned}
w_{\text{新}}&=w-\eta\frac{\partial L}{\partial w}\\
b_{\text{新}}&=b-\eta\frac{\partial L}{\partial b}
\end{aligned}
$$

减号表示朝负梯度走。若某项梯度为负，减去负数会增加该参数。

取 $\eta=0.05$，第一次更新得到 $w=2.5,b=0.675$。重新预测后，训练 MSE 变为 3.093125，比初始 54.75 小。但这次更新仍没有到最好位置，需要重新计算当前梯度，再走下一步。

所有梯度必须由更新前的同一组参数计算。不能先改 $w$，再拿这个新 $w$ 求本应属于旧位置的 $b$ 梯度。

```python
import numpy as np

x_train = np.array([1, 2, 4, 5], dtype=np.float64)
y_train = np.array([3, 5, 8, 11], dtype=np.float64)
x_valid = np.array([3, 6], dtype=np.float64)
y_valid = np.array([6, 12], dtype=np.float64)

w, b = 0.0, 0.0
learning_rate = 0.05
steps = 600

for step in range(steps + 1):
    residual = w * x_train + b - y_train
    train_loss = float(np.mean(residual ** 2))
    if step in (0, 1, 10, 100, 600):
        valid_loss = float(np.mean((w * x_valid + b - y_valid) ** 2))
        print(step, round(w, 6), round(b, 6),
              round(train_loss, 6), round(valid_loss, 6))
    if step == steps:
        break

    g_w = 2 * np.mean(residual * x_train)
    g_b = 2 * np.mean(residual)
    w = w - learning_rate * g_w
    b = b - learning_rate * g_b

baseline = float(np.mean((y_train.mean() - y_valid) ** 2))
print("训练均值基线的验证 MSE：", baseline)
print("3 道题的预测分钟数：", round(w * 3 + b, 6))
```

前五列依次是已完成更新次数、$w$、$b$、训练 MSE、验证 MSE。按这份数据与配置运行，舍入到六位小数得到：

```text
0   0.0       0.0       54.75     90.0
1   2.5       0.675     3.093125  9.118125
10  2.01018   0.635107  0.199964  0.463881
100 1.917348  0.984673  0.163429  0.390822
600 1.900001  1.049998  0.1625    0.3825
```

这些是这段小程序的数值计算结果，不是语言模型性能，也不是收集到的真实学习行为。运行 600 次更新不涉及随机抽样；每次都用全部四条训练记录，称为**全批量梯度下降**。每次只用一部分记录的训练方式会有不同的更新轨迹，这里先不混用。

![六百次实际参数更新对应的训练与验证均方误差：两者早期快速变化，最终分别约为 0.1625 和 0.3825；纵轴使用对数刻度。](/images/math/regression-real-history.png)

图中连接的是配套实验保存的全部 601 个参数状态，包括更新前的第 0 步；没有补造中间结果。纵轴每一大格相差十倍，方便同时看清初始误差和后期误差。验证曲线是在每个参数状态下，用那两条验证记录另外计算的，不参与更新。它可能暂时低于训练误差；验证误差并没有“必然更大”的规定。

程序还会输出均值基线的验证 MSE 为 14.0625。这个基线不看题数，只把训练目标均值 6.75 用作每条预测。训练出的直线在两条构造验证记录上更好，说明它利用了这份数据里的题数关系；样本这么少，仍不足以推断实际效果。

![四个训练点、两个验证点，以及第六百步的拟合直线和始终预测 6.75 分钟的均值基线。](/images/math/regression-fit-and-holdout.png)

圆点参与拟合，叉号只用来检查。直线没有穿过每一个点：我们的目标是让训练记录的平均平方误差变小，不是强行让所有误差都为零。

### 算错了配对，第一行损失却完全一样 {#wrong-pairs}

假设把预测从 `(4,)` 改成 `(4,1)`，目标仍然是 `(4,)`。回忆[三个人的差值表](./numpy-shapes-axes-broadcasting#match-by-id)。现在会出现多少个差？用下面三组参数各试一次。每一行的第一项损失按同一条记录相减，第二项让每条预测与所有目标各减一次。

```python
import numpy as np

x = np.array([1., 2., 4., 5.])
y = np.array([3., 5., 8., 11.])
for w, b in [(0., 0.), (1.9, 1.05), (0., 6.75)]:
    prediction = w * x + b
    paired = prediction - y
    crossed = prediction[:, None] - y
    print(w, b, round(float(np.mean(paired ** 2)), 4),
          round(float(np.mean(crossed ** 2)), 4))
```

这里的 `[:, None]` 给每个数留一列，效果与 `reshape(-1, 1)` 相同。多出来的轴改变了配对方式。比较下面的后两行，哪组参数的损失更低？

| 参数 $(w,b)$ | 逐条配对，4 个差 | 全部组合，16 个差 |
|---|---:|---:|
| $(0,0)$ | 54.75 | 54.75 |
| $(1.9,1.05)$ | 0.1625 | 18.2125 |
| $(0,6.75)$ | 9.1875 | 9.1875 |

::: details 为什么错误的公式反倒喜欢总猜平均数
在起点，四条预测都是 0。多算出的只是四组完全一样的差，求平均后就看不出来了。换一组让预测彼此不同的参数，问题才露出来。

从十六个差中取一行。这个预测记作 $a$，它会与四个用时 $y_j$ 分别比较。把 $a-y_j$ 拆成 $(a-\bar y)+(\bar y-y_j)$，展开平方再平均。交叉项含有四个 $\bar y-y_j$ 的和，恰好为零。于是

$$
\frac14\sum_{j=1}^4(a-y_j)^2
=(a-6.75)^2+9.1875.
$$

右侧只有第一项随预测变化。每一行都在 $a=6.75$ 时最低，所以错误的训练目标鼓励模型对所有题数都猜同一个值。训练前先检查预测和目标的形状、记录编号与顺序，手算时至少试一组预测不同的参数。
:::

## 学习率过大，下降方向也会走坏

梯度描述的是局部变化。仍从零开始，如果把学习率改为 0.2，第一次更新得到 $w=10,b=2.7$，已经越过了合适的参数区域：

```python
import numpy as np

x = np.array([1, 2, 4, 5], dtype=np.float64)
y = np.array([3, 5, 8, 11], dtype=np.float64)
initial_loss = float(np.mean(y ** 2))
for learning_rate in (0.05, 0.2):
    w = learning_rate * 50
    b = learning_rate * 13.5
    new_loss = float(np.mean((w * x + b - y) ** 2))
    print("学习率：", learning_rate,
          "初始损失：", initial_loss, "一步后：", round(new_loss, 6))
```

两个更新后的损失为 3.093125 与 837.59。梯度符号没有错，第二个步长却把损失推得更高。排查训练发散时，除了检查公式，也要检查学习率、输入尺度，以及是否把平均损失写成了总和。

对一个更简单的 $f(w)=w^2$，更新可以写成 $w_{\text{新}}=(1-2\eta)w$。当 $0<\eta<1$，绝对值逐步缩小；$\eta=1$ 时在正负之间等幅来回；$\eta>1$ 时绝对值会增大。这个范围只属于该函数，不能直接当作所有模型的安全学习率。

## 特征单位改变，也会改变优化的尺度

假如把题数编码为原来的 100 倍，而目标分钟数不变，起点的 $w$ 梯度也会变为原来的 100 倍。仍用 0.05，一步后的 $w$ 就是 250；再乘放大过的输入，预测会非常大。

要保持同一条预测直线，输入乘 100 时，相应权重应除以 100。这种参数坐标变化意味着，简单照搬旧学习率未必合适；不能只看到梯度乘 100，就断言所有优化影响都能用学习率除以 100 消掉。

一种常见做法是对数值特征先中心化和缩放：

$$
z=\frac{x-\mu_{\text{训练}}}{\sigma_{\text{训练}}}
$$

两个统计量只从训练输入计算。当前训练题数均值为 3，总体标准差为 $\sqrt{2.5}$。这里是在描述这组输入的尺度，因此使用 `ddof=0`，不是估计未知总体方差。

```python
import numpy as np

x_train = np.array([1, 2, 4, 5], dtype=np.float64)
x_valid = np.array([3, 6], dtype=np.float64)
mean = x_train.mean()
scale = x_train.std(ddof=0)
if scale == 0:
    raise ValueError("题数全部相同，不能按标准差缩放这个特征")
z_train = (x_train - mean) / scale
z_valid = (x_valid - mean) / scale

print("训练均值、标准差：", mean, scale)
print("缩放后的训练均值、方差：", z_train.mean(), z_train.var())
print("验证特征：", z_valid)
```

训练标准化后的均值接近 0、方差接近 1。验证记录也使用同一份训练均值与标准差；不要给验证集重新拟合自己的尺度，更不要先把全部记录混在一起计算。

如果在 $z$ 上学到 $\hat y=w_z z+b_z$，换回原题数的系数是：

$$
w=\frac{w_z}{\sigma_{\text{训练}}},
\qquad
b=b_z-\frac{w_z\mu_{\text{训练}}}{\sigma_{\text{训练}}}
$$

缩放改变了计算坐标，不需要改变读者最终输入“几道题”的含义。当前四条原始数据已能稳定训练；本节用来说明换一组数值尺度时为什么应重新检查。

## 同一个起点，用两条记录走一步会怎样？ {#batch-curvature}

固定刚才的四条训练记录 $(1,3),(2,5),(4,8),(5,11)$，每对数依次是题数和用时。从同一个 $w=b=0$ 起步，把完整数据拆成前后两批。先不要更新参数，各算一次**批内平均**损失的梯度，顺序为 $(\partial L/\partial w,\partial L/\partial b)$。

| 用哪几条 | 梯度 |
| --- | --- |
| 前两条 | $(-13,-8)$ |
| 后两条 | $(-87,-19)$ |
| 全部四条 | $(-50,-13.5)$ |

两个等大的批各占一半，平均后恰好是全批量梯度。若分成一条与三条，权重要改成 $1/4$ 和 $3/4$。每次从四条中等概率取一条、在当前点估计梯度，就是这里最简单的随机梯度下降。取几条再求平均是小批量做法。本例可以把四条全列出来，直接看见估计会向哪边偏。

把每批损失从平均改为求和，还会产生另一种变化：对同样的四条记录，求和梯度是平均梯度的四倍。若希望在这个点走到同一个位置，求和版本的学习率要除以四。若先在前两条上**真的更新**，再用后两条求梯度，第二次的参数已经不同，两次更新通常不会等于一次全批量更新。

<details>
<summary>为什么一个方向还走得很慢，另一个方向已经来回跳？</summary>

想象站在一条狭长的谷底附近。沿谷底前进，损失变化慢；横穿谷底，损失很快增大。这两个方向可以从本例的公式精确算出。令 $A$ 是四行两列的设计矩阵，每一行是 $(x_i,1)$。对平均平方损失求两次导数，得到描述梯度怎样随参数改变的矩阵，叫海森矩阵：

$$
H=2A^\top A/4=\begin{pmatrix}23&6\\6&2\end{pmatrix}.
$$

沿 $H$ 的两个单位特征方向，曲率分别约为 24.5934 和 0.4066。两者之比约 60.48，称为这个正定矩阵的**条件数**。离最优参数的误差在曲率为 $\lambda$ 的方向上，每次完整更新都会乘以 $1-\eta\lambda$，其中 $\eta$ 为学习率。想让两个方向的误差都逐步缩小，要让这两个因子的绝对值都小于 1。这要求 $0<\eta<2/24.5934\approx0.08132$。取 0.05 时，陡方向的因子约为 $-0.230$，会越过谷底但幅度缩小；缓方向的因子约为 0.980，缩得慢。取 0.1 时，陡方向的因子约为 $-1.459$，通常会越跳越远。

若先用训练集的均值 3 和标准差 $\sqrt{2.5}$ 把题数改成 $z=(x-3)/\sqrt{2.5}$，新设计矩阵的两列正交、平均平方都为 1。这时海森矩阵是 $2I$。在这组特定数据的全批量平方损失上，学习率 $1/2$ 的一次更新就能到最小二乘解。还原到题数单位，斜率是 1.9、截距是 1.05，预测同一条直线。对其他损失、未标准化的多列相关特征或随机小批量，不能照搬这个一步到达的结果。[第 303 节的主方向与特征值](./dot-products-linear-maps#one-projection)

</details>

可以直接在 Python 中复核表格。把下面程序存成 `batch_step.py` 后运行。注意前两次调用都把参数固定在零点；最后分别走一次全批量更新和两次小批量更新。

```python
records = [(1, 3), (2, 5), (4, 8), (5, 11)]

def mean_gradient(rows, w, b):
    dw = sum(2 * (w*x + b - y) * x for x, y in rows) / len(rows)
    db = sum(2 * (w*x + b - y) for x, y in rows) / len(rows)
    return dw, db

for rows in (records[:2], records[2:], records):
    print(mean_gradient(rows, 0, 0))

for batches in ([records], [records[:2], records[2:]]):
    w = b = 0.0
    for rows in batches:
        dw, db = mean_gradient(rows, w, b)
        w -= 0.05 * dw
        b -= 0.05 * db
    print(round(w, 5), round(b, 5))
```

最后两行分别为 `2.5 0.675` 和 `3.4875 1.0175`。二者用到同样四条记录，但更新次数、第二个批次看到的参数都不同。

## 验证集没有参与梯度，也可能被间接用过头

上面的代码只把训练残差用于更新，验证误差只打印出来。但如果反复看验证结果，挑模型、挑特征、挑学习率，验证信息就参与了方案选择。最后还需要一份没有参与这些选择的测试数据，才能更独立地检查最终方案。

以下做法会让分数比实际使用情况乐观：

- 同一条记录复制后分别进入训练与验证。模型遇到的内容并不新。
- 同一个学习者或同一套题高度相似的记录跨组，而使用场景要求预测新人或新题。应按需要隔离的对象分组划分。
- 预测开始前的用时，却把“最终完成时刻”“最终实际用时”或其他事后才知道的字段放进输入。
- 用全部数据拟合预处理规则，再称验证记录完全未被使用。

这些统称与**数据泄漏**有关的问题：训练或选择过程得到了一些真正预测时不应提前知道的信息。划分方式取决于目标；预测未来记录时，还要考虑按时间先后划分。

训练损失下降，首先说明优化器在改善已定义的训练目标。验证损失、任务覆盖与数据来源，才帮助我们判断它能否处理目标场景。直线还可能在远处给出负分钟数；本模型没有硬性非负约束，所以不应把任何输入下的输出都当可信用时，更不能把它叫作概率。

<details>
<summary>不用迭代也能拟合直线：用最小二乘对照</summary>

对这类只有两个参数的平方损失，可以令两个偏导为零，直接求解。先由偏置梯度为零得到：

$$
\begin{aligned}
\sum_i(wx_i+b-y_i)&=0\\
w\bar x+b-\bar y&=0\\
b&=\bar y-w\bar x
\end{aligned}
$$

$\bar x,\bar y$ 分别是训练输入与目标的均值。把它代回 $w$ 的梯度方程，整理得到：

$$
w=
\frac{\sum_i(x_i-\bar x)(y_i-\bar y)}
{\sum_i(x_i-\bar x)^2}
$$

前提是分母大于零，也就是训练题数不是全都相同。本例 $\bar x=3,\bar y=6.75$，分子为 19，分母为 10，所以 $w=1.9,b=1.05$，对应 MSE 为 0.1625。这与梯度下降逐渐接近的结果一致。

也可以把两列组成矩阵 $A$：第一列是题数，第二列全为 1。参数向量为 $\theta=[w,b]^\top$，预测是 $A\theta$。NumPy 提供最小二乘求解器：

```python
import numpy as np

x = np.array([1, 2, 4, 5], dtype=np.float64)
y = np.array([3, 5, 8, 11], dtype=np.float64)
A = np.column_stack([x, np.ones_like(x)])
theta, residual_sums, rank, singular_values = np.linalg.lstsq(A, y, rcond=None)
prediction = A @ theta
print("A 的形状：", A.shape)
print("w、b：", theta)
print("直接重算 MSE：", np.mean((prediction - y) ** 2))
print("独立列数：", rank)
```

`column_stack` 把两个 `(4,)` 数组并排组成 `(4,2)`。结果参数为 `[1.9,1.05]`，MSE 接近 0.1625，独立列数为 2。

`rank` 是矩阵的秩，这里可先理解为有多少列提供独立的线性信息。如果所有 $x$ 都等于 2，第一列就是第二列的两倍，只能确定 $2w+b$，不能唯一分清 $w,b$。这正是[两道题的预测不变](./derivatives-and-gradients#unchanged-prediction)那道题的情况。

[lstsq 官方文档](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html)说明：它最小化残差的欧几里得长度；存在多个最优参数时返回参数长度最小的一个。`residual_sums` 在某些形状或秩不足时可能为空，因此这里从预测重新计算 MSE，不把空数组当成误差为零。

这个对照适合当前小型线性问题；更复杂的模型通常不能这样一次解出参数。本节也不需要显式计算矩阵逆。

</details>

### 如果所有练习都只有两道题 {#constant-input}

再看两条新记录，都是两道题，用时分别为 4 和 6 分钟。要让两条记录的均方误差最小，应该预测几分钟？这时斜率与截距能分别确定吗？

::: details 把 4 和 6 的中点代进去
把同一个预测值写成 $5+h$。两条残差是 $1+h$ 和 $-1+h$，平方后平均得到 $1+h^2$。最低损失为 1，在预测 5 分钟时取得。

只要 $2w+b=5$ 就能做到。$(w,b)=(2,1)$ 和 $(1,3)$ 在这两条记录上完全打平，但遇到三道题会分别预测 7 和 6 分钟。没有新题数的信息，我们分不出哪条直线更合用。
:::

在[第三编实验包](/labs/math-ml/math-ml-v1.zip)里打开 `labs/08-gradient-regression`。先跑 `check_examples.py`，再用 `gradient_regression.py` 复算训练过程。把第 1 步的两个参数与手算值对齐后再看后面的损失。

## 练习：让每一步都能手算

**1.** 两条记录 $x=[1,2],y=[3,5]$，参数 $w=1,b=0$。预测、残差与 MSE 是多少？

<details>
<summary>查看答案</summary>

预测为 $[1,2]$，残差为 $[-2,-3]$，MSE 为 $(4+9)/2=6.5$。平均残差的平方是 6.25，不能替代 MSE。

</details>

**2.** 对上题计算两个梯度，再用学习率 0.1 更新一次。

<details>
<summary>查看答案</summary>

$$
\begin{aligned}
g_w&=\frac22[(-2)(1)+(-3)(2)]=-8\\
g_b&=\frac22(-2-3)=-5
\end{aligned}
$$

新参数为 $w=1.8,b=0.5$，预测 $[2.3,4.1]$，残差 $[-0.7,-0.9]$，MSE 为 $(0.49+0.81)/2=0.65$。

</details>

**3.** 四条训练记录的损失从均值改成总和，但其余设置不变，梯度会怎样变？怎样保持这一次更新相同？

<details>
<summary>查看答案</summary>

总和损失与梯度都变成原来的 4 倍。对于本章最简单的梯度下降，把学习率除以 4 能保持同一位置的一次更新相同。不能只换报告口径而忘记训练中实际采用的目标。

</details>

**4.** 最小二乘解处梯度接近零，MSE 却为 0.1625，是否矛盾？

<details>
<summary>查看答案</summary>

不矛盾。四个点不能被同一条直线完全穿过。不同记录的梯度贡献可以抵消，使平均损失在该模型类中达到最小，但每条残差不必都为零。梯度零与损失零是不同命题。

</details>

**5.** 只把验证目标从 $[6,12]$ 改成 $[60,120]$，保持本章训练代码不变，最终 $w,b$ 应该改变吗？

<details>
<summary>查看答案</summary>

不应该，因为梯度只用训练数据。验证损失会改变。如果参数跟着变了，应检查是否把验证记录混入更新，或者是否根据验证值改变了停止时机、模型选择等流程。本例步数和学习率固定。

</details>

**6.** 把全部六条题数先计算均值与标准差，再划分训练和验证，为什么与本章顺序不同？

<details>
<summary>查看答案</summary>

预处理已利用验证输入的分布信息。常规留出评测应先划分，再仅用训练集拟合均值与尺度，最后原样应用于验证。真实任务还要核对哪些字段在预测时可获得，以及相同用户或题目是否跨组。

</details>

这次训练已经实际改变了两个参数：由输入计算预测，用目标计算损失，按梯度更新，再在另一组记录上检查。仓库的 `labs/08-gradient-regression` 把这些计算与数值梯度检查放在完整脚本中，还可以保存每次更新的真实记录。模型规模虽然只有两个参数，训练与评测的责任仍然要分清。
