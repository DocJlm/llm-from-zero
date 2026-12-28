---
id: lab-codec-packing
title: 声音码本实验，两秒钟能装进多少字节
description: 改变帧数、编号写法和一个连续声学值，比较浏览器生成的真实字节，并在 CPU 上逐个还原编号。
kind: lab
part: 语音合成与离散表示
order: 309
hardware: CPU，Python 标准库。实际码本核查与单卡至多卡实验设计见说明。
code: labs/171-codec-packing
prerequisites:
  - id: course-speech-generation-dialogue
    title: 模型怎样发出声音并参与对话
    link: /zh-cn/course/16-multimodal/speech-generation-dialogue
related: [model-voxtral-tts, paper-voxtral-tts, course-speech-generation-dialogue, course-audio-inputs]
sources:
  - title: Voxtral Codec 量化与码率
    url: https://arxiv.org/html/2603.25551v1#S2.SS1
    version: 表 1 与公式
  - title: 固定声学量化实现
    url: https://github.com/vllm-project/vllm-omni/blob/e25c9682a7315d9ecccb9c17266f21f2a0b31f81/vllm_omni/model_executor/models/voxtral_tts/voxtral_tts_audio_tokenizer.py
    version: 固定 e25c968
---

<script setup>
import CodecPackingLab from '../../.vitepress/theme/components/CodecPackingLab.vue'
</script>

# 声音码本实验，两秒钟能装进多少字节

假设你已经拿到了两秒声音的全部编号，一共 25 帧。每帧有一个 0 至 8191 的语义编号，还有 36 个 0 至 20 的声学编号。把它们装进文件时，可以给每个编号留固定数量的位，也可以先给整帧编一个大号。先猜哪种占空间少，再切换“编号写法”，保存文件看看。

<CodecPackingLab />

## 留五个位，为什么还有十一种写法用不到

四位只能表示 16 种数，放不下 21 个等级，因此单独保存一个声学编号至少要五位。五位能表示 32 种数，其中 21 到 31 都不会出现在合法声学记录里。语义编号恰好需要 13 位，每帧合计 $13+36\times5=193$ 位。

把整帧当作一个编号，思路和钟表相似：三个小时加五分钟可以写成 185 分钟，取余 60 又可以还原那五分钟。这里从语义编号出发，每读到一个声学编号，就把已有值乘 21 再加上它。反过来，每次除以 21 取余，就找回最后一个声学编号。整帧共有 $8192\times21^{36}$ 种合法组合，定宽存整帧需要 172 位。25 帧分别需要 4825 位和 4300 位。只在整段末尾补到整字节，得到 604 字节和 538 字节。[码本在模型里怎样形成](/zh-cn/models/voxtral-tts)

## 换一个数，字节什么时候才改变

固定帧数和编号写法，把首个声学值从 0.01 切到 0.02。它们都量化成 10。开头字节保持相同，后续编号又没有动，所以整个文件也相同。换到 0.2，编号变成 12，文件内容便会改变，长度仍然一样。若选择零帧，就没有能修改的首个值，两种写法都输出空文件。

这些样本由确定的整数规则构造。按钮保存的是实际二进制负载；要读回它，接收方还需知道帧数和编号写法。重建声音则需要另外的解码器。比较压缩与音质时要同时记录输出字节、原音、重建音频和评价方法。[论文的编码器对照](/zh-cn/papers/voxtral-tts)

## 下载后逐个解回编号

[下载声音码本 CPU 实验包](/labs/codec-packing/codec-packing.zip)。解压进入 codec-packing 目录，运行下面三条命令。前两条生成标准样本，打印字节数并把结果解回去。第三条另查空文件、最大编号、非法编号和末尾补位。

~~~sh
python -B run.py --frames 25 --mode fields
python -B run.py --frames 25 --mode rank
python -B check.py
~~~

再把网页保存的文件交给 Python。选“整帧编号”、25 帧、首值 0.02，保存到解压后的目录，运行 `python -B read_payload.py codec-rank-25.bin --frames 25 --mode rank`。第一帧的首个声学编号应为 10。改成 0.2 再保存，编号变为 12。两次的默认文件名相同，如果浏览器在第二份文件名里加了序号，命令里也要换成实际文件名。

为什么都写出 538 字节，却不能直接和 `run.py` 的默认样本逐字节比？看 `sample_frames`，第 0 帧第 0 个声学编号为 $(0+3\times0)\bmod 21=0$。网页把这一项换成了你选的数值量化后的编号。读回时要按实际选择对照首项。包内 README 另列语音重建和单卡、多卡吞吐的实验条件。

<details class="check-question"><summary>零帧为什么不需要用一个零字节作标志？</summary>

本实验由调用方单独提供帧数。零帧的负载为空；若要设计自描述文件，可以另加文件头并单独计费。

</details>

<details class="check-question"><summary>25 帧按 172 位写，要在末尾补几位？</summary>

4300 位除以 8 余 4，再补 4 位，最终 538 字节。不能把每帧都单独补成 22 字节后再乘 25。

</details>

<details class="check-question"><summary>哪个步骤能一字不差地还原，哪个步骤会丢失信息？</summary>

两种打包都精确还原所有离散编号。量化把一段连续范围并到同一等级，因此通常不能恢复量化前的原值。

</details>
