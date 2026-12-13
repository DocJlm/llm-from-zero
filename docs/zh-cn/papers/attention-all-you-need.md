---
id: paper-attention-all-you-need
title: 带读 Transformer，八个头为什么没把投影参数乘八
description: 跟着“请关门”读懂三种注意力，从图 1 追到表 3，亲手核对头数、键宽、前馈层和三版论文之间的差异。
kind: paper
part: 架构与系统
order: 406
originalTitle: Attention Is All You Need
originalUrl: https://proceedings.neurips.cc/paper_files/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html
sourceChecked: 2026-12-13
code: labs/27-multihead-position/multihead_position.py
prerequisites:
  - id: course-causal-attention
    title: 单头因果注意力
    link: /zh-cn/course/06-transformer/causal-attention
  - id: course-multi-head-attention
    title: 多个头怎样一起读
    link: /zh-cn/course/06-transformer/multi-head
related: [course-multi-head-attention, course-residual-normalization-ffn, course-decoder-block, model-gpt-early, paper-bert, course-flash-attention]
sources:
  - title: Vaswani 等，Attention Is All You Need
    url: https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf
    version: NIPS 2017 会议版共 11 页，图 1、图 2、式 1、式 2、表 1 至表 3。
  - title: Attention Is All You Need 初稿
    url: https://arxiv.org/pdf/1706.03762v1
    version: arXiv v1，2017-06-12，复核第 4、5、8、9 页的图、公式与表格。
  - title: Attention Is All You Need 修订稿
    url: https://arxiv.org/pdf/1706.03762v7
    version: arXiv v7，2023-08-02，共 15 页，另看第 8 页英法分数与第 13 至 15 页注意力图。
---

<script setup>
import AttentionBudget from '../../.vitepress/theme/components/AttentionBudget.vue'
</script>

# 带读 Transformer，八个头为什么没把投影参数乘八

把“请关门”译成英语。写到 “close the” 时，你想知道接下来该写什么。手头有两段可读的文字。中文从头到尾都摆在眼前，英文只写到了 the。哪一段允许往后看？

