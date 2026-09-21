---
id: course-scoring-text-and-code
title: 答案怎样从文本变成分数
description: 从一个正确终值、重复词元和四段列表代码出发，逐步算清匹配、F1、LCS和代码测试，保留分数没有表达的任务条件。
kind: course
part: 第十四编 · 知道模型哪里会，哪里不会
order: 1403
prerequisites:
  - id: course-designing-task-evaluation
    title: 为学习助手写一份可执行的考卷
    link: /zh-cn/course/14-evaluation-reliability/designing-task-evaluation
  - id: course-interpreting-perplexity
    title: 两个loss，先问是不是同一道题
    link: /zh-cn/course/14-evaluation-reliability/interpreting-perplexity
related:
  - course-unicode-utf8
  - course-answer-verifiers
  - course-test-time-compute
  - course-classification-metrics-thresholds
goals:
  - 为原文匹配、规范化匹配与等价答案分别说明比较规则
  - 按重复次数推导词元precision、recall和F1
  - 填出LCS动态规划表并回溯一条有效对齐
  - 区分完整空答案、缺失记录、多参考与跨题汇总
  - 用完整函数合同和逐项测试解释代码通过标签与pass@k
code: labs/83-text-code-scoring/run_lab.py
sources:
  - title: SQuAD 1.1评分器的Ai2 BiDAF保存副本
    url: https://github.com/allenai/bi-att-flow/blob/49004549e9a88b78c359b31481afa7792dbb3f4a/squad/evaluate-v1.1.py
    version: 固定副本94行；规范化、EM、词元F1、多参考与输入输出，不声称与不可取回的历史CodaLab原件完成字节同一性验证
  - title: "ROUGE: A Package for Automatic Evaluation of Summaries"
    url: https://aclanthology.org/W04-1013/
    version: Lin，2004；§2、§2.1、§3.1与§3.2，采用一元重叠和明确β=1的单序列LCS子集
  - title: Evaluating Large Language Models Trained on Code
    url: https://arxiv.org/abs/2107.03374v2
    version: v2，2021-07-14；§2、§3.2与Appendix A的功能正确性、执行条件和pass@k
  - title: HumanEval官方评测源码
    url: https://github.com/openai/human-eval/tree/6d43fb980f9fee3c892a914eda09951f772ad10d
    version: 固定2025仓库快照；evaluation、execution、data、CLI与README，不等同于2021论文当时运行环境
---

<!-- 维护状态：部分候选，当前第1–3节完成，其余待续；未作为完整章交付。本轮全文读固定intake、三份源读中文notes、Lab83五文件与独立静态review。SQuAD固定副本94行由本作者上一任务实读；ROUGE原件8页和HumanEval v2有限范围的原始阅读由来源代理完成，本轮继承其notes，不声称本人再次读原PDF。Lab83本作者零运行，保存结果尚待root提供。 -->

# 答案怎样从文本变成分数

学习助手回答了一道找错题，只写了“2.4。”。数值对了，这题该给通过吗？

题目来自前面的考卷：学生对 $f(x)=x^2$ 求得当前位置梯度为 $6$，接着写“$3-6=-3$”。已知学习率是 $0.1$，要求指出错误并改正计算。

下面三份回答，都会出现正确终值：

| 回答 | 实际完成了什么 |
| --- | --- |
| “2.4。” | 给出了终值，没有说明原来错在哪里 |
| “更新漏乘学习率，应为 $3-0.1\times6=2.4$。” | 定位错误，并给出修正过程 |
| 在第二份后加“所以以后更新都可以不乘学习率” | 前半段正确，后半段又加入实质错误 |

如果评分程序只寻找“2.4”，三份都会命中。程序没有算错，它只是只检查了很小的一件事。现在要做的，是把“它检查哪件事”写清楚。

## 1．先决定比较什么，再把它变成数字

### 1.1 一个字符串相等，能证明多少事

假设任务只要求返回某座城市的名称，参考答案为`北京`。最直接的程序比较是：

```python
prediction == reference
```

