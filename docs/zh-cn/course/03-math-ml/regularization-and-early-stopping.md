---
id: course-regularization-early-stopping
title: 正则化与早停：训练误差还在降，为什么要停下来
description: 用同一份原创用时数据真实比较无正则、L2、线性基线与过强惩罚，推导正则梯度，并实现有明确 patience、min_delta 和最佳状态恢复规则的早停。
kind: course
part: 第三编 · 数学与机器学习
order: 314
prerequisites:
  - id: course-classification-metrics-thresholds
    title: 分类指标与阈值：哪些错误被一个分数藏起来了
    link: ./classification-metrics-and-thresholds
related:
  - course-linear-regression-gradient-descent
  - course-derivatives-gradients
  - course-data-splits-generalization
goals:
  - 区分数据损失、正则项和用于更新参数的总目标
  - 推导 L2 对权重的梯度并说明偏置的处理
  - 在相同数据、初始化和学习率下比较真实训练过程
  - 解释早停等待次数、最小改善量和恢复最佳状态的具体规则
  - 用验证集选择方案与步数，保留最终测试用途
sources:
  - title: Datawhale math-for-ai — 损失、L2 与泛化
    url: https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/ch8/ch8_2.md
    version: 8a73d6b3c037981f575b877c77b7c7eda9ea32cc，已全文阅读，图像和外部文献范围另记
  - title: Datawhale math-for-ai — 模型选择与交叉验证
    url: https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/ch8/ch8_6.md
    version: 8a73d6b3c037981f575b877c77b7c7eda9ea32cc，已全文阅读
---

# 正则化与早停：训练误差还在降，为什么要停下来

[线性回归一章](./linear-regression-gradient-descent)让学习助手根据题数预测用时。模型训练到一半，你发现它对训练记录越来越准，对另一些练习记录却越来越差。是训练还不够，还是已经训练得太久？

我们先给这个现象找一组能逐步核算的数据，再尝试两件不同的事：修改训练目标，以及提前结束训练。所有曲线都来自下面这份小数据的真实计算，不能据此推断真实学习者的用时。

## 让模型能弯，也让它有机会追着噪声弯

此前的预测为 $wx+b$，是一条直线。这次用同一个输入 $x$ 构造五个特征：

$$
\phi(u)=[u,u^2,u^3,u^4,u^5].
$$

这里 $\phi$ 只是“把一个数变成一排特征”的函数名，$u$ 是缩放后的题数，$u^2$ 表示 $u$ 乘自己，$u^3$ 表示三个 $u$ 相乘。预测为：

$$
\begin{aligned}
\hat y={}&b+w_1u+w_2u^2\\
&+w_3u^3+w_4u^4+w_5u^5.
\end{aligned}
$$

这叫**五次多项式回归**。“五次”指最高出现 $u^5$，不是训练五次。它对输入可以弯曲，但对参数仍然是线性的：每个权重只乘一个预先算好的特征。

直线有一个权重和一个偏置，共两个参数；这里有五个权重和一个偏置，共六个参数。能够表达更多种形状，是模型**容量**增加的一种具体方式。容量大不自动等于坏事：真实关系若确实弯曲，直线就可能不够用；数据很少时，多出的自由度也可能拿去适应偶然误差。

本书构造的目标规则为：

$$
y=2+1.5x+\varepsilon.
$$

$x$ 是题数，$y$ 是分钟，$\varepsilon$ 是明确列出的扰动。它可以帮助我们想象熟悉程度、暂停等未记录因素，但这些数不是从真实人群抽样得到的。

<div class="compact-numbers">

| 训练编号 | 题数 $x$ | 扰动 $\varepsilon$ | 分钟 $y$ |
|---|---:|---:|---:|
| t1 | 1 | 1 | 4.5 |
| t2 | 3 | −1.5 | 5 |
| t3 | 5 | 2 | 11.5 |
| t4 | 7 | −2 | 10.5 |
| t5 | 9 | 1.5 | 17 |
| t6 | 11 | −1 | 17.5 |

</div>

