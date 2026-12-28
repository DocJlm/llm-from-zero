---
id: lab-seat-map-packing
title: 座位图实验，两张图要占多少位置
description: 调换座位图的顺序、缩短窗口或改动一轮回答，检查图块、跨图掩码和对话历史的影响。
kind: lab
part: 多图理解与视觉评测
order: 297
hardware: CPU，Python 与 Pillow。真实模型的单卡推理和多卡扩展见实验设计。
code: labs/167-seat-map-packing
prerequisites:
  - id: course-visual-sequences
    title: 把像素排成序列：从局部计算到ViT
    link: /zh-cn/course/16-multimodal/visual-sequences
related: [model-pixtral, paper-pixtral, course-image-resolution-and-documents, course-visual-evidence-evaluation]
sources:
  - title: 原创双图输入、计数器与逐例结果
    url: https://github.com/DocJlm/llm-from-zero/tree/main/labs/167-seat-map-packing
    version: Lab167
  - title: Pixtral 图像预处理
    url: https://github.com/mistralai/mistral-common/blob/14c02b2fbea5db64a58dce9aa5cd36dc955e144e/src/mistral_common/tokens/tokenizers/image.py
    version: 固定 14c02b2
---

<script setup>
import SeatMapPackingLab from '../../.vitepress/theme/components/SeatMapPackingLab.vue'
</script>

# 座位图实验，两张图要占多少位置

剧场给你两张座位图。A 是两排四座，B 是四排两座。黄色空位上有一个小圆圈，蓝色表示已占。先数第一张图首行有几个空位，再把第二张图的全部空位加上。交换两张图，试着预测两个答案分别会怎么变。

<SeatMapPackingLab />

## 为什么只少一个位置就要拒绝

输入由一个开头位置、第一张图、两个过渡位置、第二张图和三个问题位置组成。这六个文字位置是为手算固定的数。图 A 有 8 块加 2 个行末，图 B 有 8 块加 4 个行末。总共 $6+10+12=28$ 个输入位置，还要给回答留 4 个位置。窗口恰好是 32 就能装下。切到 31，看结果在哪一步停下。若直接截走一个位置，可能丢掉问题的结尾或弄断图像的边界。这个实验选择整例拒绝，保留完整的位置账本供检查。

## 为什么要把 B 全涂蓝

两张原图各有 4 个空位、8 个图块。把空位记为 1、已占记为 0，A 图块的平均值是 0.5。如果错误地让 A 去看两张图的全部位置，碰巧也会得到 0.5。现在保持 A 的每一格原样，点击“B 全部占用”。只看 A 时均值仍为 0.5；两张混在一起时只有 4 个空位，分母变成 16，均值跌到 0.25。查掩码时，应该改动哪个输入、观察哪个输出，就在这组对照里。

这里用等权平均，让每个数都能手算。真实模型会根据特征计算各位置的权重。想追查视觉编码和语言解码分别允许哪些位置互看，可以对照家族页的分块对角掩码。[Pixtral 的两张图](/zh-cn/models/pixtral)

## 第二轮在哪儿接住了第一轮的错误 {#seat-history}

保留 A 在前、B 在后及两张原图。第一问答 2，第二问沿用这个数再加 4，得到 6。勾上“第一轮多报一个”后，计数器故意报 3。把它自己的回答送回历史，第二轮得到 7；把标注的正确历史送回去，第二轮仍是 6。两种评测帮助你定位是第二张图算错了，还是沿用了上一轮的错误。实际模型的回答和误差需要另外采样。[论文如何构造多轮问题](/zh-cn/papers/pixtral)

### 把 B 放在前面，第一轮多报一个会怎样？ {#seat-first-b}

把图片顺序改成 BA，保留两张原图，仍让第一轮多报一个。B 第一排只有一个空位，程序却答 2。第二轮再加 A 的 4 个空位，沿用参考历史得到 5，沿用自己的回答得到 6。若评测要把许多段长短不一的对话合成一个数，还要决定每轮占多大比重。[给第四轮加一分试试](/zh-cn/papers/pixtral#turn-weight)

## 在自己的目录复算

[下载座位图 CPU 实验包](/labs/seat-map-packing/seat-map-packing.zip)。解压后进入 seat-map-packing 目录，在 Python 环境里按 requirements.txt 安装 Pillow。先核 24 个组合，再让输出显示每个位置对应的图名、行号和列号。

~~~sh
python -m pip install -r requirements.txt
python -B check.py
python -B run.py --order BA --first-error
python -B run.py --repaint-b
~~~

把最后一条命令输出中的 `per_image_means` 与 `unmasked_means` 按 `owners` 对齐，就能定位 A 的每个位置。换到真实模型时先用 CPU 比较词表编号和投影前的图块数，单卡记录两轮生成原文与实际 token 数，多卡按原图组分配完整对话再合并，避免同一张图的变体跨入测试集。下载包中的 DESIGN.md 给出控制变量与结果记录方式。

<details class="check-question"><summary>图像顺序由 AB 换成 BA，为何窗口门槛没变？</summary>

10 和 12 两个长度交换顺序，总和仍是 22。题目引用的是第一张图的首行，答案却取决于顺序。

</details>
<details class="check-question"><summary>为什么在 31 个位置下看不到第二轮预测？</summary>

输入与预留生成共需 32 个位置。程序先计算空间，发现超出窗口，保留排布并返回拒绝。没有运行后面的计数。

</details>
<details class="check-question"><summary>如果只用两张原图，能用 A 的均值判断有无跨图混合吗？</summary>

两图的空位率都为一半，正确与错误的平均都等于 0.5。改变 B 而保持 A 原样，才能在这组数里看出差异。

</details>
