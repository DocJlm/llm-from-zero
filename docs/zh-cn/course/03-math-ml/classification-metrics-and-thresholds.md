---
id: course-classification-metrics-thresholds
title: 分类指标与阈值：哪些错误被一个分数藏起来了
description: 从十条预测手算混淆矩阵与 F1，再比较宏平均、微平均和加权平均；只在验证集选择阈值，用实际频数理解概率校准及小样本限制。
kind: course
part: 第三编 · 数学与机器学习
order: 313
prerequisites:
  - id: course-data-splits-generalization
    title: 数据划分与泛化：验证集为什么不能只是换几行
    link: ./data-splits-and-generalization
related:
  - course-binary-logistic-regression
  - course-multiclass-softmax-cross-entropy
  - course-probability-from-counts
  - lab-document-splits
goals:
  - 从逐条标签构造混淆矩阵并算出准确率、精确率、召回率和 F1
  - 解释正类约定、类别顺序以及零分母时的指标含义
  - 区分多分类中的宏平均、微平均和按真实样本数加权
  - 在验证集选择并固定阈值，然后使用测试集
  - 用分箱频数检查概率含义，同时保留样本量与适用范围
sources:
  - title: scikit-learn precision_recall_fscore_support
    url: https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html
    version: 1.9.1，接口正文、平均方式、零分母约定和示例已核查，2026-09-19
  - title: scikit-learn Probability calibration
    url: https://scikit-learn.org/stable/modules/calibration.html
    version: 1.9.1，导言与 Calibration curves 文字段落，2026-09-19
  - title: Datawhale math-for-ai — 模型输出与概率相关章节
    url: https://github.com/datawhalechina/math-for-ai/blob/8a73d6b3c037981f575b877c77b7c7eda9ea32cc/docs/ch12/ch12_6.md
    version: 8a73d6b3c037981f575b877c77b7c7eda9ea32cc，正文已读
---

# 分类指标与阈值：哪些错误被一个分数藏起来了

学习助手要把需要代码操作的问题送进代码处理流程。漏掉一个代码问题，读者可能只收到概念说明；误把概念问题送进去，可能多走一段没必要的处理。这两种错误的后果不同，却都只会让准确率里的“答对数”少一个。

这章先不训练新模型。我们给出完整的人工构造标签、预测与概率，把每一个分数都算清楚。它们用于演示评测方法，**不是某个真实模型的测试成绩**。实际模型可以接入相同的计算过程，但首先要满足上一章的数据划分条件。

## 十条预测，先按错误类型分类

约定代码问题为标签 1，其他问题为标签 0。我们把关注的标签 1 称为**正类**，0 称为**负类**。这里的“正”不是好坏评价，只是在说明这次要统计哪种事件。

十条记录的真实标签和预测如下：

| 编号 | 真实标签 | 预测标签 | 情况 |
|---|---:|---:|---|
| 1 | 1 | 1 | 代码问题，预测成代码 |
| 2 | 1 | 1 | 代码问题，预测成代码 |
| 3 | 1 | 1 | 代码问题，预测成代码 |
| 4 | 1 | 0 | 漏掉代码问题 |
| 5 | 1 | 0 | 漏掉代码问题 |
| 6 | 0 | 1 | 把其他问题误判成代码 |
| 7 | 0 | 0 | 其他问题，预测成其他 |
| 8 | 0 | 0 | 其他问题，预测成其他 |
| 9 | 0 | 0 | 其他问题，预测成其他 |
| 10 | 0 | 0 | 其他问题，预测成其他 |

把这些记录放进一个“真实类别 × 预测类别”的表，就得到**混淆矩阵**：

<div class="compact-numbers">

| 真实 \ 预测 | 0 | 1 |
|---|---:|---:|
| 0 | 4 | 1 |
| 1 | 2 | 3 |

</div>

本章固定**行是真实标签，列是预测标签**；两边类别顺序均为 0、1。别凭位置猜含义，有些工具或图会交换轴。

四种计数有常用缩写：

- 真正例（true positive，TP）：真实为 1、预测为 1，这里是 3。
- 假正例（false positive，FP）：真实为 0、预测为 1，这里是 1。
- 假负例（false negative，FN）：真实为 1、预测为 0，这里是 2。
- 真负例（true negative，TN）：真实为 0、预测为 0，这里是 4。

