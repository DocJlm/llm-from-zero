---
id: course-numpy-shapes-axes-broadcasting
title: NumPy 数组：形状、轴与广播
description: 用练习记录演算数组索引、逐元素计算、按轴统计与广播，检查意外扩维、共享修改和数据类型造成的错误。
kind: course
part: 第三编 · 数学与机器学习
order: 302
prerequisites:
  - id: course-tables-vectors-matrices-tensors
    title: 从练习记录到向量、矩阵与张量
    link: ./tables-vectors-matrices-tensors
  - id: course-python-install-environments
    title: 安装 Python、运行文件与隔离依赖
    link: ../02-computer-python/python-install-environments
related:
  - course-python-exceptions-debugging
goals:
  - 创建数值数组，检查 shape、ndim、size 与 dtype
  - 在逐元素计算前说明每个轴的含义
  - 根据 axis 判断统计后保留哪些轴
  - 手算广播的结果形状，并阻止不符合任务的广播
  - 区分基本切片的视图、独立副本与 reshape
sources:
  - title: Datawhale powerful-numpy — 入门 Notebook
    url: https://github.com/datawhalechina/powerful-numpy/blob/3da1c9c2c19d6f018607a85c4fa795b5d63c97c1/src/introduction/ch-all.ipynb
    version: 3da1c9c2c19d6f018607a85c4fa795b5d63c97c1
  - title: NumPy — Broadcasting
    url: https://numpy.org/doc/stable/user/basics.broadcasting.html
    version: NumPy 2.5 文档，2026-09-19 核查
  - title: NumPy — mean
    url: https://numpy.org/doc/stable/reference/generated/numpy.mean.html
    version: NumPy 2.5 文档，2026-09-19 核查
  - title: NumPy — Copies and views
    url: https://numpy.org/doc/stable/user/basics.copies.html
    version: NumPy 2.5 文档，2026-09-19 核查
  - title: NumPy — reshape
    url: https://numpy.org/doc/stable/reference/generated/numpy.reshape.html
    version: NumPy 2.5 文档，2026-09-19 核查
---

<script setup>
import RecordPairing from '../../../.vitepress/theme/components/RecordPairing.vue'
</script>

# NumPy 数组：形状、轴与广播

三次练习的题目数是 `[10, 10, 5]`，答对数是 `[8, 6, 4]`。逐条做减法，就得到错题数 `[2, 4, 1]`。

用 Python 循环能完成这个任务。数据多了以后，我们希望直接写“题目数减答对数”，让程序对相应位置一起计算。**NumPy** 是用于数值计算的 Python 库，它提供的**数组**把规则排列的数放在一起，并定义了这些成批运算。

短代码带来一个要求：你要知道它把哪些位置配到了一起。本章会把正确计算和几种容易漏掉的错误放在同一组数据上比较。

## 在项目环境中安装

本编的数组、概率、回归、分类、评测与早停脚本都在[第三编实验包](/labs/math-ml/math-ml-v1.zip)里。想先看数组形状，可以把它解压到独立目录，找到 `labs/05-array-shapes`。已有兼容环境的读者可以直接用同一解释器运行。

