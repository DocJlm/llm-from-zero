---
id: paper-phi-speech-inputs
title: 带读 Phi 多模态报告，一段声音怎样占用文字位置
description: 沿着输入占位、音频适配和评测表，区分声学帧、语言位置、转写错率与听懂问题。
kind: paper
part: 多模态
originalTitle: "Phi-4-Mini Technical Report: Compact yet Powerful Multimodal Language Models via Mixture-of-LoRAs"
originalUrl: https://arxiv.org/abs/2503.01743v2
order: 344
sourceChecked: 2026-11-14
code: labs/184-audio-frame-ledger
prerequisites:
  - id: course-audio-inputs
    title: 声音怎样变成模型输入
    link: /zh-cn/course/16-multimodal/audio-inputs
related: [lab-audio-frame-ledger, course-speech-recognition, model-microsoft-phi]
sources:
  - title: Phi-4-Mini Technical Report
    url: https://arxiv.org/pdf/2503.01743v2
    version: v2，图 1、表 3–4 与第 2.2 节
---

# 带读 Phi 多模态报告，一段声音怎样占用文字位置

给模型一段录音，说“刚才的六改为七”，可以提两个问题。请它把这句话写下来，检查的是转写。再问“总题数有没有改变”，它得从上下文中分清改的是哪个数。翻到论文第 12 页的表 3，这两类任务分别落在语音识别和语音问答的行里，它们连计分单位都不同。[表 3](https://arxiv.org/pdf/2503.01743v2#page=12)

## 沿图 1 追一段声音

图 1 中间是文字分词器，左右分别是视觉和音频编码器。输入提示中预留了放声音的位置。音频分支先按短窗口取出频带特征，再用带卷积降采样的编码器压缩时间序列，最后由两层投影网络把每个向量从 1024 维变成语言骨干使用的 3072 维。这样语言模型就可以同时接收问题里的文字和录音里的声音表示。[第 4–5 页图 1 与模态说明](https://arxiv.org/pdf/2503.01743v2#page=4)

报告给出 10 毫秒的声学帧步长和八倍降采样。估算一分钟录音占多少位置，可以用 $60/0.08=750$。精确到一段录音时，还要处理起始窗和最后不足一组的帧。例如在 16 kHz 下，窗口宽 400 点，步长 160 点。第 97 个窗口从编号 15360 的点开始，需要读到编号 15759 的点。总长 15759 点时只有 96 帧，在文字序列里占 12 个位置。末尾补一个零就能放下第 97 帧，要再预留一个位置。[声学帧实验](/zh-cn/labs/audio-frame-ledger)

图右侧标了原始权重及两种 LoRA 适配权重。训练语音分支时，先用自动转录数据让音频编码器和投影器对齐语言骨干，语言解码器冻结。到语音指令训练阶段，音频编码器冻结，更新投影器和语音 LoRA。前一步让模型学会从声音写出文字，后一步才加入按要求问答、摘要等任务。报告说摘要任务最长用过 30 分钟音频，其他语音任务训练最长 30 秒。按上下文长度推算的更长时长还需要单独验证任务质量。[第 5 页训练过程](https://arxiv.org/pdf/2503.01743v2#page=5) · [Phi 家族](/zh-cn/models/microsoft-phi)

## 表 4 的 6.14 是怎样来的

看第 13 页的 OpenASR 部分。这里有八个英语测试子集，各自列出词错率。Phi 在八行的数依次为 11.69、10.16、9.78、3.13、2.90、1.68、3.83、5.91。把它们相加除以八，得 6.135，显示到小数点后两位是 6.14。每个子集在这个平均数里占八分之一。若要算把所有录音拼在一起的总体词错率，需要各子集的错误词数与参考词数，光有这八个百分数算不出来。[第 13 页表 4](https://arxiv.org/pdf/2503.01743v2#page=13)

同表 canary 一列平均为 6.50。两者相差 $6.50-6.14=0.36$ 个百分点。报告写的相对下降约 5.5%，分母取的是 6.50。再向上读 CV15、FLEURS 两组，每组同样列八种语言，但中文、日语数错字，其余六种语言数错词。比如把“六改为七”写成“六改为九”，按四个汉字、不计标点，字符错误率是一次替换除以四。这个手算例子给出的是一句话的错率。报告里还需要注明数据集、语言、标准化和提示条件。[转写与错误率的计算](/zh-cn/course/16-multimodal/speech-recognition)

## 摘要表里哪几行可以比较

表 3 中，ASR 的错误率越低越好，翻译用的 BLEU 越高越好。语音问答又分成 MT-Bench 的十分制评分和 MMMLU 的准确率。假如系统把录音里的每个字都抄对，却在回答时把“充分依据数”当成“已回答数”，转写仍可得零错，问答却会失败。分别保存参考转写、问题答案和各自的评分规则，才能定位错误出现在哪一步。[第 12 页表 3](https://arxiv.org/pdf/2503.01743v2#page=12)

<details class="check-question"><summary>一分钟约 750 个位置，能据此算出录音说了多少个汉字吗？</summary>

位置数由音频长度、窗口和压缩方式决定。说话速度、停顿和含义会改变转写文字，需要另一份参考转写来核对。

</details>

<details class="check-question"><summary>6.50 到 6.14 的 0.36 与 5.5% 各自是什么量？</summary>

0.36 是两个百分比相减得到的百分点差，约 5.5% 是这项差值除以起点 6.50 后的相对下降。

</details>

<details class="check-question"><summary>能用表 3 里的摘要评分预测中文转写的错字数吗？</summary>

摘要评分衡量整段输出，错字数要逐字与参考文字对齐。即使是同一个模型，两类评分也需要不同的参考材料。

</details>
