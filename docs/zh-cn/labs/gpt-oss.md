---
id: lab-gpt-oss
title: 用小数组看懂 gpt-oss 的量化、sink 与缓存
description: 在CPU上实现明确规则的FP4教学编码器，检查共享尺度、逐行补齐和误差，再核算sink概率与两款模型的参数、缓存分项。
kind: lab
part: 量化表示与推理内存实验
order: 110
hardware: CPU；Python 3.12标准库；无权重、网络请求或API
code: labs/26-gpt-oss/gpt_oss_evidence.py
sourceChecked: 2026-09-19
prerequisites:
  - id: model-gpt-oss
    title: gpt-oss：一千多亿参数，为什么能用低比特权重运行
    link: /zh-cn/models/gpt-oss
  - id: course-python-functions-dictionaries
    title: 函数与字典：把练习记录整理清楚
    link: /zh-cn/course/02-computer-python/functions-and-dictionaries
related:
  - paper-gpt-oss
  - resource-memory-ledger
sources:
  - title: AIME25 题目重复与答案抽取
    url: https://github.com/openai/gpt-oss/blob/7b583341fe16729127f6d5b94a7b09ccae97e1a1/gpt_oss/evals/aime_eval.py
    version: 7b583341，2026-12-09 只对原创答句运行 extract_boxed_text，未加载原题。
  - title: 报告的分数聚合
    url: https://github.com/openai/gpt-oss/blob/7b583341fe16729127f6d5b94a7b09ccae97e1a1/gpt_oss/evals/report.py
    version: 7b583341，2026-12-09 选读第 27 至 79 行，单独运行两个统计函数。
  - title: gpt-oss原始模型卡
    url: https://arxiv.org/pdf/2508.10925v1
    version: v1，结构与量化见PDF第5页
  - title: 官方MXFP4解包代码
    url: https://github.com/openai/gpt-oss/blob/7b583341fe16729127f6d5b94a7b09ccae97e1a1/gpt_oss/torch/weights.py
    version: 7b583341fe16729127f6d5b94a7b09ccae97e1a1
  - title: 官方参考缓存实现
    url: https://github.com/openai/gpt-oss/blob/7b583341fe16729127f6d5b94a7b09ccae97e1a1/gpt_oss/triton/model.py
    version: 7b583341fe16729127f6d5b94a7b09ccae97e1a1
---

# 用小数组看懂 gpt-oss 的量化、sink 与缓存

先不尝试放进一个209亿参数的模型。把32个小数装进一个低比特块，看看它们怎样变；把两个注意力分数放进带sink的分母，看看结果怎样变。这两件事都能用Python标准库完成。

本实验有三个可复查的输出：原创小数组的编码与误差、sink的真实数值计算、从固定模型结构推导的参数和缓存账。它们不是模型的答题成绩，也不包含大模型训练。

## 运行与保存

[下载 GPT 两组实验和复核记录](/labs/gpt-protocols/gpt-protocols.zip)。解压后先进入能看到 `labs` 的目录。在这个目录打开终端，下面的相对路径才指向正确位置。只做本页实验无需安装额外依赖。

代码位于`labs/26-gpt-oss/`。使用Python 3.12，无需安装PyTorch、NumPy或模型库。`model-facts.json`保存两款模型的结构事实、来源提交、URL和原始配置SHA256；这些事实已转成实验自己的字段，并非可以直接交给模型库加载的配置。

从项目根目录执行：

```text
python -X utf8 labs/26-gpt-oss/gpt_oss_evidence.py
python -X utf8 labs/26-gpt-oss/check_examples.py
```

默认只打印摘要，不写文件。保存完整报告时指定一个**尚不存在**的目录：

```text
python -X utf8 labs/26-gpt-oss/gpt_oss_evidence.py --output labs/runs/gpt-oss-first
```

报告写到该目录的`report.json`，包含程序与事实文件SHA、原始数组、打包码、尺度、解码值、误差和资源条件。已有目录会拒绝覆盖，重新运行时换一个名字。

本实验默认单序列、缓存容量131072位置、KV每元素2字节。可改参数观察缩放：

```text
python -X utf8 labs/26-gpt-oss/gpt_oss_evidence.py --tokens 4096 --batch 2 --kv-bytes 2 --output labs/runs/gpt-oss-short
```

