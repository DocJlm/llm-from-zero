---
id: course-autoregressive-sampling
title: 从 logits 到一句话：每一步怎样选下一个 token
description: 用可手算的概率和实际随机轨迹理解贪心、温度、top-k、top-p的顺序，区分解码策略、模型分布与停止条件。
kind: course
part: 第五编 · 文字与语言建模
order: 505
prerequisites:
  - id: course-next-token-objective
    title: 下一个token的输入、标签与损失掩码
    link: ./next-token-objective
  - id: course-multiclass-softmax-cross-entropy
    title: 多分类与稳定softmax
    link: /zh-cn/course/03-math-ml/multiclass-softmax-cross-entropy
related:
  - course-language-model-evaluation
  - course-tokenizers-bpe
goals:
  - 根据一行logits构造概率并完成一次可复算的抽样
  - 解释逐步接回token与教师强制之间的区别
  - 算清温度、top-k、top-p的处理顺序和重新归一化
  - 区分随机种子、理论分布、EOS和新增长度上限
code: labs/23-language-generation/language_generation.py
sources:
  - title: Transformers的采样处理器与生成循环
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py
    version: v4.57.6，采样warper顺序与_sample方法
  - title: Temperature、TopK与TopP源码
    url: https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/logits_process.py
    version: v4.57.6，三类的定义、参数边界和过滤实现
  - title: A Diversity-Promoting Objective Function for Neural Conversation Models
    url: https://aclanthology.org/N16-1014/
    version: NAACL 2016，第 115 页表 2 与第 5.2 节的 distinct-1、distinct-2 计数定义
  - title: Rethinking and Refining the Distinct Metric
    url: https://aclanthology.org/2022.acl-short.86/
    version: ACL 2022，图 1、第 2 节与第 3.1 节的长度影响及分母讨论
  - title: Python随机数与可复现性
    url: https://docs.python.org/3.12/library/random.html
    version: Python3.12文档，seed、random及Notes on Reproducibility；2026-09-19核查
---

<script setup>
import GreedyRounding from '../../../.vitepress/theme/components/GreedyRounding.vue'
</script>

# 从 logits 到一句话：每一步怎样选下一个 token

上一章训练模型为每个位置预测下一个 token。现在先假设模型已经给出了分数：下一步有四个候选，它们的概率分别是 0.5、0.25、0.15、0.1。

概率最高的是第一个。可是“最高概率”和“每次必选”是两件事。我们可以总选它，也可以按这四个概率抽签，还可以先缩小候选范围再抽签。选择方式会影响生成文本，即使模型权重完全没变。

先把一次抽签算清楚，再接成逐步生成的循环。

## 把一行分数变成一次选择

模型输出的是 logits，也就是词表中每个候选的原始分数。设四个分数为：

$$
z=[\log0.5,\log0.25,\log0.15,\log0.1].
$$

这是为了手算而指定的一行分数，不是某个已训练模型的输出。softmax 给出：

$$
p_i=\frac{e^{z_i}}{\sum_j e^{z_j}}.
$$

$i$ 是候选编号，$j$ 遍历所有候选。由于这四个数的指数恰好相加为1，得到的概率就是前面的四个小数。

抽样可以想成把 $[0,1)$ 分成四段：

| 候选 | 概率 | 随机数落在哪一段就选它 |
|---|---:|---|
| A | 0.50 | $[0,0.50)$ |
| B | 0.25 | $[0.50,0.75)$ |
| C | 0.15 | $[0.75,0.90)$ |
| D | 0.10 | $[0.90,1)$ |

若均匀随机数 $u=0.62$，它落在 B 的区间，因此选 B。$u=0.50$ 也选 B，因为第一个区间不包含右端点。区间长度正好等于各候选的概率。

这个方法叫按**累积概率**抽样。独立抽很多次，各区间被命中的比例会接近对应概率；抽一次时，却没有“应该按比例出现”的要求。概率为 0.1 的候选完全可能被第一次就抽到。