“假正例”中的“正”说的是预测成正类，“假”说的是这个预测不符合真实标签。用这个顺序读，比较不容易记反。

## 准确率、精确率和召回率分别在问什么

**准确率（accuracy）**问全部记录里答对多少：

$$
\begin{aligned}
\text{accuracy}
&=\frac{TP+TN}{TP+FP+FN+TN}\\
&=\frac{3+4}{10}=0.7.
\end{aligned}
$$

**精确率（precision）**问：预测成代码的这些问题里，多少真的需要代码？

$$
\begin{aligned}
\text{precision}&=\frac{TP}{TP+FP}\\
&=\frac{3}{3+1}=0.75.
\end{aligned}
$$

**召回率（recall）**问：真实需要代码的问题里，找回了多少？

$$
\text{recall}
=\frac{TP}{TP+FN}
=\frac{3}{3+2}
=0.6.
$$

精确率的分母是“预测正类数”，召回率的分母是“真实正类数”。二者的观察起点不同，不是两个名字相近的准确率。

如果将所有问题都预测为代码，就不会漏掉这批真实代码问题，召回率达到 1；但五个非代码问题也被误送进去，精确率只有 0.5。这说明单独追求一个指标，可能换来另一种错误。

**F1 分数**把精确率 $P$ 和召回率 $R$ 合成一个数，使用调和平均：

$$
\begin{aligned}
F_1&=\frac{2PR}{P+R}\\
&=\frac{2TP}{2TP+FP+FN}.
\end{aligned}
$$

当相应分母不为零时，两种写法相同。代入我们的计数：

$$
F_1=\frac{6}{6+1+2}
=\frac{2}{3}\approx0.6667.
$$

为什么不直接做算术平均？以 $P=1$、$R=0.1$ 为例，算术平均为 0.55，而 F1 约为 0.1818，更明显地保留了其中一项很低的问题。它仍然不是万能的效用函数：F1 没有计入 TN，也没有自动知道“漏掉一次”和“误报一次”各值多少损失。

下面用 Python 列表逐条计数。输入约定是整数标签。试试把第一个 `1` 换成 `True` 或 `1.0`，两者和 `1` 比较都相等。只写 `value in (0, 1)` 会让它们通过。这里先用 `type(value) is int` 检查类型，再看取值。

```python
truth = [1, 1, 1, 1, 1, 0, 0, 0, 0, 0]
predicted = [1, 1, 1, 0, 0, 1, 0, 0, 0, 0]

if not truth or len(truth) != len(predicted):
    raise ValueError("两列必须等长且非空")
if any(type(value) is not int or value not in (0, 1) for value in truth + predicted):
    raise ValueError("标签只能是整数 0 或 1")

matrix = [[0, 0], [0, 0]]
for actual, guess in zip(truth, predicted):
    matrix[actual][guess] += 1

tn, fp = matrix[0]
fn, tp = matrix[1]

def ratio(numerator, denominator):
    return numerator / denominator if denominator else None

print("混淆矩阵：", matrix)
print("accuracy：", (tp + tn) / len(truth))
print("precision：", ratio(tp, tp + fp))
print("recall：", ratio(tp, tp + fn))
print("F1：", ratio(2 * tp, 2 * tp + fp + fn))
```

矩阵形状为两行两列，可以写作 `(2, 2)`；`truth` 和 `predicted` 都是一维、长度 10 的序列。输出对应上面四个手算值。

## 分母为零时，别把“没测到”写成“测得很好”

假设验证集有三个问题，全是负类，而程序也全预测为负类。

准确率是 1。但这批记录没有任何真实正类，不能用来观察“真实代码问题能找回多少”；也没有任何预测正类，不能观察“被送进代码流程的问题有多准”。

零分母的情况应分别判断：

| 条件 | 哪项不能按原公式定义 |
|---|---|
| $TP+FP=0$，没有预测正类 | 精确率 |
| $TP+FN=0$，没有真实正类 | 召回率 |
| $2TP+FP+FN=0$，既无真实正类也无预测正类 | 计数式 F1 |