默认的终端摘要省略了缓存明细，单看摘要很难看出修改是否生效。打开 `labs/runs/gpt-oss-short/report.json`，在 `models` 里分别查两个型号的 `cache`。整长分配的 `reference_full_allocation_gib` 应为 0.5625 和 0.375。假设局部层改用循环缓存，`hypothetical_rolling_gib` 分别为 0.2900390625 和 0.193359375。这些数字是容量计算，不是运行时峰值。

## 一个字节怎样装两个FP4值

4bit最多表示16个码。这里用8个绝对值，再用一位符号：

| 低3位编号 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 绝对值 | 0 | 0.5 | 1 | 1.5 | 2 | 3 | 4 | 6 |

编号的第4位为负号标记。比如二进制`0010`表示1，`1010`表示−1。4bit的半个字节叫**nibble**；两个nibble可以合成一个完整字节。

若打包字节为十六进制`0x21`，它的低4位为1，高4位为2，先解低位再解高位，就得到0.5、1。再乘共享尺度。尺度字节128对应指数$128-127=1$，实际尺度为$2^1=2$，最后得到1、2。

下面代码可单独运行：

```python
import math

magnitudes = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0]
packed = 0x21
scale_byte = 128
decoded = []
for code in [packed & 15, packed >> 4]:
    value = magnitudes[code & 7]
    if code & 8:
        value = -value
    decoded.append(math.ldexp(value, scale_byte - 127))
print(decoded)  # [1.0, 2.0]
```

`&15`取低4位，`>>4`把高4位移到低位。`ldexp(x,e)`计算$x\times2^e$。完整块有16个打包字节和1个尺度字节，还原32个值。

## 编码需要另外规定“选哪个尺度”

解码格式明确，不意味着训练时怎样选尺度、怎样处理舍入也已完整公开。为了能从输入一路算到输出，本实验给编码器一个自己的规则：

1. 一行每32个值一块，末块不足时补0。
2. 选择最小的可用$2^e$，使最大绝对值不超过$6\times2^e$。
3. 每个缩放后的数选最近的FP4值；等距时选绝对值较小的一边。
4. 全零块固定使用尺度1；编码的零统一用正零码。

有限值尺度指数限制在−127至127，尺度字节255不在本实验支持范围内。超大值、NaN和无穷会报错。非常接近0的数可能在最小尺度下量化成0。

**这是用公开存储格式写的教学编码器，尺度选择和等距规则是本实验约定**。它不声称复现Triton量化核的全部舍入策略，更不复现gpt-oss量化后训练。

例如某块最大值是0.8。$6\times2^{-3}=0.75$装不下，$6\times2^{-2}=1.5$装得下，所以选尺度0.25。这一块的非负可表示值为：

$$
\begin{gathered}
0,\ 0.125,\ 0.25,\ 0.375,\\
0.5,\ 0.75,\ 1,\ 1.5.
\end{gathered}
$$

原来的0.1变成0.125，0.3变成0.25，0.6变成0.5。量化后的值不必等于输入，误差就是我们下一步要量的东西。

## 一个大值会怎样影响同块的小值

实验构造32个值：0.1、0.2直到0.8，重复四遍。然后只把最后一个0.8改为24，其余31个值保持原样。

原块尺度是0.25。改后要容纳24，尺度变成4；最小的非零正值于是变成$0.5\times4=2$。前31个小值都比0与2的中点1小，因此按本规则全部量化为0，24则恰好表示。

比较误差时，专门只比较**两组相同的前31项**，避免把新增的大值也混进分母。均方误差MSE为：

$$
\mathrm{MSE}=\frac1{31}\sum_{i=1}^{31}(\hat x_i-x_i)^2.
$$

下列代码从项目根目录运行；只导入本实验自己的文件：

```python
from pathlib import Path
import math
import sys

sys.path.insert(0, str(Path("labs/26-gpt-oss").resolve()))
from gpt_oss_evidence import quantize_rows

original = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8] * 4
changed = original[:-1] + [24.0]
for data in [original, changed]:
    result = quantize_rows([data])
    restored = result["decoded"][0]
    mse = math.fsum((a-b)**2 for a, b in zip(original[:31], restored[:31])) / 31
    print(result["blocks"][0][0]["scale_byte"] - 127, round(mse, 9))
# -2 0.00266129
#  2 0.242580645
```

这是一个“共享尺度被大值影响”的具体例子，不是“大值一定有害”的定理。分块方式、数据分布、舍入、训练适配都可能改变结果。权重MSE也不等于语言模型准确率：同样大小的权重误差，经过不同网络可能产生不同影响。

