---
id: lab-shelf-chart
title: 图表读数实验，答对数字还要指对条形
description: 从原创归还册数图的 RGB 像素中读取长度和取数点，比较读对晚班、只看上方和读错图例三种规则。
kind: lab
part: 多模态证据与图表评测
order: 375
code: labs/192-chart-evidence
hardware: CPU 读图使用 Python 与 Pillow。将同一协议用于视觉模型时，单卡及多卡另有测量设计。
sourceChecked: 2026-12-10
prerequisites:
  - id: course-visual-evidence-evaluation
    title: 对照应变化与应保持的图像证据
    link: /zh-cn/course/16-multimodal/visual-evidence-evaluation
related:
  - paper-chartqa
  - model-claude-vision
  - course-image-resolution-and-documents
sources:
  - title: ChartQA
    url: https://aclanthology.org/2022.findings-acl.177/
    version: 第 5.1 节的数值容差；以下图像、任务和取证位置均为本书原创
---

<script setup>
import ShelfChartEvidence from '../../.vitepress/theme/components/ShelfChartEvidence.vue'
</script>

# 图表读数实验，答对数字还要指对条形

图书室有 A、B 两架书。每次交班，值班员分别登记早班 AM 和晚班 PM 的归还册数。问题始终是同一句：**B 架晚班归还了多少册？** 答题者要交一个数字，还要用一个点指出它从哪里读数。

## 只改一根条，哪种读法会跟着变？ {#change-one-bar}

先看“两班都是 20 册”。选“按早班图例取数”，观察圆圈在哪根条上，以及判分给了什么结果。再把册数改成“早班多 4 册”，保留读法。若只记了先前那次完全相同的数字，就看不出它依赖了早班。把取数方法换成“总取 B 架上方条”，再交换上下顺序，看看这次圈中的班次。

<ShelfChartEvidence />

圆圈的位置来自图像读数程序。它先在图例方块中心取得颜色，再从 B 架两条横条的左端沿中心线向右数连续同色的像素。图上每册宽 10 像素，200 个连续像素就是 20 册，程序把最后一个同色像素作为取证点。只看上方的规则跳过了图例选择。图像布局、比例尺和 B 架的位置已给定，三种规则都没有读取制图时的册数表。

## 同样的二十张图，有四种成绩

设计先固定五种数值状态：两班相同，只让晚班增加 1 或 4，再只让早班增加 1 或 4。每种状态各有两种上下次序、两种颜色分配，得到 20 张 PNG。下面每个格子都以 20 张为分母。

| 取数方法 | 数字完全正确 | 数值误差在 5% 内 | 点在晚班条形内 | 数字和点同时正确 |
| --- | ---: | ---: | ---: | ---: |
| 按晚班图例 | 20 | 20 | 20 | 20 |
| 总取 B 架上方条 | 12 | 16 | 10 | 10 |
| 按早班图例 | 4 | 12 | 0 | 0 |

为什么最后一行有三个不同的数？原先两班同值的四张图让早班读法精确命中四次。再算上两种相差一册的状态，误差都在 5% 以内，又添八次。但早班条与晚班条从不重叠，证据点始终落在错误的条上。

判数值时，对本实验的正整数金标 $g$ 和读数 $p$，程序用 $20|p-g|\le g$ 处理边界。判位置时，先在原图坐标找到晚班条的左、上、右、下边界，左和上包含在内，右和下不含。四项分别保存，能追到每一张图的数字和点。

## 有了二十行结果，能当作二十幅独立场景吗？ {#one-design}

固定“按早班图例”这条读法。它有 12 行通过数值容差，却一行也没指对。假如有人把这 12 行各再复制一遍，只公布宽松准确率，会发生什么？

<details class="check-question"><summary>先在纸上给原有的二十行加权</summary>

原来是 $12/20=60\%$。只把通过的行再记一次，分子和分母各加 12，得到 $24/32=75\%$。证据点正确率仍为零。读数程序、原图和它指向的位置都没变。

这二十幅图本身也由同一个基础场景变换而来。它们可以检验颜色、条形位置和数值变化带来的影响。若要声称适用于不同图表，下一批应独立设计场景，连同每个场景派生出哪些版本一起登记。[ChartQA 的三种分母](../papers/chartqa#one-chart-one-vote)能进一步比较行数和图数的作用。

</details>

## 下载后读像素，再重画一遍

下载[完整实验包](/labs/shelf-chart/shelf-chart.zip)，进入 `shelf-chart/labs/192-chart-evidence`。参考环境使用 Pillow 12.0.0 和 Python 3。首次准备依赖可用 `python -m pip install Pillow==12.0.0`。随后运行：

~~~bash
python -B read_chart.py
python -B read_chart.py --show same_am-first_blue-am.png
python -B make_charts.py fresh-charts
python -B read_chart.py --charts fresh-charts --save fresh-results.json
~~~

第二条命令会显示一张原图的三份答案、取证坐标和右下边界。最后两条从制图输入重新画图并判分，需要新的目录名和报告名。网页练习引用的是包里同一组 PNG 和逐图记录。[原始论文的同值门店格](../papers/chartqa) · [Claude 视觉成绩表](../models/claude-vision#june-chart-score)

## 单卡或多卡实验怎样保留位置证据？

换成真正的视觉模型时，把同一张 PNG 和同一句问题送进模型，要求回答册数和一个坐标点。先固定图像尺寸约定。若模型接收的是缩放或填充后的图，必须记下缩放比例与边距，把返回点换回原图后再判断落在哪一行。单卡记录每张输入、原始输出、解析失败和延迟。多卡用原图 ID 分派，在合并时核对丢失或重复的 ID。若要报告跨场景的表现，还需添加独立绘制的不同基础场景。此处交付的是固定排版的 CPU 读图实测与扩展实验设计。
