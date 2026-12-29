---
id: course-random-variables-distributions
title: 随机变量与分布：平均多少，又会波动多少
description: 从四次短练习理解随机变量、期望和方差，区分总体与样本方差，认识伯努利、类别和连续分布。
kind: course
part: 第三编 · 数学与机器学习
order: 305
prerequisites:
  - id: course-probability-from-counts
    title: 从频率到概率：条件、独立与贝叶斯
    link: ./probability-from-counts
related:
  - course-numpy-shapes-axes-broadcasting
goals:
  - 从随机结果构造数值变量，并写出它的分布
  - 手算期望、方差与标准差，解释单位及其局限
  - 根据统计目标选择除以 n 或 n-1
  - 区分类别概率与连续密度，不把密度高度当概率
sources:
  - title: MIT 18.05 — Beta 与伯努利共轭更新
    url: https://ocw.mit.edu/courses/18-05-introduction-to-probability-and-statistics-spring-2022/mit18_05_s22_class15-prep.pdf
    version: 2022 年春季，第 5.1 与 5.2 节
  - title: MIT 18.05 — 后验预测
    url: https://ocw.mit.edu/courses/18-05-introduction-to-probability-and-statistics-spring-2022/mit18_05_s22_class12-prep-a.pdf
    version: 2022 年春季，第 3.2 节
  - title: Datawhale math-for-ai — 概率统计量与独立性
    url: https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/ch6/ch6_4.md
    version: 8a73d6b3c037981f575b877c77b7c7eda9ea32cc
  - title: H. Pishro-Nik — Variance
    url: https://www.probabilitycourse.com/chapter3/3_2_4_variance.php
    version: 作者在线教材，2026-09-19 核查
  - title: NumPy var
    url: https://numpy.org/doc/stable/reference/generated/numpy.var.html
    version: NumPy 2.5 文档，2026-09-19 核查
  - title: Python statistics — NormalDist
    url: https://docs.python.org/3/library/statistics.html#statistics.NormalDist
    version: Python 3.14 文档，2026-09-19 核查
  - title: NumPy Generator.choice
    url: https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.choice.html
    version: NumPy 2.5 文档，2026-09-19 核查
---

# 随机变量与分布：平均多少，又会波动多少

“这道题是否答对”是一个事件。“一次练习错了几题”则是一个数。学习助手还可能关心完成时间、一次预测的误差，或者一批练习的平均成绩。

先看一组新的教学记录：四次练习，每次两道题，错题数分别为 `0、1、1、2`。我们规定从四条记录中等可能抽一条，研究抽到的错题数。这里仍然是在分析一个明确构造的抽取过程，不是在声称所有真实练习都服从这组规律。

## 随机变量是把结果变成数的规则

随机抽到哪个记录编号，是一次结果；把这个结果转换成错题数的规则，叫作**随机变量**。用 $X$ 表示它。

<div class="compact-numbers">

| 抽到的记录 | 题数 | 答对数 | $X$：错题数 |
|---|---:|---:|---:|
| s1 | 2 | 2 | 0 |
| s2 | 2 | 1 | 1 |
| s3 | 2 | 1 | 1 |
| s4 | 2 | 0 | 2 |

</div>

记录 s2 和 s3 不同，但经过这个规则都得到 $X=1$。因此，列出错题数的概率时，要把它们合并：

$$
P(X=0)=\frac14,\qquad
P(X=1)=\frac12,\qquad
P(X=2)=\frac14
$$

给每个可能的数值分配概率，就是 $X$ 的**概率分布**。只有有限个或可以逐个列出的数值时，称为离散随机变量；上面的分布也可以写成一张数值与概率的对照表。

大写 $X$ 表示取值前的规则；小写 $x$ 常表示已经取得的某个具体数。例如观测到 $x=2$，不代表 $X$ 从此永远等于 2。

## 期望就是按概率加权的平均

四条记录的平均错题数是：

$$
\frac{0+1+1+2}{4}=1
$$

按刚才的分布计算，同样得到：

$$
\mathbb E[X]
=0\times\frac14+1\times\frac12+2\times\frac14
=1
$$

