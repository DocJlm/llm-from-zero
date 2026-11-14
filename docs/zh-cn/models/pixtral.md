---
id: model-pixtral
title: Pixtral 怎样把两张图放进同一段对话
description: 用两张座位图追踪图块、行末标记与跨图比较，读出 12B 和 Large 配置里的差异。
kind: model
part: Mistral 与多模态模型
family: Mistral / Pixtral
versions: ["Pixtral-12B-2409", "Pixtral-Large-Instruct-2411"]
order: 295
code: labs/167-seat-map-packing
sourceChecked: 2026-11-14
prerequisites:
  - id: course-visual-sequences
    title: 把像素排成序列：从局部计算到ViT
    link: /zh-cn/course/16-multimodal/visual-sequences
related: [paper-pixtral, lab-seat-map-packing, course-image-resolution-and-documents, course-visual-language-connectors]
sources:
  - title: Pixtral 12B 报告
    url: https://arxiv.org/abs/2410.07073v2
    version: arXiv v2
  - title: 12B 发布配置
    url: https://huggingface.co/mistralai/Pixtral-12B-2409/blob/a5ca2b7a9421a35ea24411c46e970758b8d3c6a7/params.json
    version: 2409
  - title: Large 发布配置
    url: https://huggingface.co/mistralai/Pixtral-Large-Instruct-2411/blob/c1e51f6f11974a1199685d35c62f5a425c2d001e/params.json
    version: 2411
---

# Pixtral 怎样把两张图放进同一段对话

请看两张座位图。A 有两排，每排四个座位。B 有四排，每排两个。你可以分别数出第一排的空位，再比较两图。现在有人只给你连续八个颜色值，却没告诉你每排在哪里结束。第五个颜色究竟在第二排还是第三排？

Pixtral 让输入保留两种线索。看图时，每块都有行、列坐标。同一张图的块可以互相交换信息。把图和问题一起交给语言模型时，再用专门的标记分隔各行。可以先在实验里交换 A、B，再回来追这两步。[动手数座位](/zh-cn/labs/seat-map-packing)

## 数清图块和行尾

原图 A 是 64×32 像素。沿宽、高各每 16 像素切一块，得到四列、两行。第一行的四块之后放一个换行标记，第二行四块之后放一个结束标记。A 在解码输入里占十个位置。B 的八块排成四行，三个换行加一个结束，占十二个位置。假如用字母 P 表示图块，A 的记录可以在纸上写成下面两行。

~~~text
P P P P 换行
P P P P 结束
~~~

