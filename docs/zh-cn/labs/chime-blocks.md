---
id: lab-chime-blocks
title: 提示音实验，一秒录音占多少位置
description: 播放两声原创提示音，改变附件边界、声音顺序和末尾静音，对照真实 Voxtral 前处理结果。
kind: lab
part: 声音输入与语音理解
order: 303
hardware: CPU，基础实验只需 Python 标准库；可选真实处理器和单卡至多卡对照设计。
code: labs/169-chime-blocks
prerequisites:
  - id: course-audio-inputs
    title: 声音怎样变成模型输入
    link: /zh-cn/course/16-multimodal/audio-inputs
related: [model-voxtral, paper-voxtral, course-audio-inputs, course-speech-recognition]
sources:
  - title: 原创提示音与固定处理器逐例输出
    url: https://github.com/DocJlm/llm-from-zero/tree/main/labs/169-chime-blocks
    version: Lab169
  - title: Voxtral 初代模型配置
    url: https://huggingface.co/mistralai/Voxtral-Mini-3B-2507/tree/3060fe34b35ba5d44202ce9ff3c097642914f8f3
    version: 固定 3060fe3
---

<script setup>
import ChimeBlocksLab from '../../.vitepress/theme/components/ChimeBlocksLab.vue'
</script>

# 提示音实验，一秒录音占多少位置

先播放两个附件。低铃响过，高铃才响。把“录音组合”切成“低铃、高铃合为一份”，听到的先后次序相同。先猜一下，两个文件合起来以后，声音在模型输入里占的位置会不会变少？

<ChimeBlocksLab />

## 为什么少一份附件就省下一整块

每个附件的起点都会开启一次分块。单个一秒录音有 16000 个采样点，前处理会在尾部补零到 480000 点。两份一秒录音各走一次，合计两块。两声合并时只有 32000 点，一个块已装得下。所需音频位置从 $2\times375=750$ 降为 375。切到“一起提问”，看结果里还有多少个其他标记。开始标记告诉模型下一个声音从哪里起，问题里的字也要编码。[从块到语言模型位置](/zh-cn/models/voxtral)

再切到“逐份转写”。此处按附件各建一个英语转写请求，每次都带任务标记。两个附件共同提问则在一个请求里只问一次。比较这两种入口时，要分清是一个长输入还是两个短输入，再数各自的长度。你看到的是运行发布的处理器得到的输入记录；顺序答案来自原始波形。

## 多一个采样点，多出来的是声音还是静音

在“30 秒少一点”“恰好 30 秒”和“30 秒多一点”三种情形间切换。三份录音开头都是完全相同的低铃，差别只在末尾，最后一种比整块多一个零采样点。为了放这一个点，处理器开启第二块，梅尔特征在批次轴上由 1 块变成 2 块。换到“补到 60 秒”，输入 WAV 的长度又变了，经过补齐后的特征与刚超过 30 秒的那例相同。

相反，选择“高铃、低铃合为一份”，声音的次序变了，位置数却与合并正序时相同。固定体积无法证明内容相同，检查内容还得看声学特征或参考波形。能从转写稿核哪些事实，则取决于转写保留了哪些声音信息。[论文怎样给语音回答打分](/zh-cn/papers/voxtral)

## 下载后复算两种任务

[下载提示音 CPU 实验包](/labs/chime-blocks/chime-blocks.zip)。进入解压后的 chime-blocks 目录，运行以下命令。第一条核八种情形中的样本身份、脉冲顺序和处理器记录，包括打开 WAV 头检查采样率。接下来两条把边界两侧的逐步计数打印出来。

~~~sh
python -B check.py
python -B run.py --case at-boundary
python -B run.py --case past-boundary
~~~

要重新计算梅尔特征，可按包内 README 安装固定处理器后运行 processor.py。基础实验不需要模型权重。对照新运行的形状、标记数和逐块特征时，请同时保存运行环境。若进一步运行完整模型，应保留生成原文，分别检查“谁先响”和“是否错误地复述提问”。扩到多卡后按原始素材组分片，将整组变体留在同一份评测里。

<details class="check-question"><summary>两份各一秒的录音都补成 30 秒，可以说录了 60 秒吗？</summary>

实录只有两秒。计算用到两块，补齐长度合计 60 秒，58 秒是附加的零采样点。

</details>

<details class="check-question"><summary>录音在第 480001 个点才结束，第二块有几个原文件里的点？</summary>

只有一个，其余用零补满。即使这个点本身也是零，原文件长度仍会触发分块。

</details>

<details class="check-question"><summary>哪个对照能区分“位置数一样”和“声音一样”？</summary>

比较合并正序与合并倒序。两者都只有一个块，但高、低铃的先后相反，逐块梅尔特征也随之改变。

</details>
