---
id: lab-audio-frame-ledger
title: 声学帧实验，从一段录音数到输入位置
description: 给同一段信号补一个零，看看第 97 帧为什么会多占一个输入位置。
kind: lab
part: 多模态
hardware: 浏览器或 Python 3.10+ 标准库，CPU
order: 345
sourceChecked: 2026-11-14
code: labs/184-audio-frame-ledger
prerequisites:
  - id: course-audio-inputs
    title: 声音怎样变成模型输入
    link: /zh-cn/course/16-multimodal/audio-inputs
related: [paper-phi-speech-inputs, model-microsoft-phi, course-speech-recognition]
sources:
  - title: Phi-4-multimodal-instruct 处理器
    url: https://huggingface.co/microsoft/Phi-4-multimodal-instruct/blob/93f923e1a7727d1c4f446756212d9d3e8fcc5d81/processing_phi4mm.py
    version: 语音窗口、滤组、批掩码与占位展开
---

<script setup>
import PhiAudioFrames from '../../.vitepress/theme/components/PhiAudioFrames.vue'
</script>

# 声学帧实验，从一段录音数到输入位置

给一段信号的末尾补一个零，前面的声音一点也没改。模型会为它多留一个位置吗？先看样本 A 最后一组的八个格子，再点“补一个零，切到 B”。这两份样本都由程序生成，学习这个实验只需看图和数字。

<PhiAudioFrames />

## 多出来的零放在哪里

把采样点从 0 开始编号。每 160 点放一把长 400 点的尺子。第一把从 0 开始，第 97 把就从 $96\times160=15360$ 开始。

| 样本 | 最后一点的编号 | 从 15360 开始能读到多少点 | 能放下第 97 把尺子吗 |
| --- | --- | --- | --- |
| A | 15758 | 399 | 还缺一点 |
| B | 15759 | 400 | 刚好放下 |

B 多出来的点编号为 15759，数值为零。数值说的是这一刻的振幅，编号说的是它在时间轴上的位置。即使振幅为零，这一刻也占用 $1/16000$ 秒。

A 已有 96 帧，按每八帧计一个位置，12 个位置刚好用满。B 的第 97 帧只好单独占第 13 个位置。拖动滑块查看其他组。八个格子里写着帧号，空格表示这一组没有那么多完整帧。上方的竖条表示同一时间段内采样值的最大绝对值，着色的条与当前组相交。两张图看起来一样，因为补一个零没有改变峰值。

## 一秒为什么只有 98 帧

切换到“指定采样点数”，选 16000 Hz 和“一秒”。把一把长 400 点的尺子放在第 0 点，读满一窗；把尺子移到 160，再移到 320。步长比窗短，所以相邻帧会共享 240 个点。只取完全放得下的窗口，一段 $N$ 点的信号、窗口宽度 $W$、步长 $H$，在 $N\ge W$ 时一共有

$$
1+\left\lfloor\frac{N-W}{H}\right\rfloor
$$

帧。代入一秒的 16000 点，得到 98 帧。最后一帧覆盖第 15520 点到第 15919 点，剩下 80 点。处理器为每一帧算 80 个频带特征，这里的“80 个特征”和“尾部 80 个点”碰巧数值相同，单位分别是每帧的特征数和时间轴上的采样点。[声音怎样变成模型输入](/zh-cn/course/16-multimodal/audio-inputs)

## 多一个点会不会多占一个位置

选“距第九帧还差一点”。在 16 kHz 下，1679 个采样点只够八个完整窗口。再选“恰好九帧”，多出来的那一个点，刚好让从 1280 开始的窗口凑足 400 点。占位数按 $\lceil F/8\rceil$ 算，八帧预留一个位置，九帧预留两个。换成 8 kHz，时间窗仍是 25 毫秒，窗和步长各自的采样点数减半。

再选样本 A，点“查看最后一组”。你会看见尾部还剩 159 点。为什么只缺一点，尾部却有这么多点？第 96 帧在编号 15599 的点结束，第 97 帧可以借到上一帧的 240 个点，加上余下的 159 个点，恰好是 399。这里按八帧分组只用于核对位置数。实际卷积编码会利用相邻帧的上下文，词语的边界仍需另做时间对齐。[报告中的音频编码器](/zh-cn/papers/phi-speech-inputs)

## 在终端重造这两个样本

[下载声学帧 CPU 实验包](/labs/audio-frame-ledger/audio-frame-ledger.zip)。解压并进入 audio-frame-ledger 目录。包里有两份 PCM16 WAV 和生成程序。先在新目录 samples 重造两份文件，再让检查程序比较解码后的采样值。重做时请给 samples 换一个新的目录名。

~~~sh
python boundary.py samples
python run.py --wav samples/edge-a.wav
python run.py --wav samples/edge-b.wav
python run.py --samples 1679 --rate 16000
python check.py
~~~

程序从 WAV 头读取采样率和每声道的采样点数，输出最后一帧的起止区间、尾部余量和预留位置。样本 A 的最后一帧占用区间 [15200, 15600)，样本 B 的最后一帧占用 [15360, 15760)。用自己的录音时，应先核采样率。固定发布代码对一秒的 44.1 kHz 信号直接使用整数除数降采样，算出 136 帧；按准确比例重采样到 16 kHz 后得到 98 帧。请在实验记录里写明用了哪条路径，包内有从 CPU 扩展到单卡和多卡的实验设计。[固定版预处理源码](https://huggingface.co/microsoft/Phi-4-multimodal-instruct/blob/93f923e1a7727d1c4f446756212d9d3e8fcc5d81/processing_phi4mm.py)

<details class="check-question"><summary>左闭右开的 [1280, 1680) 一共包含几个采样点？</summary>

共 400 个，最后一个点是 1679。如果文件只有 1679 个点，编号最大为 1678，这个窗口还缺一点。

</details>

<details class="check-question"><summary>再给样本 B 补一个零，能得到第 98 帧吗？</summary>

还不够。第 98 帧从 15520 开始，需要 15920 个点才能放下。样本 B 有 15760 个点，添一个点后还差 159 个。

</details>

<details class="check-question"><summary>转写漏了一个字，会改变 WAV 的声学帧数吗？</summary>

相同的 WAV 经相同的处理器会得到相同的帧数。漏字发生在输出文字，相对参考文字计算删除数时才会体现。

</details>
