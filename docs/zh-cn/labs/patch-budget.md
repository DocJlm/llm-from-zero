---
id: lab-patch-budget
title: 图块预算实验，一张长标签占几行
description: 对照十种原图、两种预算，把缩放后的网格和批数组中的补齐位置逐行对应。
kind: lab
part: 多模态
hardware: 浏览器或 Python 3.10+ 标准库，CPU
order: 343
sourceChecked: 2026-11-14
code: labs/183-patch-budget
prerequisites:
  - id: course-image-resolution-and-documents
    title: 小字、表格与多图为什么更难
    link: /zh-cn/course/16-multimodal/image-resolution-and-documents
related: [paper-phi-vision-budget, model-microsoft-phi, course-visual-sequences]
sources:
  - title: Phi-4-reasoning-vision-15B 图像处理器
    url: https://huggingface.co/microsoft/Phi-4-reasoning-vision-15B/blob/c3e4fac79ddace21976ced56fbf1564b8bd8c89f/modeling_phi4_visionr.py
    version: Siglip2ImageProcessorNoUpscale 与视觉塔读取掩码的分支
---

<script setup>
import PhiPatchBudget from '../../.vitepress/theme/components/PhiPatchBudget.vue'
</script>

# 图块预算实验，一张长标签占几行

一张货架标签高 48、宽 320 像素。按每格 16 × 16 像素，原图可以摆下 $3\times20=60$ 格。处理器想给小图多留些空间，于是把它的目标预算设到 256。你猜会得到 256 个有内容的图块，还是会剩几个位置？在下方选择“细长标签”，点一下“最后一个图块”，再点“第一行补齐”。

<PhiPatchBudget />

## 图上的行与数组里的行

标签把两边放大两倍后，高 96、宽 640，放得下 6 行、40 列，共 240 格。要再放大一点，两边都得向上凑到整格，至少需要 $7\times41=287$ 格，超过 256。于是原尺寸估到的 60、用来选尺寸的 256、实际有内容的 240，各有用处。

程序从网格左上角开始横向取图块，一行取完再到下一行。每个图块的红绿蓝三个通道共有 $16\times16\times3=768$ 个数，铺成数组的一行。界面以 1 开始编号。第 40 行装网格第一行的末格，第 41 行装网格第二行的首格，第 240 行装最后一格。把上限设为 3600 时，第 241 到 3600 行用于补齐，掩码为 0。视觉塔按掩码取回有效特征后，补齐行不会作为这张图的视觉特征送去投影。[从像素到视觉序列](/zh-cn/course/16-multimodal/visual-sequences)

## 哪些图会用到更大的预算

试“宽屏截图”。在 2048 上限下，网格是 34 × 60，共 2040 格。调到 3600，原图的 45 × 80 格可以完整保留。再切回“细长标签”，目标仍是 256，有效格仍是 240，变化的是数组末尾留出的行数。由此可以给“增大上限”补上条件：还要知道原图尺寸，以及它实际用掉了多少格。[报告中四套测试的对照](/zh-cn/papers/phi-vision-budget)

## 下载后怎样核对

[下载图块预算 CPU 实验包](/labs/patch-budget/patch-budget.zip)。解压，进入 patch-budget 目录运行下面三条命令。

~~~sh
python run.py --case thin-label --maximum 3600
python run.py --case wide --maximum 2048
python check.py
~~~

第一条输出原尺寸、预算、网格、补齐数和缩放后的像素尺寸。第二条只需把上限改成 3600，就能复查宽屏例子。第三条枚举行数或列数发生变化的倍率，用另一个算法核对全部 20 组结果。包内说明还给出单卡与多卡的配对实验设计。若要判断小字是否读对，需要另备有标准答案的图片和提问，按同一组图比较两个预算下的答案。[图像分辨率与文档阅读](/zh-cn/course/16-multimodal/image-resolution-and-documents)

<details class="check-question"><summary>48 × 320 的标签有 240 个有效格，把图块上限降到 2048 会有几行补齐？</summary>

目标预算仍为 256，网格相同，补齐 2048 − 240 = 1808 行。

</details>

<details class="check-question"><summary>横向的账页和转过来的账页，怎样核对它们的区别？</summary>

前者是 24 行 40 列，后者是 40 行 24 列，两者都是 960 个有效格。逐格定位时仍需要知道列数，才能把数组行号还原成二维位置。

</details>

<details class="check-question"><summary>3600 行的数组里一定有 3600 行会进入语言模型吗？</summary>

先查该图片的有效网格与掩码，再看特征提取和投影的实现。细长标签只向后续阶段提供 240 个有效图块的特征。

</details>
