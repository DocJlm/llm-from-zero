---
id: course-multiclass-softmax-cross-entropy
title: 多分类与稳定 softmax：让一行分数形成一个分布
description: 将同一批提问分成概念、数学、代码三类，推导 softmax 交叉熵的 p-onehot 梯度，解释按行归一化、稳定对数概率与矩阵参数更新。
kind: course
part: 第三编 · 数学与机器学习
order: 311
prerequisites:
  - id: course-binary-logistic-regression
    title: 二分类与 sigmoid：从分数到概率，再到训练
    link: ./binary-classification-logistic-regression
related:
  - course-logarithms-entropy-cross-entropy
  - course-numpy-shapes-axes-broadcasting
goals:
  - 为单标签多分类构造每行和为 1 的概率分布
  - 手算 softmax 交叉熵及其对每个 logit 的梯度
  - 用减最大值和对数求和处理极端 logits
  - 从 logit 梯度推导 W 和 b 的形状与更新
  - 区分概率、argmax 类别、损失口径和人工特征边界
sources:
  - title: Datawhale thorough-pytorch — 损失函数
    url: https://github.com/datawhalechina/thorough-pytorch/blob/4fe55664dc6b37dd32d551a96e317a61ba69e83e/source/第三章/3.6%20损失函数.md
    version: 4fe55664dc6b37dd32d551a96e317a61ba69e83e
  - title: Dive into Deep Learning — Cross-Entropy
    url: https://d2l.ai/chapter_mdl-information-theory/mdl-information-theory.html#cross-entropy
    version: 原阅读范围为 1.0.3 版第 22.11.5 节正文与代码，2026-12-13 另核新版第 25.1.2.3 节的定义和分解式
  - title: NumPy logaddexp
    url: https://numpy.org/doc/stable/reference/generated/numpy.logaddexp.html
    version: NumPy 2.5，接口正文与示例完整核查，2026-09-19
---

# 多分类与稳定 softmax：让一行分数形成一个分布

上一章把“概念”和“数学”都合成了“其他”。现在保留这两类，学习助手要从**概念、数学、代码**三个入口中选择一个。

任务标签顺序固定为 `0=概念、1=数学、2=代码`。这几个数字是类别编号，不表示数学比概念“大 1”、代码又“大 1”。当前任务规定每条文本只有一个主要类别；如果允许一条提问同时属于多个标签，就需要重新定义输出和损失，不能照搬本章的单标签约定。

数据、三组关键词和训练/验证划分沿用[二分类章](./binary-classification-logistic-regression)。下面的完整程序也会重新列出文本，因此可以独立运行。

## 每个类别给一个分数

现在不只算一个 logit，而是给每条输入算三个：

$$
z=[z_0,z_1,z_2]
$$

例如三个分数为 $[\ln2,0,0]$，意思是给概念类一个更高的分数。它们仍不是概率：有的可以为负，总和也不必是 1。

**softmax** 按下面的方法把分数变成概率：

$$
p_j=\frac{e^{z_j}}{\sum_{k=0}^{C-1}e^{z_k}}
$$

$C$ 是类别数，这里为 3；$j$ 指当前类别，$k$ 遍历所有类别。先取指数使各项为正，再除以同一个总和，得到和为 1 的一行概率。

手算 $z=[\ln2,0,0]$：指数为 $[2,1,1]$，总和为 4，所以：

$$
p=[0.5,0.25,0.25]
$$

最大概率类别是概念。取最大值对应的编号，叫 **argmax**；它输出类别索引，不输出概率。在这个单标签任务里，三类相互竞争，增大某个 logit 会挤占其他类的概率。

分别对三个分数做 sigmoid 不会得到这个约束。例如三个零分数会各得 0.5，加起来为 1.5。多个独立 sigmoid 可以用于其他任务，但不是当前“一条只能选一类”的 softmax。

## 对数概率让损失更直接

如果实际类别为 $t$，单条交叉熵为：

$$
\ell=-\ln p_t
$$

在上例中，实际是数学类 $t=1$，损失为 $-\ln0.25=\ln4\approx1.386294$。不要因为概念概率最高，就拿它的 0.5 评分。

把“数学”写成一行标签 `[0, 1, 0]`。如果按三个标签数值给三项负对数概率加权，第一项和第三项都乘以 0，只剩中间一项。这就解释了为什么上面的式子只用真实类别的概率。回看“对数、熵与交叉熵”一课时，要留意字母的含义。那里的第一个分布给出权重，本章后面用 `q` 表示这行标签，用 `p` 表示模型预测。无论字母怎么取，放在对数里面的都是模型给出的概率。

