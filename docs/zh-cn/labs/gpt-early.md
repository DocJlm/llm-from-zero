---
id: lab-gpt-early
title: 早期 GPT 实验：参数、任务损失与提示预算
description: 不加载大模型，在CPU上复算历史参数与6NT预算、手动更新候选分类头、比较评分规则，并检查真实GPT-2分词和缓存边界。
kind: lab
part: 模型证据与CPU实验
order: 111
hardware: CPU
code: labs/29-gpt-early/early_gpt.py
prerequisites:
  - id: model-gpt-early
    title: GPT前三代的任务接口
    link: /zh-cn/models/gpt-early
  - id: course-python-text-files-json
    title: 读取和保存JSON
    link: /zh-cn/course/02-computer-python/text-files-and-json
related:
  - paper-gpt-2018
  - paper-gpt-2
  - paper-gpt-3
sources:
  - title: GPT2018固定形状及微调实现
    url: https://github.com/openai/finetune-transformer-lm/tree/a69b5c43b0452462890bca8ff92fb75dee9290cf
    version: a69b5c43b0452462890bca8ff92fb75dee9290cf
  - title: GPT-2固定模型与分词实现
    url: https://github.com/openai/gpt-2/tree/9b63575ef42771a015060c964af2c3da4cf7c8ab
    version: 9b63575ef42771a015060c964af2c3da4cf7c8ab
  - title: GPT-3原报告
    url: https://arxiv.org/abs/2005.14165v4
    version: v4，表2.1–2.2、附录B/D与任务评分协议
---

# 早期 GPT 实验：参数、任务损失与提示预算

你已经看到三种“让模型做题”的方式。本实验先解决几件能亲手核算的事：模型名字里的M/B来自哪些参数；两条候选怎样通过分类头得到概率；多放几个示例要占多少位置；生成时只算一个新token，注意力到底还能看见谁。

这里没有GPT权重，也不调用API。**分词结果是真实运行固定GPT-2分词器得到的；两维隐藏向量和候选概率则是人工构造。**程序会在报告中分别标明。算对它们，不等于已经复现原模型的任务成绩。

## 准备和运行

代码位于仓库`labs/29-gpt-early/`。默认实验只用Python标准库，正式记录使用Python3.12.10；无需安装TensorFlow、PyTorch或下载权重。

在仓库根目录运行：

```bash
python -X utf8 labs/29-gpt-early/check_examples.py
python -X utf8 labs/29-gpt-early/early_gpt.py
```

第二条命令打印JSON，不写文件。如果希望保留自己的结果，指定一个从未存在的目录：

```bash
python -X utf8 labs/29-gpt-early/early_gpt.py --output-dir runs/gpt-early-first
```

目录已存在就会报错，防止新实验覆盖旧记录。仓库已有的正式结果在`labs/29-gpt-early/outputs/formal-20260920/report.json`；检查保存结果可运行：

```bash
python -X utf8 labs/29-gpt-early/verify_results.py
```

默认实验读取已保存的原创提示分词测量，不会偷偷联网取分词器。若想重新编码，后面给出独立的可选步骤。

## 第一个结果：逐矩阵数参数

先看GPT-2的一层。记隐藏宽度为$d$，前馈中间宽度$4d$：

| 部分 | 权重元素数 | 偏置/缩放元素数 |
|---|---:|---:|
| Q、K、V三份投影 | $3d^2$ | $3d$ |
| 注意力输出投影 | $d^2$ | $d$ |
| 前馈的扩展与缩回 | $8d^2$ | $5d$ |
| 两个LayerNorm | 0 | $4d$ |

相加得到每层$12d^2+13d$。词表与学习位置表有$(V+T)d$个参数，末LayerNorm再加$2d$。输入表和输出头绑权，所以不要重复计一个$Vd$。

下面是完整可独立执行的小核算：

```python
vocab, context, width, layers = 50257, 1024, 768, 12
tables = (vocab + context) * width
blocks = layers * (12 * width**2 + 13 * width)
total = tables + blocks + 2 * width
print(total)
print(round(total * 2 / 2**30, 6))
```

