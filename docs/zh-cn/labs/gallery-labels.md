---
id: lab-gallery-labels
title: 展签判定实验，漏报的年份在哪里
description: 检查六张展签的原文与标签，切换问题、阈值和等号，逐卡追踪命中、误报、漏报及 F1。
kind: lab
part: 分类评测与阈值
hardware: CPU，Python 标准库。单卡与多卡推理评测设计见实验包。
order: 318
sourceChecked: 2026-11-14
code: labs/174-gallery-labels
prerequisites:
  - id: course-calibrating-confidence
    title: 说“有九成把握”真的有九成吗
    link: /zh-cn/course/14-evaluation-reliability/calibrating-confidence
related: [model-shieldstral, paper-shieldstral, course-evaluating-refusal-and-instruction-boundaries]
sources:
  - title: Shieldstral 报告
    url: https://arxiv.org/html/2607.25857v2
    version: arXiv v2，2026-08-04
  - title: Shieldstral 模型卡与打分示例
    url: https://huggingface.co/mistralai/Shieldstral-1.0-3B/blob/003ec7e2b0bab5f0e6307edbaf186fa5822b76f5/README.md
    version: 固定 003ec7e
  - title: Mistral Moderation 发布文
    url: https://mistral.ai/news/mistral-moderation/
    version: 2024-11-07
---

<script setup>
import GalleryLabelLab from '../../.vitepress/theme/components/GalleryLabelLab.vue'
</script>

# 展签判定实验，漏报的年份在哪里

小钟卡片上写“2010 年入藏”。如果馆里要求补齐所有藏品的**制作年份**，这张卡能交差吗？先读六张展签，再比较人工标签和程序给出的判断。这里的原始分都是手写的，目的是让每一步都能复算。

<GalleryLabelLab />

## 找出错的两张

先选“制作年份”、阈值 0.5、等于时判否。E 的得分约为 0.731，程序报“是”，可原文只有入藏年份，这是一张误报。F 明明写着制作于 1890 年，两项原始分却相等，得分 0.5，程序报“否”，这是一张漏报。其余四张中，A、C 是命中，B、D 是正确排除。于是六张卡得到 $TP=2,FP=1,FN=1,TN=2$。[分数怎样从两项原始分得到](/zh-cn/models/shieldstral)

现在把等于阈值的情况改为判“是”。F 从漏报移到命中，E 仍然误报。精确率要看交出的四张阳性卡有几张真的符合要求，得 $3/4$；召回率要看三张真正给了年份的卡找回多少，得 $3/3$。F1 的分子是两倍命中数，分母再加上误报与漏报，这次为 $6/7$。换问“现在的展厅”时，请先按新问题重读 E 与 F 的文字。

## 一张都没报“是”，怎样写分母

把阈值升到 0.95，没有一张达到它。人工标出的三张正例仍在，召回率为 0/3；精确率则是 0/0，页面显示“未定义”。公式 $2TP/(2TP+FP+FN)$ 在这个例子里仍有正分母，F1 为零。若系统评的是拒答、分类或校对，每次都要记清楚“是”对应哪个事件，才能解释这样的结果。[报告如何分开评测任务](/zh-cn/papers/shieldstral)

## 两柜的 F1 都没变，为什么全馆变了 {#pool-counts}

展开上面“分成两柜，再合并计数”。两柜各有三张，A、C、F 柜都写了制作年份，B、D、E 柜都没写。用两个按钮来回切换，等于阈值时都判“是”。盯住 D 卡，它的制作年份待考，得分约为 0.269。

| 制作年份阈值 | A、C、F 柜 F1 | B、D、E 柜 F1 | 合并六张的 F1 |
| --- | ---: | ---: | ---: |
| 0.25 | 6/6 | 0/2 | 6/8 |
| 0.5 | 6/6 | 0/1 | 6/7 |

阈值升到 0.5，D 从误报变为正确排除，E 仍误报。第二柜没有命中，两次 F1 都为零，但分母从 2 变成 1。若只留下“两柜各三张，F1 分别是 1 和 0”，就区分不了这两行。合并时可以把各柜的 $2TP$ 相加，再除以各柜 $2TP+FP+FN$ 的和。

再用顶部选项把阈值提到 0.95。第二柜既无真正例，也没有报“是”，F1 成了 0/0。全馆还有三张漏报，仍能算出 0/3。看[报告里的三个图像基准](/zh-cn/papers/shieldstral#dataset-f1)时，也要先问有没有保留这些计数。

## 下载后逐卡复算

[下载展签判定 CPU 实验包](/labs/gallery-labels/gallery-labels.zip)。解压后进入 gallery-labels 目录。运行前两条命令，比较输出中 F 卡的 predicted 字段和最后的四项计数。最后一条用集合运算复核所有组合。

~~~sh
python -B run.py --question made --threshold 0.5
python -B run.py --question made --threshold 0.5 --include-equal
python -B check.py
~~~

如果换成真实模型，请保留每件展品的编号、问法、参考标签、分数与判定规则。把同一件展品的不同改写放在同一数据分组，选阈值和最终测试使用不同分组。多卡可分头算分，汇总时先合并计数。单卡和多卡的对照步骤见包内 README。

<details class="check-question"><summary>E 卡说 2010 年入藏，为什么在制作年份这题可成为误报？</summary>

问的是何时制作。入藏时间没有回答它，系统若报“是”就是误报。

</details>

<details class="check-question"><summary>把相等时的判定从否改为是，所有分数都要重算吗？</summary>

分数与人工标签都可以沿用。只有正好等于阈值的卡需要改判并更新计数。

</details>

<details class="check-question"><summary>阈值为 0.95 时为什么精确率未定义，召回率却为零？</summary>

精确率的分母是报阳性的卡数，本例为零。召回率的分母是人工正例数，本例有三张。

</details>