验证集题数为 `[2, 4, 6, 8, 10]`，扰动全部为 0，用时为 `[5, 8, 11, 14, 17]`。我们刻意让它落在训练点之间、沿着直线，便于观察模型是否追着训练扰动弯曲。

另留五条构造测试记录，题数同样为 `[2, 4, 6, 8, 10]`，扰动为 `[0.3, -0.2, 0.1, -0.3, 0.2]`，用时为 `[5.3, 7.8, 11.1, 13.7, 17.2]`。题数相同不表示记录相同：现实中不同人完全可以做相同数量的题。不过这里没有真实用户，也没有借这十条记录声称统计独立性或代表性；它们只是固定了“开发时能看哪份数据”的演示协议。

生成式是设计者已知的教学真相。训练含较大固定扰动、验证没有扰动、测试只加较小固定扰动，三份数据并不是同分布的随机抽样。测试题数还与验证题数位于同一组位置，因此它也没有检验新的题数位置。这个例子用来观察算法怎样适应指定数据，不是新输入泛化能力的实证。

### 先把尺度交代清楚

若直接计算 $11^5=161051$，五次特征会比一次特征大很多，梯度更新容易受尺度影响。这里只用训练题数计算中心和最大偏离量：

$$
\mu=6,\qquad s=5,\qquad u=\frac{x-\mu}{s}.
$$

训练的 $u$ 为 `[-1, -0.6, -0.2, 0.2, 0.6, 1]`。验证与测试沿用这两个数，不重新计算。

例如题数 7 对应 $u=0.2$，特征行就是：

$$
[0.2,\ 0.04,\ 0.008,\ 0.0016,\ 0.00032].
$$

六条训练记录形成矩阵 $X\in\mathbb R^{6\times5}$，权重 $w\in\mathbb R^5$，目标 $y\in\mathbb R^6$，偏置 $b$ 是一个数。于是 $Xw+b$ 产生六个预测。程序采用 NumPy 的 `float64`，让小规模梯度与结果复算比较清楚；它不表示训练大模型也应一律使用这种精度。

```python
import numpy as np

x = np.array([1, 3, 5, 7, 9, 11], dtype=np.float64)
center = x.mean()
scale = np.max(np.abs(x - center))
u = (x - center) / scale
X = u[:, None] ** np.arange(1, 6)

print("中心与尺度：", center, scale)
print("形状：", X.shape)
print("题数 7 的特征：", X[3])
```

`u[:, None]` 把 `(6,)` 变成 `(6, 1)`，`np.arange(1, 6)` 给出五个指数。广播后，每行一个题数，每列一种乘方。这里没有把偏置塞进 $w$；后面我们会专门说明它是否受到惩罚。

## L2 改的是训练目标

仍然用平均平方误差作为数据损失：

$$
L_{\text{data}}(w,b)
=\frac1n\sum_{i=1}^n(\hat y_i-y_i)^2.
$$

$n$ 为训练记录数。为了让较大的权重付出额外代价，加入：

$$
\begin{aligned}
L_{\text{penalty}}(w)
&=\frac{\lambda}{2}\sum_{j=1}^{d}w_j^2,\\
J(w,b)&=L_{\text{data}}(w,b)+L_{\text{penalty}}(w).
\end{aligned}
$$

$d$ 为特征数，这里是 5。$\lambda$ 读作“lambda”，是我们指定的非负惩罚强度，不是程序通过本次梯度自动学出的权重。

$\sum_jw_j^2$ 也写作 $\|w\|_2^2$：下标 2 对应平方求和后的欧氏长度，外面的平方让结果重新成为平方和。这就是 **L2 正则化**。**正则化**在这里指通过训练目标表达一种偏好：在拟合数据之外，也倾向于使用较小的权重。

前面的 $1/2$ 是为了让求导简洁，不影响方法的本质。某些资料写 $\lambda\sum_jw_j^2$，对应梯度 $2\lambda w$；另一些还对整个目标采用不同的求和或平均口径。因此照抄同一个 $\lambda$ 数值前，必须先核对公式。

