---
id: paper-smolvlm
title: 带读 SmolVLM，图上少了位置，数字去了哪里
description: 用编号网格重做论文图 4 的重排，读懂图 5 损失曲线、图 8 内外圈分母，以及表 1 两种批量下的资源读数。
kind: paper
part: 小模型与多模态
order: 384
originalTitle: "SmolVLM: Redefining small and efficient multimodal models"
originalUrl: https://arxiv.org/abs/2504.05299v1
sourceChecked: 2026-12-10
prerequisites:
  - id: course-image-resolution-and-documents
    title: 图像怎样切成局部视图
    link: /zh-cn/course/16-multimodal/image-resolution-and-documents
related:
  - model-smolvlm
  - lab-smolvlm-views
  - resource-memory-ledger
sources:
  - title: "SmolVLM: Redefining small and efficient multimodal models"
    url: https://arxiv.org/abs/2504.05299v1
    version: v1，第 2、4、5、8、9 页，图 2、4、5、8 与表 1
  - title: 初代连接器重排和投影
    url: https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/idefics3/modeling_idefics3.py
    version: v4.57.3，Idefics3Connector.pixel_shuffle
  - title: 位置标记的发布说明
    url: https://github.com/huggingface/blog/blob/bfcde35eff55cf63a39c5ed6041c39dd9429dbb5/smolervlm.md
    version: 256M 和 500M 的行列标记与旧字符串拆分例子
---

# 带读 SmolVLM，图上少了位置，数字去了哪里

图 2 里，一张图的局部视图和全景都经过视觉编码器，再传给语言模型。如果每个视觉小块都占一个上下文位置，几张图就能比问题本身长很多。作者在中间做了一次重排。读图 4 时，可以用 16 个编号验证它究竟省了什么。[论文图 2](https://arxiv.org/pdf/2504.05299v1#page=2)

## 图 4 的左上四格去了哪里？ {#shuffle-by-hand}

想象桌上有四行四列小方格，按行编号，从 0 到 15。取左上角相邻的四格，得到 0、1、4、5。现在把它们放进同一位置的四个通道，如同在这一格里保留四个有顺序的槽位。接着取右上角，再处理下一行块。下面的程序只用 Python 标准库：

~~~python
side = 4
group = 2
blocks = []
for top in range(0, side, group):
    for left in range(0, side, group):
        block = [(top + dy) * side + left + dx
                 for dy in range(group) for dx in range(group)]
        blocks.append(block)
print(blocks)
~~~

输出为 `[[0, 1, 4, 5], [2, 3, 6, 7], [8, 9, 12, 13], [10, 11, 14, 15]]`。图 4 画出的 64×64×1 到 32×32×4 也是同一道算术：空间位置数缩为四分之一，每个位置的通道数变为四倍，标量仍有 4,096 个。这里能按槽位顺序还原原来的网格。下一层会把合并后的长向量投影到语言模型的宽度；此时能否保留细小笔画，要看学到的投影和后续任务。[论文图 4](https://arxiv.org/pdf/2504.05299v1#page=4) · [实际 64 与 81 个位置怎样算](../models/smolvlm#positions-per-view)

## 图 5 左边的损失骤降该和哪张图对读？ {#location-spellings}

切出多张图以后，模型还要知道哪一张是第几行、第几列。可以把 `<row_1_col_1>` 当普通字符串交给分词器，也可以把整个标记登记为一个 token。前一种写法中，模型要预测尖括号、数字等组成部分；后一种只需预测一个位置标记。训练时逐 token 求平均，连要预测几项都变了。

图 5 左边按训练步画每 token 损失，字符串位置方案出现过明显的平台和骤降。中图比较的是图像描述与问答表现；右图两轴分别是图像与视频评测。作者用这些任务上的比较支持学得的位置标记。在左图找出最低的那一段曲线，无法据此读出 OCR 成绩。[原论文图 5](https://arxiv.org/pdf/2504.05299v1#page=5)

还可以拿发布文件核标记长度。六个词表实际编码从 `<row_1_col_1>` 到 `<row_6_col_6>` 的全部 36 种组合。所取初代 2.2B 每种都拆为九项，另外五份每种都是一项；在 256M 上把列号改成 7，又会拆成九项。作者博客用旧标记拆成七项举例。要把这个数写进自己的上下文预算，须同时给出所用版本、原始字符串以及是否另加边界符。[作者的标记改动说明](https://github.com/huggingface/blog/blob/bfcde35eff55cf63a39c5ed6041c39dd9429dbb5/smolervlm.md) · [初代 2.2B 分词器](https://huggingface.co/HuggingFaceTB/SmolVLM-Instruct/blob/bb436dc36521da6d8cf80a8fdeb12e6b2e323f81/tokenizer.json)

<details class="check-question"><summary>多两幅局部图，133 个新增位置里还有哪五个？</summary>

在[这份 256M 的输入](../labs/smolvlm-views#extra-input-positions)里，每个局部图前先有一个图像边界和一个行列标记。两张局部图多出两处边界、两个行列标记。两块之后还有连续两次换行，在此处合成一个编号 1116。原来的全景标记两边都有，不再多算。

用编号检查更直接。先找 `49189、49153`，略过 64 个 `49190`。再找 `49189、49154`，再略过 64 个 `49190`，随后就是 1116。这样一共增加 `2 + 64 + 2 + 64 + 1 = 133` 个位置。

</details>

<details class="check-question"><summary>只把两个行列标记各从一项换成九项，222 会变成多少？</summary>

每处多 8 个，两处多 16 个，结果是 238。这里特意把其他部分固定住了。换到真实的初代 2.2B，单视图的视觉位置还会从 64 变成 81，模板和文字的编号也得重查。238 只能当作这道替换练习的答案。

</details>

## 图 8 的 48% 以哪一圈为分母？ {#rings-and-denominators}

左图内圈把视觉训练阶段的数据分成图像 86%、文字 14%。外圈标出的“OCR 和文档 48%”位于**图像**扇区里。如果用图上四舍五入的百分比核算，它约占这阶段总量的 $0.86\times0.48=41.28\%$。这个乘积只还原图中比例，不能给出精确样本数。

右图换成视频微调阶段。内圈标出单图 35%、视频 33%、文字 20%、多图 12%。正文第 4.1 节同页却写这个阶段保留 14% 文字和 33% 视频。视频比例一致，文字比例不一致。若要复现数据采样，下一步应查对应版本的混合配置和采样单位；仅看圆环面积无法消除这个差异。[论文图 8 与同页正文](https://arxiv.org/pdf/2504.05299v1#page=8)

## 表 1 的 0.8 GB 对应多大批量？ {#read-the-memory-rows}

同样是论文表 1 的 256M，一次给一个样本时作者列出 0.8 GB，批量为 64 时列出 15.0 GB，约为前者的 18.75 倍。模型权重能供同一批的多个样本共用，每份输入自己的视觉特征和缓存又会随批量增加。表格上方的 ChartQA 行记录了另一类测量。从 256M 到 500M、2.2B，这一行分别为 55.6%、62.8%、68.7%。不能拿这些分数预测一张新桌面图必定会答对，也不能拿发布权重的文件字节数替代实际内存峰值。[原论文表 1](https://arxiv.org/pdf/2504.05299v1#page=9)

把这个区分带到[真实卡片计数实验](../labs/smolvlm-views#view-the-input)。选择空桌面，再比较全景和三视图。哪一项能由输入形状直接算出，哪一项必须等模型生成以后才知道？
