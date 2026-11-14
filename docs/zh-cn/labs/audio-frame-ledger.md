---
id: lab-audio-frame-ledger
title: 声学帧实验，从一段录音数到输入位置
description: 播放两段讲解，按采样点追踪 25 毫秒窗口、10 毫秒步长及八倍压缩的边界。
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

原讲解里有三个数，分别是十二、九、六。先听原讲解，再选“更正录音”，自己听听改了哪个数。播放器下面可以展开文字核对。接着只看更正这段的长度，算一算 Phi-4-multimodal 会给它留几个位置。

<PhiAudioFrames />

## 一秒为什么只有 98 帧

切换到“指定采样点数”，选 16000 Hz 和“一秒”。把一把长 400 点的尺子放在第 0 点，读满一窗；把尺子移到 160，再移到 320。步长比窗短，所以相邻帧会共享 240 个点。只取完全放得下的窗口，一段 $N$ 点的信号、窗口宽度 $W$、步长 $H$，在 $N\ge W$ 时一共有

$$
1+\left\lfloor\frac{N-W}{H}\right\rfloor
$$

帧。代入一秒的 16000 点，得到 98 帧。最后一帧覆盖第 15520 点到第 15919 点，剩下 80 点。处理器为每一帧算 80 个频带特征，这里的“80 个特征”和“尾部 80 个点”碰巧数值相同，单位分别是每帧的特征数和时间轴上的采样点。[声音怎样变成模型输入](/zh-cn/course/16-multimodal/audio-inputs)

## 多一个点会不会多占一个位置

选“距第九帧还差一点”。在 16 kHz 下，1679 个采样点只够八个完整窗口。再选“恰好九帧”，多出来的那一个点，刚好让从 1280 开始的窗口凑足 400 点。占位数按 $\lceil F/8\rceil$ 算，八帧预留一个位置，九帧预留两个。换成 8 kHz，时间窗仍是 25 毫秒，窗和步长各自的采样点数减半。

再选更正录音，点“查看最后一组”。完整帧数为 1372，前 171 组各计八帧，最后一组只计四帧。这里的分组用来核对预留位置数。实际卷积编码会利用相邻帧的上下文。上方波形每条竖线表示一小段采样的峰值，着色区是与所选窗口相交的波形条。按钮把播放器移到组首，适合回听附近一段声音，词语的边界仍需另做时间对齐。[报告中的音频编码器](/zh-cn/papers/phi-speech-inputs)

## 把原件拿到终端核对

[下载声学帧 CPU 实验包](/labs/audio-frame-ledger/audio-frame-ledger.zip)。解压并进入 audio-frame-ledger 目录。包里有页面播放的两份 PCM16 WAV。

~~~sh
python run.py --wav speech-main.wav
python run.py --wav speech-correction.wav
python run.py --samples 1679 --rate 16000
python check.py
~~~

程序从 WAV 头读取采样率和每声道的采样点数，输出最后一帧的起止区间、尾部余量和预留位置。原讲解的 302640 点得到 1890 帧和 237 个位置，更正录音的 219840 点得到 1372 帧和 172 个位置。用自己的录音时，应先核采样率。固定发布代码对一秒的 44.1 kHz 信号直接使用整数除数降采样，算出 136 帧；按准确比例重采样到 16 kHz 后得到 98 帧。请在实验记录里写明用了哪条路径，包内有从 CPU 扩展到单卡和多卡的实验设计。[固定版预处理源码](https://huggingface.co/microsoft/Phi-4-multimodal-instruct/blob/93f923e1a7727d1c4f446756212d9d3e8fcc5d81/processing_phi4mm.py)

<details class="check-question"><summary>左闭右开的 [1280, 1680) 一共包含几个采样点？</summary>

共 400 个，最后一个点是 1679。如果文件只有 1679 个点，编号最大为 1678，这个窗口还缺一点。

</details>

<details class="check-question"><summary>原讲解的最后一组有几帧？</summary>

前 236 组共计 1888 帧，余下 2 帧，合计预留 237 个位置。

</details>

<details class="check-question"><summary>转写漏了一个字，会改变 WAV 的声学帧数吗？</summary>

相同的 WAV 经相同的处理器会得到相同的帧数。漏字发生在输出文字，相对参考文字计算删除数时才会体现。

</details>