Lab23 的 `choose` 会保留实际随机数。读者可以据区间独立复算，而不必只相信屏幕最后打印的文字。

<details class="check-question"><summary>只看到两列，能查出概率表有错吗？</summary>

某张表有 7 列，编号从 0 开始。它把最后一列标成 7，又说同一行里，第一列分数是 0，最后一列分数是 $\log 2$，对应概率分别为 0.1 和 0.3。先假设这些数都精确，直接做 softmax，没有其他处理。这里有两处要改。

第一，最后一列的编号是 6。第二，取同一行两个概率的比，公共分母会消掉，应该得到

$$
\frac{p_6}{p_0}=\frac{e^{\log 2}}{e^0}=2.
$$

如果第一列是 0.1，最后一列只能是 0.2。其他五列的分数会影响公共分母，不能把这两项的比从 2 改成 3。

</details>

## 选完以后，要把结果接回前缀

假设提示是“我”，模型选出了“学”。下一步预测要基于“我学”，而不是再次只基于“我”。若之后选到“AI”，前缀变成“我学AI”。

循环可以写成：

```text
读取当前前缀 → 计算最后位置的logits
处理概率并选择一个token → 把这个token接回前缀
检查是否结束 → 尚未结束则继续
```

一般自回归模型给出的序列概率可以逐步分解：

$$
P(x_1,\ldots,x_n\mid c)
=\prod_{t=1}^{n}P(x_t\mid c,x_{<t}).
$$

$c$ 是原提示，$x_{<t}$ 表示此前已生成的 token。这里并没有假设每步彼此独立；恰恰相反，前面的选择会改变后面的条件。

训练时的教师强制使用真实文本的前缀。生成时没有真实未来答案，要接回自己刚选的 token。一次错误、重复或意外转向，会进入后续上下文。[Transformers v4.57.6 的生成循环](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L2688)也按这条逻辑取最后位置分数、选择、追加并检查停止。

## 总选第一名，是一种确定的解码策略

每次选择最大 logit，叫**贪心解码，greedy decoding**。在精确计算下，指数函数保持大小顺序，各项又除以同一个正数。因此，只要并列时的选择规则相同，直接找最高分就能选出概率最大的那一项。

它容易复核，但只做局部选择，不保证整条回答概率最高。看一个两步例子：第一步 A 概率 0.6，B 概率 0.4；A 后最好的下一步概率为 0.5，B 后某个下一步概率为 0.9。贪心先选 A，得到路径概率 0.3；B 的那条路径却有 $0.4\times0.9=0.36$。

这也不表示最高整段概率一定最有用，只说明贪心的目标是每一步取当前第一名。若最高分并列，需要明确打破平局的规则。Lab23 按词表中较小的编号选择，便于复算。

## 温度调整整行概率的集中程度

采样前，可以把 logits 除以正数温度 $\tau$：

$$
q_i(\tau)=\frac{e^{z_i/\tau}}
{\sum_j e^{z_j/\tau}}.
$$

当 $\tau=1$，分布不变；温度低于1，较高分相对更占优势；温度高于1，概率通常更平坦。对原概率 $p_i$，也可以写成：

$$
q_i(\tau)=\frac{p_i^{1/\tau}}
{\sum_j p_j^{1/\tau}}.
$$

四项例子取 $\tau=0.5$，先平方，再除以平方和：

$$
\begin{aligned}
\sum_j p_j^2
&=0.25+0.0625\\
&\quad+0.0225+0.01\\
&=0.345.
\end{aligned}
$$

A、B、C、D 的新概率依次约为 0.724638、0.181159、0.065217 和 0.028986。A 从 0.5 升到约 0.725，但仍可能抽到其他候选。温度改变的是采样用的分布，没有在这一步更新模型权重。