本章**不惩罚偏置 $b$**。偏置描述整体用时的平移；让它被同样拉向 0 未必符合这个任务。如果另一个实验把偏置也纳入正则项，它就是不同的约定，需要在公式、代码和结果里明确写出。

$\lambda=0$ 时回到原来的损失；增大它，会更看重缩小权重。但小权重不是普遍的“简单”或“不过拟合”证明。把某一列特征乘 100，再把对应权重除以 100，可以保持预测完全相同，却改变权重平方和。这正是特征尺度与正则强度必须一起说明的原因。

## 把梯度算到每一个参数

令残差 $r=Xw+b-y$，形状为 `(n,)`。数据项的梯度沿用线性回归一章：

$$
\begin{aligned}
\nabla_w L_{\text{data}}&=\frac{2}{n}X^\top r,\\
\frac{\partial L_{\text{data}}}{\partial b}
&=\frac{2}{n}\sum_i r_i.
\end{aligned}
$$

对第 $j$ 个正则权重项求导：

$$
\frac{\partial}{\partial w_j}
\left(\frac{\lambda}{2}w_j^2\right)
=\frac{\lambda}{2}\cdot2w_j
=\lambda w_j.
$$

加起来就是：

$$
\begin{aligned}
\nabla_wJ&=\frac{2}{n}X^\top r+\lambda w,\\
\frac{\partial J}{\partial b}&=\frac{2}{n}\sum_i r_i.
\end{aligned}
$$

正则项没有 $b$，所以偏置梯度不增加 $\lambda b$。

### 手算一次带正则的更新

先缩小成一条记录、两个特征：

$$
\begin{aligned}
\phi&=[0.5,0.25],\quad w=[2,-1],\\
b&=3,\quad y=4.
\end{aligned}
$$

预测为 $0.5\times2+0.25\times(-1)+3=3.75$，残差为 $-0.25$，数据损失为 $0.0625$。

取 $\lambda=0.1$：

$$
L_{\text{penalty}}
=\frac{0.1}{2}(2^2+(-1)^2)=0.25,
$$

因此总目标 $J=0.3125$。两个权重的数据梯度为 $[-0.25,-0.125]$，正则梯度为 $[0.2,-0.1]$，总梯度为 $[-0.05,-0.225]$。偏置梯度为 $-0.5$。

学习率取 $\eta=0.2$，执行“旧值减去学习率乘梯度”：

$$
w_{\text{new}}=[2.01,-0.955],
\qquad b_{\text{new}}=3.1.
$$

注意第一个权重仍然变大了。L2 给出了朝 0 的梯度贡献，并不保证每次完整更新后的每个权重都变小；数据梯度也在起作用。

```python
import numpy as np

X = np.array([[0.5, 0.25]], dtype=np.float64)
y = np.array([4.0])
w = np.array([2.0, -1.0])
b, lam, rate = 3.0, 0.1, 0.2

residual = X @ w + b - y
data_loss = np.mean(residual ** 2)
penalty = lam * np.sum(w ** 2) / 2
gw = 2 * X.T @ residual / len(y) + lam * w
gb = 2 * residual.mean()

print("数据损失、惩罚、总目标：", data_loss, penalty, data_loss + penalty)
print("梯度：", gw, gb)
print("更新后：", w - rate * gw, b - rate * gb)
```

### 什么时候它等价于权重衰减

在**没有动量、没有自适应缩放、没有额外梯度处理的普通 SGD 更新**中，SGD 指随机梯度下降；下面的同一条更新式也适用于本章一次使用全部训练记录的梯度下降。若数据梯度记为 $g_{\text{data}}$：

$$
\begin{aligned}
w_{\text{new}}
&=w-\eta(g_{\text{data}}+\lambda w)\\
&=(1-\eta\lambda)w-\eta g_{\text{data}}.
\end{aligned}
$$

后一行看起来就是先将旧权重乘上一个衰减因子，再减去数据梯度。这称为**权重衰减（weight decay）**。

