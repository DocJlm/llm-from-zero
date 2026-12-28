---
id: lab-crop-coordinates
title: 平面图裁切实验，放大后的点击落在哪里
description: 在四张平面图上逐步裁切，把局部千分位换回原图坐标，再比较边界判定和两种命中率。
kind: lab
part: 第十六编 · 从图像和声音到多模态模型
hardware: 浏览器交互与 Python 标准库 CPU 复算
order: 338
sourceChecked: 2026-11-14
code: labs/181-crop-coordinates
prerequisites:
  - id: course-image-resolution-and-documents
    title: 小字、表格与多图为什么更难
    link: /zh-cn/course/16-multimodal/image-resolution-and-documents
related: [paper-glimmer-grounding, model-meta-muse, course-visual-evidence-evaluation]
sources:
  - title: Muse Glimmer Evaluation Methodology
    url: https://research.meta.ai/static/muse-glimmer-methodology
    version: 第 4 页 ScreenSpot-Pro
  - title: ScreenSpot-Pro 公开正样本判分函数
    url: https://github.com/likaixin2000/ScreenSpot-Pro-GUI-Grounding/blob/dbe00114bc53a32c61c1a267786da85967710da8/eval_screenspot_pro.py#L137-L152
    version: dbe0011，四边比较
---

<script setup>
import CropCoordinates from '../../.vitepress/theme/components/CropCoordinates.vue'
</script>

# 平面图裁切实验，放大后的点击落在哪里

请找图书归还口。你看到一张 800 × 600 的图，只截取右上四分之一，再点这个小框正中。你的手落在小框中央，换到整张图上，却已经在宽度的四分之三处。下面先看第二次提交，按“第 1 次裁切后”，观察同一个点在两幅图上的位置。

<CropCoordinates />

<div id="沿着裁切顺序换算一次" aria-hidden="true"></div>

## 沿着裁切顺序换算一次 {#crop-to-original}

原点在左上角，向右横坐标增加，向下纵坐标增加。小框的左上角在原图的 (400, 0)，宽 400、高 300。局部点 (500, 500) 表示横、纵都走当前视野的千分之五百。换回原图，横坐标是 $400+400\times500/1000=600$，纵坐标是 $0+300\times500/1000=150$。

换到归还口的第三次提交。第一刀仍切出右上四分之一。第二刀在这个区域里从 (250, 250) 裁到 (750, 750)，对应原图从 (500, 75) 到 (700, 225)。现在点 (700, 500)，在原图上的结果是 (640, 150)。两次裁切只是为这一次点击做准备，所以分母仍加一。[真实报告怎样计算一次尝试](/zh-cn/papers/glimmer-grounding)

## 同一个点，边界算不算命中

第四次提交落在 (630, 180)，恰好是目标的右下角。选择“含左、上边”，这个点落在框外。选择“含四条边”，同一点得到一分。对相邻、共用边线的矩形，第一种约定方便把点分给唯一一侧。ScreenSpot-Pro 的公开正样本判分函数对上下左右都用含等号的比较。对照实验时要写明采用的版本和约定。[基准判分函数](https://github.com/likaixin2000/ScreenSpot-Pro-GUI-Grounding/blob/dbe00114bc53a32c61c1a267786da85967710da8/eval_screenspot_pro.py#L137-L152)

采用第一种约定时，十六次提交里有四次命中，四张图里有三张至少成功一次。改成四边都算，归还口第四次、阅览室第三次这两个点变成命中，总计六次。它们来自已经点中过的图，因此图的覆盖仍是 3/4。这里用的是四张原创平面图与手写提交。[同一组候选怎样算覆盖率](/zh-cn/labs/card-ballots)

再看归还口第四次提交。它的横坐标 630 换成整图千分位是 $630/800\times1000=787.5$。若四舍五入写成 788，再还原就到了 630.4。即使允许点在右边线上，这次也会落到框外。这里多了一次取整，实验包的原始结果保留精确值。[自己调节千分位精度](/zh-cn/papers/glimmer-grounding#point-precision)

## 下载、运行，再改一个点

[下载平面图裁切 CPU 实验包](/labs/crop-coordinates/crop-coordinates.zip)。解压进入 crop-coordinates 目录，用 Python 3.10 或更新版本运行：

~~~sh
python -X utf8 run.py
python -X utf8 run.py --include-far-edges
python -X utf8 check.py
~~~

前两条打印两种约定的逐点结果，Python 用分数保存坐标直到判分。第三条从最后一次裁切反向复算，也把标注框换到局部坐标再查一遍。尝试把饮水点第四次提交的纵坐标从 600 改成 500，先预测哪张图的覆盖会改变，再运行前两条命令。

<details class="check-question"><summary>右上小框的 (0, 0) 在哪里？</summary>

小框的原点在原图的 (400, 0)。要先加上这个偏移，再考虑在小框内移动了多少。

</details>

<details class="check-question"><summary>图上看似已经碰到边框，应当以什么判分？</summary>

用提交点的数值和选定的边界约定。屏幕上标记本身有宽度，放大图或改变线条粗细都可能改变外观。

</details>

<details class="check-question"><summary>若把饮水点第四次纵坐标改为 500 呢？</summary>

这次视野从 (105, 385) 到 (315, 770)。点会落在 (210, 577.5)，两种约定都命中。此前饮水点四次全失，现在四张图都至少成功一次。

</details>