本章代码对没有定义的单类指标返回 `None`，表示没有可用数值。比如只有负类却报了一次正类，那么精确率为 0，召回率没有定义，而计数式 F1 为 0，因为此时 FP 大于 0，F1 的分母并不为零。

软件必须选择一种显示和平均约定。有些工具会把没有定义的项填成 0 并给警告，有些允许填成其他值或排除。本实验在**逐类报告保留 `None`，算宏平均或加权平均时约定将它当作 0**，并在结果中写明这一规则。不要把这个软件约定解释成“真实召回能力就是零”。官方指标接口也专门提供了零分母处理选项，比较结果时要核对。[scikit-learn 指标与零分母约定](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html)

如果整份评测数据为空，实验直接报错，不给出“准确率 0”或“准确率 100%”。没有样本时不应该伪造一个可比较的成绩。

## 三个类别，不能把“平均”两个字省掉

回到概念、数学、代码三类，依次编号 0、1、2。下面九条原始标签生成一张三分类矩阵：

```text
真实标签：0 0 0 0 0 1 1 2 2
预测标签：0 0 0 0 1 0 1 1 2
```

<div class="compact-numbers">

| 真实 \ 预测 | 概念 0 | 数学 1 | 代码 2 |
|---|---:|---:|---:|
| 概念 0 | 4 | 1 | 0 |
| 数学 1 | 1 | 1 | 0 |
| 代码 2 | 0 | 1 | 1 |

</div>

把某一类看成正类，其余类别合起来看成负类，就能为每类单独算指标。例如数学类的 TP 为 1：真正的数学题且预测数学。FP 为 2：一条概念、一条代码被猜成数学。FN 为 1：一条数学被猜成概念。

| 类别 | 真实条数 | 精确率 | 召回率 | F1 |
|---|---:|---:|---:|---:|
| 概念 | 5 | $4/5$ | $4/5$ | $4/5$ |
| 数学 | 2 | $1/3$ | $1/2$ | $2/5$ |
| 代码 | 2 | $1$ | $1/2$ | $2/3$ |

真实条数也叫这个类别的**支持数（support）**。这里每条记录只有一个标签，所以三个支持数相加等于总条数 9。

**宏平均（macro）**先各算各的，再让每个类别占同样权重。以 F1 为例：

$$
\begin{aligned}
F_{1,\text{macro}}
&=\frac{4/5+2/5+2/3}{3}\\
&=\frac{28}{45}\approx0.6222.
\end{aligned}
$$

数学虽然只有两条，也和五条的概念类占相同权重。它方便观察各类是否都能处理，但小类样本少时，分数也容易波动。

**加权平均（weighted）**先算每类指标，再按真实支持数加权：

$$
\begin{aligned}
F_{1,\text{weighted}}
&=\frac{5(4/5)+2(2/5)+2(2/3)}{9}\\
&=\frac{92}{135}\approx0.6815.
\end{aligned}
$$

“加权”在这里不是按预测成各类的数量，也不是按类别编号加权。数量多的类会占更大比重，因而也可能掩盖数量少的类的困难。

**微平均（micro）**不先平均分数，而是先把每类的 TP、FP、FN 相加。这个例子中：

$$
\begin{aligned}
TP_{\text{all}}&=4+1+1=6,\\
FP_{\text{all}}&=1+2+0=3,\\
FN_{\text{all}}&=1+1+1=3.
\end{aligned}
$$

所以微平均精确率、召回率和 F1 都为 $6/9=2/3$，恰好等于准确率。

原因很具体：在**所有类别都纳入统计的单标签多分类**中，每次错误恰好让真实类别多一个 FN，让预测类别多一个 FP；每次正确贡献一个 TP。这个等式不能随便推广到一条记录允许多个标签、只报告部分标签或其他指标定义的情况。

另外，宏平均 F1 是“各类 F1 的平均”，并不通常等于“宏平均精确率和宏平均召回率再合成一个 F1”。

下面从原始标签开始复算这张表：