这里的等价要求衰减使用相同学习率和 $\lambda$，针对同一组参数，数据梯度在同一个旧参数位置计算。若先衰减，再用衰减后的参数重新算数据梯度，就不是上面这一式。

有动量或自适应梯度缩放时，不应照搬这个等价关系。尤其不能仅凭某个优化器有一个 `weight_decay` 参数，就断定它与“在损失里加这个 L2 项”完全相同。AdamW 等优化器需要结合完整更新式讨论；本实验只用已经推导清楚的普通梯度下降。

## 真实比较：同一初始化、同一步数，再看两条误差

我们将五次模型的权重和偏置都初始化为 0，学习率固定为 0.05，各训练 3000 步。唯一改动是 $\lambda$ 从 0 变为 0.01。数据、特征缩放、精度都相同。

这里的“一步”处理全部六条训练记录，求平均梯度后更新一次。日志中的第 0 步表示尚未更新；第 3000 步表示已经更新 3000 次。

两次真实计算得到：

| 五次模型 | 步数 | 训练 MSE | 验证 MSE |
|---|---:|---:|---:|
| 无 L2 | 322 | 2.023848 | 0.006195 |
| 无 L2 | 3000 | 1.573729 | 0.246321 |
| $\lambda=0.01$ | 400 | 2.010215 | 0.004345 |
| $\lambda=0.01$ | 3000 | 1.774096 | 0.054876 |

![同一初始化训练3000步，无L2与L2等于0.01的训练MSE持续下降，验证MSE在各自最低点后升高](/images/math/regularization-losses.png)

图中画出了全部 3001 个状态，包含尚未更新的第 0 步。纵轴采用对数刻度：相邻的 $10^{-2}$ 与 $10^{-1}$ 相差十倍，不是相差 0.1；上下两幅图的纵轴范围也不同。圆点标出各自实际观察到的最低验证误差。

训练 MSE 是没有正则项的数据误差，验证 MSE 也只衡量预测误差。**不要拿某次训练的“数据损失加正则项”，去和另一次验证的纯 MSE 直接比较高低。** 配套日志分别保存 `train_mse`、`penalty`、`objective`、`validation_mse`。

无 L2 的训练 MSE 从约 2.02 继续降到 1.57，验证 MSE 却上升。这符合本例中过度适应训练扰动的现象。加入 0.01 的 L2 后，同样训练 3000 步时验证误差较小，但它也高于自己第 400 步附近的误差。L2 没有让“训练得越久越好”变成真理。

训练误差比验证误差高，在这里并不是程序出了问题：训练目标有较大扰动，验证目标被我们刻意设成没有扰动的直线。两边的数据条件不同，所以不要死记“训练误差一定小于验证误差”。

容量也不是单向比较。只用一次特征的直线模型，在后面的早停设置下，验证 MSE 约为 0.040816；它好于训练过久的无正则五次模型，却不如这个特定算例中适时停止的五次模型。数据点、扰动和验证目标是设计出来的，不能据此宣布“五次加 L2 是练习用时的最佳算法”。

直线基线的形式与设计者给出的生成式一致，因此它在过滤这些特定扰动时本来就有构造上的优势。换成真实弯曲关系，或者换一组扰动，比较结果可以改变。

## 早停需要定义三个动作

**早停（early stopping）**用开发阶段的验证表现决定何时结束训练。它至少包含三件事：

1. 用什么指标判断进展。
2. 连续多久没有足够进展就停止。
3. 停下来后，用最后参数，还是恢复之前的某个参数状态。

本章监控验证 MSE，越小越好。每次更新后评估一次。设置：

- `patience=80`：连续 80 次评估没有足够进展就停止。它数的是评估次数，不天然等于 80 个 epoch；本章恰好每步评估，所以对应 80 步。
- `min_delta=0.00001`：只有比“上一次明显改善时的参考值”再降低超过 0.00001，才重新开始等待。
- 最佳快照：只要出现严格更低的验证 MSE，就复制保存参数，不受 `min_delta` 限制。
- 结束后恢复这个已观察到的最低验证 MSE 快照。

