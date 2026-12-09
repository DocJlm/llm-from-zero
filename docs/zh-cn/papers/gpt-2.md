---
id: paper-gpt-2
title: GPT-2 带读：同一个续写模型，怎样进入不同任务
description: 读懂GPT-2的任务提示、字节BPE、pre-norm与缓存实现，并用摘要、问答和污染分析检查多任务能力的边界。
kind: paper
part: 预训练与上下文中的任务
order: 110
originalTitle: Language Models are Unsupervised Multitask Learners
originalUrl: https://cdn.openai.com/better-language-models/language-models.pdf
sourceChecked: 2026-09-19
prerequisites:
  - id: paper-gpt-2018
    title: 预训练怎样用于任务微调
    link: ./gpt-2018
  - id: course-tokenizers-bpe
    title: 分词与BPE
    link: /zh-cn/course/05-text-language/tokenizers-and-bpe
related:
  - model-gpt-early
  - paper-gpt-3
  - lab-gpt-early
sources:
  - title: GPT-2原始报告
    url: https://cdn.openai.com/better-language-models/language-models.pdf
    version: 2019，24页，§2–4与生成样例附录
  - title: 官方模型定义
    url: https://github.com/openai/gpt-2/blob/9b63575ef42771a015060c964af2c3da4cf7c8ab/src/model.py
    version: 9b63575ef42771a015060c964af2c3da4cf7c8ab
  - title: 官方字节BPE
    url: https://github.com/openai/gpt-2/blob/9b63575ef42771a015060c964af2c3da4cf7c8ab/src/encoder.py
    version: 相同固定提交，50257词表与50000次合并
---

# GPT-2 带读：同一个续写模型，怎样进入不同任务

中文学习助手要做三件事：给练习写摘要、回答教材问题、把一个术语翻译成英文。如果为每项任务单独训练，就需要分别准备训练数据，并决定怎样输入、输出。GPT-2提出的问题更直接：输入已经写成文章、问答或双语对照的样子时，同一个语言模型能不能顺着这种格式继续？

这里的**多任务**不是说训练时一定建立了三个显式任务分类器。网络仍然预测下一个token；任务可以通过上下文体现。能进入格式，也不等于能可靠完成任务。

## 从一个概率分解开始

对一段token序列$x_1,\ldots,x_T$，自回归语言模型给出：

$$
p_\theta(x_1,\ldots,x_T)
=\prod_{t=1}^{T}p_\theta(x_t\mid x_{<t}).
$$

它把“整段文本有多可能”拆成一步一步的条件概率。训练中只要接触过文章接摘要、问题接答案等结构，就可能学习到不同文本之间的关系。不过，某类结构在语料里出现过，只说明有潜在学习信号，不证明模型已经掌握对应任务。

本书可以构造两种输入：

```text
内容：今天练习了列表索引和循环，并修正了一处越界错误。
摘要：
```

```text
材料：列表的第一个元素下标是0。
问：第一个元素的下标是多少？
答：
```