程序要求 $\tau>0$。直接除以0没有定义；要贪心就使用明确的 greedy 分支。温度趋近0且最大分唯一时，分布才趋向那一个候选；若最大分并列，还需要处理平局。[固定版本 TemperatureLogitsWarper](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/logits_process.py#L231)

实现时先减最大分再求指数，继续沿用前面学过的稳定 softmax。低温会放大分数差，更需要避免直接计算巨大指数。

### 本来该停，为什么又写了一个“学”？ {#greedy-rounding}

假设前缀是“我”，现在只允许两个候选。借用本章实验 Lab23 的编号，1 是“学”，6 是结束标记 EOS。选 1 就得到“我学”，还要继续预测。选 6 就停下，读者看到的还是“我”。

这一次给“学”打 0 分，给 EOS 打 $1/1024$ 分。两项都除以 4，EOS 仍以 $1/4096$ 领先。直接比较这两个分数会停。再试一条路，先算出概率，将它们各自存成 16 位浮点数，最后比较存下来的数。

<GreedyRounding />

先保持 EOS 领先，把 FP16 换成 FP32。两条路选中的编号有什么变化？再换回 FP16，把高分给“学”。这一次只看最终选中的字，能发现并列吗？

这里的 16 位和 32 位指保存一个数所用的位数。可保存的数之间有间隔。前面两项概率约为 0.499939 和 0.500061。用 FP16 保存时，离两者最近的可表示值恰好都是 0.5。按[第一个最大项优先的规则](https://docs.pytorch.org/docs/2.9/generated/torch.argmax.html)，编号 1 排在编号 6 前面，结果就变成了“学”。换成 FP32，这一对概率能分开。

<details class="check-question"><summary>如果两行都印成 0.50，就一定发生了并列吗？</summary>

先查程序拿什么做比较。显示时只写两位小数，内存里仍可能是两个不同的数。这个练习的“舍入前”一行只展示近似值，“保存后”一行才用于第二次选择。

还可以把温度改成 1。此时 FP16 存下来的两项是 0.499755859375 和 0.5。它们可以分出高低，加起来却略小于 1。分别舍入后，每项都取最近的可表示值，未必恰好凑成 1。

</details>

这个练习只改第一步的分数，不用随机数。正式的 Lab23 贪心分支直接比较分数。读[生成循环的两处分支](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L2802-L2844)时也留意，程序先处理最后一个位置的分数。抽样分支需要概率，贪心分支直接对处理过的分数取最大项。若之前禁选了某个词元，就要先应用这个限制，不能跳回未经处理的原分数。

以后读到[分类器的温度校准](/zh-cn/course/14-evaluation-reliability/calibrating-confidence#calibration-rounding)时，可以带着这个例子去检查实现。

## 限制候选时，保留概率也要重新计算

**Top-k** 先保留最高的若干候选。四项分布取 $k=2$，留下 A 与 B，总概率只有0.75。要在这两个候选中继续抽样，需要重新归一化：

$$
\begin{aligned}
q&=[0.5/0.75,\ 0.25/0.75,\ 0,\ 0]\\
 &=[2/3,1/3,0,0].
\end{aligned}
$$

被排除的候选概率为0；保留者的相对比值仍为2:1。若把原来的0.5和0.25直接当作总和为1的分布去抽，剩下的0.25区间就没有正确含义。

要看清阈值用在哪一列。Lab23 在概率中找第 $k$ 大的值，[这里的 Transformers 实现](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/logits_process.py#L577-L581)在处理到这一步的分数中找。两者都保留等于阈值的候选。若概率为 $[0.4,0.3,0.3]$、$k=2$，三项都会保留，因为后两项并列。若某实现要求严格留下两项，还必须另定并列取舍规则。

**Top-p，也叫 nucleus sampling**，按概率从大到小累加，保留累计质量达到阈值 $p_{\mathrm{cut}}$ 的最小前缀。它限制的是质量，不是固定项数。

四项分布取 $p_{\mathrm{cut}}=0.6$：只留 A 有0.5，还不够；再加 B 达到0.75，便停在这里。越过阈值的 B 要保留，随后重归一化为 $[2/3,1/3,0,0]$。阈值不是“每项概率至少0.6”，也不是“保留60%的词表”。

Top-p 至少留一个候选。本实验取 $0<p_{\mathrm{cut}}\le1$；1表示不做这项过滤。概率并列时按编号排序，精确边界还会受浮点舍入影响，因此复现时要保存实现版本和规则。[TopP 与 TopK 的固定源码](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/logits_process.py#L464)

## 为什么处理顺序会改变答案

Lab23 采用以下顺序：

```text
logits → 除以温度 → softmax
       → top-k并重新归一化
       → top-p并重新归一化 → 抽样
```

固定版本 Transformers 在采样分支依次加入 temperature、top-k、top-p，最后抽样前再 softmax。它通过把排除项设成负无穷来保留分数，Lab23 为了展示中间结果，显式保存各阶段的归一化概率。对于下面这组没有边界并列的数字，两种写法保留的编号一致。换成刚才的半精度例子，若两项保存值都是 0.5，按这两个数做阈值式 top-k，哪怕 $k=1$ 也会留下两项。若在仍能分出高低的分数上做，就只留一项。

仍用 $[0.5,0.25,0.15,0.1]$，设 $k=2$、$p_{\mathrm{cut}}=0.6$：

| 顺序 | 第一轮后 | 最后保留 |
|---|---|---|
| 先top-k，再top-p | A/B变成 $2/3,1/3$ | A一个就超过0.6，只留A |
| 先top-p，再top-k | A/B变成 $2/3,1/3$ | top-k允许两项，仍留A/B |

相同的两个参数，顺序一换，候选集合就不同。温度也会影响 top-p 累计多少项才够。实际应用中若还有重复惩罚、词表约束或强制 token，需要继续查它们的位置，而不是仅保存两个小数参数。

<SamplingLab />

## 运行一个真正抽样的小循环

解压[第五编实验包](/labs/text-language/text-language.zip)，在能看到 `labs` 的目录运行：

```text
python -X utf8 labs/23-language-generation/language_generation.py --out labs/runs/generation-first
python -X utf8 labs/23-language-generation/check_examples.py
```

只需要 Python 3.12 标准库。`report.json` 包含采样轨迹，以及下一章的 NLL/PPL 计算。若已照 `START.txt` 跑过第一条命令，可沿用那份报告。重新生成时请改用新目录，避免覆盖已有结果。

Lab23 使用七个完整词符：“我、学、用、AI、。、你、EOS”。这些编号仅在本实验中有效，与 Lab21 的字节编号不同。每个可见词符都是完整 Unicode 字符串，因此直接拼接不会切断 UTF-8 字节。若接入字节级分词器，就需要增量解码与结束时的完整性检查，不能把这里的拼接原样照搬。

条件概率表写在 `model_logits` 中。例如前一个词符是“我”时，“学”的概率为 0.6；前一个是“学”时，“AI”的概率为 0.75。当前缀以“AI”结尾，就从这个“AI”起向前数，最多看三个词符。前缀“我、用、AI”的三个位置里有“我”，下一步句号的概率是 0.9。把前缀换成“我、用、用、AI”，窗口里只剩“用、用、AI”，句号概率降到 0.4。这两个数来自实验里的手写规则。

默认 seed 为7，纯采样的前三个随机数约为0.323833、0.150849、0.650934，依次选出“学、AI、。”。接下来句号后的 EOS 概率虽为0.9，第四个随机数约为 0.072436，却选到“你”。这次最终因达到新增长度上限才停下。

贪心路径则是“学→AI→。→EOS”，显示为“我学AI。”。这些输出是代码真实执行的结果，只验证给定条件表和采样过程，不代表任何模型的语言能力。

### 句号后真的抽到了“你”吗？ {#after-period}

现在只读刚才生成的报告，不再抽一次。把下面的程序放在与 `labs` 同级的位置，核对纯采样的第 4 步。若你换过输出目录，先改第一行路径。

```python
import json
from pathlib import Path
from math import fsum

path = Path("labs/runs/generation-first/report.json")
report = json.loads(path.read_bytes())
row = report["sampling"]["base"]["trace"][3]
probs = row["probabilities"]["final"]
i = row["selected_id"]
u = row["uniform_draw"]
left, right = fsum(probs[:i]), fsum(probs[:i + 1])
print(row["prefix"], row["selected_token"])
print(round(left, 6), round(u, 6), round(right, 6), left <= u < right)
```

<details><summary>EOS 有九成概率，为什么这次没有停？</summary>

此时已经有了「我学AI。」。按编号排列，前五项概率加起来是 0.07，编号 5 的「你」占 0.03，所以它分到区间 $[0.07,0.10)$。默认种子下，这次随机数约为 0.072436，正好落在里面。编号 6 的 EOS 对应区间从 0.10 才开始。

区间按编号排。前面用 top-p 按概率排序，是为了决定留下谁。留下哪些候选和用什么顺序分配抽签区间要分开看。

</details>

如果此时要给参考答案中的「你」计分，该看报告里的 `raw` 还是 `final`？下一课用[同一位置的两种概率](./perplexity#before-filter)检查。

## 随机种子与停止条件要分别记录

`random.Random(seed)` 创建局部伪随机流。在相同实现、调用顺序和输入条件下，重用 seed 可以复算轨迹；它没有把概率分布改成一个确定候选。换 seed 后也不保证文字一定变化，因为不同随机数可能落在同一概率区间。

不要在每一步重新创建同一个 seed 的随机流，那会反复拿到开头的随机数。程序应创建一次，再逐步取下一个数。不同后端、浮点实现、并发执行或随机 API 可能产生差异；Python 文档也明确指出，同 seed 的 `choice` 与 `choices` 不保证相同序列。[再现性说明](https://docs.python.org/3.12/library/random.html#notes-on-reproducibility)

本实验另记录两个停止原因：

- `eos`：模型确实选出了结束编号；轨迹保留这个 token，显示文字时隐藏它。
- `max_new_tokens`：新增 token 数达到预算；程序停止，但没有声称模型认为句子结束。

新增上限为2时，贪心只生成“学AI”，不会偷偷补上句号或 EOS。新增数不包含原提示，包含实际生成的 EOS。某些框架的 `max_length` 却包含提示长度；看接口时要核对计数对象。

最后保留两个分布：模型原始概率 $p$ 与解码后的概率 $q$。训练和下一章常规似然评测关注原始 $p$；top-k、top-p 或温度改造后的 $q$ 决定如何生成。被 top-k 删掉的词，其原模型概率并没有因此变成0。

## 同样三条回答，用词有多少变化？ {#count-distinct-words}

想看改变温度后回答的措辞有没有变化，可以先拿三条写好的回答试试计数方法。假设问题是“在展馆里怎样找到出口？”，三条回答依次是“看地图”“看地图找出口”“找出口”。我们约定只数回答正文，按表里的空格切词，每条回答单独结束。

| 回答 | 按约定切出的词 | 这条回答内的相邻词对 |
| --- | --- | --- |
| 第一条 | 看 地图 | 看→地图 |
| 第二条 | 看 地图 找 出口 | 看→地图、地图→找、找→出口 |
| 第三条 | 找 出口 | 找→出口 |

总共读到 8 个词，见过的词只有“看、地图、找、出口”4 种。把三条回答汇在一起，**distinct-1** 是 4/8。要是先在每条内去重再各自打分，三条都会得 1，因为每条内部都没有重复。前一种算法能看见不同回答之间反复用到的词。

相邻两个词组成一个**二元组**。表中一共有 5 个词对位置，其中出现过 3 种词对。Li 等人在 2016 年论文的表 2 里把不同二元组数除以生成的**总词数**，按这个定义，**distinct-2** 是 3/8。如果问题换成“所有词对位置中有多大比例贡献了不同词对”，相应比值是 3/5。写报告时标出分母，才能复算。第一条末尾的“地图”和第二条开头的“看”属于两次独立回答，不能拼成一个词对。[Li 等，表 2 和第 5.2 节](https://aclanthology.org/N16-1014.pdf#page=6)

用下面几行 Python 可以核对表里的四个计数。这里用空格直接给出分词结果；换用模型自己的分词器时，同一个汉语词可能被拆成多个 token，需要同时记录分词规则。

```python
answers = ["看 地图", "看 地图 找 出口", "找 出口"]
rows = [answer.split() for answer in answers]
words = [word for row in rows for word in row]
pairs = [pair for row in rows for pair in zip(row, row[1:])]
print(len(words), len(set(words)), len(pairs), len(set(pairs)))
```

<details>
<summary>把第三条再收录一次，哪两个分数会变？</summary>

多出来的一条“找 出口”带来两个词和一个相邻位置，没有带来新词或新词对。总词数变成 10，词对位置变成 6。按论文表 2 的口径，distinct-1 从 4/8 降到 4/10，distinct-2 从 3/8 降到 3/10。按词对位置计的另一个比值则从 3/5 变成 3/6。

</details>

比较两套采样策略时，保留相同提示、每题计划生成的条数、实际返回条数和长度，再用相同分词与回答边界计算。只返回空文本时，总词数为零，这两个比值都没有定义。Liu 等人固定采样来源、按不同长度取样，观察到原始指标会受到长度影响。即使某套参数得到更多词种，还要回看回答是否真能帮读者找到出口。[Liu 等，图 1 和第 2 节](https://aclanthology.org/2022.acl-short.86.pdf#page=2)

## 练习

### 1. 按区间选择

在四项分布 $[0.5,0.25,0.15,0.1]$ 中，随机数0.74、0.75、0.95分别选谁？

<details>
<summary>展开解答</summary>

分别选B、C、D。B区间是$[0.5,0.75)$，所以0.75已进入C。区间端点必须统一；概率为0的候选不应因为边界处理而被选中。

</details>

### 2. 低温改变了什么

原分布为$[0.8,0.2]$，温度0.5时新分布是什么？是否改变了模型参数？

<details>
<summary>展开解答</summary>

先平方得到$[0.64,0.04]$，归一化后为$[16/17,1/17]$，约$[0.941176,0.058824]$。参数没有更新，只改变了采样分布；第二项仍可能被选中。

</details>

### 3. Top-p越过边界的那一项

概率为$[0.55,0.25,0.20]$，top-p阈值0.7时保留几项？最终概率是什么？

<details>
<summary>展开解答</summary>

保留前两项，累计0.8才达到阈值。重新归一化后为$[0.6875,0.3125,0]$。若丢掉越过阈值的第二项，只剩0.55，就没有达到要求的概率质量。

</details>

### 4. 过滤顺序为何不能交换

对四项例子先top-k=2再top-p=0.6，为什么最终只留A？

<details>
<summary>展开解答</summary>

Top-k后A/B被归一化成$2/3,1/3$。此时A一项已超过0.6，top-p便停止。若先按原分布做top-p，需要A与B共同达到0.6；后续top-k=2不会再删掉B。因此参数相同，顺序仍是实现合同的一部分。

</details>

### 5. 同seed一定得到同一句话吗

两套程序用同一个seed，一套每步多调用一次随机数做日志抽样，另一套没有。能要求生成文本逐字一致吗？

<details>
<summary>展开解答</summary>

不能，因为用于选择token的随机数位置已经不同。可使用独立随机流把两类任务隔开，并记录算法、输入和调用顺序。同seed并不替代这些条件；即使两个seed不同，也可能偶然生成相同文字。

</details>

### 6. 达到长度上限说明模型选择了EOS吗

生成编号为“学、AI”，上限为2，此时应怎样保存结果？

<details>
<summary>展开解答</summary>

保留这两个实际token，停止原因记`max_new_tokens`，不能伪造第三个EOS。显示文字可以是不完整的“我学AI”。若要做后续统计，应区分自然结束与预算截断，否则会误判模型的停止行为。

</details>
