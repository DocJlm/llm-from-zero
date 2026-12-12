---
id: paper-latent-index
title: 带读潜在语义索引，没写查询词的文档怎么也找到了
description: 对照 1990 年论文的九份题名，算一次伪文档投影和余弦，再用一个重建单元判断附录中两种印数该取哪一个。
kind: paper
part: 检索与应用
originalTitle: Indexing by Latent Semantic Analysis
originalUrl: https://www.microsoft.com/en-us/research/publication/indexing-by-latent-semantic-analysis/
order: 401
sourceChecked: 2026-12-12
code: labs/199-latent-index/latent_index.py
prerequisites:
  - id: course-lexical-retrieval
    title: 先做一个不用神经网络的检索器
    link: /zh-cn/course/15-applications/lexical-retrieval
related: [lab-latent-index, model-bge, course-retrieval-vectors, lab-reading-room-retrieval]
sources:
  - title: Deerwester 等，Indexing by Latent Semantic Analysis
    url: https://www.stat.cmu.edu/~cshalizi/350/2008/readings/Deerwester-et-al.pdf
    version: JASIS 1990 年第 41 卷第 6 期，第 396–404 页及第 405–406 页附录，表 2 和图 1–6
  - title: 作者文献页
    url: https://www.microsoft.com/en-us/research/publication/indexing-by-latent-semantic-analysis/
    version: 题名、作者和发表信息
---

# 带读潜在语义索引，没写查询词的文档怎么也找到了

有人来找“人机交互”方面的论文。目录里有一篇研究用户界面管理系统，还有一篇研究用户感受到的响应时间。两篇都值得看。可是用英文查询 *human computer interaction* 逐词去找，两个题名都没有一个词能匹配。