`==`比较两份字符串是否相同。相同记1，不同记0，这是一种**严格匹配**，常缩写为EM，来自exact match。

可以把一题的规则写成：

$$
\mathrm{EM}_{\mathrm{raw}}(y,r)
=\begin{cases}
1,&y=r,\\
0,&y\ne r.
\end{cases}
$$

$y$是得到的回答，$r$是参考字符串；下标raw提醒我们比较原文。`北京`与`北京市`在这个规则下不同，即使当前任务可能接受两种城市名称。反过来，解释题的参考句出现在输出里，也不代表整段输出没有矛盾。

因此，EM是否合适取决于题目。固定标签、明确格式的短答经常方便使用；要求指出错误、解释理由、依据材料回答时，需要保留[任务准则](/zh-cn/course/14-evaluation-reliability/designing-task-evaluation)中的动作要求。

“0分是不是只因为换了一种说法”也不能只凭想象回答。[上一章](/zh-cn/course/14-evaluation-reliability/interpreting-perplexity)的Lab54保存了实际输出，应先看它到底写了什么。那里的严格原文EM还要求正常结束且没有非法协议或UNK内容；不能把本章的裸字符串比较直接换进旧表，认为同名字段就有同一定义。

### 1.2 一次评分至少要经过哪些判断

给同一份输出留下一条能追溯的路线：

| 这一步问什么 | 一个具体例子 | 应留下什么 |
| --- | --- | --- |
| 答案是否完整取得 | 文件丢失，还是正常返回了空字符串 | 采集状态与原因 |
| 任务要比较哪一部分 | 只要最终数值，还是整段找错解释 | 提取规则，或明确不提取 |
| 哪些表示差别允许忽略 | 城市短答的外围空白 | 规范化规则和处理后的文本 |
| 用什么关系比较 | 字符串、数值、词元重合、代码行为 | 指标与中间依据 |
| 它是否完成了任务 | 终值对但漏了说明，或附带矛盾 | 逐项准则与最终判断 |

顺序很重要。没有取得输出时，先记录缺失；不要补一个空串，让后面的函数装作已经拿到答案。需要提取最终数值时，规则要预先确定；不能看见参考是2.4，就在一长串数字里挑出2.4。