```python
truth = [0, 0, 0, 0, 0, 1, 1, 2, 2]
predicted = [0, 0, 0, 0, 1, 0, 1, 1, 2]
classes = [0, 1, 2]
if not classes or any(type(c) is not int for c in classes):
    raise ValueError("请声明非空的整数类别表")
if len(set(classes)) != len(classes):
    raise ValueError("每个类别只能声明一次")
index = {label: position for position, label in enumerate(classes)}

if not truth or len(truth) != len(predicted):
    raise ValueError("标签长度必须相同且非空")
if any(type(label) is not int or label not in index for label in truth + predicted):
    raise ValueError("发现未声明的类别")

matrix = [[0] * len(classes) for _ in classes]
for actual, guess in zip(truth, predicted):
    matrix[index[actual]][index[guess]] += 1

def ratio(a, b):
    return a / b if b else None

rows = []
for i, label in enumerate(classes):
    tp = matrix[i][i]
    support = sum(matrix[i])
    fp = sum(row[i] for row in matrix) - tp
    fn = support - tp
    rows.append({
        "label": label, "support": support,
        "tp": tp, "fp": fp, "fn": fn,
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    })

# 平均时，明确将没有定义的逐类 F1 记作 0。
scores = [0.0 if row["f1"] is None else row["f1"] for row in rows]
macro = sum(scores) / len(classes)
weighted = sum(score * row["support"]
               for score, row in zip(scores, rows)) / len(truth)
total_tp = sum(row["tp"] for row in rows)
total_fp = sum(row["fp"] for row in rows)
total_fn = sum(row["fn"] for row in rows)
micro = ratio(2 * total_tp, 2 * total_tp + total_fp + total_fn)

print("矩阵：", matrix)
for row in rows:
    print(row)
print("macro F1：", round(macro, 6))
print("micro F1：", round(micro, 6))
print("weighted F1：", round(weighted, 6))
```

最后三行依次是 0.622222、0.666667、0.681481。若调整 `classes` 的顺序，矩阵行列要一起调整，类别名称也要跟着移动。只换图上的文字，会把别人的错误算到另一个类别头上。

## 把概率变成动作，阈值由验证集决定

二分类模型输出 $p$，表示它给正类的概率。选一个阈值 $t$，就能产生预测类别：

$$
\hat y=
\begin{cases}
1,&p\geq t,\\
0,&p<t.
\end{cases}
$$

本章明确“等于阈值也判正类”。改成严格大于会影响刚好处于边界的样本，必须与代码一致。

0.5 是常见起点，但不是每个任务都应该固定用它。比如漏掉代码问题的代价较高，可以考虑降低阈值。**对固定一批分数，降低阈值不会减少预测正类数。如果有真实正例，召回率也不会下降；精确率并不保证单调变化。** 新加入的样本可能是真的正类，也可能是误报。

下面十条是用于选择阈值的**构造验证数据**。它们与开头那组硬预测是两个独立算例：

```text
编号：v1  v2  v3  v4  v5   v6   v7  v8  v9  v10
概率：.9  .8  .7  .6  .55  .45  .4  .3  .2  .1
标签： 1   1   0   1    0    1   1   0   0   0
```

在看测试之前，先固定选择规则：候选阈值只有 0.3、0.5、0.7，选择验证 F1 最大的一个；如果相同，选较大的阈值。平票规则只是让实验可重复，不表示较大阈值永远更合理。

| 阈值 | TP | FP | FN | 验证 F1 |
|---|---:|---:|---:|---:|
| 0.3 | 5 | 3 | 0 | $10/13\approx0.7692$ |
| 0.5 | 3 | 2 | 2 | $6/10=0.6$ |
| 0.7 | 2 | 1 | 3 | $4/8=0.5$ |

因此选定 0.3。这里采用 F1 是为了做一个完整可算的例子；真实任务可以事先规定“召回率至少达到某个要求，再尽量减少误报”，或直接按错误成本决定。应先选反映任务的标准，再比较候选，不能在看到结果后挑最能显示优势的指标。

接着才用另外六条**构造测试数据**检查固定的 0.3：

```text
编号：e1   e2   e3  e4   e5   e6
概率：.85  .65  .5  .35  .25  .05
标签：  1    0   1    0    1    0
```

前四条预测为 1，后两条预测为 0。得到 TP=2、FP=2、FN=1、TN=1：

$$
\begin{aligned}
\text{accuracy}&=\frac{3}{6}=0.5,\\
P&=\frac{2}{4}=0.5,\\
R&=\frac{2}{3},\\
F_1&=\frac{4}{7}\approx0.5714.
\end{aligned}
$$

