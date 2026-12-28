---
id: paper-glimmer-grounding
title: 带读 Glimmer 评测，一次点击怎样变成一分
description: 对读界面操作、静态截图定位和文档解析三种任务，从评测说明追到公开的坐标判分函数。
kind: paper
part: 第十六编 · 从图像和声音到多模态模型
originalTitle: Muse Glimmer Evaluation Methodology
originalUrl: https://research.meta.ai/static/muse-glimmer-methodology
order: 337
sourceChecked: 2026-11-14
code: labs/181-crop-coordinates
prerequisites:
  - id: course-visual-evidence-evaluation
    title: 这句视觉回答到底依据哪里
    link: /zh-cn/course/16-multimodal/visual-evidence-evaluation
related: [lab-crop-coordinates, model-meta-muse, paper-muse-spark-evaluation]
sources:
  - title: Muse Glimmer Evaluation Methodology
    url: https://research.meta.ai/static/muse-glimmer-methodology
    version: 第 1、3–5、7 页指定条目
  - title: ScreenSpot-Pro 原作者评测实现
    url: https://github.com/likaixin2000/ScreenSpot-Pro-GUI-Grounding/blob/dbe00114bc53a32c61c1a267786da85967710da8/eval_screenspot_pro.py
    version: dbe0011，正样本坐标与结果统计
---

<script setup>
import PointPrecision from '../../.vitepress/theme/components/PointPrecision.vue'
</script>

# 带读 Glimmer 评测，一次点击怎样变成一分

在屏幕上找到“保存”按钮，与把文档保存到指定文件夹，是两道不同的题。第一道题可以只提交一个点；第二道题即使点对了按钮，还得选对文件夹、写入文件。翻到报告第 3、4 页，对照 OSWorld-Verified 和 ScreenSpot-Pro 的评分对象，就能读懂为什么它们分别列在表里。[评测说明第 3–4 页](https://research.meta.ai/static/muse-glimmer-methodology#page=3)

## 第 3 页看结束状态，第 4 页看最后落点

OSWorld-Verified 让模型在虚拟桌面中执行任务，程序在结束时检查状态。ScreenSpot-Pro 给出静态截图与目标说明。Glimmer 的评测设置允许先预测位置、裁出局部、放大后再定位，并把新点换回原图。每次尝试可以做多轮细化，最后用一个点与标注框比较。报告对每个样例的四次独立预测取平均。[报告第 4 页](https://research.meta.ai/static/muse-glimmer-methodology#page=4)

假设同一道题四次最终提交依次得 0、1、0、0。这四个结果估计一次提交的命中率，平均是 $1/4$。如果把题目改成“四次中有没有一次命中”，这道题会记一整分。内层裁切几次、外层独立作答几次、交卷后怎样合分，都要单独记录。[用四张平面图复算](/zh-cn/labs/crop-coordinates) · [Muse 的模型版本与使用方式](/zh-cn/models/meta-muse)

## 沿着公开代码查一个刚好压线的点

先数分母。固定版本的 26 个标注文件给出 1581 条记录，各指向一个不同的图片路径。按界面元素类型分，604 条要求找图标，977 条要求找文字。图片目录还列有 4 个未被这些标注引用的路径。计算命中率时从标注记录出发，单数目录里的图片会把分母多算四个。[固定标注目录](https://huggingface.co/datasets/likaixin/ScreenSpot-Pro/tree/210e78d3844251110bff86c95835ebd37a6930fa/annotations)

翻到基准原论文第 4 页表 1，把最后两列分别相加，也会得到 604 和 977。用这张表算，文字目标占 $977/1581\approx61.8\%$；第 5 页正文写的是 62.6%。如果要按文字和图标的成绩复算整表平均值，应当用实际参加评分的各类题数作权重，并把这处差异记下来。[基准原论文第 4–5 页](https://arxiv.org/pdf/2504.07981v1#page=4)

打开基准作者的正样本判分函数。它把原图标注框的左右坐标除以图宽，上下坐标除以图高，然后把提交点与这四个归一化坐标比较。四条边都含等号。若提交点为空，函数给出格式错误，汇总时这次尝试仍占分母。用这一版本复查自己的结果时，先写清传入的是原图比例还是局部图比例。Glimmer 报告描述了裁切流程，文中没有给出其内部判分实现的固定提交号。[公开判分与计数实现](https://github.com/likaixin2000/ScreenSpot-Pro-GUI-Grounding/blob/dbe00114bc53a32c61c1a267786da85967710da8/eval_screenspot_pro.py#L112-L152)

## 写成整数后，只差 0.16 像素为什么就越界了？ {#point-precision}

从[固定标注中的第 63 号图标](https://huggingface.co/datasets/likaixin/ScreenSpot-Pro/blob/210e78d3844251110bff86c95835ebd37a6930fa/annotations/android_studio_macos.json)取一个例子，记录编号是 `android_studio_macos_63`。截图宽 3840、高 2160。图标框的左上角是 (484, 262)，右下角是 (498, 274)。从左上角沿对角线向内走 10%，点就到了 (485.4, 263.2)。下面把这个小框放大，试着只改千分位保留的小数位数。

<PointPrecision />

先只看横坐标。$485.4/3840\times1000=126.40625$，四舍五入到整数是 126。再换回像素，$126/1000\times3840=483.84$，比左边界 484 少了 0.16 像素。保留一位小数就能写成 126.4，换回去是 485.376，仍在框内。这里一直用四边都算命中的规则。改变的是传递坐标时保留的精度。

把同样的操作放到 1581 个标注框上。每个框各取中心点和从左上角沿对角线走 10% 的点，转成整数千分位后还原。中心点全部留在框内，另一组有 4 个点移出框外。点是根据已知的标注框构造的。这个实验量的是取整带来的变化，Glimmer 的报告没有说它一定这样取整。[回到裁切实验，比较局部和整图的坐标](/zh-cn/labs/crop-coordinates#crop-to-original)

## 第 5 页换成文档，分数的含义又变了

OmniDocBench 一项让模型读整页文字、表格和公式。报告说明其内部实现把公式并进文本计算编辑距离，另给表格评分，还交代了如何配对预测元素与标注元素。两份成绩即便都写同一数据集名，也应先核对公式是否单独计分、页面元素如何配对。再翻到第 7 页，Glimmer 的 HLE 条目标的是纯文本子集且禁用工具；回看 Spark 首发报告时也要把这些条件一并带上。[第 5 页文档解析](https://research.meta.ai/static/muse-glimmer-methodology#page=5) · [第 7 页 HLE](https://research.meta.ai/static/muse-glimmer-methodology#page=7) · [Spark 首发评测带读](/zh-cn/papers/muse-spark-evaluation)

<details class="check-question"><summary>一次尝试裁切两轮后点中，分子加几？</summary>

一次最终提交命中，分子加一。中间裁切轮数属于该次尝试的过程记录。

</details>

<details class="check-question"><summary>预测横坐标是 500，能直接与 0.51 比大小吗？</summary>

先核对单位。若 500 指整图千分位，换算后是 0.5；若来自局部裁切，还须还原原图上的偏移和尺度。

</details>

<details class="check-question"><summary>模型点中了“保存”，OSWorld 的任务就成功了吗？</summary>

还得检查任务要求的最终状态，例如目标路径是否出现内容正确的文件。

</details>
