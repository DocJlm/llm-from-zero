---
id: lab-latent-index
title: 多留一个方向，为什么反而漏掉两篇
description: 用同一张词频表改变保留的维数和余弦门槛，对照九份文档的入选情况、重建误差和原文中的一个小数。
kind: lab
part: 检索与应用
hardware: 浏览器可操作，Python 3.10+ 标准库可复核，重新分解用 CPU 与 NumPy
order: 402
sourceChecked: 2026-12-12
code: labs/199-latent-index
prerequisites:
  - id: course-lexical-retrieval
    title: 先做一个不用神经网络的检索器
    link: /zh-cn/course/15-applications/lexical-retrieval
related: [paper-latent-index, course-retrieval-answer-evaluation, course-retrieval-vectors, model-bge, lab-reading-room-retrieval]
sources:
  - title: Indexing by Latent Semantic Analysis
    url: https://www.stat.cmu.edu/~cshalizi/350/2008/readings/Deerwester-et-al.pdf
    version: 第 396–399 页九份题名、图 1、第 400–404 页的评测和第 405–406 页的附录
  - title: 格拉斯哥大学 MED 检索集合
    url: https://ir.dcs.gla.ac.uk/resources/test_collections/medl/
    version: 1,033 篇，30 个查询，归档及各文件的 SHA-256 见逐题记录
  - title: 格拉斯哥大学 CISI 检索集合
    url: https://ir.dcs.gla.ac.uk/resources/test_collections/cisi/
    version: 1,460 篇，取编号 1–35 的查询，按原始相关性编号复算
---

<script setup>
import LatentIndex from '../../.vitepress/theme/components/LatentIndex.vue'
import RankedDocuments from '../../.vitepress/theme/components/RankedDocuments.vue'
</script>

# 多留一个方向，为什么反而漏掉两篇

有九篇文档等你筛选。前五篇 c1 到 c5 讲人机交互，后四篇 m1 到 m4 讲图论。这次想把人机交互的五篇全找出来。每篇题名有十二个词频数字，允许你只留其中几个方向上的投影。多留一个方向，会多找到一篇吗？

## 把两个方向改成三个 {#change-rank}

先把门槛留在 0.90。看 c2 和 c5，然后把上面的滑块向右挪一格。再把方向数调回 2，单独把门槛提高到 0.95，比较两次漏掉的编号。

<LatentIndex />

“共同词”只数词表里与查询重合的词。文档按原表顺序排，便于盯住同一行。余弦达到门槛就入选，比较时使用保存的完整精度。重建误差的算法是逐格算原计数与重建值之差，把差的平方相加，最后开平方。

<details class="check-question"><summary>为什么两次都少了两篇，排查方法却不同？</summary>

从两维换到三维，c2 的余弦从约 0.9375 降到 0.6614，c5 从约 0.9076 降到 0.3554。两者都跌破 0.90，重建误差却从约 3.6576 降到 2.7995。另一次只提高门槛，原来的九个余弦都没变。两次都少了 c2、c5。若日志只有入选名单，就分不清是表示变了还是门槛变了。

</details>

