---
id: paper-codestral-embed
title: 带读 Codestral Embed，一张检索图怎样算分
description: 从图例、存储分母和六类任务，还原代码检索发布文的比较条件，再读到 Notebook 主循环结束的那一行。
kind: paper
part: 代码检索与评测
originalTitle: Codestral Embed
originalUrl: https://mistral.ai/news/codestral-embed/
order: 314
sourceChecked: 2026-12-11
code: labs/173-code-file-retrieval
prerequisites:
  - id: course-retrieval-answer-evaluation
    title: 这次错误发生在检索，还是发生在回答
    link: /zh-cn/course/15-applications/retrieval-answer-evaluation
related: [model-codestral-embed, lab-code-file-retrieval, course-retrieval-vectors]
sources:
  - title: Codestral Embed 发布文与检索图
    version: 2025-05-28
    url: https://mistral.ai/news/codestral-embed/
  - title: Code Embeddings 接口文档
    version: 2026-12-11 重核输出类型、默认维数 1536、示例 1553 与上限 3072
    url: https://docs.mistral.ai/inference/embeddings/code-embeddings
  - title: 官方代码检索 Notebook
    version: 固定 b37f7eb
    url: https://github.com/mistralai/cookbook/blob/b37f7ebfd08bcc326ad86622585c39648490e9b9/mistral/embeddings/code_embedding.ipynb
---

# 带读 Codestral Embed，一张检索图怎样算分

发布图里一枚橙色方块写着“256, int8”，另一枚橙色三角也写着 256。为什么它们在横轴上离得那么远？先遮住纵轴。每个方块坐标占一字节，每个三角坐标只占一位，同为 256 维，原始载荷已经差了八倍。[对照发布图](https://mistral.ai/news/codestral-embed/)

## 先读横轴，再问谁排在前十

横轴是相对存储，使用对数刻度。用最右侧 3072 维 float32 的 12288 字节作参照，256 维 int8 占 $256/12288=1/48$，按位打包占 $32/12288=1/384$。纵轴标的是 NDCG@10，它奖励把相关项放在靠前的位置。颜色区分模型，点形区分格式，读某个点时需一起记下模型、维数、精度和任务范围。[家族页里的格式换算](/zh-cn/models/codestral-embed)

如果有两个相关文件，第一个排第一，第二个落到第十一，后者在前十的分数里没有贡献。若它排第二，就能得到折扣后的增益。即使两份相关文件都进了前十，它们占的是哪两个名次，也会影响得分。先在手里只有五份文件时试一次。[改变小票文件的排名](/zh-cn/labs/code-file-retrieval)

### 相关文件换位，一定会扣分吗 {#equal-gain}

给小票实验里的两份相关文件各贴一颗星，其余文件不贴。假设只看前三名，第一、第三名有星。第一名得 1 分，第三名得 $1/\log_2(4)=0.5$ 分。交换这两份有星的文件，总分还是 1.5。要是把第三名换到第二名，才会多得约 0.131 分。

本题最好的排法是让两颗星都排在最前面，得 $1+1/\log_2(3)$ 分。拿刚才的 1.5 除以这个理想分数，得到 NDCG@3 约 0.920。这三种排法的 Recall@3 都是 2/2。这里用的是实验里的二值标签，计算发布图时还要换回相应任务的标注和前十名的截断位置。

## 十二个基准怎样合成一个数

发布文末表中，SWE-Bench Lite 的任务是根据问题描述找出补丁涉及的文件。其余基准还包括由说明找函数、由问题找 SQL、由编程题找解答。发布方先算各类平均，再对六个类别等权平均。如数据科学类只有一个基准，它占最终均值的六分之一；算法题类有四个，它们合计也占六分之一。若直接把十二个基准等权相加，算法题就会变成数据科学的四倍权重。文件命中以后，补丁能否通过测试还得另行评估。[基准明细表](https://mistral.ai/news/codestral-embed/)

把每个基准的一分折成总分来检查。DS 1000 单独一类，提高一分，总分增加 $1/6$ 分。MBPP+ 在四项算法题里只占一席，提高一分，总分只增加 $1/24$ 分。再把“该改的文件找到了吗”换成“改完能通过吗”，还要换一道计分题。可以接着看 [Devstral 的两种抽题方法](/zh-cn/papers/devstral-agents#sampling-unit)。

## 一格输出里的 1.000 究竟覆盖几道题

打开配套 Notebook，先看默认参数和循环结尾。示例从 33 个候选仓库结构起步，只保留非空 Python 文件。它对归一化向量做内积搜索，先取至多 100 个片段，再按文件取最高分，返回前五份。若某份文件全是负分，源码的零初值会把其最高分抬到零。若前 100 段都属于一份长文件，后续归并也找不出其余文件。[固定代码检索 Notebook](https://github.com/mistralai/cookbook/blob/b37f7ebfd08bcc326ad86622585c39648490e9b9/mistral/embeddings/code_embedding.ipynb)

主循环会跳过缺标签或缺语料的实例，在首个实际计分的实例之后遇到 break。保存的例子只有一份相关文件，前五名包含了它，所以该例 Recall@5 为 1。另一个单元格嵌着三根柱，不切块为 44.8，3K 字符、1K 重叠为 81.0，图上纵轴只写了 Retrieval Quality。要声称复现这根柱，还需要完整的样本清单、指标定义和同条件的运行结果。[固定图与主循环](https://github.com/mistralai/cookbook/blob/b37f7ebfd08bcc326ad86622585c39648490e9b9/mistral/embeddings/code_embedding.ipynb)

<details class="check-question"><summary>两种表示都为 256 维，int8 的载荷是按位打包的几倍？</summary>

八倍。每维八位与每维一位相除即可，不能只对比维数。

</details>

<details class="check-question"><summary>算法题类的四个基准各提高一分，另外五类都不变，六类宏平均提高多少？</summary>

算法题类自身的均分提高一分，最后六类等权，整体提高六分之一分。

</details>

<details class="check-question"><summary>示例打印 Average Recall@5 等于 1，可以说 33 个实例全命中吗？</summary>

沿循环看实际写入的结果。它在首个计分实例就退出，保存的平均只覆盖该例。

</details>
