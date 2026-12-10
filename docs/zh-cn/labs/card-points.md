---
id: lab-card-points
title: 三张卡都数到了，为什么还有一张没指到
description: 在两张原创 PNG 上切换八份答卷，从实际像素、距离配对与区域命中复算精确率、召回率和 F1。
kind: lab
part: 视觉定位与计数
order: 380
hardware: CPU 和 Pillow 可复算全部设定答卷，单卡生成与多卡对照另有实验设计。
code: labs/194-card-points
sourceChecked: 2026-12-10
prerequisites:
  - id: course-visual-evidence-evaluation
    title: 给视觉回答找依据
    link: /zh-cn/course/16-multimodal/visual-evidence-evaluation
related:
  - model-molmo-grounding
  - paper-molmo-pixmo
  - lab-shelf-chart
sources:
  - title: Molmo PointingEval
    url: https://github.com/allenai/molmo/blob/793fa387edfd6fd0f5b21eb8e0a7620a1f3799e1/olmo/eval/evaluators.py#L418-L473
    version: 初代固定的点到中心距离、逐对象掩码与无目标情形。两张图及八份答卷为本书原创。
---

<script setup>
import CardPoints from '../../.vitepress/theme/components/CardPoints.vue'
</script>

# 三张卡都数到了，为什么还有一张没指到

图上有三张青色卡。预测者提交三个点，前两个都压在左上那张卡里，第三个点在左下。现在遮住分数，先回答两个问题：提交的点里有几个能各自配上一张卡？三张不同的卡里又有几张被找到？

## 重复点到了哪一张？ {#inspect-three-points}

<CardPoints />

默认答卷中的第二点在 (58, 24)。这确实是一个青色像素。可是把第一点配给 A 后，第二点与右上角的 B 配对时，坐标仍在 A 里面。这对不算命中。选“漏掉右上角”会移除第二点。剩下两点都指对，精确率变为 100%；三个目标仍只找到两个，召回率约为 66.7%。F1 是两率的调和平均，这时 $2\times1\times(2/3)/(1+2/3)=0.8$。

再试“第二点写成横向 100%”。原图宽 200，列从 0 到 199 编号。按这里的坐标约定，100% 会换成 200，已经到了最右一列之外。把图在手机上缩小显示，也不会改变原始像素坐标。[坐标是怎样解出来的](../models/molmo-grounding#image-to-point)

## 空桌面上该怎样给分？ {#empty-table}

选择“空桌面，回答没有”。这时没有参考对象，也没有预测点，平常的除法会出现零分母。固定的 Molmo 指点评分器为此单独约定，两边都空时三项都记 1；若还报出一个点，三项都记 0。有三张卡时只提交数字“三”，则没有可核的位置，三项都为 0。这些是逐图指点规则。若任务只问“有几张”，就应另记数量得分。[论文中两种任务的区别](../papers/molmo-pixmo#match-before-mask)

## 从 PNG 重新算一次 {#read-the-card-pixels}

下载[两张原图与计分程序](/labs/card-points/card-points.zip)。进入 `card-points/labs/194-card-points`，在装有 Pillow 的 Python 环境运行：

~~~bash
python -B score_cards.py
~~~

它从每个参考中心出发，在 PNG 中向上下左右寻找连通的同色像素，得到三张卡各自占据的区域。然后对这张小图穷举距离总和最小的一对一配对，最后检查预测点落进哪个区域。输出中的 `pairs` 是配上的组合，`hits` 只留下确实命中的组合，编号从零开始。试着把 `scene.json` 里重复答卷的第二个横坐标从 29 改为 66，再运行一次。三点会各自命中一张卡。

如果要测模型，保留相同原图，另存真实生成文本和解析出的点，并记下切图、分辨率、版本和无效返回。单卡先走通原图到原坐标的变换；多卡把相同题集分给各设备，汇总时按图像编号排回原序。把设备数、每卡样本数与是否产生漏题一起记录。[另一份图表的取证点实验](./shelf-chart#change-one-bar)