这里刻意把“保存最低值”和“要不要重新开始等待”分开。不同工具可能采用不同约定，不能只看参数名字就认定行为一样。等于参考值减 `min_delta`，在本章不算超过最小改善量。

用一个短表检查这套规则：设 `patience=2`、`min_delta=0.01`。

| 评估步 | 验证值 | 最低值是否更新 | 未明显改善次数 |
|---|---:|---|---:|
| 0 | 1.000 | 初始化快照 | 0 |
| 1 | 0.800 | 是，参考值也改成 0.800 | 0 |
| 2 | 0.795 | 是，但下降不足 0.01 | 1 |
| 3 | 0.810 | 否 | 2，停止 |

恢复的是第 2 步的 0.795 快照，不是最后一步，也不是第 1 步的明显改善参考值。第 4 步以后没有执行，不能说第 2 步是所有未来训练中的全局最好。

保存 NumPy 权重时要使用 `w.copy()`，保存一份独立内容。如果写 `best_w = w` 后又对 `w` 原地更新，两者可能引用同一个数组，“最佳权重”就会跟着改变。本章还保存对应的偏置、步数与验证值。

## 一段完整的训练、早停和最终选择

下面代码独立可运行。`patience=None` 表示固定训练到上限；其他情况执行刚才定义的等待规则。四个早停候选的设置事先固定，最终只对选中的一个方案计算测试误差。

```python
import numpy as np

train_x = np.array([1, 3, 5, 7, 9, 11], dtype=np.float64)
train_y = np.array([4.5, 5, 11.5, 10.5, 17, 17.5], dtype=np.float64)
valid_x = np.array([2, 4, 6, 8, 10], dtype=np.float64)
valid_y = np.array([5, 8, 11, 14, 17], dtype=np.float64)
center = train_x.mean()
scale = np.max(np.abs(train_x - center))

def features(x, degree):
    u = (x - center) / scale
    return u[:, None] ** np.arange(1, degree + 1)

def train(degree, lam, patience, max_steps=3000, min_delta=1e-5):
    X, V = features(train_x, degree), features(valid_x, degree)
    w, b = np.zeros(degree, dtype=np.float64), 0.0
    best_value, reference = float("inf"), float("inf")
    best, history, bad = None, [], 0

    for step in range(max_steps + 1):
        residual = X @ w + b - train_y
        train_mse = float(np.mean(residual ** 2))
        validation_mse = float(np.mean((V @ w + b - valid_y) ** 2))
        history.append((step, train_mse, validation_mse))

        if validation_mse < best_value:
            best_value = validation_mse
            best = (step, w.copy(), float(b))
        if validation_mse < reference - min_delta:
            reference, bad = validation_mse, 0
        else:
            bad += 1

        if patience is not None and bad >= patience:
            break
        if step == max_steps:
            break

        gw = 2 * X.T @ residual / len(train_y) + lam * w
        gb = 2 * residual.mean()  # 本实验不惩罚偏置。
        w = w - 0.05 * gw
        b = b - 0.05 * gb

    return {
        "degree": degree, "lam": lam, "history": history,
        "best_value": best_value, "best": best, "last": history[-1],
    }

for lam in [0.0, 0.01]:
    fixed = train(5, lam, None)
    print("固定步数：", lam, "最佳步", fixed["best"][0],
          "最后训练/验证", fixed["last"][1:])

candidates = [
    train(5, 0.0, 80),
    train(5, 0.01, 80),
    train(1, 0.0, 80),
    train(5, 1.0, 80),
]
for result in candidates:
    print("早停：", result["degree"], result["lam"],
          "最佳步/停止步", result["best"][0], result["last"][0],
          "最佳验证", result["best_value"])

# 只根据验证值选择；完全相同时保留列表中靠前的候选。
selected = min(candidates, key=lambda result: result["best_value"])
best_step, best_w, best_b = selected["best"]

test_x = np.array([2, 4, 6, 8, 10], dtype=np.float64)
test_y = np.array([5.3, 7.8, 11.1, 13.7, 17.2], dtype=np.float64)
test_prediction = features(test_x, selected["degree"]) @ best_w + best_b
test_mse = float(np.mean((test_prediction - test_y) ** 2))
print("选中次数、lambda、步数：", selected["degree"], selected["lam"], best_step)
print("最终测试 MSE：", round(test_mse, 6))
```

