---
id: course-dot-products-linear-maps
title: 点积与矩阵乘法：把输入变成另一组数
description: 从错题数的加权和出发，逐项推导点积、矩阵乘法、转置与线性映射，分清偏置、距离和批量运算的维度。
kind: course
part: 第三编 · 数学与机器学习
order: 303
prerequisites:
  - id: course-numpy-shapes-axes-broadcasting
    title: NumPy 数组：形状、轴与广播
    link: ./numpy-shapes-axes-broadcasting
related:
  - course-model-parameters-training
  - course-tables-vectors-matrices-tensors
goals:
  - 把一条加权规则写成点积，并解释每个权重的位置
  - 手算矩阵乘法中一个元素及完整小矩阵
  - 对照公式与代码的输入、权重和输出形状
  - 区分线性映射、带偏置的仿射映射和逐元素运算
  - 用长度与距离说明点积的另一种含义及其限制
sources:
  - title: Andrew Ng — Principal Components Analysis
    url: https://cs229.stanford.edu/notes2020spring/cs229-notes10.pdf
    version: CS229 讲义，选读中心化、投影方差与主方向推导
  - title: Datawhale math-for-ai — 矩阵
    url: https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/ch2/ch2_2.md
    version: 8a73d6b3c037981f575b877c77b7c7eda9ea32cc
  - title: Datawhale math-for-ai — 线性映射
    url: https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/ch2/ch2_7.md
    version: 8a73d6b3c037981f575b877c77b7c7eda9ea32cc
  - title: NumPy — matmul
    url: https://numpy.org/doc/stable/reference/generated/numpy.matmul.html
    version: NumPy 2.5 文档，2026-09-19 核查
  - title: NumPy — transpose
    url: https://numpy.org/doc/stable/reference/generated/numpy.transpose.html
    version: NumPy 2.5 文档，2026-09-19 核查
  - title: NumPy — vector_norm
    url: https://numpy.org/doc/stable/reference/generated/numpy.linalg.vector_norm.html
    version: NumPy 2.5 文档，2026-09-19 核查
---

# 点积与矩阵乘法：把输入变成另一组数

学习助手要统计错题数。输入仍是“题目数、答对数”，比如小林的 `[10, 8]`。规则很简单：

$$
\text{错题数}=1\times\text{题目数}+(-1)\times\text{答对数}=2
$$

现在把规则中的 `1` 和 `-1` 也存成一组数 `[1, -1]`。数据与规则分开以后，同一条规则就能用于三个人、三千个人。点积和矩阵乘法，就是表达这类“对应相乘，再按指定位置相加”的工具。

本章的规则都是手工给定的，没有经过训练。运算可以准确算出错题数，但不会仅凭两个数字知道读者究竟哪里没听懂。

沿用上一章安装的 NumPy。下面每段完整 Python 示例可以单独保存到 `llm-study/linear_demo.py`，替换内容后运行。Windows 用 `.\.venv\Scripts\python.exe -X utf8 linear_demo.py`；macOS/Linux 用 `./.venv/bin/python -X utf8 linear_demo.py`。

## 点积把两个等长向量变成一个数

设输入是 $x=[10,8]$，规则是 $w=[1,-1]$。其中 $w$ 的两个数叫作**权重**，表示各输入分量以多少倍参与结果。

先逐项相乘，得到 $[10,-8]$；再相加，得到 $2$。这个结果叫作两个向量的**点积**，写成 $x\cdot w$。

如果有 $d$ 个分量，定义就是：

$$
x\cdot w=\sum_{j=1}^{d}x_jw_j
=x_1w_1+x_2w_2+\cdots+x_dw_d
$$

$d$ 是分量个数，$j$ 是当前分量的位置。$\sum$ 是“求和”的符号；下面的 $j=1$ 与上面的 $d$ 告诉我们从第 1 项加到第 $d$ 项。两个向量必须等长，因为每一项都需要找到对应的另一项。

```python
import numpy as np

x = np.array([10, 8], dtype=np.float64)
w = np.array([1, -1], dtype=np.float64)

products = x * w
print("先相乘：", products)
print("再相加：", products.sum())
print("点积：", x @ w)
```