测试 F1 低于验证 F1，照样保留。如果现在因为测试分数不满意而改选 0.7，这六条已经被用于选阈值，就不再是原来声称的最终检验了。

完整代码把阈值选择函数的输入限定为验证数据：

```python
def evaluate(probabilities, labels, threshold):
    if not labels or len(probabilities) != len(labels):
        raise ValueError("概率与标签必须等长且非空")
    # 区间比较也会排除无穷大和 NaN。布尔值不能充当概率。
    if any(type(p) not in (int, float) or not 0 <= p <= 1 for p in probabilities):
        raise ValueError("概率必须在 [0, 1] 内")
    if type(threshold) not in (int, float) or not 0 <= threshold <= 1:
        raise ValueError("阈值必须在 [0, 1] 内")
    if any(type(y) is not int or y not in (0, 1) for y in labels):
        raise ValueError("标签只能是整数 0 或 1")
    predicted = [int(p >= threshold) for p in probabilities]
    tp = sum(y == 1 and g == 1 for y, g in zip(labels, predicted))
    fp = sum(y == 0 and g == 1 for y, g in zip(labels, predicted))
    fn = sum(y == 1 and g == 0 for y, g in zip(labels, predicted))
    tn = len(labels) - tp - fp - fn
    denominator = 2 * tp + fp + fn
    f1 = 2 * tp / denominator if denominator else None
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "f1": f1}

def choose_threshold(validation_p, validation_y, candidates):
    results = []
    for threshold in candidates:
        result = evaluate(validation_p, validation_y, threshold)
        # 只有选择过程采用“未定义 F1 按 0 排序”的约定。
        score = 0.0 if result["f1"] is None else result["f1"]
        results.append((score, threshold))
    if not results:
        raise ValueError("至少需要一个候选阈值")
    return max(results)[1]  # 先比 F1，相同则比阈值。

validation_p = [.9, .8, .7, .6, .55, .45, .4, .3, .2, .1]
validation_y = [1, 1, 0, 1, 0, 1, 1, 0, 0, 0]
chosen = choose_threshold(validation_p, validation_y, [.3, .5, .7])
print("固定阈值：", chosen)

test_p = [.85, .65, .5, .35, .25, .05]
test_y = [1, 0, 1, 0, 1, 0]
print("最终测试：", evaluate(test_p, test_y, chosen))
```

代码只在最后一次 `evaluate` 调用使用测试数据。配套实验还检查：替换测试标签会改变测试结果，却不会改变选择出来的阈值。这不能替代人为遵守评测流程，但可以发现选择函数错误地接入测试数据的问题。

十条验证记录不足以支持精细的阈值优化。试的候选越多，越容易追逐这几条记录的偶然性。正式评测需要更多独立样本，还应报告正类数量、来源范围和波动，而不是把三位小数当作三位小数的可靠性。

## 概率 0.8，不等于“这一次一定八成正确”

标签预测和概率评估是两件事。假如十个问题都被赋予“代码概率 0.8”，其中恰好八个真的属于代码类，我们会得到：

- 平均预测概率为 0.8。
- 这十条中的正类频率为 $8/10=0.8$。

这描述的是一组预测与一组结果之间的对应。单条结果只能是正类或负类，不能独自检验“0.8 准不准”。

