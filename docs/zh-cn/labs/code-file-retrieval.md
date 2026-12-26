---
id: lab-code-file-retrieval
title: 小票文件检索实验，正确文件排第几
description: 为三个小票问题选择坐标数、编码和交付文件数，从六个片段手算文件召回与排序得分。
kind: lab
part: 检索与证据评测
hardware: Python 3.10 及以上，CPU 标准库。单卡与多卡扩展见下载包。
order: 315
sourceChecked: 2026-11-14
code: labs/173-code-file-retrieval
prerequisites:
  - id: course-retrieval-vectors
    title: 怎样把问题和段落变成可比较的向量
    link: /zh-cn/course/15-applications/retrieval-vectors
related: [model-codestral-embed, paper-codestral-embed, course-retrieval-answer-evaluation]
sources:
  - title: Codestral Embed 发布文与检索图
    version: 2025-05-28
    url: https://mistral.ai/news/codestral-embed/
  - title: Code Embeddings 接口文档
    version: 2026-11-14 快照，2026-12-13 复核接口文档入口和向量维数
    url: https://docs.mistral.ai/inference/embeddings/code-embeddings
  - title: 官方代码检索 Notebook
    version: 固定 b37f7eb
    url: https://github.com/mistralai/cookbook/blob/b37f7ebfd08bcc326ad86622585c39648490e9b9/mistral/embeddings/code_embedding.ipynb
---

<script setup>
import CodeFileRetrievalLab from '../../.vitepress/theme/components/CodeFileRetrievalLab.vue'
</script>

# 小票文件检索实验，正确文件排第几

有两个函数都在做加法。一个把价格乘件数再加起来，另一个只加件数。你要找第二个。先选“统计件数”“前 8 维”“只存正负号”，打开下方代码，预测 C1 与 C3 谁能排前面。这里的坐标是为手算准备的整数，文件和函数可以逐个打开对照。

<CodeFileRetrievalLab />

## 为什么头两个片段只交出一份文件

默认设置下，C1、C2、C3 的前八个坐标全为正，得到的字节都是 255。它们同查询的符号有零处不同，按片段编号打破平局。C1、C2 都属于 amount.py，合并后才轮到 units.py。把“看前几个文件”从 1 改成 2，正确文件便进了结果。再换到 16 维，观察 C3 在后八位上怎样和查询相合。“负汉明距离”把不同的位数加上负号，因此越接近零，次序越靠前。[位打包与浮点坐标](/zh-cn/models/codestral-embed)

## 召回相同，为什么还要看名次 {#binary-gain}

一个相关文件排第二，取前两份时召回率为 1，NDCG 为 $1/\log_2(3)\approx 0.631$。换成第一名，召回依旧为 1，NDCG 升到 1。现在选“改总价和显示”，人工标签有两份，只给一份文件时，哪怕恰好命中，召回最多也只能到一半。NDCG 的分母用本题在相同截断位置能得到的理想增益，第一名命中时 NDCG@1 可以为 1。[发布图的名次和分母](/zh-cn/papers/codestral-embed)

<details class="check-question"><summary>把增益规则换成指数，为什么这里的分数一个也没变？</summary>

每份文件只有相关和无关两档。把它们写成 1 和 0，分别代入 $2^r-1$，得到的还是 1 和 0。每个名次的贡献不变，理想榜的分母也不变。注意要先把同一文件的片段合并，否则命中两次的 amount.py 会多占一个名次。

拿三个问题、两种维数、两种编码和三个截断位置逐一核算，共 36 组。把已排好的文件序列交给 Lab92，线性和指数两列均与本实验保留八位小数的结果相符。若改用四档相关程度，连[同三份资料的胜负](../course/15-applications/retrieval-answer-evaluation#same-three)都可能反过来。

</details>

## 在自己的目录重算一遍

[下载小票文件检索 CPU 实验包](/labs/code-file-retrieval/code-file-retrieval.zip)。解压后进入 code-file-retrieval 目录。第一条命令显示完整片段得分和去重后的文件序列；第二条逐组核算三个问题、两种维数、两种格式和三个截断位置。要改相关文件或手写坐标，编辑 fixtures.json 后重新运行第一条。

~~~sh
python -B run.py --query count --width 8 --format binary --k 2
python -B check.py
~~~

现在把手写的 8 维或 16 维向量换成真实编码器。以本页资料中的 Codestral Embed 为例，接口文档给出的默认维数是 1536，最大维数是 3072。先数一数返回的向量有几个坐标。假如文件索引按 1536 维建好，查询却返回 3072 维，连第一对向量的点积也算不出来。

做对照时固定问题、片段编号、文件路径和相关性标签。每换一种编码配置，都用这套配置重新编码查询和片段，保存两边的输出，核对维数再排名。多卡可以各自编码一部分文件，但同一文件的片段如果分散在不同卡，必须把它们的最高分汇合后再送出文件排名。下载包的 README 说明单卡和分片对照怎么做。

<details class="check-question"><summary>一份长文件的两个片段分列第一和第二，用户要两份文件，第二份怎么取？</summary>

继续沿片段排名向后，直到遇到文件名不同的片段。按每个文件最高分排名会得到相同结果，平局规则也要一致。

</details>

<details class="check-question"><summary>两份相关文件，只返回排名第一的一份且命中，召回和 NDCG@1 各是多少？</summary>

召回为 1/2。第一位已经达到 k=1 时的理想增益，所以 NDCG@1 为 1。

</details>

<details class="check-question"><summary>从前八维改为十六维，存符号的每段原始载荷怎样变化？</summary>

从一字节变为两字节。它只计手写向量的载荷，文件原文、路径与查询索引另占空间。

</details>