令 $S=\sum_k e^{z_k}$，则：

$$
\ln p_j=z_j-\ln S,\qquad
\ell=\ln S-z_t
$$

其中 $\ln\sum_k e^{z_k}$ 常叫 **logsumexp**，即“指数求和后取对数”。这不是新的概率模型，而是把同一个损失换一种计算形式。

本章前四段 Python 各自带有完整输入，可以分别保存为 `llm-study/softmax_demo.py`。Windows 使用 `.\.venv\Scripts\python.exe -X utf8 softmax_demo.py`；macOS/Linux 使用 `./.venv/bin/python -X utf8 softmax_demo.py`。最后的[复算练习](#reopen-prediction)需要先运行实验包里的训练脚本，那里会另行说明文件和位置。

```python
import numpy as np

z = np.array([[np.log(2), 0.0, 0.0]], dtype=np.float64)
shifted = z - z.max(axis=1, keepdims=True)
log_probabilities = shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))
probabilities = np.exp(log_probabilities)
print("概率：", probabilities)
print("实际数学类的损失：", -log_probabilities[0, 1])
print("预测类别编号：", probabilities.argmax(axis=1))
```

概率为 `[[0.5,0.25,0.25]]`，损失约为 1.386294，预测编号为 `[0]`。数组形状保持 `(1,3)`，即使只有一条记录，也保留样本轴。

## 减最大值没有改变分类分布

刚才的代码先从一行分数减去了这一行的最大值。对同一行减任何常数 $m$，softmax 都不变，因为分子分母同时乘了 $e^{-m}$：

$$
\frac{e^{z_j-m}}{\sum_k e^{z_k-m}}
=\frac{e^{z_j}}{\sum_k e^{z_k}}
$$

取 $m=\max_j z_j$，那么平移后的每项都不大于零，至少一项为零。指数不会因正数太大而溢出，指数总和也至少为 1。

稳定的 logsumexp 写为：

$$
\operatorname{LSE}(z)
=m+\ln\sum_k e^{z_k-m}
$$

计算对数概率时，让共同的 $m$ 直接抵消：

$$
\ln p_j
=(z_j-m)-\ln\sum_k e^{z_k-m}
$$

这样不必先得到很大的 LSE，再与很大的原 logit 相减。逐行减最大值是等价改写，不是截断分数，也不需要把梯度偷偷置零。

看两个极端例子：

```python
import numpy as np

z = np.array([
    [1000.0, -1000.0, 0.0],
    [-1000.0, 1000.0, 0.0],
])
labels = np.array([1, 1], dtype=np.int64)
shifted = z - z.max(axis=1, keepdims=True)
log_p = shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))
p = np.exp(log_p)
losses = -log_p[np.arange(len(labels)), labels]
print("概率：", p)
print("对数概率：", log_p)
print("逐条损失：", losses)
print("损失有限：", np.isfinite(losses).all())
```

第一条把真实数学类排得极低，损失为 2000；第二条高置信度选对，损失在 float64 中接近到 0。第一条的数学类概率可能下溢为 0，但其对数概率仍能保存为 −2000。

因此应直接保留 `log_p`，不能先做 `p=np.exp(log_p)`，再用 `np.log(p)` 把已经丢失的信息“算回来”。也不应给零概率统一加一个小数：那会把 2000 的损失变成由这个小数决定的另一种分数。

NumPy 的 `logaddexp` 是两个输入版本的稳定对数求和；本章对一整行显式实现减最大值版本，便于检查归一化轴。这里演示有限的正负一千，不声称任意接近浮点上限的两数相减都永不溢出。

## 梯度为什么是概率减独热标签

单条损失已经写成：

$$
\ell=\ln S-z_t,\qquad S=\sum_k e^{z_k}
$$

对第 $j$ 个 logit 求偏导。第一项经过对数和指数：

$$
\frac{\partial\ln S}{\partial z_j}
=\frac1S e^{z_j}=p_j
$$

第二项只有在 $j=t$ 时对 $z_j$ 的导数为 −1，其他位置为 0。用独热标签 $q$ 表示：真实类别位置为 1，其余为 0。于是：

$$
\frac{\partial\ell}{\partial z_j}=p_j-q_j
$$

把整行写出来，就是 $p-q$。例如刚才的概率 $[0.5,0.25,0.25]$、真实数学类的独热标签 $[0,1,0]$，梯度为：

$$
g_z=[0.5,-0.75,0.25]
$$

梯度下降会倾向减少两个错误类的 logit，增加真实类的 logit。三项相加为 0；这与“给一行全部分数加同一个常数，不改变损失”的性质一致。

<details>
<summary>如果先对 softmax 本身求导，会得到什么？</summary>

由 $p_i=\exp(z_i-\ln S)$，对 $z_j$ 用链式法则：

$$
\frac{\partial p_i}{\partial z_j}
=p_i(\delta_{ij}-p_j)
$$

$\delta_{ij}$ 在 $i=j$ 时为 1，否则为 0。对角项是 $p_i(1-p_i)$，不同类别之间的项是 $-p_ip_j$，说明一个分数会影响整行概率。

将真实类别损失 $-\ln p_t$ 的导数接上：

$$
\begin{aligned}
\frac{\partial\ell}{\partial z_j}
&=-\frac1{p_t}\,p_t(\delta_{tj}-p_j)\\
&=p_j-\delta_{tj}
\end{aligned}
$$

同样得到 $p-q$。这里每个概率占一行，每个分数占一列，正是[第 308 课的雅可比矩阵](./chain-rule-computation-graphs#two-predictions)。实现训练时不必构造每行 `C×C` 的完整导数矩阵；利用化简可直接得到需要的损失梯度。

</details>

## 权重现在是一张矩阵

每个类别都需要自己的一组特征权重。令：

- $X$ 的形状为 `(n,d)`：样本数、特征数。
- $W$ 的形状为 `(d,C)`：每一列是一类的权重。
- $b$ 的形状为 `(C,)`：每类一个偏置。
- $Z=XW+b$ 和概率 $P$ 的形状都为 `(n,C)`。

偏置通过广播加到每一行。平均损失为 $L=(1/n)\sum_i\ell_i$，因此：

$$
G=\frac{P-Q}{n}
$$

$Q$ 的每行是一个独热标签，$G$ 是损失对 logits 的梯度，形状 `(n,C)`。沿矩阵乘法往回传：

$$
\frac{\partial L}{\partial W}=X^\top G,
\qquad
\frac{\partial L}{\partial b}=\sum_i G_{i,:}
$$

第一项形状为 `(d,n) @ (n,C) → (d,C)`；第二项沿样本轴求和，得到 `(C,)`。分母 $n$ 已包含在 $G$ 中，后面求和时不再除一次。

例如两条样本、两个特征、三个类别，故意让特征数和类别数不同：

```python
import numpy as np

X = np.array([[1.0, 0.0], [0.0, 2.0]])
labels = np.array([0, 2], dtype=np.int64)
W = np.zeros((2, 3))
b = np.zeros(3)
Z = X @ W + b
shifted = Z - Z.max(axis=1, keepdims=True)
P = np.exp(shifted) / np.exp(shifted).sum(axis=1, keepdims=True)
G = P.copy()
G[np.arange(len(labels)), labels] -= 1
G /= len(labels)
g_W = X.T @ G
g_b = G.sum(axis=0)
print("G：", G)
print("W 梯度形状：", g_W.shape)
print("W 梯度：", g_W)
print("b 梯度：", g_b)
```

初始概率每项为 $1/3$。权重梯度为：

$$
g_W=
\begin{bmatrix}
-1/3&1/6&1/6\\
1/3&1/3&-2/3
\end{bmatrix}
$$

偏置梯度为 $[-1/6,1/3,-1/6]$。不要因上一个任务刚好有三个特征、三个类别，就把 $W$ 的两个轴交换还误以为正确。

## 用相同文本实际训练三个类别

下面完整程序复用上一章的特征定义和九条训练文本。标签恢复为三类，形状是 `(9,)` 的整数数组；计算时通过索引减 1，无需先保存整张独热矩阵。

```python
import numpy as np

groups = [("什么", "解释", "含义"),
          ("计算", "概率", "矩阵"),
          ("代码", "python", "报错")]


def encode(texts):
    return np.array([
        [sum(word in text.lower() for word in group) for group in groups]
        for text in texts
    ], dtype=np.float64)


def log_softmax(z):
    shifted = z - z.max(axis=1, keepdims=True)
    return shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))


train = ["解释 token 的含义", "什么是训练", "解释矩阵的含义",
         "计算两个概率的和", "计算矩阵乘积", "请计算结果并解释步骤",
         "给我 Python 代码", "这段代码报错了", "用代码计算概率"]
valid = ["这个 token 有什么含义", "请解释怎么计算概率", "请用 Python 解释这段代码"]
X, Xv = encode(train), encode(valid)
y = np.array([0, 0, 0, 1, 1, 1, 2, 2, 2], dtype=np.int64)
yv = np.array([0, 1, 2], dtype=np.int64)
W = np.zeros((3, 3))
b = np.zeros(3)

for step in range(401):
    log_p = log_softmax(X @ W + b)
    loss = float(-log_p[np.arange(len(y)), y].mean())
    if step in (0, 1, 100, 400):
        log_pv = log_softmax(Xv @ W + b)
        valid_loss = float(-log_pv[np.arange(len(yv)), yv].mean())
        accuracy = float(np.mean(log_pv.argmax(axis=1) == yv))
        print(step, round(loss, 6), round(valid_loss, 6), accuracy)
    if step == 400:
        break
    G = np.exp(log_p)
    G[np.arange(len(y)), y] -= 1
    G /= len(y)
    g_W = X.T @ G
    g_b = G.sum(axis=0)
    W -= 0.3 * g_W
    b -= 0.3 * g_b

print("验证概率：")
print(np.round(np.exp(log_softmax(Xv @ W + b)), 6))
```

代码各行先得到当前全部梯度，再更新参数。每一步都用九条训练记录，400 次实际更新的结果为：

```text
0   1.098612 1.098612 0.3333333333333333
1   0.960502 0.946948 1.0
100 0.147641 0.059791 1.0
400 0.056719 0.014612 1.0
```

三条验证概率约为：

$$
\begin{bmatrix}
0.998776&0.001156&0.000068\\
0.002388&0.988590&0.009023\\
0.030633&0.000023&0.969344
\end{bmatrix}
$$

每行按“概念、数学、代码”排列。舍入后的行和可能与 1 相差最后一位，不要用显示小数重新判断原数组是否合法。

三类训练数量相同，因此训练类别频率基线给出 $[1/3,1/3,1/3]$，每条损失为 $\ln3\approx1.098612$。若以第一个最大值作为并列时的决策，永远选概念，验证准确率为 $1/3$。

当前训练提高了这份小数据上的结果，但仍受人工关键词表示限制。它没有因此学会词序、否定关系或新领域；三条验证记录也不足以证明模型输出 0.97 的时候长期恰有 97% 正确。

![实际运行的 401 个状态：训练与验证交叉熵继续下降，而三条验证记录的准确率从第 1 步起便保持三条全对。](/images/math/classification-real-history.png)

图中每个状态来自配套程序保存的实际 CPU 运行记录，包括尚未更新参数的第 0 步。验证准确率只看最大概率落在哪一类；交叉熵还看分给真实类别的概率有多大。所以两者可以同时出现“一条水平线”和“一条下降曲线”。这里观察到的下降也不保证换一组数据后仍然成立。

## 出错时先查轴和输入是什么

softmax 在本章沿类别轴 `axis=1` 归一化。一行必须形成一个分布；若沿 `axis=0`，就让同一类别在不同样本间争分母，某条文本的概率还会随着同批其他文本变化。

输入损失的是 logits 或已明确计算的对数概率。不要把 softmax 后的概率重新当 logits 再做一次 softmax。例如把 `[0.99,0.005,0.005]` 当三个分数，重新归一化会压低原本的置信度，已经改变了模型。

本章标签为整数编号 `(n,)`，不能传入 `(n,1)` 或浮点类别编号让程序猜。编号范围为 0 到 $C-1$，并且顺序必须与 $W$ 的列、展示的类别名称一致。

批量平均的分母是样本数 $n$。如果把独热交叉熵写成 `-(Q*log_p).mean()`，会同时平均样本和类别，额外除以 $C$；正确写法是先沿类别求和，再沿样本求平均。改变 reduction，也必须同步改变梯度尺度。

[下载含 Lab09 的第三编实验包](/labs/math-ml/math-ml-v1.zip)。在 `labs/09-classification` 里按说明分别用 `--mode binary` 和 `--mode multiclass` 运行，比较同一批提问的输出列数和验证概率。

## 练习：逐行核对概率与梯度

**1.** 三个 logits 全是零，真实类别为代码。概率、损失与单条 logit 梯度是多少？

<details>
<summary>查看答案</summary>

概率为 $[1/3,1/3,1/3]$，损失为 $\ln3$，梯度为 $[1/3,1/3,-2/3]$。它不是全零梯度；真实标签打破了三个类别在这条记录上的相同地位。

</details>

**2.** 给一行 logits 全加 1000，概率和交叉熵应改变吗？全乘 2 呢？

<details>
<summary>查看答案</summary>

同加常数不改变概率和损失，稳定计算也应验证这一点。全乘 2 一般会改变概率，使相对分数差距变大；例如把 $[\ln 2,0,0]$ 变成 $[2\ln 2,0,0]$，指数从 $[2,1,1]$ 变成 $[4,1,1]$，第一类概率从 $1/2$ 增加到 $2/3$。

</details>

**3.** logits 为 $[1000,-1000,0]$，真实类别为编号 1。稳定损失为什么接近 2000，而不是无穷？

<details>
<summary>查看答案</summary>

减最大值得到 $[0,-2000,-1000]$，对数归一化项接近 0，所以目标对数概率接近 −2000，损失接近 2000。真实 logit 有限，先得到下溢概率 0 再取对数才会丢失这个结果。

</details>

**4.** $X$ 的形状为 `(4,2)`，有三类。$W,Z,G,g_W,g_b$ 的形状分别是什么？

<details>
<summary>查看答案</summary>

$W$ 为 `(2,3)`，$Z,G$ 为 `(4,3)`，$g_W=X^\top G$ 为 `(2,3)`。$g_b$ 对应代码 `G.sum(axis=0)`，形状为 `(3,)`。每一项都能与参数形状对应。

</details>

**5.** 对九条、三类的数据，用 `-(Q*log_p).mean()` 代替正确平均交叉熵，会差多少倍？

<details>
<summary>查看答案</summary>

会额外除以类别数 3，得到正确损失的三分之一。正确的是 `-(Q*log_p).sum(axis=1).mean()`，或者按整数标签取实际类别的负对数后求均值。

</details>

**6.** 一条提问可同时属于代码与数学，却被要求只标一个类别。模型预测“错了”，一定是优化器问题吗？

<details>
<summary>查看答案</summary>

不一定。先检查任务是否真的要求唯一主类、标注是否一致。本章的 softmax 在互斥类别中分配总量 1；允许多个标签时，应重新定义标签、概率和评测。不能靠增加训练步数解决任务定义冲突。

</details>

## 综合练习：关掉训练脚本，还能复算第二条预测吗？ {#reopen-prediction}

[下载六个 CPU 实验](/labs/math-ml/math-ml-v1.zip)，解压后在 `labs/09-classification` 目录打开终端。用已装好本实验 NumPy 的解释器运行 `python -X utf8 classification.py --mode multiclass --output-dir card-run`。目录名请选一个还没有使用的；程序会创建它，保存 `run.json` 和 `history.csv`。第一次训练结束后退出该进程。

终端仍留在 `labs/09-classification`，确认这里能看到 `card-run`。如果上一步换了输出目录名，下面 `Path` 中的 `card-run` 也要换成同一个名字。再在 `classification.py` 旁新建 `reopen.py`。从保存文件读出关键词组、类别顺序和最后一步的参数，用第二条验证问题重新走一遍前向计算。这里不需要读取它的正确标签。

```python
import json
from pathlib import Path

import numpy as np

saved = json.loads(Path("card-run/run.json").read_text(encoding="utf-8"))
groups = saved["keywords"]
names = saved["class_names"]
valid = [row for row in saved["records"] if row["split"] == "valid"]
row = valid[1]
text = row["text"].lower()
x = np.array([sum(word in text for word in group) for group in groups])

theta = np.array(saved["final"]["parameters"])
weights = theta[:-len(names)].reshape(len(groups), len(names))
bias = theta[-len(names):]
logits = x @ weights + bias
exp_scores = np.exp(logits - logits.max())
probs = exp_scores / exp_scores.sum()
np.testing.assert_allclose(probs, saved["validation_probabilities"][1], rtol=1e-12)
winner = int(probs.argmax())
print(row["id"], names[winner], round(float(probs[winner]), 6))
```

运行 `python -X utf8 reopen.py`。默认 400 步得到 `v2 数学 0.98859`。输出这行字之前，程序已将三个类别的概率逐项核回。若只核最高概率类别，许多不同的参数都可能碰巧答对这一题。改变训练步数，先用另一个新目录保存结果，再把读取路径改到那里，就可以比较这条判断在什么时候形成。

<details>
<summary>一个能重放预测的参数快照，足够接着做下一步吗？</summary>

这个固定例子每步都用同一份训练数据求全批量梯度，再减去学习率乘梯度。`history.csv` 第 37 步的参数配上原数据、特征规则与学习率，就可以计算第 38 步，并逐个对照保存值。换成带动量的优化器时，还需要保存积累的动量；若批次随机，还要恢复抽样位置或相应随机状态。能重算一次前向预测，只检查了其中一部分。

</details>

仓库 `labs/09-classification` 保存了两类与三类的完整实现、数值梯度校验、极端 logit 对照和可选真实日志。接下来评估一个分类器，需要更仔细地检查它在哪些记录上失败，以及训练之外的数据是否代表预定使用场景。
