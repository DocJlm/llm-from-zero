---
id: model-voxtral
title: Voxtral 怎样听完一段录音再回答
description: 从一秒提示音追踪采样点、声学帧、音频位置和文字任务，比较初代 Mini 与 Small 的结构及发布选择。
kind: model
part: Mistral 与多模态模型
family: Mistral / Voxtral
versions: ["Voxtral-Mini-3B-2507", "Voxtral-Small-24B-2507"]
order: 301
code: labs/169-chime-blocks
sourceChecked: 2026-11-14
prerequisites:
  - id: course-audio-inputs
    title: 声音怎样变成模型输入
    link: /zh-cn/course/16-multimodal/audio-inputs
related: [model-voxtral-realtime, paper-voxtral, lab-chime-blocks, course-audio-inputs, course-speech-recognition]
sources:
  - title: 初代 Voxtral 技术报告
    url: https://arxiv.org/abs/2507.13264v1
    version: 2507 初代
  - title: Mini 模型卡与原生配置
    url: https://huggingface.co/mistralai/Voxtral-Mini-3B-2507/tree/3060fe34b35ba5d44202ce9ff3c097642914f8f3
    version: 固定 3060fe3
  - title: Small 模型卡与原生配置
    url: https://huggingface.co/mistralai/Voxtral-Small-24B-2507/tree/da5b42409f279fdd92febee0511a6c32828569c1
    version: 固定 da5b424
---

# Voxtral 怎样听完一段录音再回答

门口先响一声低铃，再响一声高铃。你可以模仿这两声，也可以回答“哪一声在前面”。如果我只给你一份写着“叮、叮”的转写，第二个任务所需的高低区别就丢了。Voxtral 把声音变成一串向量，让语言模型同时接收声音和文字问题，再用文字回答。下面追踪 2025 年 7 月发布的 Mini 和 Small 两个初代模型。[动手比较两声铃](/zh-cn/labs/chime-blocks)

## 一秒录音为什么也占 375 个位置

先看一秒单声道录音，每秒采 16000 个点。从中取 400 点，可以观察连续 25 毫秒内不同频率的能量；窗口每次向前移动 160 点，即 10 毫秒。每帧得到 128 个梅尔频带值。128 是频率方向的宽度，读时间长度要看另一个轴。[采样率与频谱](/zh-cn/course/16-multimodal/audio-inputs)

初代模型沿用了 Whisper 的 30 秒编码块。处理器把一秒录音的末尾补到 480000 个点，得到 3000 帧。卷积将时间轴缩短一半，编码器得到 1500 个位置。适配器将连续四个宽 1280 的向量拼成宽 5120 的向量，再投影到语言模型的宽度。至此，一个完整块共有 $3000/2/4=375$ 个音频位置。仍要给文件开始标记、文字问题和回答留出空间。[报告第 2 节](https://arxiv.org/html/2507.13264v1#S2)

这里有个容易算错的地方。用 12.5 个位置每秒乘以一秒，容易猜出 12 或 13。打开实验，把录音切到一秒，查看真实处理器返回的音频标记数。它先给每个附件补齐，再计算标记个数，填进去的静音也占位置。在这个版本的对话请求中，这些音频占位符的注意力掩码都是 1。对两秒以内的录音，拆成两个附件就可能使声音部分的位置数翻倍。[实际输入对照](/zh-cn/labs/chime-blocks)

## 三十分钟的声音怎样装进语言模型

30 分钟共有 1800 秒。以编码器输出的 50 Hz 直接送入，声音就需要 90000 个位置。每四个压成一个后，同一段录音占 22500 个位置。长录音在编码器中逐个 30 秒块独立计算，每一块重新起算内部位置，再按原顺序接起来。读第二块时，区分整段录音先后的信息还要靠后续语言模型看到的排列顺序。[架构图与时间压缩](https://arxiv.org/html/2507.13264v1#S2)

Mini 发布卡将转写和理解分别写为最长约 30 分钟和 40 分钟。40 分钟连续音频本身就要 30000 个音频位置。短问答和逐字转写需要的输出空间可能很不一样。复现实验时应核整个请求。原生配置写 32768，而转换配置中的文字子模型字段写 131072；后一个数单独不足以证明发布模型在更长录音上的理解表现。[Mini 发布卡](https://huggingface.co/mistralai/Voxtral-Mini-3B-2507/blob/3060fe34b35ba5d44202ce9ff3c097642914f8f3/README.md) · [转换配置](https://huggingface.co/mistralai/Voxtral-Mini-3B-2507/blob/3060fe34b35ba5d44202ce9ff3c097642914f8f3/config.json)

## Mini 和 Small 共用哪部分设计

两份原生配置中的声音编码器都为 32 层、宽 1280，使用 20 个注意力头。Mini 语言端为 30 层、宽 3072，Small 为 40 层、宽 5120。相同的 375 个位置因此可以有不同的特征宽度。报告表 1 把音频编码器、适配器、文字嵌入和语言解码器分别列账，合计约 4.7B 和 24.3B。按模型名只写一个“3B”会漏掉声音部分等参数。[报告表 1](https://arxiv.org/html/2507.13264v1#S2.T1)

同一段话还可以配两种目标。一种要求把它说过的内容照写下来，另一种要求依着上下文续写后面的内容。预训练时用不同标记告诉模型要做哪一个。后续训练的纯转写模式也有专用标记。要判断模型究竟能否按问题作答，可以固定输入音频，分别运行问答与转写，再依各自的标准核答案。[带读任务和评分表](/zh-cn/papers/voxtral)

需要边说边出字幕时，可以沿实时分支追踪每个 80 毫秒步的输入和输出。[Voxtral Realtime](/zh-cn/models/voxtral-realtime)

<details class="check-question"><summary>两份独立的一秒录音与一份两秒录音，各有多少音频位置？</summary>

前者每个附件各补成一块，合计 750；后者只需一块，共 375。附件的开始标记另计。

</details>

<details class="check-question"><summary>128 个梅尔频带是否意味着录音只有 128 个时刻？</summary>

每个时刻用 128 个频带值描述。一个完整的 30 秒块沿时间方向展开后有 3000 个声学帧。

</details>

<details class="check-question"><summary>可以把问答的最长输入时长直接许给逐字转写任务吗？</summary>

要分别计算输入、指令、历史和预留输出。对同一段长录音，转写全文通常比回答一道短问题需要更多输出位置。

</details>
