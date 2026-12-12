---
id: model-bge
title: BGE 家族，先给告示建索引还是逐对打分
description: 跟随中文小型编码器、M3 三种表示和两个重排器，计算一段文字该保存哪些数、一个问题需要运行几次模型。
kind: model
part: 检索与应用
family: BGE
versions: [BGE-small-zh-v1.5, BGE-M3, BGE-reranker-base, BGE-reranker-v2-m3]
order: 346
sourceChecked: 2026-11-14
code: labs/185-reading-room-retrieval
prerequisites:
  - id: course-retrieval-vectors
    title: 怎样把问题和段落变成可比较的向量
    link: /zh-cn/course/15-applications/retrieval-vectors
related: [paper-bge-m3, paper-latent-index, lab-latent-index, paper-bert, lab-answer-windows, lab-reading-room-retrieval, lab-notice-reranking, course-fusion-and-reranking]
sources:
  - title: BGE-small-zh-v1.5
    url: https://huggingface.co/BAAI/bge-small-zh-v1.5/tree/7999e1d3359715c523056ef9478215996d62a620
    version: 中文 small v1.5 配置、池化和模型卡
  - title: BGE-M3
    url: https://huggingface.co/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181
    version: 编码器、分词器与两个额外投影头
  - title: BGE-reranker-v2-m3
    url: https://huggingface.co/BAAI/bge-reranker-v2-m3/tree/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e
    version: 模型卡、配置与权重头
---

# BGE 家族，先给告示建索引还是逐对打分

阅览室每天收到不同的问题，墙上的六张告示却很少改变。如果把每张告示先交给模型，留下一份可检索的表示，下一位读者来时就只需处理新问题。若模型一定要同时读到问题和告示，问题一换，六对输入就全变了。选 BGE 家族里的模型，先看它要求你交进去的究竟是哪一种输入。

## 把一段话存成一行数

BGE-small-zh-v1.5 是一个中文检索编码器。固定配置有 4 层、8 个注意力头，隐藏宽度 512。句首特殊位置经过各层注意力，带上了同句其他词的信息。把这个位置的 512 个数取出来并做长度归一化，就可以把问题和告示的两个单位向量点乘。若资料库有 $M$ 张告示，先分别存好 $M$ 份表示，新问题只编码一次。随后仍要做向量查找，耗时取决于文档数、索引和候选深度。[中文 small 配置与用法](https://huggingface.co/BAAI/bge-small-zh-v1.5/blob/7999e1d3359715c523056ef9478215996d62a620/README.md) · [从分词到检索向量](/zh-cn/course/15-applications/retrieval-vectors)

在检索的早期工作里，研究者也把文档存成一行数。那一行来自整张词频表的分解。给新问题算坐标时，要用当初建索引的同一组轴。看[九份题名的计算](/zh-cn/papers/latent-index#fold-query)，再[改一次维数](/zh-cn/labs/latent-index#change-rank)，可以体会为什么做比较之前要把两边的表示规则核对清楚。

## M3 留下三份不同粒度的线索

BGE-M3 用 24 层、宽度 1024 的多语言编码器。它先得到每个输入位置的上下文向量，再从同一批向量取三种表示。整段向量适合先找语义接近的告示；词面权重保留实际出现的词元编号，便于查一个编号在哪些文档出现；逐词向量让问题中的不同部分分别在告示里寻找匹配。后两条各有自己的线性投影。模型卡标出最长 8192 个词元，部署时还要按实际配置安排截断和批大小。[模型卡](https://huggingface.co/BAAI/bge-m3/blob/5617a9f61b028005a4858fdac845db406aefb181/README.md) · [三种相关分的论文带读](/zh-cn/papers/bge-m3)

拿“补办丢失的蓝卡要带什么”试一次。D4 与问题共享“蓝”“卡”，词面分约 0.130；D5 写的是“蓝色借阅证遗失后，请带有照片的身份证明到一楼补领”，词面分约 0.107。在整段向量上，D5 得 0.721，高于 D4 的 0.671。先读告示内容，再看这两个排序，就能理解同一个模型的两路分数何以给出不同线索。[六张告示的交互实验](/zh-cn/labs/reading-room-retrieval)

## 名字里带 reranker 时，输入也变了

BGE-reranker-base 把问题与一张候选告示拼成一对，送入同一个编码器，最后用分类头给这一对打分。其配置为 12 层、隐藏宽度 768。v2-m3 重排器的编码器增到 24 层、宽度 1024，分类头最后一层的权重形状是 $1\times1024$，输出一个相关性分数。模型卡提供将分数送入 sigmoid 的选项，便于显示在 0 到 1 之间。分数转换保留排序；若要用 0.8 表示有八成把握，还需用本任务的标注查询检查校准。[base 配置](https://huggingface.co/BAAI/bge-reranker-base/blob/2cfc18c9415c912f9d8155881c133215df768a70/config.json) · [v2-m3 模型卡](https://huggingface.co/BAAI/bge-reranker-v2-m3/blob/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e/README.md)

把一张告示排到第一名后，读者还想知道哪几个字是取件码。此时需要给正文的各个位置打分，找出答案的起点和终点。可以用四个位置手算一遍，再把取件码移过阅读窗口的边界。[手算抽取式问答](/zh-cn/papers/bert) · [移动取件码的阅读窗口](/zh-cn/labs/answer-windows#move-window)

面对几十万条资料，可以先预算候选深度。若初检选出 20 张告示，就有 20 对输入需要联合打分，可以把它们组成批次。在此之前若只把 D4 交进来，重排器便没有机会读到说明补办材料的 D5。[候选融合与重排](/zh-cn/course/15-applications/fusion-and-reranking)

以四份手套和雨伞公告为例，问题和公告分别分词，再构成同一条输入。两款重排器都对这条输入的首位置打分。若截断后仅留下共享的登记前言，实际编号相同，就会得到相同的单条分数。可以核对哪些字还在输入里，再比较预算增加后的排名。[逐对输入与截断](/zh-cn/labs/notice-reranking)

<details class="check-question"><summary>六张告示预先编码好，换三个问题以后要重新算几份文档向量？</summary>

文档、编码规则和模型版本相同，各告示原有的表示可以复用。三个问题各自需要一份查询表示。

</details>

<details class="check-question"><summary>为什么 M3 的逐词向量比整段向量占用更多存储？</summary>

整段只保留一个向量。逐词表示为多个输入位置各留一个向量，存储量随保留的词元数增加。

</details>

<details class="check-question"><summary>reranker 输出的一个数能当作这张告示的永久向量吗？</summary>

它记录的是当前问题与告示这一对的相关分。换成别的问题，告示需要与新问题一起经过模型。

</details>

若重排把正确段落推到了第一名，回答却还引用旧版本，错在什么地方？沿[一道题的证据链](/zh-cn/labs/assistant-research#_3-沿着证据链检查一题)从最后一句话倒查，依次对齐引用编号、传给模型的片段和排序结果，找到版本最早发生变化的一步。