四个实际早停候选得到：

| 次数 | $\lambda$ | 最佳步 | 停止步 | 最佳验证 MSE |
|---|---:|---:|---:|---:|
| 5 | 0 | 322 | 401 | 0.006195 |
| 5 | 0.01 | 400 | 478 | 0.004345 |
| 1 | 0 | 363 | 363 | 0.040816 |
| 5 | 1 | 290 | 290 | 4.813669 |

第一列里的“次数”仍是多项式次数，不是运行次数。直线模型和过强 L2 模型在停止时仍有非常微小的改善，因此最佳步恰好等于停止步；但它们已经连续很久没有超过 `min_delta` 的明显改善。

早停的无 L2 训练只执行到 401 步；最低验证误差出现在 322 步，恢复 322 步参数。L2=0.01 的训练执行到 478 步，恢复 400 步参数。不能拿停止步的训练日志当作恢复后参数的日志；实验同时保留 `best`、`last` 和 `restored`。

![无L2在401步停止并恢复322步，L2等于0.01在478步停止并恢复400步；曲线到实际停止位置结束](/images/math/early-stopping-checkpoints.png)

这张图放大了第 250 步以后的局部，纵轴改用普通线性刻度。圆点是恢复的快照，叉号是实际停止位置；曲线到叉号结束，没有画出提前停止后未执行的步骤。停止步与最佳步的距离不一定正好是 80，因为等待计数比较的是“明显改善参考值”，不是每一个微小的新低。

过强 L2 的验证 MSE 达到约 4.81，展示了惩罚过强的失败条件。它限制了权重，也限制了本来应该学到的变化。我们没有删掉这一行，只留下看起来有帮助的配置。

四个候选按验证值选择，最终是五次、$\lambda=0.01$、第 400 步快照。用它在最后五条构造测试记录上计算一次，MSE 约为 **0.046560**，单位为分钟的平方。这个分数不是平均“差了 0.046560 分钟”；平方误差的单位也被平方了。

固定步数的两条长轨迹用于教学观察，不拿它们去多试几次测试集。验证集同时参与 $\lambda$、容量和步数选择，因此验证最低值不是一个从未参与选择的成绩。若不断扩充候选、挑数据、调整扰动，应该承认自己正在设计和开发这个算例；这五条测试记录也不足以作真实应用质量保证。

此外，每步查看验证结果、比较多个候选，都让验证集参与了选择。即使代码只计算一次测试指标，也不能消除设计者看过结果后调整数据或配置带来的选择效应；本章是公开全部过程的教学演示，不把它包装成事先盲测的实验。

## 使用实验日志继续核对

[下载第三编实验包](/labs/math-ml/math-ml-v1.zip)。解压后，在能看到 `labs` 的目录打开终端。已有仓库时使用项目根目录。进入已配置的学习环境后，先安装固定依赖，再运行 Lab11。

```bash
python -X utf8 -m pip install -r labs/11-regularization/requirements.txt
python -X utf8 labs/11-regularization/regularization.py
python -X utf8 labs/11-regularization/check_examples.py
```

只需要 CPU。默认不写文件；可选的新目录保存方式见实验 README。每条历史都包含权重、偏置、训练数据损失、正则项、总目标、验证误差、当前最佳步、等待参考值和等待次数。

读日志时可以亲自检查：无 L2 和 L2 的第 0 步参数完全相同；因为零权重时正则梯度也为 0，第 1 步参数仍然相同，从后面才逐渐分开。两条曲线不能通过换初始化、换数据或换学习率来制造差别。

若出现数值溢出，先检查特征乘方前的尺度与学习率；L2 不是避免所有数值问题的保险。若早停特别早，先查 `min_delta` 的量纲与评估频率，再查是否把验证指标误写成训练目标。若恢复后预测与最佳步对不上，检查快照是否独立复制、偏置是否一起恢复。

