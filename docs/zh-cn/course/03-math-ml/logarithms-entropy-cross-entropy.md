---
id: course-logarithms-entropy-cross-entropy
title: 对数、熵与交叉熵：怎样给概率预测打分
description: 从指数与对数的逆运算讲起，手算信息量、熵和交叉熵，并区分对数底、样本平均、KL 方向与零概率边界。
kind: course
part: 第三编 · 数学与机器学习
order: 306
prerequisites:
  - id: course-random-variables-distributions
    title: 随机变量与分布：平均多少，又会波动多少
    link: ./random-variables-and-distributions
related:
  - model-glm51-glm52
  - paper-bebop
  - lab-bebop-rejection
  - course-probability-from-counts
  - course-model-parameters-training
goals:
  - 用指数与对数的逆关系理解概率的负对数
  - 说明以 2 和 e 为底时数值与单位的区别
  - 从单次代价推导熵与交叉熵的加权平均
  - 根据每条记录的目标类别计算平均负对数损失
  - 识别零概率、未归一化输入与 KL 方向错误
sources:
  - title: Python math — 指数与对数
    url: https://docs.python.org/3/library/math.html#math.log
    version: Python 3.14 文档，2026-09-19 核查
  - title: Dive into Deep Learning — Entropy, Cross-Entropy, and KL Divergence
    url: https://d2l.ai/chapter_mdl-information-theory/mdl-information-theory.html
    version: 原核查为 1.0.3 版第 22.11 节选段（2026-09-19），2026-12-13 复核新版第 25.1.1 节的熵和第 25.1.2 节的 KL 定义
  - title: Datawhale math-for-ai — 概率与统计量
    url: https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/ch6/ch6_4.md
    version: 8a73d6b3c037981f575b877c77b7c7eda9ea32cc
---

# 对数、熵与交叉熵：怎样给概率预测打分

两个程序都预测下一题会答对。一个给出“答对概率 0.6”，另一个给出“答对概率 0.99”。如果真的答对，只看对错，两者都算对；如果答错，第二个程序就错得更加自信。

我们需要一种分数，让“把实际结果说得很不可能”付出更高代价。同时，这个分数还要能对很多条记录取平均，供程序比较不同参数。

本章使用人工指定的概率演算，不读取真实模型。先从一个算术问题开始：2 要乘自己多少次，才得到 8？

## 指数与对数是一对相反的问题

$2^3=2\times2\times2=8$，这里 2 叫底数，3 叫指数。反过来问“指数是多少”，写成：

$$
\log_2 8=3
$$

$\log$ 表示**对数**，下标 2 是底数。它不是把 8 除以 2；它是在找“2 的几次方等于 8”。

同样：

$$
2^0=1,\quad \log_2 1=0;\qquad
2^{-2}=\frac1{2^2}=\frac14,\quad \log_2\frac14=-2
$$

负指数对应倒数，所以小于 1 的正数，其以 2 为底的对数是负数。指数不必是整数，例如 $2^{1/2}=\sqrt2$。

机器学习中还常用底数 $e\approx2.71828$，它是一个固定数学常数。以 $e$ 为底的对数叫**自然对数**，写作 $\ln x$；$e^x$ 常写作 $\exp(x)$。它们仍是相反的计算，例如 $\exp(\ln 0.25)=0.25$。

```python
import math

print(2 ** 3)
print(math.log2(8))
print(math.log2(0.25))
print(math.log(0.25))
print(math.exp(math.log(0.25)))
```

