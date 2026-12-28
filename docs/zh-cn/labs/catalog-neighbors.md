---
id: lab-catalog-neighbors
title: 书架近邻实验，删掉哪张练习卡会改变答案
description: 按词集合的相似度移除练习卡，保留八张考核卡，从单题邻居追查两组分母与总分。
kind: lab
part: 数据、训练与评测
hardware: 浏览器或 Python 3.10+ 标准库，CPU
order: 341
sourceChecked: 2026-11-14
code: labs/182-catalog-neighbors
prerequisites:
  - id: course-data-cleaning-dedup
    title: 清洗与去重
    link: /zh-cn/course/08-data-pretraining/data-cleaning-dedup
related: [paper-phi-textbooks, model-microsoft-phi, course-evaluation-contamination]
sources:
  - title: Textbooks Are All You Need
    url: https://arxiv.org/pdf/2306.11644v2#page=13
    version: 第 5.2 节，原始实验的两组考核题
---

<script setup>
import CatalogNeighbors from '../../.vitepress/theme/components/CatalogNeighbors.vue'
</script>

# 书架近邻实验，删掉哪张练习卡会改变答案

卡 E04 写着“车站、折页、路线、时刻”。遮住架名，从九张有标签的练习卡里挑最像的一张，照着它的架名作答。阈值先设为 3/5，展开练习库，看看 E04 原本借用了哪张卡。再看那张卡为什么被移除了。

<CatalogNeighbors />

## 先认出谁和谁相似

词的顺序在这个实验里没有作用。两个集合都出现的词有几个？合并去重后总共有几个？用前者除以后者就得到 Jaccard 相似度。换成 E02，它与 T03 的共同词是曲谱、合唱、分声部，合并后一共有五个词。$3/5$ 恰好达到阈值，T03 因此进入全库移除清单。同一张练习卡即使被多张考核卡匹配到，也只删一次。

E04 与 T02 共用“车站、折页”，六个不同的词里占两个，得 $2/6=1/3$，低于 3/5。可它仍然借用 T02 作答，因为挑答案时选的是库里最像的一张。切换到 E07，你会发现 E07 与 T02 共用三个词，恰好够到阈值。T02 被 E07 匹配并移除，于是 E04 的答案也变了。并列时程序固定取编号最小的一张。这个次序也属于实验条件。[论文里的相似组与非相似组](/zh-cn/papers/phi-textbooks)

## 分组固定在哪一步

先用完整库把八张考核卡分成有近邻、无近邻两组，再固定这两组分别打分。在阈值 3/5，有近邻的五张从答对四张变成三张，无近邻的三张从三张全对变成一张对。两组合在一起是 $7/8$ 变成 $4/8$。如果用两个子组比率的简单平均代替总体，每个小组就会得到相同的权重，分母会悄悄改变。

换到阈值 1，只会移除与某道考核题完全同词的练习卡。阈值 0 则连交集为空的配对都达标，九张练习卡全部移除。此时八张考核卡都归入“原库有近邻”；另一组没有题可以计算准确率。屏幕上保留这个空组，方便核对分母。[哪些重合会影响对成绩的解释](/zh-cn/course/14-evaluation-reliability/test-contamination)

## 从减了三分追到三张卡 {#which-cards}

把阈值设为 3/5。先选 E07，它让 T02 离开了书架，自己改借另一张地图架的卡，前后都没答对。再查 E04，它从地图架改选乐谱架，丢了一分。按同样办法逐张查，另外两张丢分的是 E06 和 E08。有了八张卡的两次答案，就能数出四张一直对、三张对变错、零张错变对、一张一直错。

试把阈值调成 0。E07 现在交空答案，依然答错。架名从“地图架”变成空，**答案变了，对错没变**。回看 [Phi 的配对问题](/zh-cn/papers/phi-textbooks#paired-passes)，那里的滑块只计算对错翻转。

## 下载和复算

[下载书架近邻 CPU 实验包](/labs/catalog-neighbors/catalog-neighbors.zip)。解压并进入 catalog-neighbors 目录，在终端运行：

~~~sh
python -X utf8 run.py --threshold 3/5
python -X utf8 run.py --threshold 1
python -X utf8 check.py
~~~

前两条逐张输出移除前后的答案和所属组。第三条把每个不同词对应到一个二进制位，用位运算独立复算交集、并集和最相似的卡。下拉框里的 15 个阈值覆盖了实际相似度的每个分界和相邻分界的中点。读 Phi 报告时要换回作者的方法：那里比较的是代码语义与语法结构，删练习后重新训练语言模型。这里重建的是原创卡片的检索库。[Phi 家族与训练材料](/zh-cn/models/microsoft-phi)

<details class="check-question"><summary>近邻阈值等于 3/5 时，恰好 3/5 的卡会被删吗？</summary>

会。判断条件使用“大于或等于”，所以分界点本身也要检查。

</details>

<details class="check-question"><summary>删减后的库为空，是把八道题从考试里删了吗？</summary>

八道题仍要交卷，每题都交空答案，因此总体是 0/8。

</details>

<details class="check-question"><summary>为什么无近邻组的得分也会下降？</summary>

一个低于阈值的邻居依然可能是最好用的参考。它被另一道题匹配并移除时，原先依赖它的题只能改找别的参考。

</details>
