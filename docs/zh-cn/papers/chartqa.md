---
id: paper-chartqa
title: 带读 ChartQA，答对 47 能说明读对了哪一格吗
description: 对照图 1、表 2 和评测段落，从折线差值、堆叠条形的同值格与 2500 条测试问题，追查图像、数据表和判分单位。
kind: paper
part: 图表问答与视觉证据
order: 374
originalTitle: "ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning"
originalUrl: https://aclanthology.org/2022.findings-acl.177/
sourceChecked: 2026-12-10
prerequisites:
  - id: course-visual-evidence-evaluation
    title: 回答依据落在哪里
    link: /zh-cn/course/16-multimodal/visual-evidence-evaluation
related:
  - model-claude-vision
  - lab-shelf-chart
  - course-data-splits-generalization
sources:
  - title: ChartQA 原论文
    url: https://aclanthology.org/2022.findings-acl.177/
    version: Findings of ACL 2022，图 1、表 2–4、第 5.1 节
  - title: ChartQA 作者仓库
    url: https://github.com/vis-nlp/ChartQA/tree/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test
    version: 044eabfc，两份测试 JSON、两幅原图及对应 CSV
---

# 带读 ChartQA，答对 47 能说明读对了哪一格吗

看一幅门店数量图，有人问“2020 年西欧有几家？”答“47”就与参考答案完全相同。可同一年的北美也是 47。一个只看答案字符串的评分器，怎样知道你认对了图例？先保留这个疑问，再看这套题是怎么出的。[作者仓库的门店图](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/png/multi_col_803.png)

## 图 1 的两道题，各要读几条线？

论文首页画了两条随年份变化的折线。一问两种意见差距最大的是哪一年。先按同一年份配对，再取两个纵坐标之差的绝对值，最后返回使差值最大的年份。另一问橙线的峰值是多少。此时图例或颜色选线，比较的是同一条线在不同年份的高度，最后交出的答案是数值。图 1 的参考答案分别是 2015 和 87。用一列数字和年份的表也可以计算第一问；第二问还需要知道“橙色”对应哪一列。[原论文图 1](https://aclanthology.org/2022.findings-acl.177.pdf#page=1)

第 4 页说明了机器出题部分怎样从人工撰写的图表摘要中先抽取候选答案，再生成问题。作者用数据表筛掉一部分不合适的问题，并对机器出题的测试集做了人工清理。表 4 的 43.0% 指 300 道随机抽取的**人工问题**中，按作者分类属于组合推理的比例。它的分母和模型测试得分的分母是两回事。[表 4 与数据构造](https://aclanthology.org/2022.findings-acl.177.pdf#page=4)

## 2,500 个问题对应多少图文件？ {#questions-and-images}

表 2 将人工问题记作 H，将根据摘要生成的问题记作 M。两部分测试集各有 1,250 问，对应 625 和 987 张图。直接把两行图数相加，会得到 1,612。回到固定仓库按图文件名取交集，两份清单有 103 个名字相同，合并后得到 $625+987-103=1{,}509$ 个不同文件名。人工部分每幅图恰有两问，机器部分最多一图五问。[原论文表 2](https://aclanthology.org/2022.findings-acl.177.pdf#page=4) · [两份测试集](https://github.com/vis-nlp/ChartQA/tree/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test)

如果评价的是“随机抽一道题答对的机会”，就按题平均。若评价“随机抽一张图，再在该图的题目中抽一道”，就先在图内平均，再把各图的均值等权平均。对一张有五问的图，前一种做法会让它贡献五次。比较两个系统时，还应保留它们在同一题上的配对，以及这些题来自哪幅图。不同文件名也不能直接证明两张图在内容上相互独立。

## 误差 5% 应该乘哪个数？ {#five-percent-of-what}

先用一幅有 14 根横条的食品价格指数图来算。羊肉一栏为 103.7，玉米为 103.13，二者相差 0.57 个指数点。对应问题要的是这个**差值**。论文第 5.1 节为数值答案允许相对于金标 5% 的误差，非数值答案要求精确匹配。因此这里的 5% 应乘 0.57，得到 0.0285。报 0.59 在范围内，报 0.60 则超出；若误用羊肉的指数作分母，这道小差值题几乎失去了区分度。[食品原图](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/png/41699051005347.png) · [对应数据表](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/tables/41699051005347.csv) · [原论文第 5.1 节](https://aclanthology.org/2022.findings-acl.177.pdf#page=7)

门店图还多一层难处。横轴先定到 2020 年，再按图例选到西欧的蓝色段；位于它上方的北美段也是 47。哪怕将容差收紧为零，错读北美仍能拿满分。要检验所用证据，可以让答题者给出指向那一段的点，再只改一个地区的数据重问一次。试一试[只改早班归还量](../labs/shelf-chart#change-one-bar)时，同样的现象会怎样暴露。[门店原始数据表](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/tables/multi_col_803.csv)

[Claude 3 与 3.5 Sonnet 的视觉表](../models/claude-vision#june-chart-score)引用了图表问答的宽松准确率。比较发布成绩可以从这些规则出发；要分析具体型号错读了多少图例，还需要它在相同问题上的实际作答和证据位置。

复核代码时还会遇到第三种情况。作者仓库里 VL-T5 训练器的一条验证路径会把提交与参考都转成字符串、去掉首尾空白，再判断两者是否相同。因此，参考是 0.57、提交是 0.59 时，这条代码判错，按论文给出的 5% 数值规则则判对。代码还按实际收到的题号计分；要对完整题集报告结果，需先核对提交是否齐全。核读一份结果时，应追到它实际调用的入口。[固定的验证调用](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/Models/VL-T5/src/vqa.py#L369-L379) · [字符串比较](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/Models/VL-T5/src/vqa_data.py#L619-L632)