## 补齐会改变每个逻辑值的平均成本

完整32项用17字节，平均4.25bit。但“两行，每行33个值”不是66项可以任意连续打包的数组。在这里，尺度分组沿每行的最后一维进行：

$$
\begin{aligned}
\text{每行块数}&=\left\lceil33/32\right\rceil=2,\\
\text{总块数}&=2\times2=4,\\
\text{有效载荷}&=4\times17=68\ \text{字节}.
\end{aligned}
$$

原始值66个，存储槽位128个，补62个。只按$66\times4.25/8$估算会漏掉补齐；先摊平再分成3块则改变了分组语义。

```python
rows, columns, block_size = 2, 33, 32
blocks_per_row = (columns + block_size - 1) // block_size
blocks = rows * blocks_per_row
print(blocks, blocks * 17, blocks * 32 - rows * columns)
# 4 68 62
```

68字节只表示打包值和尺度的二进制有效载荷。本实验为了可读，把它们写成JSON列表，文件实际会大很多，还包含shape、来源与误差。不要把JSON文件大小拿来验证68字节。

两款真实gpt-oss专家矩阵在相应分组轴上宽2880，能被32整除。大矩阵这里不需要行尾补齐；Lab26仍保留补齐公式，防止换成教学小矩阵后悄悄失算。

## sink：分母多一项，真实位置的权重和就变了

令真实位置分数为$z_i$，sink分数为$s$。稳定算法先取：

$$
m=\max(s,z_1,\ldots,z_n),
$$

再计算$e^{z_i-m}$和$e^{s-m}$。它们都不大于1，避免直接算$e^{1000}$溢出。分母包含两类项，最终输出只汇总真实V。

```python
import math

scores = [-1000.0, 1000.0]
values = [2.0, 4.0]
sink = 1000.0
offset = max(scores + [sink])
raw = [math.exp(x - offset) for x in scores]
raw_sink = math.exp(sink - offset)
denominator = math.fsum(raw) + raw_sink
weights = [x / denominator for x in raw]
output = math.fsum(w * v for w, v in zip(weights, values))
print(weights, raw_sink / denominator, output)
# [0.0, 0.5] 0.5 2.0
```

第一项指数在浮点中下溢为0，第二项与sink各占一半。因此真实位置的总权重只有0.5，输出为2。数学上第一项是极小正数，程序里的0来自有限精度；这里没有靠截断概率来掩盖溢出。

如果所有真实score和sink一起加同一个常数，结果不变；只改真实score却不改sink，相对关系就变了。检查脚本同时覆盖这两个情况。

## 最后核算模型参数和缓存

资源报告来自`model-facts.json`的明确条件。它包括输入/输出两张表、QKV和输出投影及bias、每头sink、norm、router以及全部专家。每个专家两张权重矩阵合计$3dI$，bias合计$2I+d$；输入输出两表各$Vd$。

独立参数总数与先前按官方模型对象shape核查的结果一致：120b为116,829,156,672，20b为20,914,757,184。active采用论文口径，输入Embedding不算、输出头算，只缩小专家路径；不拿active替代常驻内存。

原始K/V缓存的每个“层×位置”需要：

$$
2\times B\times n_{\mathrm{KV}}\times d_{\mathrm{head}}
\times\text{每元素字节数}.
$$

这里的2表示K与V，$B$是序列数。两款模型的KV头为8、头宽64。下面单独计算120b在容量131072、$B=1$、BF16条件下的两种分配：

```python
layers, tokens, window = 36, 131072, 128
batch, kv_heads, head_width, element_bytes = 1, 8, 64, 2
per_layer_position = 2 * batch * kv_heads * head_width * element_bytes
full = layers * tokens * per_layer_position
rolling = (18 * tokens + 18 * min(tokens, window)) * per_layer_position
print(full / 2**30, rolling / 2**30)
# 9.0 4.50439453125
```

第一项对应本篇锁定Triton参考代码为所有层分配完整context的做法。第二项是假设局部层真的只保留最近128位置的理论账，**不是本实验测到了另一个部署程序**。若容量小于128，两种账应当相等；检查脚本也验证了这一边界。

这些数都不包含激活、工作区、通信和框架额外空间。实验只算整数，不申请几GiB内存；低资源电脑可以跑相同代码，无需换缩小版模型。

## 八条回答没变，为什么得分变了？ {#score-audit}