依次输出 `8`、`3.0`、`-2.0`、约 `-1.38629436`、`0.25`。Python 的 `math.log(x)` 默认是自然对数，`math.log2(x)` 才是以 2 为底；[官方接口定义](https://docs.python.org/3/library/math.html#math.log)可以用来核对。

本章每段代码可以单独保存到 `llm-study/information_demo.py`。Windows 使用 `.\.venv\Scripts\python.exe -X utf8 information_demo.py`；macOS/Linux 使用 `./.venv/bin/python -X utf8 information_demo.py`。需要 NumPy 的例子沿用前面安装的环境。

## 概率相乘，对数就相加

为什么训练代码经常出现 `log`？先看指数规则：

$$
2^a2^b=2^{a+b}
$$

由这个关系反过来，就得到正数 $u,v$ 的对数规则：

$$
\log(uv)=\log u+\log v
$$

两边必须使用相同底数。相除则对应相减：$\log(u/v)=\log u-\log v$。

例如一个三步结果的概率，按条件概率链式规则写为 $0.8\times0.5\times0.25=0.1$。这里每一步都已经以前面的结果为条件，并没有假设三步独立。

```python
import math

step_probabilities = [0.8, 0.5, 0.25]
product = math.prod(step_probabilities)
negative_log_sum = 0.0
for probability in step_probabilities:
    negative_log_sum += -math.log(probability)

print("联合概率：", product)
print("先相乘再取负对数：", -math.log(product))
print("逐项负对数相加：", negative_log_sum)
```

后两行都约为 `2.30258509`。`math.prod` 计算列表中数值的乘积。

如果把一千个 0.01 相乘，数学上仍是正数，但通常已经小到浮点数存不下；按负对数相加仍能得到有限结果：

```python
import math

probabilities = [0.01] * 1000
print("浮点乘积：", math.prod(probabilities))
print("负对数之和：", round(-sum(math.log(p) for p in probabilities), 6))
```

结果为 `0.0` 和约 `4605.170186`。前者是数值范围造成的下溢，不是数学上证明了事件不可能。实际模型实现还会直接从未归一化分数计算稳定的对数概率；这里先理解“乘积转成和”的原因。

## 单个结果的信息量

如果某结果的概率为 $p>0$，用下面这个量描述看到它时的不确定性减少：

$$
I(p)=-\log_2p
$$

它称为**自信息量**。取负号以后，概率越小，数值越大：

<div class="compact-numbers">

| 结果的概率 | 自信息量 |
|---:|---:|
| 1 | 0 |
| 1/2 | 1 |
| 1/4 | 2 |
| 1/8 | 3 |

</div>

以 2 为底时，单位是 **bit（比特）**。四个等可能选项可以用 `00、01、10、11` 区分，确定其中一个需要两个二进制位；概率 $1/4$ 的自信息量也正好是 2 bit。

概率不是 $1/2$ 的整数次幂时，自信息量可以是小数。不要把每个小数 bit 都当成一条消息必须占用的实际整数文件长度；编码的平均长度还涉及一组消息和具体编码方案。

如果使用自然对数 $-\ln p$，单位叫 **nat**。同一个结果的两个数值只差固定比例：

$$
-\ln p=(-\log_2p)\ln2
$$

所以 1 bit 对应约 0.6931 nat。比较两份损失值前，必须先看对数底和求平均的单位。本书后面的代码若用 `np.log` 或 `math.log`，都指自然对数。

这里的信息量衡量的是相对于指定概率分布的意外程度，不是知识价值。一个非常罕见的乱码结果可以有很大自信息量，却未必包含有用知识；模型认为一段话常见，也不保证这段话真实。

## 熵：按结果出现的机会平均信息量

假设一种人工构造的题目机制中，答对概率为 0.75、答错概率为 0.25。顺序固定为“对、错”，记分布为 $p=[0.75,0.25]$。

答对这个结果的信息量约为 $-\log_2 0.75=0.4150$ bit，答错的信息量是 2 bit。按各自出现的概率加权平均：

$$
H(p)
=-0.75\log_2 0.75-0.25\log_2 0.25
\approx0.8113\ \text{bit}
$$

这个平均自信息量叫作**熵**。对有限个类别：

$$
H(p)=-\sum_i p_i\log p_i
$$

$i$ 遍历类别，$p_i$ 是第 $i$ 类的概率；对数底决定单位。它就是上一章的期望，只是现在要平均的数变成了 $-\log p_i$。[信息论教材中的熵定义](https://d2l.ai/chapter_mdl-information-theory/mdl-information-theory.html#entropy)使用同样的结构。

如果两类各一半，熵为 1 bit；如果一类必然出现，熵为 0。前一种结果更难在观察前确定，后一种没有这种不确定性。

熵不是“错误率”。一个预测系统总把全部概率压在错误类别上，自己的输出分布熵也可以很低。评价它还必须看实际目标。

## 交叉熵：结果按 p 发生，却按 q 给分

现在把产生结果的分布与预测分布分开。仍设结果按 $p=[0.75,0.25]$ 发生，但预测程序给出 $q=[0.5,0.5]$。

每当答对，我们按程序给出的 0.5 计算代价；答错也按它给出的 0.5 计算。长期平均代价是：

$$
H(p,q)
=-0.75\log_2 0.5-0.25\log_2 0.5
=1\ \text{bit}
$$

这叫**交叉熵**：

$$
H(p,q)=-\sum_i p_i\log q_i
$$

左侧写两个分布，右侧也分工明确：$p_i$ 决定某项占平均的多少，$q_i$ 决定这个结果被预测得有多不可能。类别的含义与排列顺序必须相同。

如果程序改成 $q=[0.99,0.01]$，它更偏向较常出现的“答对”，但会在四分之一的答错结果上付出很大代价。三个方案如下：

| 预测概率 $q$（对、错） | 在同一个 $p$ 下的交叉熵，bit |
|---|---:|
| [0.75,0.25] | 约 0.811278 |
| [0.5,0.5] | 1 |
| [0.99,0.01] | 约 1.671839 |

让最常见的类别更自信，并不总会降低平均损失。预测分布要反映其他结果出现的机会。

![实际答对概率固定为0.75时，交叉熵在预测答对概率0.75处最低，约0.8113bit；预测0.5时为1bit，预测0.99时升至约1.6718bit。](/images/math/cross-entropy-overconfidence.png)

这条曲线由上面的公式直接计算，横轴是预测“答对”的概率 $q$，预测“答错”的概率始终为 $1-q$。图中纵轴只显示 0 到 3 bit；当 $q$ 越来越接近 0 或 1，损失还会继续上升。它展示的是指定分布下的数学关系，不是模型训练曲线。

现实中通常不知道完整的真实 $p$，只能拿到样本。某组记录的频率可以构成经验分布，但它与未知真实机制仍有区别。不同题目的条件不同，程序也通常会对每题输出不同的 $q$，不能把所有输入忽略后只计算一组类别比例。

## 每条记录有自己的预测，怎样计算

给四条演示记录分别指定“对、错”概率，并给出已经观察到的答案标签：

<div class="compact-numbers">

| 记录 | 预测对 | 预测错 | 实际类别 |
|---|---:|---:|---|
| 1 | 0.8 | 0.2 | 对 |
| 2 | 0.7 | 0.3 | 对 |
| 3 | 0.9 | 0.1 | 对 |
| 4 | 0.4 | 0.6 | 错 |

</div>

每条记录只取实际类别对应的预测概率：`0.8、0.7、0.9、0.6`。它们的平均负自然对数为：

$$
L=-\frac{\ln0.8+\ln0.7+\ln0.9+\ln0.6}{4}
\approx0.2990\ \text{nat/条}
$$

把每条目标看成一个独热分布，交叉熵求和时只有目标类别那一项有权重 1，其他项权重为 0，所以就简化成这个公式。这也叫**负对数似然损失**：实际结果被预测的概率越小，负对数越大。

```python
import numpy as np

probabilities = np.array([
    [0.8, 0.2],
    [0.7, 0.3],
    [0.9, 0.1],
    [0.4, 0.6],
], dtype=np.float64)
labels = np.array([0, 0, 0, 1], dtype=np.int64)

row_indices = np.arange(len(labels))
target_probabilities = probabilities[row_indices, labels]
per_record_loss = -np.log(target_probabilities)
print("实际类别对应的概率：", target_probabilities)
print("逐条损失：", np.round(per_record_loss, 6))
print("平均损失：", round(float(per_record_loss.mean()), 6))
print("总损失：", round(float(per_record_loss.sum()), 6))
```

结果为：

```text
实际类别对应的概率： [0.8 0.7 0.9 0.6]
逐条损失： [0.223144 0.356675 0.105361 0.510826]
平均损失： 0.299001
总损失： 1.196005
```

`probabilities` 的形状是 `(4,2)`，`labels` 的形状是 `(4,)`。`np.arange` 生成 `[0,1,2,3]`；两个索引数组按位置配对，依次选中 `(0,0)、(1,0)、(2,0)、(3,1)`。

把四条都复制一次，总损失会翻倍，平均损失不变。因此报告一个损失值时，要同时说明是在求和还是求平均；语言模型还要说明按序列、按有效 token，还是按其他单位平均。

上例每行都已是合法概率。模型内部常先输出尚未归一化的分数，称为 logit；不能直接把那些分数传给 `np.log` 当成概率。这里先完成概率层面的计算，暂不推导从分数到概率的变换及其梯度。

### 仍是三对一错，平均损失会变吗？ {#labels-in-order}

回到开头。若实际答错，两个程序给“错”的概率分别是 0.4 和 0.01。用自然对数计分，前者的损失约 0.9163，后者约 4.6052。只看它们都猜错了，就看不到这个差别。

再试刚才的四条记录。保留原概率表，只把 `labels` 里的 `[0, 0, 0, 1]` 换成 `[0, 0, 1, 0]`。仍有三次答对。先圈出会换列的两行，猜平均损失的变化方向，再运行。

::: details 为什么平均损失升到了约 0.949674
第三行从取 0.9 改成取 0.1，第四行从取 0.6 改成取 0.4。前两行不变。四项负自然对数加起来再除以 4，得到约 0.949674 nat/条。原来的平均损失约为 0.299001 nat/条。

若只是整张表换了顺序，概率行和标签理应一起换。把第三、四行的概率也调换，四项损失只是重新排列，平均数会复原。可以对照[三个人的差值表](./numpy-shapes-axes-broadcasting#match-by-id)检查同一种错位。
:::

## 零概率要按含义处理

熵公式中，若 $p_i=0$，约定这一项 $-p_i\log p_i$ 贡献为 0。可以理解为让正概率越来越接近零时，这一项的极限是 0。

交叉熵却有另一个情况：若 $p_i>0$，预测却给 $q_i=0$，结果意味着平均代价为正无穷。它把会出现的结果说成了完全不可能，不能把报错或无效值直接删掉。

下面是一个完整的小实现。它只处理有限离散分布，既检查输入，也明确处理零：

```python
import math
import numpy as np


def check_distribution(values):
    p = np.asarray(values, dtype=np.float64)
    if p.ndim != 1 or p.size == 0:
        raise ValueError("分布需要非空的一维数组")
    if not np.isfinite(p).all() or (p < 0).any() or (p > 1).any():
        raise ValueError("每项概率必须是 0 到 1 的有限数")
    if not np.isclose(p.sum(), 1.0, rtol=0, atol=1e-12):
        raise ValueError("概率之和必须为 1")
    return p


def cross_entropy(p_values, q_values, base=math.e):
    p = check_distribution(p_values)
    q = check_distribution(q_values)
    if p.shape != q.shape:
        raise ValueError("两个分布的类别数必须相同")
    if not math.isfinite(base) or base <= 1:
        raise ValueError("本例的信息单位要求底数大于 1")
    active = p > 0
    if (q[active] == 0).any():
        return math.inf
    return float(-(p[active] * np.log(q[active])).sum() / math.log(base))


p = [0.75, 0.25]
for q in ([0.75, 0.25], [0.5, 0.5], [0.99, 0.01]):
    print(q, round(cross_entropy(p, q, base=2), 6))
print("确定结果的熵：", cross_entropy([1, 0], [1, 0]))
print("排除实际可能结果：", cross_entropy([0.75, 0.25], [1, 0]))
```

前三行与比较表一致，后两行分别为零（可能显示 `-0.0`）和 `inf`。计算熵时让 $q=p$ 即可；`active` 只取 $p_i>0$ 的位置，避免计算没有贡献的零概率项。

这个函数不会自动把 `[2,1]` 改成 `[2/3,1/3]`，因为输入是否已经是概率是调用者应明确的约定。也没有给每个概率偷偷加一个小数：那会改变分布和损失。真实训练中的稳定实现应从计算流程解决数值问题，并记录采用的处理方式。

## KL 散度：相对于 p，还多付出多少

把交叉熵减去 $p$ 自己的熵：

$$
\begin{aligned}
H(p,q)-H(p)
&=-\sum_i p_i\log q_i+\sum_i p_i\log p_i\\
&=\sum_i p_i\log\frac{p_i}{q_i}
\end{aligned}
$$

这个量叫 **Kullback–Leibler 散度**，通常简称 **KL 散度**，写作 $D_{\mathrm{KL}}(p\|q)$。因此：

$$
H(p,q)=H(p)+D_{\mathrm{KL}}(p\|q)
$$

对有限离散分布，KL 不小于 0。两份分布相同时，KL 为 0。如果 $p$ 认为某一类可能发生，而 $q$ 给这一类的概率为零，KL 就是正无穷。因此，固定 $p$ 时，交叉熵的最低值是 $H(p)$，在 $q=p$ 时取得。[KL 的定义与性质](https://d2l.ai/chapter_mdl-information-theory/mdl-information-theory.html#the-kullbackleibler-divergence)与这里的方向一致。

这个方向不能随意交换。用自然对数时：

$$
D_{\mathrm{KL}}([0.75,0.25]\|[0.5,0.5])
\approx0.130812
$$

反过来约为 0.143841。它一般不对称，所以不能当作普通几何距离。

<details>
<summary>非负不代表每一项都非负</summary>

在上例中，第一项 $0.75\ln(0.75/0.5)$ 为正，第二项 $0.25\ln(0.25/0.5)$ 为负。它们加起来才得到非负的 KL。

因此，看到某一项为负不需要取绝对值；看到总和出现很小的浮点负误差，应检查误差尺度、输入是否合法和计算过程。直接把每项或总和取绝对值，会掩盖真正的实现错误。

KL 的一般非负性可从对数不等式 $\ln t\le t-1$（$t>0$）推出。对 $p_i>0$ 的位置令 $t=q_i/p_i$，得到：

$$
p_i\ln\frac{p_i}{q_i}\ge p_i-q_i
$$

把这些项相加，右侧为 $1-\sum_{i:p_i>0}q_i\ge0$。若某个相关 $q_i=0$，KL 已是正无穷，也符合非负性。这里用到的对数不等式可以在学过导数后，通过比较 $\ln t$ 与 $t-1$ 的变化率证明。

</details>

[下载第三编实验包](/labs/math-ml/math-ml-v1.zip)，在 `labs/07-probability` 里运行 `probability_examples.py`。先找哪一项对应真实发生的结果，再核对换成另一组预测时，损失改变了多少。安装和检查命令见同目录的 `README.md`。

## 练习：先确认分布、方向与单位

**1.** 一个目标结果的预测概率是 $1/8$，负对数代价是多少 bit？换成 nat 呢？

<details>
<summary>查看答案</summary>

$-\log_2(1/8)=3$ bit。换成自然对数，得到 $3\ln2\approx2.079442$ nat。两者衡量同一结果，只是单位不同。

</details>

**2.** 四个类别等可能，熵是多少？只有其中一个类别必然出现时呢？

<details>
<summary>查看答案</summary>

等可能时每项概率为 $1/4$，信息量都为 2 bit，加权平均仍是 2 bit。只有一个类别概率为 1 时，它的信息量为 0，其他零概率项不贡献熵，因此熵为 0。

</details>

**3.** 实际结果是第二类，程序预测 `[0.9,0.1]`。单条自然对数损失应该取 `-ln(0.9)` 还是 `-ln(0.1)`？

<details>
<summary>查看答案</summary>

取实际类别的概率，所以是 $-\ln0.1\approx2.302585$。不是取程序最自信类别的概率，否则越自信地猜错，反而可能得到很小的损失。

</details>

**4.** $p=[1,0]$、$q=[0.5,0.5]$ 时，$D_{\mathrm{KL}}(p\|q)$ 是多少？反过来呢？

<details>
<summary>查看答案</summary>

以自然对数计算，前者为 $\ln2\approx0.693147$。反过来，平均使用 $q$ 的两项概率，其中第二类权重为 0.5，却要用 $p$ 给出的零概率评分，所以为正无穷。方向会改变零概率出现的位置。

</details>

**5.** 为什么四条记录中“有三条答对”还不足以确定平均交叉熵？

<details>
<summary>查看答案</summary>

还需要每条记录上实际类别被预测的概率。四个条件不同，通常有四个预测分布。只有在每条记录都使用相同 $q$ 时，才可以仅按这四条的经验类别比例计算 $H(p_{\text{经验}},q)$。

</details>

**6.** 函数遇到 `[0.7,0.4]`、`[1,0]` 和 `[-0.1,1.1]`，哪些属于合法概率分布？

<details>
<summary>查看答案</summary>

只有 `[1,0]` 合法。第一组总和为 1.1，第三组含负概率和大于 1 的概率。合法分布可以包含零；是否因此产生无限损失，取决于它在公式中扮演什么角色，以及另一个分布给这些类别什么权重。

</details>

现在已经能把“概率预测得怎么样”写成一个数。这个数还只是检查结果；要让参数根据它改善，需要把参数、预测和损失连成一条计算链，再研究改变参数时损失怎样变化。

[Bebop带读](/zh-cn/papers/bebop)给出熵与最大概率同时增加的三分类反例，再用[Lab132](/zh-cn/labs/bebop-rejection)区分梯度界与训练效果。