本章的[Lab83](https://github.com/DocJlm/llm-from-zero/blob/main/labs/83-text-code-scoring/README.md)没有自动提取聊天答案。它只处理八条明确写出的文本记录和四个原创函数。这样每个分数都能从输入、比较步骤和报告逐项看回来。

## 2．哪些差别可以忽略，必须由任务决定

### 2.1 外围空白，与中间内容不同

城市短答里，` 北京 `比`北京`多了前后空格。如果任务允许忽略它们，可以先处理两边，再比较：

```python
prediction.strip() == reference.strip()
```

`strip()`只去掉字符串两端的空白，不删除中间所有空格。任务若要求引用原句，原句内部的空白可能需要保留；代码中的缩进更可能决定程序结构。不能从这一题推出“评测前全部去空白”。

记允许的变换为 $N$，规范化匹配就是：

$$
\mathrm{EM}_{N}(y,r)
=\mathbf 1[N(y)=N(r)].
$$

$\mathbf 1[\cdot]$表示条件成立记1、不成立记0。这个写法多了一个 $N$，也多了一项必须交代的测量条件。两个人都报告“EM”，一个原样比较、另一个删掉大小写和符号，分数就未必能直接对照。

### 2.2 保留原文，才能看见规范化改变了什么

Lab83有三种规则，每条记录选其中一种：

| 规则 | 做什么 | 没有顺带做什么 |
| --- | --- | --- |
| `identity` | 原样保留 | 不改空白或字符 |
| `strip` | 去外围空白 | 不删内部空白、负号或单位 |
| `NFC` | 处理Unicode规范等价表示 | 不自动启用NFKC、不改大小写 |

T01保存`raw=" 北京 "`，使用strip后得到`normalized="北京"`。因此报告可以同时保留`raw_exact=false`和`normalized_exact=true`，不用把原文改写成看不出差别的一份文本。

T02比较两种`café`写法。一边的最后部分由`e`和组合重音组成，另一边直接使用`é`。这个任务允许NFC，处理后相同。这里沿用[Unicode一章](/zh-cn/course/05-text-language/unicode-and-utf8)的区别：NFC不是任意改写文本；兼容规范化NFKC还可能改变上标、全角等表示，不能因为方便就悄悄替换。

程序也核对词元数组是否覆盖了**规范化后的完整文本**。T01的词元是`["北", "京"]`，连接后等于`北京`。如果只将规则改成identity，这组词元就漏掉了原文两端的空格，程序会拒绝这条不一致输入；它不会猜作者想忽略哪些字符。

### 2.3 为什么不能照搬一个英文评分器

一个具体参照是[Ai2 BiDAF仓库保存的SQuAD 1.1评分副本](https://github.com/allenai/bi-att-flow/blob/49004549e9a88b78c359b31481afa7792dbb3f4a/squad/evaluate-v1.1.py#L11-L43)。固定到提交`49004549…`，其规范化顺序是：转小写，删除`string.punctuation`中的ASCII标点，删除独立英文冠词a／an／the，再折叠空白。

这套规则能把`The U.S. Navy`变为`us navy`。但删标点是直接删除字符，不是换成空格，所以`red-blue`会变为`redblue`。负号也在被删的ASCII符号中；若拿它评温度，`-3`与`3`可能因此被合到一起。中文句号`。`又不属于这个ASCII标点集合。

这些行为说明它采用了特定英文阅读理解任务的规则。没有必要把本书的中文、数学、代码任务都变成同一种清洗流程。这里引用的是固定Ai2副本；历史官网指向的CodaLab原件目前无法取回，不能把副本称作已经与原件逐字核验的一份文件。

### 2.4 多种正确写法，先各自作为完整参考

城市名称任务可以明确接受`北京`和`北京市`。两份参考各自有编号，T06分别叫`short-city`和`full-city`。回答`北京市`时，先与两份参考独立比较，再依规则选择最大分。

这仍不是所有正确表达的集合。例如“我国首都是北京”是否应接受，还取决于任务是不是要求只返回城市名。增加参考可以覆盖更多已知写法，但不能靠不断往列表里塞字符串，自动得到一个完整语义判断器。

多参考也不能拼接。若参考一是`北京`、参考二是`上海`，这并不表示`北京上海`是一份新合法短答。后面的F1同样要先对每份参考算完，再选分数。

## 3．token F1数的是重合次数

### 3.1 先用手指把它们一一配上

T03的预测为`学学习`，参考为`学习`。这次明确按下面的词元数组比较：

```text
预测：[学, 学, 习]
参考：[学,     习]
```

预测里有两个`学`，参考里只有一个。参考的一次出现只能配给预测的一次出现，不能被借两次。因此总共能匹配两次：一个`学`，一个`习`。

| 词元 | 预测次数 | 参考次数 | 可以配对几次 |
| --- | ---: | ---: | ---: |
| 学 | 2 | 1 | 1 |
| 习 | 1 | 1 | 1 |
| 合计 | 3 | 2 | 2 |

保存重复次数的集合叫**多重集合**。这里把词序暂时放下，但没有把重复删掉。直接用Python的`set`去重，会让两边都变成`{学, 习}`，于是看起来完全相同；那已经换成另一种问题。

### 3.2 precision与recall各用哪个分母

把预测词元数记为 $n$，参考词元数记为 $m$，可配对次数记为 $M$。对每一种词元 $t$，两边的次数分别为 $c_y(t)$、$c_r(t)$：

$$
M=\sum_t\min\{c_y(t),c_r(t)\}.
$$

求和时每种词元列一次，次数仍进入min。T03有 $n=3$、$m=2$、$M=2$。

**Precision，精确率**，问的是“预测写出的词元里，有多大比例能在参考中配上”：

$$
P=\frac{M}{n}=\frac23.
$$

**Recall，召回率**，问的是“参考里的词元，有多大比例被预测覆盖”：

$$
R=\frac{M}{m}=\frac22=1.
$$

一个分母是预测长度，一个是参考长度。参考已经全部覆盖，所以R为1；预测额外重复了一项，所以P低于1。这里的“精确”仍只指词元配对，不能替换成“事实都正确”。

这与[分类指标](/zh-cn/course/03-math-ml/classification-metrics-and-thresholds)用同样的名字，但计数对象不同。分类时数的是样本标签的判对与判错；现在是在一份答案内部数词元出现次数。

### 3.3 F1为什么这样合并

只看R，抄一大段包含所有参考词的文本可能占便宜；只看P，极短回答可能漏掉大量内容。F1用调和平均把两者放到一起：

$$
F_1=\frac{2PR}{P+R}.
$$

当 $M>0$ 时，代入刚才的两个比例：

$$
\begin{aligned}
F_1
&=\frac{2(M/n)(M/m)}{M/n+M/m}\\
&=\frac{2M}{n+m}.
\end{aligned}
$$

所以T03得到：

$$
F_1=\frac{2\times2}{3+2}=\frac45=0.8.
$$

这不是P和R的算术平均。调和平均会更受较小那一项影响，但仍只是在合并这两个表面覆盖量，并没有添加理解句意的能力。

下面把计数写成可读的Python。`Counter`为每种词元保存次数，`&`取两边次数的较小值；`Fraction`保存准确的分数：

```python
from collections import Counter
from fractions import Fraction

predicted = ["学", "学", "习"]
reference = ["学", "习"]
common = Counter(predicted) & Counter(reference)
matched = sum(common.values())

precision = Fraction(matched, len(predicted))
recall = Fraction(matched, len(reference))
f1 = Fraction(2 * matched, len(predicted) + len(reference))
print(precision, recall, f1)
```

这段只处理上面明确非空的例子。完整[评分文件](https://github.com/DocJlm/llm-from-zero/blob/main/labs/83-text-code-scoring/scoring.py)还处理空预测，并保存每种词元的次数、总重合数和分数，便于检查分母。

### 3.4 “token”不是自动等于模型分词器

预测`北京市`可以写成`[北, 京, 市]`，也可以按任务约定写成`[北京市]`。它与参考`北京`的词元重叠会因此不同。更换单位，就是改变测量；不能用相同的F1名称掩盖它。

Lab83把词元明确写在fixture里，不调用模型tokenizer或中文分词器。T06采用`[北, 京, 市]`与`[北, 京]`，因此对短参考的重合是2次、F1为4/5；对完整参考的重合是3次、F1为1。

SQuAD固定副本则在英文规范化之后按空白切分。它不会自动把没有空格的一句中文拆成汉字。这是两套协议的实际差别，不是谁算错了公式。

### 3.5 完整空答与没有取得答案

T07确实取得了一个空字符串，状态为`completed`，词元数组为空。参考是非空城市名称。这份任务的约定是P、R、F1记0：P的空分母在代码里单独处理，不是对0/0求值；R与F1的参考分母仍有效。

T08没有取得输出。原文与词元都是null，状态为`missing`，附原因；它跳过评分，`max_by_metric`为null。0表示“已经按规则给出一个零分”，null表示“这里没有这个分数”。

| 情况 | 原文 | 状态 | 自动分数 |
| --- | --- | --- | --- |
| 完整但空 | `""` | `completed` | 按本题约定为0 |
| 没有取得 | `null` | `missing` | `null` |
| 没有合法参考 | 另查参考输入 | 不能开始正常比较 | 本Lab拒绝输入 |

Lab83要求参考规范化后非空，没有额外约定“双空参考判满分”。SQuAD 1.1固定副本恰好采用另一条边界：双方规范化后为空时EM为真、F1为0；如果有预测却连参考列表都是空的，它会在取max时报错。函数名称相同，不代表这些边界自动一致。

<!-- 阶段稿到此：第1–3节完整落盘，后续继续第4–8节与六题。 -->