三行得到 `[10., -8.]`、`2.0`、`2.0`。`@` 在这里用于两个一维数组，结果是一个标量；`*` 只相乘，保留两个数。

权重并不要求非负，也不要求和为 1。这里权重之和为 0，却完全能表达减法。只有明确要算加权平均或概率时，才需要对应的限制。

如果把输入字段交换成“答对数、题目数”，权重也要交换成 `[-1, 1]`。数组形状相同不会提醒你字段错位。

## 对三条记录使用同一组权重

三条记录组成的输入矩阵仍然是：

$$
X=
\begin{bmatrix}
10&8\\
10&6\\
5&4
\end{bmatrix},
\qquad
w=
\begin{bmatrix}
1\\
-1
\end{bmatrix}
$$

这里把 $w$ 写成一列，是为了显示每一行的两个输入怎样与两个权重对应。分别算每一行：

$$
Xw=
\begin{bmatrix}
10\times1+8\times(-1)\\
10\times1+6\times(-1)\\
5\times1+4\times(-1)
\end{bmatrix}
=
\begin{bmatrix}
2\\
4\\
1
\end{bmatrix}
$$

```python
import numpy as np

X = np.array([[10, 8], [10, 6], [5, 4]], dtype=np.float64)
w = np.array([1, -1], dtype=np.float64)

result = X @ w
column_result = X @ w.reshape(2, 1)
print(result, result.shape)
print(column_result, column_result.shape)
```