如果在目标数据条件下，大量相近概率的预测对应的实际正类比例也接近该概率，我们称这些概率具有较好的**校准（calibration）**。一种检查办法是**分箱**：把概率按区间分组，每组同时报告平均概率、正类频率和样本数。这里的“箱”就是一个区间，并不涉及新的模型。[概率校准与分箱检查](https://scikit-learn.org/stable/modules/calibration.html)

下面只用两个区间 $[0,0.5)$ 和 $[0.5,1]$。第一个包含 0、不包含 0.5；第二个包含 0.5 和 1。所有数据均公开在代码里：

```python
from math import fsum

probabilities = [.8] * 10
labels = [1] * 8 + [0] * 2
edges = [0.0, 0.5, 1.0]

# 如果把 0.8 误写成 8，直接分箱会让这条记录悄悄消失。
if not labels or len(probabilities) != len(labels):
    raise ValueError("概率与标签必须等长且非空")
if any(type(y) is not int or y not in (0, 1) for y in labels):
    raise ValueError("标签只能是整数 0 或 1")
if any(type(p) not in (int, float) or not 0 <= p <= 1 for p in probabilities + edges):
    raise ValueError("概率与分箱边界必须在 [0, 1] 内")
if (len(edges) < 2 or edges[0] != 0 or edges[-1] != 1
        or any(a >= b for a, b in zip(edges, edges[1:]))):
    raise ValueError("分箱边界必须从 0 严格递增到 1")

for i, (left, right) in enumerate(zip(edges, edges[1:])):
    indices = [
        j for j, p in enumerate(probabilities)
        if left <= p < right or (i == len(edges) - 2 and p == right)
    ]
    count = len(indices)
    mean_probability = (
        fsum(probabilities[j] for j in indices) / count if count else None
    )
    positive_frequency = (
        sum(labels[j] for j in indices) / count if count else None
    )
    print(left, right, count, mean_probability, positive_frequency)
```

第一箱为空，输出 `0.0 0.5 0 None None`；第二箱有十条，输出 `0.5 1.0 10 0.8 0.8`。

不要把第一箱的正类频率填成 0，它没有观察值。也不要因为第二箱恰好吻合，就说“模型已经校准”：这些概率和标签是人为构造的，数量很少，其他概率区间没有证据。即使换成真实样本，十次中恰好八次也可能包含抽样波动。

实际检查还需要留意：箱太宽时，箱内的高估和低估可能互相抵消；不同用户或题型也可能出现相反偏差。所以样本数、分箱规则和目标人群必须一起解释。若进一步拟合一个修正概率的校准器，它也是从数据学习的步骤，需要独立的开发安排，不能用最终测试结果来拟合，再声称测试依然独立。

一个模型可能准确率高，却把每次预测都说得过于确定；另一个总报类别比例的模型可能在总体上校准，却没有区分不同问题的能力。交叉熵同时反映概率预测的多个方面，交叉熵降低也不能单独证明校准变好。评测时要保留这些不同问题，不能用一个数字包办。

### 两组人放在一起，偏差去哪儿了？ {#cancelled-bins}

只改上一段程序里的两行。把概率换成 `[.6] * 5 + [1.] * 5`，把标签换成 `[1] * 4 + [0] + [1] * 4 + [0]`。前五条和后五条都恰好有四个正例。先用原来的分箱边界，再把 `edges` 改为 `[0.0, 0.5, 0.9, 1.0]`。

::: details 第一遍仍是 0.8 对 0.8，第二遍呢？
原来的大箱把 10 条都收进去。平均概率是 $(5\times 0.6+5\times 1)/10=0.8$，实际正类比例也是 $8/10$。

加一道分界后，前五条平均报 0.6，实际有 0.8，低了 0.2。后五条全报 1，实际也只有 0.8，高了 0.2。两组一样大，合在一起恰好抵消。概率恰好为 1 的五条必须落进最后一箱，检查各箱条数相加仍为 10。

这组数据专门构造来演示抵消。不能根据这 10 条就确定以后该怎样分箱。
:::

## 运行和排错

[下载第三编实验包](/labs/math-ml/math-ml-v1.zip)，解压后在能看到 `labs` 的目录运行下列命令。已有仓库时可在根目录运行。Lab10 使用 Python 3.10 或更新版本的标准库。想先核清哪些记录可以算在同一份验证集里，回到[八段文字的分组实验](../../labs/document-splits)。

```bash
python -X utf8 labs/10-evaluation/evaluation.py
python -X utf8 labs/10-evaluation/check_examples.py
```

完整实验只用标准库，默认不写结果文件。它额外检查类别顺序、空集、未声明标签、概率边界、分箱覆盖和测试隔离。可选保存会同时记录原始数据、规则和结果；已有目录会被拒绝覆盖。

排错时先核对这些具体问题：

- 精确率与召回率互换：检查 FP、FN 是否反了，矩阵的行和列是否读反。
- 某类突然消失：检查是否只按当前出现的标签生成类别表，漏掉了预先声明但本批没有出现的类别。
- 不同工具给出不同平均值：检查类别集合、macro/micro/weighted、零分母约定、是否按样本加权。
- 阈值边界对不上：检查使用的是 `>=` 还是 `>`，以及比较前有没有不必要地四舍五入概率。
- F1 很高但误报仍多：回到 TP、FP、FN 的绝对数量和业务需求，不要只盯住总分。

## 六个练习

### 1. 从原始记录手算

真实标签为 `[1, 1, 0, 0]`，预测为 `[1, 0, 1, 0]`。写出混淆矩阵和四个指标。

<details>
<summary>查看解答</summary>

按真实行、预测列，矩阵为 `[[1, 1], [1, 1]]`。TP、FP、FN、TN 都是 1。准确率、精确率、召回率、F1 都为 0.5。这一次四个数相同只是计数恰好对称，不能据此把四种定义混为一谈。

</details>

### 2. 没有正例时发生什么？

真实和预测均为 `[0, 0, 0]`。再把最后一条预测改为 1，各项指标怎么变化？

<details>
<summary>查看解答</summary>

全部预测 0 时，准确率为 1；精确率、召回率和计数式 F1 的分母都为零，本章逐项返回 `None`。最后一条改成 1 后，TN=2、FP=1、TP=FN=0：准确率变为 $2/3$，精确率为 0，召回率仍未定义，计数式 F1 为 0。不能把两种情况中的“未定义”都直接读成有证据的零能力。

</details>

### 3. 多数类能怎样掩盖问题？

100 条记录里，90 条为概念类，10 条为代码类。总猜概念，准确率是多少？若把代码当正类，召回率与 F1 是多少？

<details>
<summary>查看解答</summary>

准确率为 0.9，但代码类 TP=0、FN=10、FP=0，因此召回率为 0，计数式 F1 为 0；精确率因没有预测正类而未定义。模型完全没找出代码类，90% 准确率不能代替这项观察。逐类指标与支持数应该同时给出。

</details>

### 4. 给三分类增加一个未出现的类别

正文三分类例子中，再声明类别 3；它既没真实样本也没预测样本。按本章约定，宏平均 F1、加权平均 F1、微平均 F1 怎么变？

<details>
<summary>查看解答</summary>

新类逐类 F1 为 `None`，平均时按 0 处理。宏平均变为

$$
\begin{aligned}
F_{1,\mathrm{macro}}&=\frac{4/5+2/5+2/3+0}{4}\\
&=\frac{7}{15}\approx0.4667.
\end{aligned}
$$

加权平均不变，因为新类支持数为 0；微平均不变，因为 TP、FP、FN 总数没有变化。这说明类别集合与零分母约定本身会影响报告，不能在不同实验中随意改变它们。

</details>

### 5. 阈值相等和选择隔离

验证概率 `[0.5, 0.4]`，标签 `[1, 0]`。候选阈值 0.4、0.5，采用 `p >= t`，应该选谁？如果测试集中某条标签改了，选择应该改变吗？

<details>
<summary>查看解答</summary>

阈值 0.4 时，两条都判正，TP=1、FP=1、FN=0，F1 为 $2/3$。阈值 0.5 时，预测恰好为 `[1, 0]`，F1 为 1，因此选 0.5。测试标签变化不应影响已经根据验证集选出的阈值。若影响了，就要检查选择过程是否读了测试结果。

</details>

### 6. 十条样本能证明校准吗？

十条预测全为 0.8，实际有八个正类。可以据此说未来所有 0.8 概率都可靠，或者说其他概率区间也可靠吗？

<details>
<summary>查看解答</summary>

都不可以。这只说明这十条记录上的平均概率和正类频率吻合。没有其他区间的观察，也没有足够样本排除随机波动，更没有保证未来题型、用户与这批数据相同。应报告样本数和来源，检查更多独立记录及不同分组，不能把这个人为算例当成模型校准实验的结论。

</details>

## 把评测规则与结果一起留下

一份可复核的分类报告，至少要让别人知道：哪些数据、怎样划分、正类是谁、类别顺序是什么、阈值怎样选、没有定义的指标怎样处理。前两章学到的梯度更新解决“参数怎样改变”，这两章则让我们判断这些改变到底在什么条件下有帮助。