$\mathbb E[X]$ 读作“$X$ 的期望”。它是按照各取值的概率计算的加权平均，不是“最希望发生的数”，也不一定是最常出现的数。

对有限个可能值 $x_1,\ldots,x_k$，相应概率为 $p_1,\ldots,p_k$：

$$
\mu=\mathbb E[X]=\sum_{i=1}^{k}p_ix_i
$$

$\mu$ 是均值的常用符号，读作“缪”；这里没有新增运算，只是给这个加权平均起个短名字。它也正是两个向量 $p$ 与 $x$ 的点积。

本章代码可分别保存为 `llm-study/distribution_demo.py`，使用现有 NumPy 环境运行。Windows 命令为 `.\.venv\Scripts\python.exe -X utf8 distribution_demo.py`；macOS/Linux 为 `./.venv/bin/python -X utf8 distribution_demo.py`。每段替换全部文件内容后单独运行。

```python
import numpy as np

values = np.array([0, 1, 2], dtype=np.float64)
probabilities = np.array([0.25, 0.5, 0.25], dtype=np.float64)
mean = probabilities @ values
print("期望：", mean)
print("四条记录的均值：", np.mean([0, 1, 1, 2]))
```

两行都是 `1.0`。概率向量的和必须为 1，否则这段点积虽然仍能计算，却不再是这里定义的期望。

期望还可能不是任何一次能出现的结果。假设只有 0 和 1 两种结果，各有一半概率，期望为 0.5，但一次结果不会是“半次答对”。

## 均值一样，波动可以完全不同

另一个抽取过程每次都返回错题数 1，均值也是 1。它与 `0、1、1、2` 的区别在于：一个完全不变，另一个会在均值附近波动。

先计算当前例子到均值的差：

$$
[0-1,\ 1-1,\ 1-1,\ 2-1]=[-1,\ 0,\ 0,\ 1]
$$

直接平均这些差会得到 0，正负抵消，看不出波动。把每项平方再平均：

$$
\frac{(-1)^2+0^2+0^2+1^2}{4}=\frac12
$$

这就是当前分布的**方差**：

$$
\operatorname{Var}(X)=\mathbb E[(X-\mu)^2]
=\sum_i p_i(x_i-\mu)^2
$$

方差不会为负。错题数的单位是“题”，方差的单位则是“题的平方”。把方差开平方，得到和原变量单位一致的**标准差**：

$$
\sigma=\sqrt{\operatorname{Var}(X)}
=\sqrt{0.5}\approx0.7071
$$