第一种结果是 `[2., 4., 1.]`，形状 `(3,)`；第二种是三个数的一列，形状 `(3, 1)`。NumPy 对一维权重数组有专门规则：计算时按所需行列方向处理，结果再去掉临时增加的那个轴。[matmul 文档](https://numpy.org/doc/stable/reference/generated/numpy.matmul.html)说明了这一行为。

因此，纸上的列向量与代码中的 `(2,)` 不是完全相同的表示。本书代码只要需要明确保留列轴，就写 `(2, 1)`；不能只凭打印出来像一行还是一列判断形状。

## 矩阵乘法是一次计算多个点积

假设还要同时输出答对数。第一个输出的权重是 `[1, -1]`，第二个输出的权重是 `[0, 1]`。把两组权重**放成两列**：

$$
W=
\begin{bmatrix}
1&0\\
-1&1
\end{bmatrix}
$$

第 1 列计算错题数，第 2 列保留答对数。结果为：

$$
Y=XW=
\begin{bmatrix}
2&8\\
4&6\\
1&4
\end{bmatrix}
$$

第 2 行第 1 列怎样得到？取 $X$ 的第 2 行 $[10,6]$，与 $W$ 的第 1 列 $[1,-1]$ 做点积，得到 $4$。这是矩阵乘法的核心规则：**左边的一行，与右边的一列，生成结果中的一个位置。**

一般地，$X$ 有 $n$ 行、$d$ 列，$W$ 有 $d$ 行、$m$ 列，那么 $Y=XW$ 有 $n$ 行、$m$ 列：

$$
\underbrace{X}_{n\times d}
\underbrace{W}_{d\times m}
=
\underbrace{Y}_{n\times m}
$$

$n$ 是样本数，$d$ 是输入特征数，$m$ 是每个样本的输出数。中间两个 $d$ 必须相等，因为每次点积的两边都要有 $d$ 个数。

更精确地，把第 $i$ 条记录的第 $k$ 个输出写出来：

$$
Y_{ik}=\sum_{j=1}^{d}X_{ij}W_{jk}
$$

$i$ 选择记录，$k$ 选择输出；只有 $j$ 在一项项累加。按这个公式看，就不会误把“输出数 $m$”和“参与相加的输入数 $d$”混在一起。

## 手算一个 2 × 3 乘 3 × 2

换一份含三个输入特征的小表：两名学习者在“概念题、计算题、代码题”上的错题数分别是 `[1, 2, 3]` 和 `[4, 5, 6]`。

助手要比较两种人工设定的复习安排分数：第一种每类错题权重都为 1；第二种权重分别为 1、2、3。它们只是计算演示，不能据此认定某类题在真实教学中必然更重要。

$$
A=
\begin{bmatrix}
1&2&3\\
4&5&6
\end{bmatrix},
\qquad
B=
\begin{bmatrix}
1&1\\
1&2\\
1&3
\end{bmatrix}
$$

四个输出逐个算：

$$
\begin{aligned}
C_{11}&=1\times1+2\times1+3\times1=6\\
C_{12}&=1\times1+2\times2+3\times3=14\\
C_{21}&=4\times1+5\times1+6\times1=15\\
C_{22}&=4\times1+5\times2+6\times3=32
\end{aligned}
$$

因此：

$$
AB=
\begin{bmatrix}
6&14\\
15&32
\end{bmatrix}
$$

下面同时用公式的三层循环和 NumPy 计算，核对每个位置：

```python
import numpy as np

A = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.float64)
B = np.array([[1, 1], [1, 2], [1, 3]], dtype=np.float64)

if A.shape[1] != B.shape[0]:
    raise ValueError("左边的列数必须等于右边的行数")

C = np.zeros((A.shape[0], B.shape[1]), dtype=np.float64)
for i in range(A.shape[0]):
    for k in range(B.shape[1]):
        for j in range(A.shape[1]):
            C[i, k] += A[i, j] * B[j, k]

expected = np.array([[6, 14], [15, 32]], dtype=np.float64)
print("循环结果：")
print(C)
print("NumPy 结果：")
print(A @ B)
np.testing.assert_allclose(C, expected, rtol=0, atol=1e-12)
np.testing.assert_allclose(A @ B, expected, rtol=0, atol=1e-12)
print("手算、循环与 NumPy 一致")
```

`np.zeros` 建立初始值全部为 0 的数组，每次 `+=` 把一项乘积累加进去。`np.testing.assert_allclose` 检查计算结果与指定答案是否在容许误差内；这里 `rtol=0` 关闭相对误差项，`atol=1e-12` 允许每个数最多有 $10^{-12}$ 的绝对误差。未通过时会抛出异常。浮点运算一般可能有舍入误差，因此不把对所有实数计算都要求逐位相等当成通用规则。

三层循环的作用是对照定义，不是建议实际项目都这么写。使用 `A @ B` 可以让数值库调用合适的实现；不要在这么小的数组上推断大模型训练速度。检查函数的容许误差定义见 [assert_allclose 文档](https://numpy.org/doc/stable/reference/generated/numpy.testing.assert_allclose.html)。

## 转置交换轴，reshape 重新排位置

把矩阵的行列交换，叫作**转置**。$X$ 的转置记为 $X^\mathsf{T}$：

$$
X^\mathsf{T}=
\begin{bmatrix}
10&10&5\\
8&6&4
\end{bmatrix}
$$

原来的“第 $i$ 行、第 $j$ 列”移到“第 $j$ 行、第 $i$ 列”，即 $(X^\mathsf{T})_{ji}=X_{ij}$。因此 `(3, 2)` 变成 `(2, 3)`，每一行现在代表一个特征。

```python
import numpy as np

X = np.array([[10, 8], [10, 6], [5, 4]], dtype=np.float64)
print("转置：")
print(X.T)
print("重新排成两行：")
print(X.reshape(2, 3))

x = np.array([10, 8], dtype=np.float64)
print("一维数组转置后的形状：", x.T.shape)
print("明确列向量的形状：", x.reshape(2, 1).shape)
```

`X.T` 得到上面的转置矩阵，`X.reshape(2, 3)` 得到 `[[10., 8., 10.], [6., 5., 4.]]`。两者形状一样，元素的位置不同。

一维数组只有一个轴，`x.T` 仍是 `(2,)`，不会自动变成 `(2, 1)`。另外，对三个或更多轴的数组，`.T` 默认把所有轴的顺序反转；它不只是交换最后两个轴。[transpose 文档](https://numpy.org/doc/stable/reference/generated/numpy.transpose.html)列出了这些行为。需要特定交换时，要明确指定轴，例如 `np.swapaxes(history, -1, -2)` 只交换最后两个轴；负轴编号从末尾倒数。

## 线性映射为什么叫“线性”

一个**映射**可以先理解为“从一种输入得到一种输出的规则”。固定权重矩阵 $W$ 后，令：

$$
f(x)=xW
$$

这里把单条输入 $x$ 约定为一行，输出也是一行。这样的规则具有两个性质：

$$
f(u+v)=f(u)+f(v),\qquad f(a u)=a f(u)
$$

$u$、$v$ 是两个等长输入，$a$ 是一个数。第一个性质说“先加输入再计算，等于各算一次再相加”；第二个说“输入放大多少倍，输出也放大多少倍”。满足这两条的映射叫作**线性映射**。

这两条不是凭名称成立。仍以错题数规则 $f([q,c])=q-c$ 为例：

$$
\begin{aligned}
f([q_1+q_2,c_1+c_2])
&=(q_1+q_2)-(c_1+c_2)\\
&=(q_1-c_1)+(q_2-c_2)
\end{aligned}
$$

把两个输入都乘 $a$ 时，也有 $a q-a c=a(q-c)$。矩阵中的每个输出都是这样的加权和，所以每一列都遵守这两条。

可以用 $u=[10,8]$、$v=[5,4]$ 手算：$f(u)=2$、$f(v)=1$，而 $f(u+v)=15-12=3$。零输入必然得到零输出，因为各项乘积都是零。这里讨论的是数值规则的性质；任意两个“学习者身份”没有相加的含义，只有选出的这些数值特征在参与运算。

几何上，若输入是平面位置 $[x_1,x_2]$，线性映射可以缩放、旋转、倾斜，也可以压到更少的方向。例如 $[x_1,x_2]\mapsto[x_1,0]$ 丢掉第二个分量。它不会自动把数据变得更“聪明”，而是按固定规则组合和改变数值。

## 加上偏置以后，零输入也可以有输出

假设演示规则还要求每条记录固定增加 1 个“基础复习单位”。就变成：

$$
g(x)=xw+b,\qquad b=1
$$

$b$ 叫作**偏置**，它与输入分量无关，在加权和之后相加。对三条记录结果为 `[3, 5, 2]`。

有多个输出时：

$$
Y=XW+b
$$

这里 $X$ 为 $n\times d$，$W$ 为 $d\times m$，$b$ 含 $m$ 个数。每一行都加上同一份 $b$，正是上一章的广播。

```python
import numpy as np

X = np.array([[10, 8], [10, 6], [5, 4]], dtype=np.float64)
W = np.array([[1, 0], [-1, 1]], dtype=np.float64)
b = np.array([1, 0], dtype=np.float64)

Y = X @ W + b
print(Y)
print("形状：", Y.shape)
print("权重与偏置的数值个数：", W.size + b.size)
```

得到 `[[3., 8.], [5., 6.], [2., 4.]]`，形状 `(3, 2)`，权重和偏置一共 6 个数。一般有 $d m+m$ 个参数。输入里的 $n d$ 个数属于数据，不算这条规则的参数。

严格说，非零偏置让它变成**仿射映射**，因为 $g(0)=b$，不再满足线性映射必须把零变成零的性质。例如一维规则 $g(t)=t+1$，有 $g(1+1)=3$，而 $g(1)+g(1)=4$。

深度学习中的“线性层”常把偏置也包括在内，是术语上的常用叫法。看到公式时仍要分清是否有 $b$。目前我们手工选了参数；训练所做的一件事，就是根据任务数据调整这些数，使输出更符合目标。

## 从差值看向量的长度与距离

还有一种常见问题：两个数值描述相差多远？假设两次练习分别有“概念题错 3 道、代码题错 4 道”和“两类题都没错”。差向量是 $[3,4]$。

把每个分量平方、相加，再开平方，得到它的**欧几里得范数**，可以先理解为普通的直线长度：

$$
\|v\|_2=\sqrt{v_1^2+\cdots+v_d^2}
$$

符号 $\|\cdot\|_2$ 表示这种长度，下面的 2 对应平方和；不是再把向量乘 2。平方根 $\sqrt{a}$ 是平方后等于非负数 $a$ 的非负数。这里 $\sqrt{3^2+4^2}=\sqrt{25}=5$。

两个向量的距离就是差向量的长度：

$$
\operatorname{distance}(u,v)=\|u-v\|_2
$$

```python
import numpy as np

u = np.array([3, 4], dtype=np.float64)
v = np.array([0, 0], dtype=np.float64)
difference = u - v
print("差向量：", difference)
print("平方和：", difference @ difference)
print("距离：", np.linalg.vector_norm(difference))
```

结果依次是 `[3., 4.]`、`25.0`、`5.0`。自己与自己的点积，就是各分量的平方和。这里只对一维向量调用 `vector_norm`，避免混入矩阵范数的其他定义。[接口文档](https://numpy.org/doc/stable/reference/generated/numpy.linalg.vector_norm.html)也支持通过 `axis` 明确成批向量的位置。

长度和距离不是不需要解释的“相似程度”。若一个特征用秒，另一个用小时，或者给某列整体乘 1000，它就可能主导距离。两条文本用“字数、句号数”表示后距离接近，也不等于意思接近。数值度量的含义依赖你怎样构造特征。

<details>
<summary>深入一点：点积也与方向有关</summary>

对非零向量 $u,v$，有：

$$
u\cdot v=\|u\|_2\|v\|_2\cos\theta
$$

$\theta$ 是两个方向的夹角；$\cos\theta$ 是余弦，在这里可以先理解为一个从 -1 到 1 的方向一致程度：同方向为 1，垂直为 0，反方向为 -1。

因此，把点积除以两个长度，得到**余弦相似度**：

$$
\frac{u\cdot v}{\|u\|_2\|v\|_2}
$$

例如 $u=[1,0]$、$v=[2,0]$，点积为 2，两者长度乘积也为 2，相似度为 1；把 $v$ 放大成 $[20,0]$，相似度仍是 1。如果改成 $v=[0,2]$，点积和相似度都是 0。

这说明原始点积同时受到长度和方向影响。比较模型内部向量时，不能无条件把“点积更大”翻译成“语义更相近”。零向量长度为零，代入余弦公式会除以零，它的方向相似度在此定义下没有意义，需要另定处理规则。

</details>

## 乘法的顺序和轴不能随便换

对本章 `A.shape == (2, 3)`、`B.shape == (3, 2)`，`A @ B` 是 `(2, 2)`，反过来 `B @ A` 是 `(3, 3)`。二者都能计算，但回答了不同问题；如果内侧长度不匹配，交换后甚至无法计算。矩阵乘法一般不满足交换律。

即使左右都是 `(2, 2)`，`*` 与 `@` 也不同：

```python
import numpy as np

P = np.array([[1, 2], [3, 4]], dtype=np.float64)
Q = np.array([[2, 0], [0, 2]], dtype=np.float64)
print("逐元素乘法：")
print(P * Q)
print("矩阵乘法：")
print(P @ Q)
```

前者为 `[[2., 0.], [0., 8.]]`，后者为 `[[2., 4.], [6., 8.]]`。矩阵乘法的输出不是只看两个同位置数字。

对形状 `(2, 3, 2)` 的两轮记录与 `(2, 2)` 的同一权重矩阵，`history @ W` 会把最后两个轴看成每轮的矩阵，对两轮分别应用相同规则，结果是 `(2, 3, 2)`。这叫作**批量矩阵乘法**，前面的轮次轴在这里是批次轴。

```python
import numpy as np

history = np.array([
    [[10, 8], [10, 6], [5, 4]],
    [[10, 9], [10, 7], [5, 5]],
], dtype=np.float64)
W = np.array([[1, 0], [-1, 1]], dtype=np.float64)

outputs = history @ W
print(outputs.shape)
print(outputs[:, :, 0])  # 每轮每人的错题数
```

输出形状是 `(2, 3, 2)`，错题数为 `[[2., 4., 1.], [1., 3., 0.]]`。如果权重也有前置轴，前置轴还需满足广播规则；矩阵内部参与点积的轴则必须等长，不能因为长度为 1 就任意广播过去。

## 在完整脚本中保留形状检查

[下载含 Lab05 的第三编实验包](/labs/math-ml/math-ml-v1.zip)，解压后找到 `labs` 目录。

本书仓库的 `labs/05-array-shapes/` 把这三章的记录转换、广播反例和手算乘法放进同一个实验。阅读该目录的 `README.md` 创建环境后，运行 `array_shapes.py` 看计算结果，运行 `check_examples.py` 检查约定。

其中 `paired_difference` 在相减前拒绝不相同的形状；`linear_map` 检查输入特征数、权重行数和偏置长度；检查脚本也包含只剩一条记录与没有记录的情况。完整代码允许空表保留 `(0, 2)`，但不把“空表的平均成绩”定义为零。

动手时先修改一条记录的答对数，再判断哪几个输出应该改变。然后运行检查、比较结果。这样能把“会写公式”变成“能追踪修改影响了谁”。

## 深入练习：如果只能留下一个数，沿哪个方向量？ {#one-projection}

每张练习卡记两项计数。四张卡依次是 $(6,6)$、$(2,2)$、$(5,3)$、$(3,5)$。现在每张卡只能存一个数，恢复时希望尽量接近原来的两项。只存第一列会漏掉第二列；如果两列经常一起增减，也许可以记下它们共同变化的方向。

这段可以先跳过。还没见过方差时，可以从[第 305 课的四次练习](./random-variables-and-distributions#均值一样-波动可以完全不同)学完再回来。这里每张卡只存一个位置，另外要为四张卡共同保存中心和方向，恢复时才能知道把它画在哪里。

两列平均数都是 4。先从每张卡减去中心 $(4,4)$，得到 $(2,2)$、$(-2,-2)$、$(1,-1)$、$(-1,1)$。将它们按行放进矩阵 $C$。给定单位列向量 $u$，点积 $z_i=c_i u$ 是第 $i$ 行在这个方向上的有符号位置。用 $z_i u^\top$ 恢复中心化的行向量，就是把它**正交投影**到一条直线上。最后还要加回中心。

取 $u=(1,1)^\top/\sqrt{2}$。前两张的位置分别为 $2\sqrt{2}$ 和 $-2\sqrt{2}$，后两张都在 0。前两张能完整恢复，后两张都恢复为 $(4,4)$，各损失 2 个单位的平方距离。四张平均损失为 1。把方向换成 $-u$，位置的符号全换，恢复出的四张卡完全相同。

为什么这条线最好？垂直分量与投影分量的平方长度之和等于原平方长度，因此让平均恢复误差最小，就要让保留下来的平均平方长度最大。中心化后位置的均值为零，平均平方长度也就是投影方差。本例把四张卡当作完整集合，协方差矩阵用 4 作分母：

$$
S=C^\top C/4=
\begin{pmatrix}2.5&1.5\\1.5&2.5\end{pmatrix}.
$$

单位方向的投影方差为 $u^\top Su$。沿同向增减的轴，$Su=4u$；沿 $(1,-1)^\top/\sqrt2$，对应的特征值是 1。这两条轴互相垂直。任一单位方向在两轴上的系数平方和为 1，因此它的投影方差是 4 和 1 的加权平均，最大为 4。**主成分分析**（PCA）选取方差最大的轴，这里第一轴保留 $4/(4+1)=80\%$ 的方差。[CS229 的 PCA 讲义](https://cs229.stanford.edu/notes2020spring/cs229-notes10.pdf)

<details>
<summary>换用奇异值分解，为什么会得到 4 和 2？</summary>

对中心化矩阵作奇异值分解 $C=U\Sigma V^\top$。把它代进 $C^\top C/4$，得到 $V(\Sigma^\top\Sigma/4)V^\top$。右奇异向量给出特征方向，奇异值平方再除以 4 给出协方差特征值。此例奇异值是 4 和 2，协方差特征值才是 4 和 1。若用样本协方差的分母 3，两项方差都放大到原来的 $4/3$ 倍，主方向与解释比例相同。

$N$ 个中心化行向量相加为零，所以至少有这一个线性关系，秩至多为 $\min(N-1,d)$，其中 $d$ 是列数。三张不同的卡 $(1,1),(2,2),(3,3)$ 居中后全在同一条线上，秩只有 1。遇到相同的最大特征值时，最好的单一方向还可能有多个。

</details>

把下面的轴从 45° 转到 135°。原来的四张卡会留在原位，方框会移动。先猜哪两张卡会恢复到中心，再核对保留方差与平均平方误差。

<CardProjectionLab />

[下载第三编深入练习包](/labs/math-deeper/math-deeper-v1.zip)，在解压目录运行 `python labs/05-array-shapes/pca_projection.py`，再加 `--case rescaled` 看第二列换单位后主方向怎样变化。用 `--case collinear` 检查三张共线卡片。[同一包中的概率练习](./random-variables-and-distributions#predict-next-card)

## 练习：算一个位置，也说明整个结果

**1.** $x=[2,5,1]$，$w=[3,-1,2]$。点积是多少？逐元素乘法又是什么？

<details>
<summary>查看答案</summary>

点积为 $2\times3+5\times(-1)+1\times2=3$。逐元素乘法保留三个结果，得到 $[6,-5,2]$。前者是标量，后者仍是有三个分量的向量。

</details>

**2.** 输入形状为 `(4, 3)`，每条记录要输出 2 个数。权重和偏置可以用什么形状？参数多少个？

<details>
<summary>查看答案</summary>

采用本章 `X @ W + b` 的约定，`W` 为 `(3, 2)`，`b` 为 `(2,)`，输出为 `(4, 2)`。参数共 `3 × 2 + 2 = 8` 个。四条输入记录不会各自拥有另一套参数，权重在记录之间共享。

</details>

**3.** 有了 `A @ B`，能不能把它写成 `B @ A`，因为“乘法交换顺序结果不变”？

<details>
<summary>查看答案</summary>

一般不能。本章的 `A @ B` 是 `(2, 2)`，而：

$$
BA=
\begin{bmatrix}
5&7&9\\
9&12&15\\
13&17&21
\end{bmatrix}
$$

它是 `(3, 3)`。即使形状恰好相同，数值也未必相同。实数乘法的交换律不能直接照搬到矩阵乘法。

</details>

**4.** “把输入乘 2 后加 1”是否为严格的线性映射？怎样用一个数检验？

<details>
<summary>查看答案</summary>

$g(t)=2t+1$ 是仿射映射。检查零就能排除线性：$g(0)=1$，不是 0。注意反过来仅有 $f(0)=0$ 还不足以证明线性，例如 $f(t)=t^2$ 也把零变成零，却不满足缩放性质。

</details>

**5.** 将差向量 `[3, 4]` 的第一列单位放大 10 倍，得到 `[30, 4]`。新的欧几里得长度是多少？能否据此说任务本身更困难了？

<details>
<summary>查看答案</summary>

新长度是 $\sqrt{30^2+4^2}=\sqrt{916}$，约 30.2655。只是改变一个分量的单位或表示尺度，就使距离大幅变化；不能据此声称练习本身更困难。使用距离前要确定单位、尺度和特征含义。

</details>

**6.** 用本章权重 `W = [[1, 0], [-1, 1]]`，连续计算 `(X @ W) @ W`，还能把结果当作“错题数、答对数”吗？

<details>
<summary>查看答案</summary>

不能沿用原来的含义。第一次输出的列已经是“错题数、答对数”，第二次却仍按“题目数减答对数”处理第一列。小林会从 `[10, 8]` 变成 `[2, 8]`，再变成 `[-6, 8]`。形状允许连续相乘，不代表字段含义允许重复使用规则。

如果只研究数学运算，$(XW)W=X(WW)$ 是合法的结合方式；如果它要代表真实统计，就必须重新解释中间结果。

</details>

到这里，学习助手已经能把一批输入交给同一组权重，得到维度明确的输出。把某个权重稍微调大，就会改变对应特征对输出的贡献；怎样判断这种改变是进步还是退步，需要进一步规定目标和误差，再研究如何调整参数。