打开 [Vaswani 等人在 2017 年发表的论文](https://proceedings.neurips.cc/paper_files/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html)。先沿图 1 找到这两段文字。再看图 2，作者让模型同时做八次这样的阅读。最后翻到表 3，换成一个头，模型的参数总量看起来竟然没变。哪一笔省了下来？

以下用会议版页码。短句和切分是本书的手算例子，论文报告的翻译实验用英语译德语和法语。

## 图 1 里的三种读法 {#three-reads}

先把[图 1](https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf#page=3)下半部的两处输入写在纸上。训练时有参考译文，可以提前把每一格要猜什么也写好。

~~~text
左边的输入     请       关      门

右边的输入   〈开始〉   close   the    door
右边的目标     close    the     door  〈结束〉
                               ↑
                         这格要预测 door
~~~

左侧的**编码器**给原句每个位置算一份表示。右侧的**解码器**一面读已写出的部分，一面查原句。图里每个注意力方框都要回答同一个问题，**谁来问，允许查哪里**？把提问的位置列成行，把供查询的位置排成列，先只数一个头。

| 图中的位置 | 第几行在问什么 | 整张分数表 |
| --- | --- | --- |
| 左塔的自注意力 | 第 2 行的“关”能联系“请、关、门” | 3 × 3 |
| 右塔下方的自注意力 | 第 3 行的 the 能读开始符、close、the | 4 × 4 |
| 右塔中间的交叉注意力 | 第 3 行带着英文前缀，能查中文的全部三格 | 4 × 3 |

这里藏着两道容易混淆的工序。**右移**把 door 交给下一格作输入，让第 3 格用 the 去猜 door。**因果遮挡**把第 3 行通往第 4 列的路截断。只有右移，模型还能从右边偷看 door。只有遮挡却把答案放在同一格，模型仍可从当前位置读到它，甚至可沿残差连接抄过去。

<details>
<summary>译文改成五格，中文仍是三格，哪张表不动？</summary>

左侧仍是 3 × 3。右侧自注意力变成 5 × 5，其中能读的格子按行数是 1、2、3、4、5。交叉注意力变成 5 × 3。交叉注意力的行数跟着译文走，列数跟着原文走。这里没有补齐用的空格。

</details>

[第 2 页](https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf#page=2)把这件事放在序列模型的历史里。此前的翻译模型已经能用注意力读取源句。循环网络还得等前一时刻的隐藏状态，才能计算下一时刻。这里把同层各行的依赖改成对上一层各行的读取。在训练中，右移后的输入已知，能把许多行一起算完。真正翻译时，生成 the 之前还不知道它是什么，逐词选择的先后关系还在。

## 图 2 最上面的线性层做了什么 {#output-projection}

看[第 4 页的式 1 和图 2](https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf#page=4)。现在只追交叉注意力的第 3 行。用这一行的状态做一次线性变换，得到查询向量 $q$。中文三行各变换出一把键 $k_j$ 和一份值 $v_j$。先用键算匹配分，再用分数决定每份值取多少。

$$
s_j=\frac{q\cdot k_j}{\sqrt{d_k}},\qquad
a_j=\frac{e^{s_j}}{\sum_{\ell=1}^3 e^{s_\ell}}
$$

假设三个分数恰好是 $0,0,\ln 2$，取指数得到 1、1、2。这个头返回 $\tfrac14v_1+\tfrac14v_2+\tfrac12v_3$。它给出了**一段向量**。要看到 door 的概率，还得经过后续层和词表打分。

为什么要除以根号？按脚注 4 的简化假设，各分量独立、均值为零、方差为一。每项乘积的均值为零，二阶矩为一，64 项相加的标准差就是 8。除以 8 能把这个尺度调回 1，减少 softmax 把几乎全部权重压给一格的情形。训练后的特征不必满足这些假设。若每头键宽从 64 降到 16，分母也要跟着从 8 改成 4。

八个头各自产生一行结果，各宽 64。把它们依次挨着放，就得到一行 512 个数。图 2 的最上方还有一个 Linear。它能把第一个头里的数和第八个头里的数混成新的特征。它在每个位置分别做这件事，**不增加能读的位置**。

[初稿第 4 页](https://arxiv.org/pdf/1706.03762v1#page=4)的图已画出这一层，下面的等式却停在拼接。读[会议版第 5 页](https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf#page=5)，等式和尺寸清单里都能找到 $W^O$。若照着初稿那行等式数参数，会漏掉 $512\times512=262\,144$ 个权重。

## 表 3 怎样让一个头和八个头公平比较 {#head-budget}

把模型每个位置的宽度记作 $d$，头数记作 $h$。每头的查询和键同宽，记作 $d_k$。值可以另取宽度 $d_v$。把同类的头并排写，逐项数一次注意力模块的矩阵权重，暂时不数偏置。

| 变换 | 单个大矩阵的形状 | 基线权重数 |
| --- | --- | --- |
| 查询 Q | $d\times(hd_k)$ | 262,144 |
| 键 K | $d\times(hd_k)$ | 262,144 |
| 值 V | $d\times(hd_v)$ | 262,144 |
| 输出 O | $(hd_v)\times d$ | 262,144 |

$$
P_{\rm attn}=2dh(d_k+d_v)
$$

翻到[表 3 的 A 组](https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf#page=9)，先用纸遮住右半边。一个头时每头宽 512。八头基线每头宽 64。十六头时每头宽 32。乘回去都是 512。于是四个矩阵总共有 $4\times512^2=1\,048\,576$ 个权重。投影的总宽度保持不动，每个头都能用完整输入算自己的查询。

再数一次短句的分数。每一对左右层、每个头有 $9+16+12=37$ 格，遮挡后允许读 $9+10+12=31$ 格。左右各六层，所以八头时共有 $37\times6\times8=1\,776$ 格，其中 1,488 格允许读。换成一个头还有几格？先猜，再按下方的 1。

<AttentionBudget />

切到 **B**，选 16。这里沿用基线的八个头，只把每头的查询和键变窄。值仍有 64 维，所以输出层也没变窄。每处投影只剩 $2\times512\times8\times(16+64)=655\,360$ 个权重。短句的分数格数却原封不动。每格少乘了几个数，格子还在。

切到 **C** 之前，先看图 1 两边各有几个前馈方框。左边每层一处，右边每层也一处。因而全模型有 12 处前馈、18 处注意力。上面只合计这两类矩阵。词表、归一化和偏置没有计入，别把基线的 44,040,192 当作论文报告的全模型参数量。

## 1024 和 2048，哪一个能解释参数差 {#ffn-width}

[初稿第 9 页](https://arxiv.org/pdf/1706.03762v1#page=9)有一个值得停下来的地方。基线的前馈内宽写成 1024，C 组里又有一行单独填了 1024。表头说空白处沿用基线。照此读法，两个配置一样，一个却有约 6500 万参数，另一个只有约 5300 万。

向前翻到[同一稿的式 2](https://arxiv.org/pdf/1706.03762v1#page=5)，文字写的是 2048。前馈层把 512 个数展开成更长的一排，负数经 ReLU 变成零，再收回 512 个数。假如内宽从 2048 减到 1024，展开和收回用的两张矩阵都缩小。在交互的 C 组选 1024，和这段 Python 的结果对照。

~~~python
def ffn_weights(inner):
    return 512 * inner + inner * 512

pairs = 6
saved = 2 * pairs * (ffn_weights(2048) - ffn_weights(1024))
print(saved)
~~~

结果是 12,582,912。若再把式 2 中第一层随内宽变化的偏置算上，还差 $12\times1\,024=12\,288$ 个数。第二层偏置仍宽 512。两行总参数以百万为单位列出，量级吻合。**算术指出了值得回查的地方，版本对读才找到了明确的配置**。[会议版表 3](https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf#page=9)与 [v7 表 3](https://arxiv.org/pdf/1706.03762v7#page=9)的基线都写 2048。

<details>
<summary>能不能把剩下的约两千万全部算成三份词表？</summary>

先看第 3.4 节。源端查词、目标端查词、末端给候选打分，论文让这三处共用一份权重。按英德约 37,000 个词片粗算，一张表约有 1,894 万个权重。具体词表大小、偏置、归一化参数和总数的取整都会影响余数。把一份权重用三次，不会凭空多出两套可训练参数。

</details>

## 表 2 和表 3 为什么差了 1.5 分 {#which-split}

把遮住的成绩列揭开。[BLEU](https://aclanthology.org/P02-1040.pdf#page=2) 会检查译文与参考译文重合的连续词串。假如唯一的参考译文是 close the door，模型写成 door door door，按单词数，三个 door 最多只算一个匹配。还要综合不同长度的词串，并对[整批译文过短的情况](https://aclanthology.org/P02-1040.pdf#page=5)作惩罚。按同一套规则，得分越高表示越接近参考。比较两行之前先确认它们翻译了同一批句子。

- [表 2](https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf#page=8)的英德基线是 **27.3**。这是 newstest2014 测试集。研究者把最后五份基线模型检查点的参数取平均，再用这一个模型翻译。
- **表 3** 的英德基线是 **25.8**。这是 newstest2013 开发集，用来比较改动，未做检查点平均。相减确实得 1.5，但句子和模型取法都换了，无法把这 1.5 全记在平均操作头上。

在表 3 内再比。一个头得 24.9，八头和十六头按表中精度同为 25.8，三十二头回落到 25.4。这个结果支持在这些设置中试多个头。它没有给出跨任务的最优头数，也没把头数与每头宽度各自的作用分离开来。

<details>
<summary>表 3 的 D 组里，困惑度更小为什么译文得分反而更低？</summary>

对照基线和把标签平滑调到零的那行。困惑度从 4.92 降到 4.67，BLEU 从 25.8 降到 25.3。前者问给定参考前缀时，模型给下一个真实词片分了多少概率。后者要先让模型自己选出一条译文，再看整批译文。给正确词片更高的概率，未必改变搜索选出的句子。标签平滑还会减少训练时把全部目标概率压给单个词片的倾向。表里按词片算的困惑度也不能与按整词算的数直接排高低。

</details>

再做一次版本检查。英法大模型在会议版表 2 和相邻正文中都写 41.0。[v7 摘要](https://arxiv.org/pdf/1706.03762v7#page=1)和[第 8 页表 2](https://arxiv.org/pdf/1706.03762v7#page=8)写 41.8，同页第 6.1 节依然写 41.0。引用时带上版本、任务和表号。仅凭这处差异，无法判断有没有重训，或哪一步导致了分数变化。

## 为什么头数还会影响运行时间 {#cost-and-checks}

[表 1](https://proceedings.neurips.cc/paper_files/paper/2017/file/3f5ee243547dee91fbd053c1c4a845aa-Paper.pdf#page=6)把自注意力每层的主要工作量写成 $O(n^2d)$。长度为 $n$ 时，一个头有 $n^2$ 对位置，每对要乘加 $d_k$ 个数。A 组中 $h d_k=d$，所以所有头的这一项合起来仍与 $n^2d$ 成正比。用权重去混合值还有同阶的一项。逐位置的稠密投影另有 $O(nd^2)$ 的代价，短句时尤其不能忽略。

每头要单独取指数、求和、归一化。这些操作处理的分数格数随头数增加。至于显存里会不会同时摆下这许多格子，还要看实现怎样分块。可以接着读[分块计算注意力](/zh-cn/course/12-training-systems/flash-attention)。

翻到第 7、8 页，作者用训练时长、GPU 数量和假定的单卡持续算力估算总浮点运算量。用基线约 12 小时试一遍，$12\times3600\times8$ 得到 345,600 个单卡秒，再乘每秒约 $9.5\times10^{12}$ 次，约为 $3.3\times10^{18}$ 次。这只能复核估算过程，不能据此预报另一台机器的训练时间。

**在 CPU 上先拆一次头。** 解压[第六编实验包](/labs/transformer-basics/transformer-basics.zip)，在包含 `labs` 的目录运行下面两行。

~~~bash
python -X utf8 labs/27-multihead-position/multihead_position.py --out labs/27-multihead-position/runs/paper
python -X utf8 labs/27-multihead-position/check_examples.py
~~~

打开输出目录下的 `report.json`，找 `multihead`。这个小例子只有一处因果自注意力，宽 4、两个头、三个位置。四个投影共 64 个权重，显式分数表有 18 格。把分头投影改成大矩阵投影后再切开，看 `fused_vs_explicit_max_difference` 是否为零。再看[调换两个头的次序](/zh-cn/course/06-transformer/multi-head)时为什么还得调换输出矩阵的行。

**若要测速度，另做一组对照。** 在一张卡上固定批量、序列长度、模型宽度、数据类型、遮挡方式和实现，只改变 A 组头数与对应头宽。记录实际选用的算子，预热后同步设备，重复计时，分开报前向、含反向的一步、峰值内存和每秒有效词片数。换多卡时固定全局有效词片数和更新次数，记录每卡批量、累积步数及通信时间。每种配置先查输出形状和遮挡，再比较计时。要判断译文质量，还须统一数据划分、分词、学习率安排、训练量、解码和评测脚本，多次更换随机种子。

<details>
<summary>论文附录里一条连线很深，就能认定这个词决定了翻译吗？</summary>

看 [v7 图 3 至图 5](https://arxiv.org/pdf/1706.03762v7#page=13)，先认清展示的是编码器的哪些层与头。设两个位置的值向量恰好相同，把权重从 0.8、0.2 换成 0.2、0.8，线条深浅会对调，加权和却完全一样。还要追踪输出投影、残差和后续层。若想问因果作用，可以固定输入与其余计算，干预这个头的输出，再测目标词分数的变化，同时说明干预可能带来的分布变化。

</details>

最后回到那句“请关门”。把中文输入整段撤掉，改成只给英文开头，模型还得知道什么？沿[微型解码器](/zh-cn/course/06-transformer/decoder-block)找到因果遮挡、位置和词表打分，再读[早期 GPT 怎样利用续写](/zh-cn/models/gpt-early)。反过来，若问题是从一段已经给全的文字中圈出答案，可以看[BERT 怎样使用左右两边的信息](./bert)。