它们不是模型输出，而是待送入模型的提示。GPT-2报告任务实验不再为每项任务更新一份专门参数。但报告翻译、事实问答的提示里放了示例，所以不能按GPT-3后来的定义，称这些输入都“没有示例”。[原报告 §3.7–3.8](https://cdn.openai.com/better-language-models/language-models.pdf)

## 第4页：为什么改成字节BPE

假如字符词表没有“龘”，直接查表可能遇到未知符号。UTF-8则把任意有效Unicode文本变成字节，每个字节只可能是0到255。GPT-2先将这些字节映射成便于处理的符号，再用BPE合并常见序列。

它不是每个字节都永远独占一个token。高频字节片段可以合并，因此最终词表为50257项。为避免词表被大量“单词+不同标点”的变体占用，原实现先按字母、数字、标点等类别分段，并对前导空格作特殊处理，再在段内合并。

因此空格和大小写也会影响结果。本书在固定原始分词器上实际运行：

| 输入 | 字节数 | token数 | 观察 |
|---|---:|---:|---|
| `Hello` | 5 | 1 | ID为15496 |
| ` Hello` | 6 | 1 | ID为18435，和上一行不同 |
| `HELLO` | 5 | 3 | 大写没有被强行折叠成小写 |
| `你好，世界！` | 18 | 14 | 单个token边界可能切在一个汉字的字节内部 |

完整编码再解码能还原这些输入。单独解码一个只含半个UTF-8字符的token，却可能得到替代字符；这与整段可以还原不矛盾。

原始`Encoder.encode`也不会把字面文本`<|endoftext|>`自动当特殊ID，它会编码成7个普通token。专用结束标记的ID是50256，需要由相应接口显式插入。遇到另一套分词库，应检查其特殊token处理规则，而不是仅看字符串长得一样。[固定encoder.py](https://github.com/openai/gpt-2/blob/9b63575ef42771a015060c964af2c3da4cf7c8ab/src/encoder.py)

## 分词变了，困惑度还能直接比较吗

平均负对数似然取自然对数时，**困惑度（perplexity，PPL）**是它的指数：

$$
\operatorname{PPL}
=\exp\left(-\frac1N\sum_t\log p(x_t\mid x_{<t})\right).
$$

$N$按什么单位计数非常重要。做一个纯算术反例：假设同一段文本的联合概率都是0.25，一种切法将它算作一个token，另一种算作两个。前者token PPL为4，后者为2；联合概率没有变，分母却变了。

```python
import math

log_probability = math.log(0.25)  # 人工指定同一段文本的概率
for token_count in [1, 2]:
    print(token_count, math.exp(-log_probability / token_count))
```

因此比较不同分词器时，要统一原文、预测范围与计量单位。GPT-2报告按基准要求计算词、字节或字符单位，并用可逆的文本还原减少预处理差异。表3同时含PPL、accuracy、每字节比特等指标，不是一个共同单位的排行榜。

## 模型与源码：两个容易照抄错的地方

GPT-2仍以词表向量加位置向量为输入，再堆叠因果注意力和前馈模块。与2018的post-norm不同，固定代码每个子模块先归一化：

$$
\begin{aligned}
a&=x+\operatorname{Attention}(\operatorname{LN}(x)),\\
y&=a+\operatorname{FFN}(\operatorname{LN}(a)).
\end{aligned}
$$

$x,a,y$形状均为$[B,T,d]$，分别是batch、位置、特征。每层前馈先从$d$扩到$4d$，GELU后再回到$d$；它处理每个位置的特征，注意力负责位置间信息交换。最后还有一次LayerNorm，再乘共享词表矩阵转置输出$[B,T,V]$的分数。

另一个变化涉及生成时的**KV缓存**：已经算过的键和值存下来，新token不必重新生成整段旧KV。固定实现的缓存形状是：

$$
[B,L,2,H,S,D_h].
$$

其中2表示K和V，$L$层、$H$头、$S$已缓存位置、$D_h$每头宽度。注意，当前查询的第0行未必是整段文本的第0个位置。

例如过去有3个token，当前只算第4个，查询长1、键长4。这一行应该允许读取全部4个键。若直接套一个形状为$1\times4$的普通左上三角掩码，就只留下第一列，错误地屏蔽了其他历史。正确做法按绝对位置对齐：

$$
\text{允许}(i,j)\iff j\le(S-Q)+i.
$$

这里$Q$是当前查询长度，$S$是合并后的键长度；查询对应最后$Q$个位置。源码返回的`present`只含本次新KV，调用方再追加到旧缓存，不能把它当成已经拼好的全缓存再重复拼接。[固定model.py](https://github.com/openai/gpt-2/blob/9b63575ef42771a015060c964af2c3da4cf7c8ab/src/model.py)

## 四档参数与资源的来源

固定发布配置为12/24/36/48层，宽度768/1024/1280/1600，头数12/16/20/25；每头宽度都为64，词表50257、窗口1024。逐矩阵求和得到124,439,808、354,823,168、774,030,080、1,557,611,200个参数。

原报告表2的117M等名称与发布计数不同，官方README明确说明原计数有误；这不是一次117M升级成124M的新架构。教学选定固定发布配置核账即可。[官方说明](https://github.com/openai/gpt-2/blob/9b63575ef42771a015060c964af2c3da4cf7c8ab/README.md)

以最大档为例，假定2字节权重，仅权重约2.901GiB；batch1、完整1024长度、MHA各层K/V也各存2字节时，KV另约0.293GiB。还没有算临时张量、运行时与训练状态。这是条件明确的算术，不能当原始TensorFlow程序的设备实测。

## 表4比漂亮摘要更值得停下来

报告用文章后接`TL;DR:`的方式引出摘要，以top-k=2采样100token，取前三句。这些解码条件会改变结果，不能只记录一个提示词。

ROUGE主要测量摘要与参考文本的词片段或序列重叠；表4报告其F1，即兼顾重叠的precision和recall。它不是事实核查。表中几项平均R-AVG：

| 方法 | R-AVG |
|---|---:|
| 取原文开头三句Lede-3 | 31.55 |
| GPT-2加摘要提示 | 21.40 |
| 随机取三句Random-3 | 20.98 |
| GPT-2不加提示 | 15.03 |

提示确实有作用，但结果仅略高于随机三句，明显落后于开头三句。这个对照比“模型生成了一段像摘要的文字”更能说明应用边界。[原报告表4](https://cdn.openai.com/better-language-models/language-models.pdf)

问答也一样：Natural Questions整体exact match为4.1%；只取最自信1%的题时，正确率63.1%。后一个数的样本已经筛选，不能覆盖掉整体结果，也不能仅凭一个高置信度子集就证明全部概率都校准。CoQA的55是dev上的F1，指标与问答精确匹配又不同。

## 污染和生成样例应该怎样读

作者用归一化后的8-gram检查重叠。这里的gram是一串连续词；Bloom filter能快速判断一个片段是否可能出现过，但精确片段之外的改写不由这个检测覆盖。

LAMBADA排除匹配例子后，准确率63.2到62.9，变化较小。这支持该检测条件下整体结果变化小，不证明训练从未记住文本。报告另承认高重复长文本可能被记住。

读附录生成样例时还要看抽样说明：著名独角兽新闻是从10次采样中挑出的一个；其它例子可能未挑。流畅历史叙述、软件操作步骤和更具体的地点，都可能没有事实支撑。把它们当成模型现象分析，不照着执行其中命令。

如果只用CPU，[配套实验](../labs/gpt-early)可以先做真实分词、参数账和缓存掩码。若后来下载权重做任务评测，应固定提示与解码、留出测试集、保留所有输出，并与简单基线比较；不要用几段好看的续写替代成功率。下一篇[GPT-3](./gpt-3)会把示例数和规模系统化，同时遇到更复杂的评测与污染问题。

## 练习

### 1. GPT-2翻译输入含三个翻译对，是否符合GPT-3的zero-shot定义？
<details><summary>展开解答</summary>

不符合。它没有任务专门参数更新，但输入有三个演示，按GPT-3口径属于few-shot。历史术语要结合各论文定义。
</details>

### 2. 两段文本都编码成1个token，ID是否相同？
<details><summary>展开解答</summary>

不一定。固定分词器中`Hello`和` Hello`各1个token，ID分别15496与18435。数量相等不代表字节内容或token身份相同。
</details>

### 3. 一段文本总负对数概率为12，按6个token或12个字节计，指数均值分别是多少？
<details><summary>展开解答</summary>

分别为$e^{12/6}=e^2\approx7.389$与$e^{12/12}=e\approx2.718$。后一单位是字节，不应不加说明地与token PPL比较。
</details>

### 4. 查询长2、合并键长4，正确因果掩码两行是什么？
<details><summary>展开解答</summary>

查询对应绝对位置2、3（从0数），因此为`[1,1,1,0]`和`[1,1,1,1]`。它们不是整段开头两行。
</details>

### 5. 按整体4.1%、最高置信1%子集63.1%，其余99%大约多少正确率？
<details><summary>展开解答</summary>

把已舍入的数当计算输入：$(0.041-0.01\times0.631)/0.99\approx0.03504$，约3.50%。这说明少量高置信样本的成绩不能代替整体成绩；不是从原始逐题记录重新统计。
</details>

### 6. 只拿GPT-2摘要21.40对比无提示15.03，结论缺了什么？
<details><summary>展开解答</summary>

这能显示提示有影响，却漏掉简单基线：Lede-3为31.55，Random-3为20.98。还应检查事实错误、数据分割和解码设置，不能由相对自己的提升推出应用已可靠。
</details>