再试两个极端。只留一个方向时，九个点在原点的同一侧，余弦都是 1，四篇图论文档也进来了。保留九个方向时，几乎可以原样还原计数表，门槛 0.90 下却一篇都进不来。原论文特意选了适合二维展示的例子，这个观察无法给其他资料库指定最佳维数。[原论文带读](/zh-cn/papers/latent-index#follow-terms)

## 用一张小表查一次乘法 {#check-cell}

c3 跟查询没有共同词，为什么余弦反而很高？下载[九篇题名的复算包](/labs/latent-index/latent-index.zip)，解压后在能看到 `labs` 的目录打开终端。下面第一条命令显示两维结果，第二条改保留方向数，第三条只改门槛。三次都会先用 Python 标准库重算九档结果并检查。

~~~text
python -X utf8 labs/199-latent-index/replay.py
python -X utf8 labs/199-latent-index/replay.py --rank 3
python -X utf8 labs/199-latent-index/replay.py --rank 2 --threshold 0.95
~~~

打开同目录的 `observed.json`。`counts` 的每一行对应一个词，列按 `documents` 排列。从第一行和第三行分别取第三个数，都是 0。现在看 `left` 的第一行和第三行，取每行的前两个数，再逐列相加。这就是查询在两根轴上的坐标，约为 $(0.4618,-0.0700)$。

取 `right_t` 的前两行第 3 列，分别乘以 `singular_values` 的前两项，得到 c3 的坐标，约为 $(1.5466,-0.3236)$。两串数长短不同，方向却很近。按[余弦公式](/zh-cn/course/15-applications/retrieval-vectors)算得约 0.9984。若两边有一边是零向量，先查词表覆盖和投影长度，余弦在这种情况下没有定义。

已有 NumPy 时可以重新从计数开始分解，第二条命令对新文件做复核。请选择尚未使用的输出文件名。

~~~text
python -X utf8 labs/199-latent-index/latent_index.py --out my-factors.json
python -X utf8 labs/199-latent-index/replay.py --input my-factors.json
~~~

程序还会给出 graph 与 c3 的重建值。把这个数与[附录里一处容易抄错的坐标](/zh-cn/papers/latent-index#appendix-check)对照，看看两位小数的输入能把结果推到哪里。

## 两份榜单都命中十篇，读到的材料相同吗 {#same-count}

换到格拉斯哥大学保存的两套检索资料。先看 MED 第 1 题。两边都取前十名，左边按照原始词频向量的余弦排序，右边先投影到 100 维再按余弦排序。两份榜单的前十名全都有相关标注。

先在左边找到 72 号，看看右边有没有它。再找 169 号，它的名次变了吗？把“查看前几名”改到 5，观察 169 号会归入哪一组。

<RankedDocuments />

<details class="check-question"><summary>第 1 题里，169 号怎么从“两边都有”变成了“投影后新增”？</summary>

它在词频榜排第十，在投影榜排第二。看前十时，两边都有它。只看前五时，词频榜的第十名没有机会交给下游，投影榜的第二名可以交过去。两份前十名单共有 5 个编号，缩到前五后只剩 15 和 513 两个共同编号。缩短名单就会改变这道题可用的材料。

</details>

再试 MED 第 12 题，保留 100 维，取前十名。词频榜有 4 篇命中，投影榜为 0。这道题有 9 篇已标相关文档，投影榜的第一篇相关文档排在第 26 位。前十的记录只能告诉你这十个位置没有命中。要查到第 26 位，需读包内记录里的 `positive_ranks`，它保存全部已标相关文档的名次。

## 从三篇命中到六篇，分母怎样选 {#recall-denominator}

选 CISI 第 11 题，100 维，查看前十名。词频榜有 3 个命中，投影榜有 6 个。投影榜少了 1089 号，又多了 1095、1098、372、1099 四篇。算净变化时，记得扣掉那一篇。

| 问题 | 词频榜 | 100 维投影榜 |
| --- | ---: | ---: |
| 十个位置有多少命中，P@10 | 3/10 | 6/10 |
| 全库这道题的 127 篇已标相关文档中找回多少，Recall@10 | 3/127 | 6/127 |
| 第一篇相关文档在第几名 | 6 | 1 |

这里把每份榜单与同一份相关性标注对照。没有出现在正例清单里的编号按未命中计。即使找到了同样多的相关文档，读者只看第一条时，体验也可能相差很远。[名次与分母怎样影响检索评测](/zh-cn/course/15-applications/retrieval-answer-evaluation)

下面把每一题的前十命中数相加。MED 每种方法占 $30\times10=300$ 个位置，CISI 占 $35\times10=350$ 个位置。同一文档若对两道题都有用，就有两次命中机会。

| 排序用的向量 | MED 命中数 / 300 | CISI 命中数 / 350 |
| --- | ---: | ---: |
| 原词频 | 154 | 70 |
| 10 维 | 62 | 46 |
| 20 维 | 79 | 42 |
| 50 维 | 116 | 54 |
| 100 维 | 135 | 63 |

在 MED 上从原词频换成 100 维，有 6 题命中数增加，14 题减少，10 题持平。持平的 10 题中，还有 5 题换了命中编号。若要查回答为什么丢掉一条依据，可以先查它的编号是否仍然进了候选，再看它有没有进入生成模型的输入。

## 从下载包复查一题 {#replay-ranking}

下载[两套集合的排名复查包](/labs/latent-index/ranked-documents.zip)。解压后在能看到 `labs` 和 `research` 的目录打开终端。只用 Python 3.10 或更高版本的标准库就能运行下面两条命令。

~~~text
python -X utf8 labs/199-latent-index/compare_rankings.py --collection MED --query 1 --depth 5
python -X utf8 labs/199-latent-index/compare_rankings.py --collection CISI --query 11 --dimensions 100
~~~

输出里的 `kept`、`gained` 和 `lost` 分别列出两边都有、投影后新增和投影后少了的相关编号。完整逐题记录在 `research/reading/lsi-collections-20261212.json`。查 MED 第 12 题的第一个相关名次时，依次找到 `collections`、`MED`、`results`、`100` 和 `records`，在 `query` 为 12 的记录中读 `positive_ranks` 的第一项。

若要从原始资料重算，需要 NumPy。包内 `labs/199-latent-index/RANKINGS.md` 说明怎样从格拉斯哥大学取回原件、核对摘要并查回全部 3,250 个前十位置。[MED 下载页](https://ir.dcs.gla.ac.uk/resources/test_collections/medl/) · [CISI 下载页](https://ir.dcs.gla.ac.uk/resources/test_collections/cisi/)

本次计算把连续英文字母转成小写词，只保留至少在两篇、最多在一半文档里出现的词。原词频和各档投影共用这份词表。余弦保留十二位小数后同分，按文档编号升序。原论文另用了停用词表，还在九个召回水平上比较查准率。回到[论文的两套评测](/zh-cn/papers/latent-index#collections)看作者怎样控制条件。

## 分给两台机器时，先共享什么

给第一台机器 c1 到 c5，第二台 m1 到 m4。两边都拿到同一词表、同一个投影基底和同一个查询向量。第一台交五个分数，第二台交四个，即使某一侧没有文档过门槛，也要把分数交齐。合并时先查九个编号是否齐全。若各自重做分解，两个“第一维”可能已经指向完全不同的方向。

对于这九份题名，双精度原表只占 $12\times9\times8=864$ 字节。保存两个方向的词坐标、文档坐标和两个奇异值共需 $(12+9+1)\times2\times8=352$ 字节。这笔账只算指定数组。大语料的稀疏表示、分解工作区、单卡和多卡复做设计见包内 `README.md`。

想换到学习得来的表示，可以沿着 [BGE 家族](/zh-cn/models/bge)进入[阅览室检索实验](/zh-cn/labs/reading-room-retrieval)。先保留每篇的原始分数，再观察哪一步改变了入选名单。