输出为`124439808`和`0.231787`。后一数是每参数假定2字节时的**仅权重GiB**，没有激活、缓存或训练状态。完整程序另外逐项列出矩阵，与紧凑公式相互核验。

GPT2018使用固定词表40478、位置512、同样宽768/层12，但没有GPT-2末归一化，预训练参数为116,534,784。任务新符号、分类头不在该数内。GPT-3公开表的信息不足以同样严格重建所有投影，本实验只使用附录D的舍入参数量估算6NT，不把它伪装成精确逐矩阵计数。

## 第二个结果：候选分类头真的更新了一步

构造两个候选的隐藏向量$h_A=(2,0)$、$h_B=(1,1)$，共享头$w=(1,0)$。输入shape为`[2个候选, 2个特征]`；这里没有batch维，也没有实际Transformer前向。

初始候选分数为2、1，A正确时交叉熵约0.313262。程序解析计算梯度$(-0.268941,0.268941)$，以学习率0.1仅更新这个头，得到：

```text
新头权重：[1.0268941421, -0.0268941421]
新分类损失：0.2990778383
```

这是一次真实的两维数值更新，不是语言能力训练。验证程序用中心差分独立核对梯度。

报告还构造了两个语言模型位置，正确token概率0.5、0.25，平均NLL为1.039721。按$\lambda=0.5$加到**初始**分类损失，总目标为0.833122。注意分类头更新的展示只使用任务项：我们没有为人工指定的语言模型概率构建一个主干，更没有伪称跑了全模型联合微调。

## 第三个结果：同一候选为什么能选出两个胜者

报告的`candidate_scoring`使用构造log概率：

| 候选 | 条件log概率逐token | 背景log概率逐token |
|---|---|---|
| A | −0.4，−0.4 | −0.5，−0.5 |
| B | −0.6，−0.6，−0.6 | −1.2，−1.2，−1.2 |

平均条件log概率选A；把整段条件log概率减去整段背景log概率，则A得0.2、B得1.8，选B。前者按长度平均，后者相当于比较条件概率与背景概率之比，两种方法在纠正不同的偏好。

若你实现论文任务时只写“挑概率最大的答案”，这里就会留下歧义：比较的是整段概率、每token均值，还是概率比？实验必须把评分方式写进配置。

## 第四个结果：K不是token数

`data/prompt-fixture.json`保存了完整原创提示、实际token ID、码点数、字节数和解码还原结果。四组提示固定说明和待答题，只改变演示数量：

```text
请给中文学习助手的练习题一个简短答案。

问：2+1等于几？
答：3

问：5+2等于几？
答：
```

这份是K=1。该组实验没有生成末尾答案。

| K | 实测GPT-2 token数 | 窗口1024、留128个生成位置后的剩余量 |
|---:|---:|---:|
| 0 | 66 | 830 |
| 1 | 93 | 803 |
| 2 | 135 | 761 |
| 4 | 218 | 678 |

将完整提示的token数记为$P$，预留生成数记为$G$，上下文窗口记为$T$。检查条件为：

$$
P+G\le T.
$$

示例长短不一，所以K每增加1，token数不必增加同样多。还要编码**完整拼好的提示**，不能假定分开编码各片段再相加一定等于一次整体编码；边界空格和合并可能产生差异。

同一汉字可能分成多个token，英文单词也可能分开，不能用字符数替代token预算。本实验的K=0提示33个Unicode码点却是66个token；这个数只属于固定GPT-2词表和原样文本。

若已有固定官方GPT-2小分词文件，可在单独环境安装`requirements-tokenizer.txt`，然后执行：

```bash
python -X utf8 labs/29-gpt-early/tokenizer_probe.py --encoder-root /path/to/gpt-2-cache --output new-tokenizer-measurement.json
```

将路径换成包含`src/encoder.py`和`models/124M/encoder.json`、`vocab.bpe`的本地目录；Windows可用带引号的本地路径。程序先核三份文件的SHA，版本不符会停止，不下载文件。具体官方来源和摘要见Lab的`SOURCES.md`。这一步仍然只分词，不加载权重。

## 第五个结果：新查询与文档边界

过去有3个token，现在生成第4个。新查询只有一行，合并键有4行，正确mask为：