## 六个练习

### 1. 正则项和偏置梯度

只有一个权重 $w=-3$、偏置 $b=2$，$\lambda=0.2$。本章的正则项是多少？它给 $w$、$b$ 各增加多少梯度？

<details>
<summary>查看解答</summary>

正则项为 $(0.2/2)\times9=0.9$。权重增加的梯度为 $0.2\times(-3)=-0.6$；偏置增加 0，因为本章不惩罚偏置。若改成也惩罚偏置，就要额外加入 $(0.2/2)\times2^2=0.4$，并给偏置梯度增加 0.4；那是另一套公式。

</details>

### 2. L2 是否保证每个权重每步变小？

设 $w=2$，数据梯度为 $-1$，$\lambda=0.1$，学习率为 0.5。更新后权重是多少？

<details>
<summary>查看解答</summary>

总梯度为 $-1+0.1\times2=-0.8$，更新后 $w=2-0.5\times(-0.8)=2.4$。权重反而变大。正则贡献在阻止它增长，但数据梯度更强；“有朝 0 的惩罚贡献”不等于“完整更新一定缩小绝对值”。

</details>

### 3. 核对普通 SGD 的等价式

仍用上一题的数据，改写成权重衰减形式。若先衰减，再重新计算数据梯度，为什么不能自动认定结果相同？

<details>
<summary>查看解答</summary>

用同一个旧位置的数据梯度，结果为

$$
\begin{aligned}
&(1-0.5\times0.1)\times2\\
&\quad-0.5\times(-1)=2.4.
\end{aligned}
$$

先衰减再重新算梯度，会改变求导的位置；新的数据梯度未必还是 −1。等价式只是对同一旧参数处的一次普通更新作代数展开，不能据此推到任意执行顺序或任意优化器。

</details>

### 4. 跟踪早停等待次数

设 `patience=2`、`min_delta=0.05`，连续验证值为 1.00、0.90、0.87、0.88。从第 0 步开始编号，何时停止？恢复哪一步？

<details>
<summary>查看解答</summary>

第 0 步初始化参考值 1.00；第 1 步降低超过 0.05，参考值改为 0.90，等待归零。第 2 步虽然成为最低值 0.87，但没有比 0.90 低超过 0.05，等待为 1。第 3 步为 0.88，等待为 2，停止。恢复第 2 步，而不是停止步，也不是第 1 步的明显改善快照。

</details>

### 5. 换尺度后能照抄 lambda 吗？

一个模型只使用特征 $\phi$，权重为 $w$。现在把特征改成 $100\phi$，权重改成 $w/100$。预测与 L2 正则项各怎么变？

<details>
<summary>查看解答</summary>

乘积仍然为 $w\phi$，所以预测不变；使用同一个 $\lambda$ 时，正则项变为原来的 $1/10000$。这说明 L2 的效果依赖特征表示与尺度，不能只说“我们都取了 lambda=0.01”，就认定两次实验正则强度等价。

</details>

### 6. 从日志选择参数

某次训练最佳验证步为 20，停止步为 25。第 25 步训练误差更小。你想比较两个 lambda，应使用哪类信息选择？最后如何使用测试集？

<details>
<summary>查看解答</summary>

先依照事先约定的方案选择规则，使用各候选恢复快照的验证误差，而不是因为第 25 步训练误差更低就换用它。若规则规定恢复最低验证误差快照，应恢复第 20 步的权重和偏置。确定 lambda、停止规则及最终快照后，再计算测试结果；不根据测试成绩回头换参数。最佳验证步只针对已经实际观察的步骤，不保证后来继续训练永远不会更好。

</details>

## 学会分别问三个问题

模型能不能表达需要的关系，要看特征与容量；训练目标偏好什么，要看损失与正则项；训练到哪里结束，要看停止规则和数据角色。这个小实验把三者分开留下记录，让“训练误差还在降”不再是唯一的决策依据。