1990 年，Deerwester 等人把这个难题做成了九份题名的例子。先把书签放在论文的[表 2](https://www.stat.cmu.edu/~cshalizi/350/2008/readings/Deerwester-et-al.pdf#page=6)，用手指从一篇题名走到另一篇，再看作者怎样用一组数把这种联系算出来。

## 先从一篇题名走到另一篇 {#follow-terms}

表中 c1 到 c5 讨论人与计算机的交互，m1 到 m4 讨论图论。每列是一份题名，每行是至少在两份题名中出现的一个词。表内填出现次数。下面只摘出追踪联系需要的四个词和四列，其余行列仍参加后面的计算。

| 词 | c1 | c2 | c3 | c5 |
| --- | ---: | ---: | ---: | ---: |
| human（人） | 1 | 0 | 0 | 0 |
| computer（计算机） | 1 | 1 | 0 | 0 |
| interface（界面） | 1 | 0 | 1 | 0 |
| response（响应） | 0 | 1 | 0 | 1 |

从 computer 这一行出发。c1 和 c2 都有这个词。沿 c1 列向下找到 interface，再往右读到 c3。沿 c2 列找到 response，又能读到 c5。原来，题名之间有共同词，查询和题名却可以没有共同词。

第三个查询词 interaction 没有进入这份小词表。只看直接命中，human 和 computer 能找出 c1、c2，还有完整表中的 c4。上面走过的两条路提示我们，**整张表里的关系也可能帮助检索**。下面的方法用全表做一次矩阵分解，实际计算时无需手写这些路径。

## 把十二个计数压到两个方向

把完整表记作 $X$，它有 12 行、9 列。拿出第 $j$ 列 $x_j$，就得到第 $j$ 篇文档在十二个词上的计数。我们想选两根互相垂直的单位轴，让原来的九个点投影上去以后，尽可能容易从两个坐标还原出各自的十二个数。

奇异值分解（SVD）给出一组按重要程度排列的方向。先保留前 $k$ 个。沿用原文的字母，$T$ 的每一列是一根词空间中的轴，$S$ 对角线上装着这几个方向的奇异值，$D$ 的每一行对应一篇文档。转置符号 $^\top$ 表示行列交换。图 2 给出完整分解，第 398 页再讲保留部分方向。[原文图 2 和缩减模型](https://www.stat.cmu.edu/~cshalizi/350/2008/readings/Deerwester-et-al.pdf#page=8)

$$
\widehat X = T S D^\top,\qquad
T\in\mathbb R^{12\times k},\quad
S\in\mathbb R^{k\times k},\quad
D\in\mathbb R^{9\times k}.
$$

想在 $k$ 个方向里尽量还原原表，可以把每格重建值与原值的差平方，再全部加起来。截断 SVD 使这笔总误差在秩至多为 $k$ 的矩阵里达到最小。检索还要回答另一件事，读者要找的题名到底排在什么地方。后面可以[亲手多留一个方向](/zh-cn/labs/latent-index#change-rank)看结果。

**沿行读，还是沿列读？** 把 $S D^\top$ 合成一张 $k$ 行、9 列的小表。第一列从上往下读，才是 c1 在各轴上的坐标。第一行从左往右读，看到的是九份题名在第一根轴上的坐标。再把一根轴反过来画，$T$ 的对应列和小表的对应行同时变号，乘积完全一样。因此，给方向取个“计算机”之类的名字只能帮助记忆，坐标为 0.9 也推不出这篇文章有九成内容在谈计算机。

## 图 1 中的查询点是怎么算出来的 {#fold-query}

作者把新查询当作一篇临时加入的短文，叫作**伪文档**。在十二格查询向量 $q$ 里，human 和 computer 处各填 1，其他格填 0。先按第 399 页求出与 $D$ 的行同一尺度的坐标 $d_q$。文档间比较时，作者又要求把两边的轴按奇异值缩放。两个步骤连在一起，除掉的数恰好又乘了回来。[第 399 页的文档比较和伪文档](https://www.stat.cmu.edu/~cshalizi/350/2008/readings/Deerwester-et-al.pdf#page=9)

$$
d_q=q^\top T S^{-1},\qquad
d_q S=q^\top T,\qquad
D S=X^\top T.
$$

这里保留的奇异值都大于零。最后一式来自完整分解中各列的正交性。若你熟悉点积，直接把查询和各文档分别投影到 $T$ 的列上，就能得到最后用于比较的坐标。

保留两维，查询只用把 $T$ 中对应的两行相加。把轴方向对齐图 1 后，得到下表。计算用全部精度，表里显示四位小数。

| 对象 | 第一维 | 第二维 | 与查询的余弦 |
| --- | ---: | ---: | ---: |
| 查询 | 0.4618 | −0.0700 | 1 |
| c3，用户界面 | 1.5466 | −0.3236 | 0.9984 |
| c5，响应时间 | 0.9337 | 0.2714 | 0.9076 |
| m4，图论 | 0.2738 | 1.3469 | 0.0500 |

把查询和 c5 的对应分量相乘相加，得到约 0.4122。再除以两个向量各自长度的乘积，约得 0.908。按图 1 的 0.90 门槛，c5 入选。若直接比较 $d_q$ 和 $D$ 的行，c5 得到约 0.8464，就会漏掉。复算检索论文时，核对向量的形状之后，还得查清作者在哪一步缩放过坐标。[原图 1](https://www.stat.cmu.edu/~cshalizi/350/2008/readings/Deerwester-et-al.pdf#page=7)

## 同一个坐标为什么印了两个数 {#appendix-check}

翻到[第 406 页附录](https://www.stat.cmu.edu/~cshalizi/350/2008/readings/Deerwester-et-al.pdf#page=16)。左栏完整的 $D_0$ 表第 3 行第 2 列是 $-0.03$，下面转置后的小表第 2 行第 3 列却是 $-0.13$。两处都在说 c3 的第二个坐标。怎样拿右栏的重建结果核对？

取 graph 这一行和 c3 这一列。用附录显示的两位小数，把有分歧的那个坐标先写成 $z$。这格重建值就是

$$
0.04\times3.34\times0.46+0.62\times2.54\times z.
$$

<details class="check-question"><summary>右栏印的是 −0.15，哪个坐标与它相符？</summary>

代入 −0.03 得 +0.014212，连正负号都变了。代入 −0.13 得 −0.143268。原表因子只印到两位小数，直接拿它们算会损失精度。从整数词频重新分解，得到该坐标约 −0.127312，这一格约 −0.145641，按两位小数显示为 −0.15。重建值可以为负，查实际出现次数仍要回到表 2。

</details>

## 九篇题名之外，作者怎样做两套评测 {#collections}

打开第 401 页的图 4。横轴是已经找回多少相关文档，纵轴是找到的文档中有多少相关。想象某题有十篇相关文档，按名次读到第五篇相关文档时，召回率达到一半。若此时一共读了八篇，查准率就是 5/8。横轴上同一个位置，可以这样比较两套方法各自要读多少篇。

在 MED 上，作者对 1,033 篇文档和 30 个查询进行比较。论文第 400 页报告的平均查准率，100 维索引约为 0.51，词项匹配约为 0.45。图 5 又把横轴换成了方向数。读图时别把“多找回一些相关文档”和“多用几个方向”当作同一个操作。[原文第 400–402 页](https://www.stat.cmu.edu/~cshalizi/350/2008/readings/Deerwester-et-al.pdf#page=10)

换到 1,460 篇文档的 CISI，作者用前 35 个查询重做比较。两种方法使用同一份 5,135 项词表时，平均查准率都约为 0.11。作者又把潜在语义索引的词表换成 SMART 所用的 5,019 项，两者的结果都约为 0.14。若只报 0.11 和 0.14，读者很容易把词表变化带来的差异也算到检索方法头上。[原文第 403–404 页](https://www.stat.cmu.edu/~cshalizi/350/2008/readings/Deerwester-et-al.pdf#page=13)

本书用自己的词表规则重算了这两套集合的 65 道查询。你可以先[找出两份前十名单换了哪些文档](/zh-cn/labs/latent-index#same-count)，再看方法比较时应该固定哪些条件。

图 1 的演示特意挑选了适合二维展示的题名和词。把它用到自己的资料库，要另留查询和相关性判断，比较不同维数的检索结果。今天的 [BGE 编码器](/zh-cn/models/bge)可以用训练得到的网络处理新句子。两条路线都值得追问，换了计算向量的规则，原来那批资料还能直接拿来比较吗？在[检索向量课](/zh-cn/course/15-applications/retrieval-vectors)里继续。