给定 r 行、c 列，视觉特征有 $rc$ 个，图像在解码器里占 $r(c+1)$ 个位置。末行用结束标记替换换行，算一次就够。实际预处理先按长边上限缩小过大的图，再将宽高对齐到图块的整数倍。17 像素宽、15 像素高会占两列一行。极细的图在缩小时短边也至少保留一个像素。[预处理源码](https://github.com/mistralai/mistral-common/blob/14c02b2fbea5db64a58dce9aa5cd36dc955e144e/src/mistral_common/tokens/tokenizers/image.py)

## 一张图在哪里看到另一张图

想象把 A 的八个块和 B 的八个块排成一个批次。画一张 16×16 的方格纸，每一行是发问的块，每一列是可供读取的块。左上 8×8 属于 A 读 A，右下 8×8 属于 B 读 B。其余两块区域遮住。这样的分块对角掩码让程序可以一起处理两张图，又让每张图的编码独立。将 B 全部涂蓝时，A 经视觉编码器得到的特征应保持一致，实际浮点比较要预先约定数值容差。[视觉编码器与分图掩码](https://github.com/mistralai/mistral-inference/blob/9eaeb91c17450e09021b6065a1d5cc69876507c8/src/mistral_inference/vision_encoder.py)

两层线性变换和中间的 GELU 把图块特征投影到语言模型的宽度。程序把这些向量填进图块占位，并给换行、结束和普通文字查词嵌入。语言解码器按整段对话的位置使用因果注意力。最后出现的“两图共有几个空位”能读到前面两张图；图 A 前面出现的文字在该位置无法读到尚未出现的图 B。图内的二维坐标、图与图的边界、对话的先后次序在这三处各有具体用途。[视觉语言连接器](/zh-cn/course/16-multimodal/visual-language-connectors) · [报告图 2、图 3](https://arxiv.org/abs/2410.07073v2)

## 12B 到 Large 变了哪些尺寸

| 固定发布配置 | 12B，2024 年 9 月 | Large，2024 年 11 月 |
| --- | ---: | ---: |
| 语言层数 / 宽度 | 40 / 5120 | 88 / 12288 |
| 查询头 / KV 头 / 头宽 | 32 / 8 / 128 | 96 / 8 / 128 |
| 视觉层数 / 宽度 | 24 / 1024 | 40 / 1408 |
| 图块 / 行间换行 / 结束的词表编号 | 10 / 12 / 13 | 10 / 14 / 15 |

12B 采用 NeMo 语言模型路线，Large 建在 Mistral Large 2 上。两者都能接收可变尺寸的图像。若把 12B 的行间标记 12 直接交给 Large，语言模型就会查到另一个词表条目。连接处理器时，可以取一张只有两行的已知输入，检查两行末尾是否分别落在当前版本的换行与结束条目，再去比较较难的答案。[12B 配置](https://huggingface.co/mistralai/Pixtral-12B-2409/blob/a5ca2b7a9421a35ea24411c46e970758b8d3c6a7/params.json) · [Large 配置](https://huggingface.co/mistralai/Pixtral-Large-Instruct-2411/blob/c1e51f6f11974a1199685d35c62f5a425c2d001e/params.json)

两份配置都给出 131072 个上下文位置。单张最大正方形有 64×64 个图块，加 64 个行尾，占 4160 个解码位置。放 30 张还剩 6272 个位置，给指令、对话历史、模板和新回答共用。实际可接收的图数还受服务参数和内存约束。12B 模型卡列 Apache 2.0，Large 模型卡列 Mistral Research License。比较旧版实验时，权重、处理器与许可都要对应到具体版本。[Large 发布说明](https://mistral.ai/news/pixtral-large/) · [多图与分辨率](/zh-cn/course/16-multimodal/image-resolution-and-documents)

## 一张收据能查出哪一步出错

Large 的发布演示问咖啡和香肠加上 18% 小费要付多少。原图确实有两杯咖啡，共 9 瑞郎。回答又取了一行 22 瑞郎的 Schweinschnitzel（猪排），算出 36.58 瑞郎。计算器能复核 $(9+22)\times1.18$，却不能替你证明题目里的香肠就是这行菜品。把回答拆成选中哪一行、读出了什么数、怎样计算三步，可以直接指出还需要顾客确认的那一步。[收据原图与回答](https://mistral.ai/news/pixtral-large/) · [怎样核查视觉依据](/zh-cn/course/16-multimodal/visual-evidence-evaluation)

<details class="check-question"><summary>把 A 的宽高交换，哪两个计数会变？</summary>

行数由 2 变 4，每行列数由 4 变 2。图块数仍为 8，行尾位置由 2 变 4，解码位置由 10 变 12。

</details>
<details class="check-question"><summary>单图 4096 个图块，为什么解码预算要写 4160？</summary>

正方形排成 64 行。前 63 行各有换行，最后一行有结束标记，共加 64 个位置。

</details>
<details class="check-question"><summary>改动 B 后，关于 A 的最终回答有变化就表示掩码坏了吗？</summary>

先比较视觉编码器中 A 的逐块输出。最后一问的解码位置本来就能读到 A 和 B。若 A 的视觉特征已变化，再追查输入预处理、图像顺序和跨图掩码。

</details>
