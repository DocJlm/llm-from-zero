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

<script setup>
import ChartDenominators from '../../.vitepress/theme/components/ChartDenominators.vue'
</script>

# 带读 ChartQA，答对 47 能说明读对了哪一格吗

看一幅门店数量图，有人问“2020 年西欧有几家？”答“47”就与参考答案完全相同。可同一年的北美也是 47。一个只看答案字符串的评分器，怎样知道你认对了图例？先保留这个疑问，再看这套题是怎么出的。[作者仓库的门店图](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/png/multi_col_803.png)

## 图 1 的两道题，各要读几条线？

论文首页画了两条随年份变化的折线。一问两种意见差距最大的是哪一年。先按同一年份配对，再取两个纵坐标之差的绝对值，最后返回使差值最大的年份。另一问橙线的峰值是多少。此时图例或颜色选线，比较的是同一条线在不同年份的高度，最后交出的答案是数值。图 1 的参考答案分别是 2015 和 87。用一列数字和年份的表也可以计算第一问；第二问还需要知道“橙色”对应哪一列。[原论文图 1](https://aclanthology.org/2022.findings-acl.177.pdf#page=1)

第 4 页说明了机器出题部分怎样从人工撰写的图表摘要中先抽取候选答案，再生成问题。作者用数据表筛掉一部分不合适的问题，并对机器出题的测试集做了人工清理。表 4 的 43.0% 指 300 道随机抽取的**人工问题**中，按作者分类属于组合推理的比例。它的分母和模型测试得分的分母是两回事。[表 4 与数据构造](https://aclanthology.org/2022.findings-acl.177.pdf#page=4)

## 2,500 个问题对应多少图文件？ {#questions-and-images}

表 2 将人工问题记作 H，将根据摘要生成的问题记作 M。两部分测试集各有 1,250 问，对应 625 和 987 张图。直接把两行图数相加，会得到 1,612。回到固定仓库按图文件名取交集，两份清单有 103 个名字相同，合并后得到 $625+987-103=1{,}509$ 个不同文件名。人工部分每幅图恰有两问，机器部分最多一图五问。[原论文表 2](https://aclanthology.org/2022.findings-acl.177.pdf#page=4) · [两份测试集](https://github.com/vis-nlp/ChartQA/tree/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test)

如果评价的是“随机抽一道题答对的机会”，就按题平均。若评价“随机抽一张图，再在该图的题目中抽一道”，就先在图内平均，再把各图的均值等权平均。对一张有五问的图，前一种做法会让它贡献五次。比较两个系统时，还应保留它们在同一题上的配对，以及这些题来自哪幅图。不同文件名也不能直接证明两张图在内容上相互独立。

## 同一份答卷，为什么能差十八个百分点？ {#one-chart-one-vote}

把两份测试文件放在一起，不先删行。按图文件名分组后，恰好只有一行的图有 687 幅，恰好有两行的也有 687 幅。假设一位答题者只在前一组答对，另一位只在后一组答对。他们各读对了同样多的图，按题计分还会打平吗？

下面的分组大小来自原始文件。哪些答对由你指定。为了一眼看清权重，这里让一幅图下的题一起对或一起错。

<ChartDenominators />

<details class="check-question"><summary>只勾一行和只勾两行，哪一项恰好翻倍？</summary>

只有一行的 687 幅图给出 687 条记录，按原始行算是 $687/2500=27.48\%$。每图两行的 687 幅图贡献 1,374 条，按原始行算是 54.96%。按图等权时，两组都是 $687/1509\approx45.53\%$。

若一幅图的题有对有错，就先算这幅图的正确比例。比如两题只对一题，该图给总和贡献 0.5。最后用所有图的贡献之和除以图数。不能见到一题答对就给整幅图一分。

</details>

<details class="check-question"><summary>18.05 个百分点是碰巧选出来的，还是一个上限？</summary>

令每幅图的正确比例为 $s_i$，原始行数为 $n_i$。按图平均减去按行平均，结果为

$$
\sum_{i=1}^{1509}\left(\frac{1}{1509}-\frac{n_i}{2500}\right)s_i.
$$

只有 $n_i=1$ 时，括号中的数为正。要把总差推到最大，就让每个正系数乘 1，负系数乘 0。刚好是只答对一行图的情形，结果约为 18.05 个百分点。按“反选”，差距大小不变，方向相反。这个界限针对固定清单、没有漏交、每行只有对错两种分数的两种平均方法。没有据此推断某个已发布模型会相差这么多。

</details>

### 同一幅图出现五次，就一定有五个不同问题吗？ {#identical-rows}

在[机器出题的固定清单](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/test_augmented.json)中，从零开始看下标 521 到 525。它们的图文件名都是 `two_col_42664.png`，题目文字与参考答案也逐字相同。两份清单共有六组完全相同的记录各出现两次，另有这一组出现五次。比较只用文件名、原问题和原答案三个字段，不改大小写、标点或空格。

<details class="check-question"><summary>为什么合并后是 2,490 行？只勾五行图时又该怎样算？</summary>

每组要留一个代表。六对各少一行，五连行少四行，剩下 $2500-6-4=2490$ 行。七幅各有五行的图原来贡献 35 行。其中六幅是人工部分各两行、机器部分各三行，剩下那幅就是五条相同的记录。只给这七幅图计正确，合并后贡献 31 行。所以三项依次是 35/2500、7/1509 和 31/2490。

第三个数字用来检查结果对重复行有多敏感。正式复核原始成绩时要保留原始行数。若同一题独立生成了多次回答，合并时还要说明究竟保留哪次、是否先平均。本练习同一幅图下的判断相同，所以没有挑选答案的问题。

</details>

下载[计分与编号复算包](/labs/answer-units/answer-units.zip)，打开解压后的 `answer-units` 目录。在终端运行下列命令，查看只勾五行图时各项的分子、分母。把 `5` 改成 `1,5` 可以同时选两组。

~~~bash
python -B -S -X utf8 labs/180-card-ballots/answer_units.py charts --sizes 5
~~~

默认按已保存的分组汇总。加 `--fetch` 会下载并核对两份原始 JSON，再重建全部分组。之后用 `--replay` 可以断网复核。去掉 `--sizes 5`，在 `repeat_locations` 中就能查到七组重复行的下标。

## 误差 5% 应该乘哪个数？ {#five-percent-of-what}

先用一幅有 14 根横条的食品价格指数图来算。羊肉一栏为 103.7，玉米为 103.13，二者相差 0.57 个指数点。对应问题要的是这个**差值**。论文第 5.1 节为数值答案允许相对于金标 5% 的误差，非数值答案要求精确匹配。因此这里的 5% 应乘 0.57，得到 0.0285。报 0.59 在范围内，报 0.60 则超出；若误用羊肉的指数作分母，这道小差值题几乎失去了区分度。[食品原图](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/png/41699051005347.png) · [对应数据表](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/tables/41699051005347.csv) · [原论文第 5.1 节](https://aclanthology.org/2022.findings-acl.177.pdf#page=7)

门店图还多一层难处。横轴先定到 2020 年，再按图例选到西欧的蓝色段；位于它上方的北美段也是 47。哪怕将容差收紧为零，错读北美仍能拿满分。要检验所用证据，可以让答题者给出指向那一段的点，再只改一个地区的数据重问一次。试一试[只改早班归还量](../labs/shelf-chart#change-one-bar)时，同样的现象会怎样暴露。[门店原始数据表](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/ChartQA%20Dataset/test/tables/multi_col_803.csv)

[Claude 3 与 3.5 Sonnet 的视觉表](../models/claude-vision#june-chart-score)引用了图表问答的宽松准确率。比较发布成绩可以从这些规则出发；要分析具体型号错读了多少图例，还需要它在相同问题上的实际作答和证据位置。

复核代码时还会遇到第三种情况。作者仓库里 VL-T5 训练器的一条验证路径会把提交与参考都转成字符串、去掉首尾空白，再判断两者是否相同。因此，参考是 0.57、提交是 0.59 时，这条代码判错，按论文给出的 5% 数值规则则判对。代码还按实际收到的题号计分；要对完整题集报告结果，需先核对提交是否齐全。核读一份结果时，应追到它实际调用的入口。[固定的验证调用](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/Models/VL-T5/src/vqa.py#L369-L379) · [字符串比较](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/Models/VL-T5/src/vqa_data.py#L619-L632)