$\sigma$ 读作“西格玛”。标准差为 0.7071 题，不表示每次都恰好偏离均值这么多；它概括的是平方偏离的平均程度。[方差的定义与单位](https://www.probabilitycourse.com/chapter3/3_2_4_variance.php)可以和这组手算对应。

```python
import numpy as np

values = np.array([0, 1, 2], dtype=np.float64)
p = np.array([0.25, 0.5, 0.25], dtype=np.float64)
mean = p @ values
variance = p @ ((values - mean) ** 2)

print("均值：", mean)
print("方差：", variance)
print("标准差：", variance ** 0.5)
print("另一种方差算法：", p @ (values ** 2) - mean ** 2)
```

结果为 `1.0`、`0.5`、约 `0.70710678` 和 `0.5`。

最后一行使用恒等式 $\operatorname{Var}(X)=\mathbb E[X^2]-\mu^2$。把 $(X-\mu)^2$ 展开成 $X^2-2\mu X+\mu^2$，逐项求期望，再用 $\mathbb E[X]=\mu$，就得到它。

这个恒等式便于推导，但对很大且彼此接近的浮点数，两个大数相减可能损失精度。写实际统计程序时优先用库函数或中心化后的计算，不因公式更短就假定数值更稳。

## 描述这四条，还是估计更多记录

如果这四条就是我们关心的完整集合，而且每条等可能，刚才除以 4 的计算就是它的总体方差。

另一种任务是：四条只是从更大的随机过程取得的样本，我们希望估计那个过程的方差。这时总体均值通常未知，只能先用样本均值代替。对于**独立、来自同一分布、方差有限**的 $n$ 个观察值，一种常用的无偏方差估计是：

$$
s^2=\frac{1}{n-1}\sum_{i=1}^{n}(x_i-\bar x)^2,
\qquad
\bar x=\frac1n\sum_{i=1}^{n}x_i
$$

$\bar x$ 是当前样本均值，$s^2$ 是方差的估计值。**无偏**表示如果按同样的抽样规则反复取样，再把这些估计值平均，平均会等于总体方差；它不保证手头这一小组样本恰好估准。

同样的 `[0,1,1,2]`，偏差平方和为 2，除以 $n=4$ 得到 $0.5$，除以 $n-1=3$ 得到 $2/3$。不是哪个公式普遍“更正确”，而是统计目标不同。

```python
import numpy as np

sample = np.array([0, 1, 1, 2], dtype=np.float64)
print("描述这四条：", sample.var(ddof=0))
print("无偏方差估计：", sample.var(ddof=1))
```

输出 `0.5` 和约 `0.66666667`。`ddof` 指从分母里的样本数中减去多少，NumPy 默认是 0；想用 $n-1$，要明确写 1。[NumPy var 文档](https://numpy.org/doc/stable/reference/generated/numpy.var.html)说明了这两种用途。

如果只有一条样本，描述它本身的方差可以为 0，但无法用它计算分母为 $n-1$ 的估计。程序应报告样本不足，而不是把出现的无效数值悄悄替换成 0。

<details>
<summary>为什么除以 n 有时会把总体波动估小？用两次抽样看一次</summary>

假设总体只有 0、1 两种数，各有一半概率。总体均值是 $1/2$，总体方差是 $1/4$。

独立抽两次，有四种等可能样本：

<div class="compact-numbers">

| 样本 | 样本均值 | 除以 2 的方差 | 除以 1 的方差 |
|---|---:|---:|---:|
| [0,0] | 0 | 0 | 0 |
| [0,1] | 0.5 | 0.25 | 0.5 |
| [1,0] | 0.5 | 0.25 | 0.5 |
| [1,1] | 1 | 0 | 0 |

</div>

第三列的平均为 $0.125$，比总体方差 $0.25$ 小。第四列的平均才等于 $0.25$。当样本碰巧全是 0 或全是 1 时，用样本自己的均值作中心，会看不见总体另一侧的波动。

这个小例子展示了修正的作用。一般的 $n-1$ 结论需要前面说明的抽样假设；相关时间序列、选择性收集的数据，不能仅靠改分母解决问题。

</details>

## 两种常见的离散分布

一次作答只有“对、错”，可以用数值 $Z=1$ 表示答对、$Z=0$ 表示答错。设答对概率为 $p$，则：

$$
P(Z=1)=p,\qquad P(Z=0)=1-p
$$

这叫**伯努利分布**，英文 Bernoulli。$p$ 可以在 0 到 1 之间变化。根据期望定义：

$$
\mathbb E[Z]=0(1-p)+1p=p
$$

因为 0 与 1 的平方仍是自身，$\mathbb E[Z^2]=p$，所以：

$$
\operatorname{Var}(Z)=p-p^2=p(1-p)
$$

例如 $p=0.75$ 时，方差为 $0.1875$。这只是一个单次结果的概率模型；说每次都服从同一个伯努利分布，还没有说明多次之间一定独立。

如果助手从“概念题、计算题、代码题”中抽取一种题型，用概率 `[0.5,0.3,0.2]` 表示三类的机会，就得到**类别分布**，英文 Categorical。各项非负，总和为 1，类别不必是数字。

把这三类编码为 0、1、2 只是方便索引；“平均类别编号为 0.7”通常没有教学含义。若需要保留类别的数值表示，可以用 `[1,0,0]`、`[0,1,0]`、`[0,0,1]` 分别表示三类，这叫**独热编码**：属于哪一类，就把那个位置置 1。

下面从人工指定的类别分布抽 1000 次：

```python
import numpy as np

topics = np.array(["概念题", "计算题", "代码题"])
p = np.array([0.5, 0.3, 0.2], dtype=np.float64)
rng = np.random.default_rng(2026)
draws = rng.choice(topics, size=1000, replace=True, p=p)

for topic in topics:
    count = int((draws == topic).sum())
    print(topic, count, count / len(draws))
print("总抽取次数：", len(draws))
```

`rng` 是随机数生成器，`2026` 是初始化它的种子；在相同实现与执行顺序下可重现这次伪随机实验。`replace=True` 表示每次抽完仍保留所有类别，后面可以再次抽到同一类。`p` 是我们给定的抽样概率，[choice 的参数定义](https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.choice.html)与这里一致。

总次数必须为 1000，三类计数加起来也必须为 1000。频率通常在指定概率附近，但不保证恰好是 500、300、200；换种子也会变化。这里没有任何语言模型参与，观察到的分布由我们给出的 `p` 决定。

## 连续数值不能用“每个点各占多少”来理解

错题数是整数，时间或测量误差却常被看作连续数值。为了先讲清一个区别，规定一个理想过程：在 0 到 0.5 秒之间均匀选一个等待时间 $T$。

“均匀”表示相同长度的区间有相同概率。整个区间长度为 0.5，概率为 1，所以每秒对应的概率密度高度为：

$$
f(t)=2,\qquad 0\le t\le0.5
$$

区间外密度为 0。这个**概率密度**可以大于 1；概率取决于区间下方的面积，而不是某个点的高度。例如：

$$
P(0.1\le T\le0.2)=2\times(0.2-0.1)=0.2
$$

高度 2 的单位是每秒，乘以宽度 0.1 秒才得到无单位的概率 0.2。在这个连续模型中，一个精确点没有宽度，单点概率为 0；不能因此说某个实际结果不可能出现，或者说附近一段区间概率也是 0。

实际计时器显示 `0.20` 秒，通常已经经过舍入，代表一个小区间。它不是数学上无限精确的那个点。这也是连续建模与有限精度记录之间的区别。

![离散分布中错题数0、1、2的概率分别是0.25、0.5、0.25；连续等待时间分布的密度为每秒2，0.1到0.2秒区间的阴影面积为0.2。](/images/math/probability-mass-and-density.png)

上图直接按本章的两组人工分布绘制。离散图的柱高就是对应取值的概率，柱宽只是绘图选择；连续图则要把密度乘以区间宽度，这里阴影部分的概率是 0.2。两幅图的纵轴含义不同。

把从最左边到位置 $t$ 的概率累加起来，记作：

$$
F(t)=P(T\le t)
$$

这叫**累积分布函数**，英文缩写 CDF。两个位置的累计值相减，得到 $F(b)-F(a)=P(a<T\le b)$。对于这里的均匀分布，$F(0.2)=0.4$、$F(0.1)=0.2$，差为 0.2；连续模型在端点没有概率，因此本例包含或排除端点不改变结果。CDF 也适用于离散变量，但离散变量的端点可能有概率，不能随意忽略这个区别。连续密度则不是所有随机变量都有。

## 正态分布先看中心、宽度与区间

另一种常见的连续分布是**正态分布**，也叫高斯分布（Normal / Gaussian）。它的密度曲线在均值两侧对称，中心最高，往两边逐渐降低；均值 $\mu$ 决定中心，标准差 $\sigma>0$ 决定宽度。

记作 $X\sim\mathcal N(\mu,\sigma^2)$。符号 $\sim$ 在这里读作“服从”，括号第二项是方差 $\sigma^2$，不是标准差。

可以先用 Python 的标准库查看一个指定分布，不必自己实现面积计算：

```python
from statistics import NormalDist

distribution = NormalDist(mu=0.0, sigma=0.1)
print("中心的密度：", round(distribution.pdf(0.0), 6))
print("落在正负一个标准差内：",
      round(distribution.cdf(0.1) - distribution.cdf(-0.1), 6))
print("落在正负两个标准差内：",
      round(distribution.cdf(0.2) - distribution.cdf(-0.2), 6))
```

输出约为 `3.989423`、`0.682689`、`0.9545`。`pdf` 返回密度高度，`cdf` 返回累计概率；所以第一个结果大于 1 并没有问题。`NormalDist` 的 `sigma` 参数填写标准差 0.1，方差则是 0.01。[Python 官方说明](https://docs.python.org/3/library/statistics.html#statistics.NormalDist)明确区分了这几个量。

这个模型适合用来认识某些正负测量误差，也常见于模型初始化中的随机数生成。正态分布允许整个实数范围内的取值；不是“看到数据像钟形”就能保证服从正态，也不能把允许负数的完整正态分布直接当作严格非负时间的精确规律。

<details>
<summary>两个量会不会一起变化：协方差的第一眼</summary>

单个量的方差看它与自身均值的偏离。两个量可以比较各自偏离的乘积：

$$
\operatorname{Cov}(X,Y)
=\mathbb E[(X-\mathbb E[X])(Y-\mathbb E[Y])]
$$

这叫**协方差**。两者经常同时高于均值或同时低于均值，乘积会偏正；经常一高一低，乘积会偏负。它也受单位与尺度影响。

独立且相关期望存在时，协方差为 0；反过来不能只凭协方差为 0 断言独立。让 $X$ 等可能取 $-1,0,1$，并令 $Y=X^2$。$X$ 的均值为 0，$Y$ 的均值为 $2/3$，两者协方差为 0；但知道 $X=0$ 就确定 $Y=0$，显然存在依赖。

可直接检查：

```python
import numpy as np

x = np.array([-1, 0, 1], dtype=np.float64)
y = x ** 2
print(np.mean((x - x.mean()) * (y - y.mean())))
```

输出 `0.0`。它只排除了这种平均乘积所反映的线性关联，没有排除所有关系。

</details>

## 深入练习：四张卡通过三张，怎样预测下一张？ {#predict-next-card}

把四张卡的检查结果依次记作 1、1、0、1，1 表示通过。这四张的通过比例可以直接数，等于 $3/4$。预测下一张时，我们多作一个假设：题源和检查器固定，给定一个未知的通过率 $p$ 后，各次结果独立。

若 $p$ 已知，这个顺序出现的概率是 $p^3(1-p)$。固定观测结果，反过来问哪个 $p$ 最能解释它，就把这个式子当作**似然**。它在 $p=3/4$ 处最大，这个点叫最大似然估计（MLE）。若只记录“恰有三张通过”，四个可能顺序贡献相同，似然要乘 4，最大点仍在原处。

也可以在看数据前，给 $p$ 的各种取值分配不同权重。本题选 $\operatorname{Beta}(2,3)$ 作为教学先验。一般 Beta 密度正比于 $p^{a-1}(1-p)^{b-1}$，$a,b>0$。把先验乘上这四次观测的似然，两个指数分别从 1、2 加到 4、3。归一化后得到 $\operatorname{Beta}(5,4)$。更新后仍是 Beta 分布，这就是 Beta 对伯努利似然的**共轭**。先验形状来自本题的建模选择。[MIT 18.05 的共轭更新表](https://ocw.mit.edu/courses/18-05-introduction-to-probability-and-statistics-spring-2022/mit18_05_s22_class15-prep.pdf#page=4)

后验密度最高的位置叫最大后验估计（MAP）。本例使 $p^4(1-p)^3$ 最大的是 $4/7$。如果关心下一张是否通过，则要把每个 $p$ 的条件预测按后验密度取平均。$\operatorname{Beta}(A,B)$ 的均值是 $A/(A+B)$，所以**下一张通过的预测概率为 $5/9$**。3/4、4/7 和 5/9 对应三个具体问题。[后验加权预测的原理](https://ocw.mit.edu/courses/18-05-introduction-to-probability-and-statistics-spring-2022/mit18_05_s22_class12-prep-a.pdf#page=3)

<details>
<summary>为什么预测接下来两张都通过，不能直接把 5/9 平方？</summary>

沿着“两张都通过”这条路径，第一张通过的概率是 $5/9$。已经观察到第一张通过时，后验变为 $\operatorname{Beta}(6,4)$，第二张通过的条件概率为 $6/10$。连乘得到 $1/3$。两次观测共用一个未知的 $p$，第一张的结果会更新对第二张的预测。

再检查先验对拟合的影响。在负对数似然上加上负对数先验，便得到 MAP 的优化目标，相差一个与 $p$ 无关的常数。这里增加的项是 $-(a-1)\log p-(b-1)\log(1-p)$。换用均匀先验 $\operatorname{Beta}(1,1)$，这一项变为零，MAP 回到 $3/4$，预测均值则是 $4/6$。不同先验会带来不同的惩罚形式。

</details>

[下载第三编深入练习包](/labs/math-deeper/math-deeper-v1.zip)。在含有 `labs` 的目录运行 `python labs/07-probability/posterior_counts.py`，对照 `mle`、`map`、`predict_one` 和 `predict_both`。先加上 `1101 --alpha 1 --beta 1`，保持四张卡的顺序不变，只换成均匀先验。再单独把 `1101` 改成 `1011`。按本题假设，两次都是三张通过、一张未通过，预测仍是 $4/6$。若不同位置的通过率也不同，就要重新检查这条假设。包里的 `posterior-prediction.md` 展开了求极值与积分的步骤。

## 练习：先决定是在描述还是在估计

**1.** 某分布以 0.75 的概率取 0、0.25 的概率取 4。它的期望是多少？一次能取到这个期望吗？

<details>
<summary>查看答案</summary>

期望为 $0\times0.75+4\times0.25=1$，但一次只能取 0 或 4，不能取 1。期望是概率加权平均，不必是一个可出现的结果。

</details>

**2.** 上题分布与本章均值为 1 的错题分布相比，哪个波动更大？

<details>
<summary>查看答案</summary>

上题方差为 $(0-1)^2\times0.75+(4-1)^2\times0.25=3$，大于本章的 0.5。均值相同不能说明分布相同。

</details>

**3.** 完整集合只有 `[2,4]` 两个等可能数。总体方差是多少？若把这两个数当作独立同分布样本，常用无偏方差估计又是多少？

<details>
<summary>查看答案</summary>

均值为 3，偏差平方和为 $1+1=2$。描述完整集合时除以 2，得到总体方差 1；以它们估计未知总体方差时，分母为 $2-1=1$，估计值为 2。第二个数不保证等于未知总体真实方差。

</details>

**4.** 均匀等待模型的密度是 2。落在 0.2 到 0.4 秒之间的概率是多少？恰好等于 0.3 秒的单点概率呢？

<details>
<summary>查看答案</summary>

区间概率为 $2\times0.2=0.4$。理想连续模型中的单点概率为 0。密度高度、区间概率与仪器舍入后的记录频率是三个不同量。

</details>

**5.** `NormalDist(mu=2, sigma=3)` 的方差是多少？把 `sigma` 改成 9，是否只是改成“方差参数写法”？

<details>
<summary>查看答案</summary>

原方差为 $3^2=9$。把 `sigma` 改为 9 会把标准差变成 9、方差变成 81，分布本身已经改变。接口参数名和数学记号必须逐项核对。

</details>

**6.** 将四条错题数都加 5，均值、方差、标准差怎样变化？都乘 5 呢？

<details>
<summary>查看答案</summary>

都加 5：均值从 1 变成 6，偏离均值的差没有改变，方差仍为 0.5，标准差仍为 $\sqrt{0.5}$。

都乘 5：均值变成 5，偏差也乘 5，平方偏差乘 25；方差变成 12.5，标准差乘 5。一般有 $\operatorname{Var}(aX+b)=a^2\operatorname{Var}(X)$；标准差乘 $|a|$，即使 $a$ 为负也不能出现负标准差。

</details>

计算一个平均损失时，我们实际上是在对不同结果的代价求平均。下一章[对数、熵与交叉熵](./logarithms-entropy-cross-entropy)会规定一种与预测概率有关的代价：把真实结果预测得越不可能，代价就越高。对数会把这种想法写成可计算的公式。