先打开 `labs/26-gpt-oss/extracted-examples.json`，只看每条的 `text` 和 `target`。R 题正确答案是 12，S 题是 5。先猜下面三种写法会得几分，再去对照 `extracted` 和 `parsed`。

| 题 | 回答片段 | 抽到的文字 | 转成整数后 |
|---|---|---|---|
| R | `\boxed{1,012}` | `012` | 12，判对 |
| R | 我先试了 12，最后没有解出。 | `12` | 12，判对 |
| S | `\boxed{5.0}` | `5.0` | 转换失败，判错 |

第一行的逗号前面还有一个 1，抽取函数只保留逗号之后的部分。第二行没有宣布答案，却被最后出现的数字救了场。第三行即使数值相等也过不了格式转换。试着运行下面这条命令。

```text
python -B -X utf8 labs/26-gpt-oss/review_scoring.py
```

文件中的抽取文字来自[指定版本的函数](../papers/gpt-oss#score-path)对本书原创回答的运行。读者脚本直接读取这些文字，重做整数转换和比对。它还试了一条更严格的课堂规则，要求整条回答只有一个 `\boxed{整数}`，只接受非负的十进制数字。前一种规则得 4/8，后一种得 1/8。前者可能把碰巧出现的数字判对，后者会拒绝带推导或更正的回答。哪一种适合你的应用，取决于是否允许解释、怎样标明最终答案。

再看 `second_trace`。两题各试四次，每题恰好成功一次。按作答次数平均是 2/8，每题只要成功过一次便算通过就是 2/2。最后的 `unequal_attempts` 又换了条件，第一题只答一次且答对，第二题三次都错。按作答平均是 1/4，先按题平均再等权合并是 1/2。这些是构造记录，用来检验评分流程，不能当成实际模型的能力分数。

## 看不懂输出或结果不一致时

- 原数组不能出现NaN、无穷、布尔值或长短不一的行；这些都会被明确拒绝。
- `encode_block`要求恰好32项；任意宽度矩阵应调用`quantize_rows`，由它逐行补齐。
- 修改了输入、编码规则或配置后，MSE和摘要都可能改变。对照报告里的程序/事实文件SHA，不要只比最后一个小数。
- 输出目录已存在时请换新名字；拒绝覆盖是为了保留旧结果。
- 若把17字节与JSON文件大小相比，先分清二进制有效载荷与可读报告。
- 18组检查通过表示这些数学和边界案例符合实验约定，不表示真实gpt-oss量化、生成或GPU部署已复现。

## 练习

### 1. 解码字节0xBA，尺度字节128

<details>
<summary>展开解答</summary>

低位A对应−1，高位B对应−1.5，尺度为$2^{128-127}=2$，所以解码顺序为−2、−3。若把高低位顺序交换，数值集合没变但位置错了，矩阵计算会改变。

</details>

### 2. 一块最大绝对值12，应选什么尺度

按本实验避免超出最大码6的规则回答。

<details>
<summary>展开解答</summary>

尺度1只能表示到6，尺度2能表示到12，因此取$2^1$，尺度字节128。这个答案依赖本实验的尺度选择规则；它不证明上游训练量化器也一定采用完全相同的优化目标。

</details>

### 3. 两行各33项为什么不是51字节

<details>
<summary>展开解答</summary>

51字节是把66项摊平后分成3个块的结果。本实验沿每行分组，每行2块，总4块68字节。两种分组共享尺度的范围不同，不能为了省一个块当成无损的存储重排。

</details>

### 4. 为什么比较误差时只取前31项

<details>
<summary>展开解答</summary>

最后一项从0.8变成24，两个数组的目标已不同。前31项输入完全相同，比较它们的误差能更直接展示“同块大值改变尺度后，未改动小值受到什么影响”。完整32项的MSE也保存在报告中，但回答的是另一种整体误差问题。

</details>

### 5. score全加100，sink保持不动，输出一定不变吗

<details>
<summary>展开解答</summary>

不一定。真实分数与sink的差变了，真实位置获得的总概率质量会改变。只有把参与同一分母的所有logit——包括sink——一起平移，softmax比例才保持不变。

</details>

### 6. 120b单序列的9 GiB缓存改为两条序列

精度和容量不变，会变成多少？是否因此要复制两套全部模型权重？

<details>
<summary>展开解答</summary>

按完整context分配的原始KV为18 GiB，因为B翻倍。若由同一模型实例批处理，两条序列可以共享权重，不必只因B=2就复制全部权重。若应用另开独立模型进程，分配方式又不同，需要重新核算。

</details>