```text
[1, 1, 1, 1]
```

若一次处理最后两个查询，分别位于绝对位置2、3，则是：

```text
[1, 1, 1, 0]
[1, 1, 1, 1]
```

这是GPT-2缓存场景的右下角对齐规则，不是对每个新块重新从全文位置0计数。

另一组构造序列为`甲 乙 eot 丙 丁 eot`。普通因果mask让“丙”看见前4个位置；若额外按文档隔离，则只能看自己。GPT-3附录B描述短文拼接加eot，没有额外文档隔离。本实验用稠密因果层展示这一区别，不实现GPT-3的完整交替稀疏注意力拓扑。

## 最后一张账：6NT不等于租卡报价

报告列出8档GPT-3的$6ND$，D固定300B token。最大档用附录174.6B参数算得$3.1428\times10^{23}$ FLOPs，约3637.5 PF-days。参数表、计算估计和实际设备日志是不同证据。

小数据的算术实验适合CPU。如果进一步训练小Transformer，增加GPU主要为矩阵计算吞吐和训练内存；若要重现原规模，还缺数据流、并行方案和大量算力。不能由“只是跑通一个小模型”推出已复现GPT-3训练。

可以设计一个较小的上下文学习对照：任务为$y=(ax+b)\bmod7$，a从1…6、b从0…6，拆分任务而非只随机拆同一任务的样本。用2层、宽64、4头的小decoder，在相同query上比较K=0/1/2/4，推理时校验参数不变；两条不同x的正确演示可由明确的模算术基线解出a/b。

该训练扩展**尚未执行**，不在本实验报告中产生曲线或准确率。完整的数据/训练/对照设计在Lab的`README.md`；它是验证合成任务上下文利用的设计，并非缩小后仍保证出现GPT-3能力。

## 出错时先检查什么

- 找不到`data/prompt-fixture.json`：确认下载了整个Lab目录，不是只拷走主程序。默认实验必须能追溯提示输入。
- 输出目录已存在：换新名字；不要为运行命令而删除之前的记录。
- 分词源SHA不匹配：你拿到的文件版本不同，不能继续沿用表内token数。
- 参数比预期多一整个$Vd$：检查是否把共享输出头重复计数。
- 缓存后续写只看到第一个历史token：检查mask是否按合并序列的绝对位置对齐。
- 交叉熵遇大分数溢出：先减最大分数再求指数；不要通过随意截断概率改变目标和梯度。

## 练习

### 1. GPT-2宽768的末LayerNorm增加多少参数？
<details><summary>展开解答</summary>

每个特征有一个gain和一个bias，共$2\times768=1536$。这不是再加一个$768\times768$矩阵。
</details>

### 2. 本例头更新后损失下降，能否说预训练有效？
<details><summary>展开解答</summary>

不能。隐藏向量是手工指定，实验只验证分类头梯度方向和一步更新。要检验预训练，需要比较随机初始化与实际预训练表示，并固定下游数据、预算和评测条件。
</details>

### 3. 提示950token，窗口1024，预留100token，是否能直接运行？
<details><summary>展开解答</summary>

不能满足本实验预算条件，因为950+100=1050，超出26。应减少输入或预留长度，或选择支持更长上下文的模型；不能只检查100≤1024。
</details>

### 4. 加入第四个示例后是否一定提升准确率？
<details><summary>展开解答</summary>

本实验只测token数，没有模型预测，不能回答是否提升。即使有预测，示例内容、顺序、相关性和剩余窗口也会影响效果；应固定query并做多次受控评测。
</details>

### 5. 两个新查询、五个总键时，第一行能看哪些位置？
<details><summary>展开解答</summary>

当前两查询在绝对位置3、4，第一行可看0…3，因此`[1,1,1,1,0]`，第二行全1。实现公式为$j\le S-Q+i$。
</details>

### 6. 一个训练计划参数100万、训练token100万，6ND是多少？
<details><summary>展开解答</summary>

$6\times10^6\times10^6=6\times10^{12}$ FLOPs。它是特定近似下工作量；没有实际吞吐和额外开销，不能直接报告完成秒数或费用。
</details>
