---
id: model-voxtral-realtime
title: Voxtral Realtime 怎样等一个词说完
description: 从直播字幕追踪 80 毫秒的声音步、词界、等待标记和两份缓存，算清目标延迟与首窗。
kind: model
part: Mistral 与多模态模型
family: Mistral / Voxtral
versions: ["Voxtral-Mini-4B-Realtime-2602"]
order: 304
code: labs/170-stream-tail
sourceChecked: 2026-12-27
prerequisites:
  - id: course-audio-inputs
    title: 声音怎样变成模型输入
    link: /zh-cn/course/16-multimodal/audio-inputs
related: [paper-voxtral-realtime, lab-stream-tail, model-voxtral, course-speech-recognition]
sources:
  - title: Voxtral Realtime 报告
    url: https://arxiv.org/html/2602.11298v1
    version: v1
  - title: Voxtral Realtime 修订版
    url: https://arxiv.org/abs/2602.11298v3
    version: v3，2026-04-06，第 3–4 页图 2、位置频率与注意力窗口
  - title: 2602 模型发布文件
    url: https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602/tree/2769294da9567371363522aac9bbcfdd19447add
    version: 固定 2769294
---

# Voxtral Realtime 怎样等一个词说完

你在会议上开了实时字幕。发言人说“周四”，字幕机收到“周”的时候，还不知道下一音节是“四”还是“三”。一直等到整场会开完能取得完整上下文，坐在现场的人却用不上这份字幕。怎样让模型学会什么时候等、什么时候开始写？

2026 年 2 月发布的 Voxtral Realtime 将声音和文字放在同一条时间轴上。声音每向前走 80 毫秒，文字端都有一次机会：可以继续等，可以标出一组词的开始，也可以写出一个子词。前面介绍的初代 Voxtral 支持读完录音回答问题，一段一秒录音也可补齐到 30 秒。这里的模型面向持续到达的声音，编码器只使用当前和过去的输入。[初代的整块输入](/zh-cn/models/voxtral) · [实时模型图 2](https://arxiv.org/html/2602.11298v1#S2.F2)

## 从声学证据到第一段字幕

每秒 16000 个采样点，梅尔窗口每 160 点前移一次。因果卷积把每秒 100 帧缩成 50 个编码位置；适配器再将四个位置合为一步，所以文字端每秒得到 12.5 个声音向量。解码时把当步声音向量与上一文字标记的嵌入相加，然后预测本步输出。等待标记也走完一步，但屏幕上不应多出一个字。一个词如果要写成三个子词，发出词界以后还需要后续输出步才能写全。[架构与时间轴](https://arxiv.org/html/2602.11298v1#S2)

训练用的语音带有词的结束时刻。假设一个词恰好在第一秒内的第 400 毫秒结束，目标延迟设成 480 毫秒。在简化的帧对齐例子里，最早允许开始提交这一组词的位置落在 880 毫秒附近。模型先要看到足够的声学证据，文字还可能占多个步，收包、排队和浏览器显示又分别花时间。请在实验里把发包方式换一换，观察同一窗口要到哪个包边界才凑齐。[末包实验](/zh-cn/labs/stream-tail)

## 两份缓存怎样跟住同一段声音

编码器每 20 毫秒留下一个位置，语言端每 80 毫秒留下一个。解码器前进一步，编码器已经新增四个键值位置。若两边都按“新增一个位置”更新索引，虽然时钟走的是同一段，取到的历史却会错位。报告的服务实现按四倍关系调整编码器缓存块及索引。编码器注意力窗口 750 个位置，对应 $750/50=15$ 秒；语言端保留 8192 个解码位置。每层注意力回看的范围、解码器携带的信息和一句字幕的等待时间各有不同的计算方式。[报告第 4 节](https://arxiv.org/html/2602.11298v1#S4)

再把两侧的窗口都换成秒。语言端的 8,192 个位置按每秒 12.5 步折算，得到 655.36 秒。把它和编码器的 15 秒放在一起看，就知道不能说“声学编码器直接回看了十多分钟的原始波形”。[修订版第 3–4 页](https://arxiv.org/pdf/2602.11298v3#page=3)仍给出这两种频率和两个窗口。

配置还提供一种把延迟要求送进网络的方法。延迟先变成一个向量，再映射为各特征通道的缩放系数。每个解码块将归一化后的状态乘以这个系数调整后的倍率，送入前馈网络。这样同一套权重可以练习多种等待长度，注意力分支的归一化不随这个乘数调整。训练以 80 毫秒为一步，从 1 至 30 步抽样；报告真正列出分数的是其中四个设置。[固定配置](https://huggingface.co/mistralai/Voxtral-Mini-4B-Realtime-2602/blob/2769294da9567371363522aac9bbcfdd19447add/params.json) · [逐项核分数](/zh-cn/papers/voxtral-realtime)

<details class="check-question"><summary>目标延迟为 480 毫秒，声音端在此期间推进几个解码步？</summary>

六步。每步 80 毫秒，这六步从词的声学结束时间起算。开机预热和字幕到达屏幕的时间另计。

</details>

<details class="check-question"><summary>解码器新增五个位置，编码器对应新增几个？</summary>

二十个。编码器每 20 毫秒推进，适配器每四个编码位置才交付一个解码步。

</details>

<details class="check-question"><summary>一句字幕用了三个子词，词界一发出，能马上把三个都显示出来吗？</summary>

模型每步只发一个标记，写全还需要后续步。记录延迟时可以分别标首个可见字和末词完整显示的时刻。

</details>