先用[环境检查命令](../02-computer-python/python-install-environments#检查-现在到底在用谁)确认 `llm-study/.venv` 中的解释器，再用它查看版本。在 `llm-study` 里，Windows 运行 `.\.venv\Scripts\python.exe -V`，macOS 或 Linux 运行 `./.venv/bin/python -V`。若还是前面能跑标准库练习的 3.10 或 3.11，保留旧环境，另选兼容版本在新目录创建环境，后面的命令也在新目录中运行。本组实验固定使用 `numpy==2.5.2`；这个版本要求 Python 3.12 或更新版本，版本要求可在 [NumPy 发布页](https://pypi.org/project/numpy/2.5.2/)核对。

Windows PowerShell，在 `llm-study` 目录运行：

```powershell
.\.venv\Scripts\python.exe -m pip install "numpy==2.5.2"
.\.venv\Scripts\python.exe -c "import numpy; print(numpy.__version__)"
```

macOS/Linux 终端：

```bash
./.venv/bin/python -m pip install "numpy==2.5.2"
./.venv/bin/python -c "import numpy; print(numpy.__version__)"
```

第二条命令应显示 `2.5.2`。安装需要联网；后面的数值例子不需要网络、账号或 GPU。

本章每段 Python 代码都可以单独保存到 `llm-study/numpy_demo.py`，替换全部内容后运行。Windows 用 `.\.venv\Scripts\python.exe -X utf8 numpy_demo.py`，macOS/Linux 用 `./.venv/bin/python -X utf8 numpy_demo.py`。不要把文件命名为 `numpy.py`，否则导入时可能先找到你自己的文件。

## 数组的四个基本属性

`import numpy as np` 把 NumPy 导入，并在本文件中简称 `np`。`np.array` 把已有列表转换成数组。

```python
import numpy as np

X = np.array([
    [10, 8],
    [10, 6],
    [5, 4],
], dtype=np.float64)

print(X)
print("shape =", X.shape)
print("ndim =", X.ndim)
print("size =", X.size)
print("dtype =", X.dtype)
```

后四行预期为：

```text
shape = (3, 2)
ndim = 2
size = 6
dtype = float64
```

`shape` 是每个轴的长度；`ndim` 是轴的个数；`size` 是元素总数。`dtype` 是数组元素的存储类型，这里用 `float64`，即每个元素使用 64 位的浮点数格式。后面要做除法和均值运算，直接使用浮点数组比较方便。屏幕显示的 `10.` 表示浮点数 `10.0`。

这四个属性没有括号，它们不是让你调用的方法。第一章的普通列表可以用 `len` 查长度，却没有这些数组属性。

同一个普通数值数组有统一的元素类型。NumPy 也支持字符串等其他数组，但本章处理数值时应保持数值类型。把数字和姓名一起交给 `np.array`，并不能得到自动理解姓名的模型输入；仍要把 `id`、姓名等记录与数值特征分开管理。

## 一次索引，可以改变结果的形状

`X[1, 0]` 表示第二行第一列。逗号分开两个轴的索引；`:` 表示取该轴的全部位置。

```python
import numpy as np

X = np.array([[10, 8], [10, 6], [5, 4]], dtype=np.float64)
print(X[1, 0])
print(X[:, 1], X[:, 1].shape)
print(X[0], X[0].shape)
print(X[0:1], X[0:1].shape)
print(X[:, 1:2], X[:, 1:2].shape)
```

逐项看结果：

| 表达式 | 取出的内容 | 形状 |
|---|---|---|
| `X[1, 0]` | 小周的题目数 `10.0` | `()` |
| `X[:, 1]` | 三个人的答对数 `[8., 6., 4.]` | `(3,)` |
| `X[0]` | 小林的一条记录 `[10., 8.]` | `(2,)` |
| `X[0:1]` | 只保留小林的一行表格 | `(1, 2)` |
| `X[:, 1:2]` | 只保留答对数的一列表格 | `(3, 1)` |

用一个整数选某轴的一个位置，会去掉该轴；用切片保留一个范围，该轴仍然存在。`0:1` 包含 0、不包含 1，所以范围内恰好只有一行。

对后续运算而言，`(3,)` 和 `(3, 1)` 不是可以随意互换的写法。稍后会看到一个不报错的反例。

## 逐元素运算：对应位置分别计算

```python
import numpy as np

X = np.array([[10, 8], [10, 6], [5, 4]], dtype=np.float64)
questions = X[:, 0]
correct = X[:, 1]

wrong = questions - correct
accuracy = correct / questions
print("错题数：", wrong)
print("答对比例：", accuracy)
print("每个答对数乘 2：", correct * 2)
print("列表乘 2：", [8, 6, 4] * 2)
```

预期输出：

```text
错题数： [2. 4. 1.]
答对比例： [0.8 0.6 0.8]
每个答对数乘 2： [16. 12.  8.]
列表乘 2： [8, 6, 4, 8, 6, 4]
```

`questions` 和 `correct` 都是形状 `(3,)` 的数组，减法按位置对应：`10 - 8`、`10 - 6`、`5 - 4`。除法同理。这里三个题目数都大于零；接入外部记录时仍要先校验，否则除以零可能出现无穷值或无效值以及警告。

数组的 `*` 也是逐元素乘法，和 Python 列表的重复不是一回事。下一章才会讨论把一组乘法再加起来的矩阵乘法。

存储类型也会影响结果。例如：

```python
import numpy as np

counts = np.array([8, 6, 4], dtype=np.int64)
counts[0] = 0.8
print(counts)
```

结果是 `[0 6 4]`。把 `0.8` 写进整数数组时，小数部分被截去了。不要把“答对比例”写回“答对题数”的整数容器。需要新浮点数组时，可以用 `counts.astype(np.float64)` 做显式转换；转换后的新数组不会自动修复此前已经丢掉的小数。

## axis 指定的是哪一条轴被合并

再从原数据整理一张表，列顺序改为“答对、答错”：

$$
C=
\begin{bmatrix}
8&2\\
6&4\\
4&1
\end{bmatrix}
$$

如果想求“大家一共答对多少、答错多少”，就要跨三条记录相加，保留两列。合并的是样本轴，也就是 `axis=0`：

$$
[8+6+4,\ 2+4+1]=[18,\ 7]
$$

如果想求“每个人共做多少题”，就要在每一行里把答对与答错相加，保留三条记录。合并的是特征轴，也就是 `axis=1`：

$$
[8+2,\ 6+4,\ 4+1]=[10,\ 10,\ 5]
$$

```python
import numpy as np

C = np.array([[8, 2], [6, 4], [4, 1]], dtype=np.float64)
print(C.sum(axis=0))
print(C.sum(axis=1))
print(C.sum())
print(C.mean(axis=0))
print(C.sum(axis=1, keepdims=True))
```

前四行依次得到 `[18., 7.]`、`[10., 10., 5.]`、`25.0` 和约 `[6., 2.33333333]`。`sum` 求和，`mean` 求平均数；不指定 `axis` 时，这两个方法会对全部元素统计。

最后一行得到：

```text
[[10.]
 [10.]
 [ 5.]]
```

`keepdims=True` 的含义是：把已经合并的轴保留为长度 1。于是 `sum(axis=1)` 的形状是 `(3,)`，加上这个参数后是 `(3, 1)`。这可以帮助后面的运算保持轴的位置。[NumPy mean 文档](https://numpy.org/doc/stable/reference/generated/numpy.mean.html)给出了 `axis` 和 `keepdims` 的定义。

别只背“axis 0 是按列，axis 1 是按行”。遇到三维数组就容易绕晕。更稳妥的办法是先写轴名：`(轮次, 人, 特征)`，再决定要合并哪一个。对形状 `(2, 3, 2)` 的历史记录，`sum(axis=0)` 合并两轮，结果 `(3, 2)`；`sum(axis=1)` 合并三个人，结果 `(2, 2)`。前一种计算还要求两轮人员顺序一致。

运算有没有意义仍由字段决定。对原来的 `X` 做 `sum(axis=1)`，会把题目数和答对数相加，得到 `[18, 16, 9]`；它不是每个人做过的总题数，因为答对题本来就包含在题目数里。

## 广播：把一份基准用于每一行

假设想与基准“10 道题、答对 5 道”比较。每条记录都减去 `[10, 5]`，手算是：

$$
\begin{bmatrix}
10-10&8-5\\
10-10&6-5\\
5-10&4-5
\end{bmatrix}
=
\begin{bmatrix}
0&3\\
0&1\\
-5&-1
\end{bmatrix}
$$

```python
import numpy as np

X = np.array([[10, 8], [10, 6], [5, 4]], dtype=np.float64)
baseline = np.array([10, 5], dtype=np.float64)
print(X - baseline)
print((X - baseline).shape)
```

虽然 `X` 是 `(3, 2)`，`baseline` 是 `(2,)`，运算仍然成立，结果是 `(3, 2)`。把较少轴的数据按规则用于多个位置，叫作**广播**，英文是 broadcasting。

比较形状时，从最右边开始对齐；每一对长度必须相同，或其中一个是 1。缺少的前置轴按长度 1 看待。因此这里相当于比较：

```text
X:          (3, 2)
baseline:   (1, 2)
结果:        (3, 2)
```

长度 1 的位置可以用于另一边对应轴的每个位置。这是计算规则，不要求先真的复制出三份基准数组；结果数组本身仍然要存储。[NumPy 广播文档](https://numpy.org/doc/stable/user/basics.broadcasting.html)说明了这些兼容条件。

把基准换成每列的均值，就是让每列减去自己的平均数，常称为**中心化**：

```python
import numpy as np

X = np.array([[10, 8], [10, 6], [5, 4]], dtype=np.float64)
means = X.mean(axis=0, keepdims=True)
centered = X - means

print("均值的形状：", means.shape)
print("中心化后的形状：", centered.shape)
print(np.round(centered, 3))
```

`means` 是 `(1, 2)`，数值为 $[25/3,\ 6]$。结果仍是 `(3, 2)`，显示为：

```text
[[ 1.667  2.   ]
 [ 1.667  0.   ]
 [-3.333 -2.   ]]
```

`np.round(centered, 3)` 只在这里把显示用的结果四舍五入到三位小数，原来的 `centered` 没有被覆盖。中心化改变每列的零点，不会让各列的量纲、范围自动相同。将来对训练与评测数据做这种处理时，均值应从训练数据确定；本例只是对三行数据演示计算。

## 一个危险反例：本来要算三个差，却算出九个

假设程序对三次练习给出了演示预测 `7、5、4`，实际答对数是 `8、6、4`。我们只想按人相减，得到 `-1、-1、0`。

但预测保存成 `(3, 1)`，实际数保存成 `(3,)`：

```python
import numpy as np

predicted = np.array([[7], [5], [4]], dtype=np.float64)
actual = np.array([8, 6, 4], dtype=np.float64)

wrong_difference = predicted - actual
print(wrong_difference)
print("意外的形状：", wrong_difference.shape)

paired_difference = predicted[:, 0] - actual
print("对应相减：", paired_difference)
print("正确的形状：", paired_difference.shape)
```

第一段结果不是报错，而是：

```text
[[-1.  1.  3.]
 [-3. -1.  1.]
 [-4. -2.  0.]]
意外的形状： (3, 3)
```

广播把 `(3,)` 按 `(1, 3)` 看待，与 `(3, 1)` 结合，得到 `(3, 3)`。矩阵里每个预测都与每个实际值比了一次。例如第一行第二列是“小林的预测 7 减去小周的实际值 6”。

后两行得到 `[-1., -1., 0.]` 与 `(3,)`。另一种正确做法是把 `actual` 变成 `(3, 1)`，保留列轴。该选哪种，取决于你的接口约定；关键是两边要一致。

这就是为什么“程序没有报错”不等于“公式实现对了”。想要一一对应相减时，可以先检查 `predicted.shape == actual.shape`，再决定是否计算。不要等最后的平均数看起来异常，才去猜哪里出了问题。

### 只剩三个差，为什么还会配错人？ {#match-by-id}

上面有九个差，其中哪三个才是自己和自己比？沿用这三条记录，每人只有一次练习，小林、小周、小陈的记录编号分别是 `r001`、`r002`、`r003`。下表把编号对应的名字写出来，方便你逐格找人。

1. 先选“按位置减”。看小林的 7 减了谁的数。
2. 保持预测的顺序，只交换前两条实际记录。结果形状变了吗？小林的差还对吗？
3. 让程序按记录编号找同一次练习，再减。留意哪两格移出了对角线。

<RecordPairing />

::: details 形状、差值与差的平方，逐项核对
原顺序按位置相减，三个差是 `−1、−1、0`。交换实际记录后按位置相减，三个差变成 `1、−3、0`。形状同为 `(3,)`，两次的差加起来也都是 −2。

把每个差乘以自己再相加，第一次得到 2，第二次得到 10。模型的预测一个都没有改，只是拿错了对照的记录。按编号配好，三个差和平方和都能恢复。横纵各留三格是为了看清配对关系，程序只收集选中的格子。

真正按编号配对之前，还要查两边的编号是否各自唯一，有没有缺项。[上一课的两轮练习](./tables-vectors-matrices-tensors#row-order)则要按学员对齐，那里一个人有两次不同的记录。
:::

## reshape 能改变排法，不能猜字段含义

`reshape` 用同一组数构造指定形状，元素总数必须相同。下面用它明确增加一个轴：

```python
import numpy as np

actual = np.array([8, 6, 4], dtype=np.float64)
column = actual.reshape(3, 1)
row = actual.reshape(1, 3)
print(column)
print(row)
print(actual.reshape(-1, 1).shape)
```

最后输出 `(3, 1)`。`-1` 表示由元素总数和其他轴推算这个轴的长度；最多只能有一个这样的待推算轴。

但是，对 `[[10, 8], [10, 6], [5, 4]]` 做 `reshape(2, 3)`，默认会按原来一行接一行的顺序重新排列成 `[[10, 8, 10], [6, 5, 4]]`。它没有把“题目数”自动归到一行，“答对数”归到另一行。改变行列的含义，需要下一章的转置操作。

元素数相同只能保证允许重新排形状，不能证明语义合理。6 个数不能变成 `(4, 2)`，而从 `(3, 2)` 变成 `(2, 3)` 虽然合法，也可能毁掉记录边界。默认的 `reshape` 可能返回共享数据的视图，也可能需要复制，不能用它代替明确的独立复制。[reshape 文档](https://numpy.org/doc/stable/reference/generated/numpy.reshape.html)列出了这两个条件。

再看一个不用改变形状就能弄错轴的例子。数组的形状是 `(3, 4, 3)`。它可以存一张高 3、宽 4 的彩色图，每个位置有红、绿、蓝三个数。它也能存三张高 4、宽 3 的灰度图，每个位置只有一个数。要把图片左右翻转，哪一条轴应该倒过来？去[点一下小图的左上角](/zh-cn/course/16-multimodal/image-inputs#flip-image-axis)，看看两个答案分别会把哪些数换位置。

## 切出来的一列，可能仍然属于原数组

```python
import numpy as np

X = np.array([[10, 8], [10, 6], [5, 4]], dtype=np.float64)
shared_column = X[:, 1]
shared_column[0] = 0
print("修改视图后：", X[0, 1])

independent_column = X[:, 1].copy()
independent_column[1] = 0
print("修改副本后：", X[1, 1])
```

输出分别是 `0.0` 和 `6.0`。第一种叫作**视图**：它是访问原数组数据的另一种方式，共享同一份数值存储。第二种显式调用 `copy()`，得到独立副本。

本章这种基本切片返回视图。用整数列表挑行，例如 `X[[0, 2]]`，属于不同的索引方式，读取结果会复制数据；不要把“所有索引都共享”当成规则。另外，`X[[0, 2]] = ...` 是直接对原数组赋值，和先取出数组再修改不是同一件事。[NumPy 的视图与复制说明](https://numpy.org/doc/stable/user/basics.copies.html)分别解释了这几种行为。

练习时故意改一处再打印原数组，是检查共享修改的简单办法。实际处理需要保留的原始数据时，则应提前决定哪里复制，而不是修改完再恢复。

## 卡住时先检查什么

| 现象 | 先检查的原因 | 处理方式 |
|---|---|---|
| `ModuleNotFoundError: No module named 'numpy'` | 安装与运行可能用了不同 Python | 用同一个 `.venv` 中的 Python 执行 `-m pip` 和脚本 |
| 报“没有匹配的发行版本” | 固定版本可能不支持当前 Python 或平台 | 检查 Python 版本与完整安装错误；按安装章重建兼容环境，不在系统目录乱装 |
| `could not be broadcast together` | 从右往左某对长度不同且都不是 1 | 写出形状与轴名，再修数据布局 |
| 不报错，却多出一条轴 | 广播制造了组合结果 | 像 `(3,1)-(3,)` 那样手算形状，核对是否要一一对应 |
| 修改切片后原数据也变了 | 基本切片共享存储 | 需要独立数据时先 `copy()` |
| 数值突然没有小数 | 结果写进整数数组或被显式转换 | 检查 `dtype` 和赋值目标，保留原始记录后再修正流程 |

如果只想问“所有答对数是否非负”，不要直接写 `if X[:, 1] >= 0:`。这个比较产生多个布尔值。`(X[:, 1] >= 0).all()` 才表示“全部满足”；`.any()` 表示“至少一个满足”。单个 `if` 需要你明确选择哪种判断。

## 练习：不用运行，先写出结果形状

**1.** `C.shape == (3, 2)`。`C.sum(axis=0, keepdims=True)` 的形状和值是什么？

<details>
<summary>查看答案</summary>

合并第 0 轴，但保留长度 1，所以形状是 `(1, 2)`，值是 `[[18., 7.]]`。如果不写 `keepdims=True`，形状才是 `(2,)`。

</details>

**2.** `(4, 3)` 数组分别与 `(3,)`、`(4,)`、`(4, 1)` 数组相加，哪些成立？结果形状是什么？

<details>
<summary>查看答案</summary>

与 `(3,)` 成立，按 `(1, 3)` 对齐，结果 `(4, 3)`；与 `(4,)` 不成立，最后一个轴的 3 与 4 不兼容；与 `(4, 1)` 成立，结果 `(4, 3)`。

前一种可以表示“每列加自己的基准”，后一种可以表示“每行加自己的偏移量”。长度相同还不够，数值含义也要匹配。

</details>

**3.** 对上面的 `predicted` 和 `actual`，怎样得到形状 `(3, 1)` 的逐人差？

<details>
<summary>查看答案</summary>

```python
import numpy as np

predicted = np.array([[7], [5], [4]], dtype=np.float64)
actual = np.array([8, 6, 4], dtype=np.float64)
actual_column = actual.reshape(-1, 1)
if predicted.shape != actual_column.shape:
    raise ValueError("预测与实际记录必须逐行对应")
print(predicted - actual_column)
```

输出 `[[-1.], [-1.], [0.]]`，每个值各在一行。变形前后要保留同一组记录顺序；单靠形状相同发现不了行被打乱。

</details>

**4.** 为什么 `X[:, 1].copy()` 比 `X[:, 1]` 更适合拿来做不影响原始数组的修改试验？

<details>
<summary>查看答案</summary>

基本切片 `X[:, 1]` 共享原来的数据；`copy()` 创建独立数值存储。代价是额外占用内存和复制时间。在本章小数组上代价很小，处理大数组时则要明确什么时候确实需要副本。

</details>

**5.** 将三个人的答对比例求平均，与总答对数除以总题数是否相同？

<details>
<summary>查看答案</summary>

本例每个人比例的平均是 $(0.8+0.6+0.8)/3=11/15$，约 0.7333；按全部题目计算是 $(8+6+4)/(10+10+5)=18/25=0.72$。前者每条记录权重相同，后者每道题权重相同。题目数不同时，两者回答的问题不同。

```python
import numpy as np

X = np.array([[10, 8], [10, 6], [5, 4]], dtype=np.float64)
print((X[:, 1] / X[:, 0]).mean())
print(X[:, 1].sum() / X[:, 0].sum())
```

不能只看某个数更高，就选择那个统计口径。

</details>

现在每次写数组运算，可以先留一行注释说明 `(样本, 特征)`，再检查结果的轴。下一步在[点积与矩阵乘法](./dot-products-linear-maps)中，把“对应相乘”变成“相乘后相加”，用它表达一个可解释的小计算规则。
