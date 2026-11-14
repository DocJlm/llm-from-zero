---
id: model-voxtral-tts
title: Voxtral TTS 怎样把一句文字读成声音
description: 沿一帧 80 毫秒的声音追踪语义编号、36 个声学等级和生成顺序，再拆开训练与播放。
kind: model
part: Mistral 与多模态模型
family: Mistral / Voxtral
versions: ["Voxtral-4B-TTS-2603"]
order: 307
code: labs/171-codec-packing
sourceChecked: 2026-11-14
prerequisites:
  - id: course-speech-generation-dialogue
    title: 模型怎样发出声音并参与对话
    link: /zh-cn/course/16-multimodal/speech-generation-dialogue
related: [paper-voxtral-tts, lab-codec-packing, model-voxtral, course-flow-matching]
sources:
  - title: Voxtral TTS 技术报告
    url: https://arxiv.org/html/2603.25551v1
    version: v1
  - title: 2603 发布配置与模型卡
    url: https://huggingface.co/mistralai/Voxtral-4B-TTS-2603/tree/b81be46c3777f88621676791b512bb01dc1cb970
    version: 固定 b81be46
---

# Voxtral TTS 怎样把一句文字读成声音

“车到了。”站在路边平静地告诉朋友，和看见末班车突然出现时喊出来，文字相同，音高、停顿和节奏却可能很不同。让机器读出这三个字，需要解决两个问题：接下来读什么，以及这一小段声音该怎样响。

Voxtral TTS 把生成过程拆成两层。主干沿时间逐帧向前，每步预测一个语义编号，并把当前状态交给另一套网络，估计这一帧的声学细节。最后由音频解码器把编号变成波形。这里的“语义编号”是学出来的码本索引，一个编号没有可以查字典得到的汉字释义。[报告图 2](https://arxiv.org/html/2603.25551v1#S2.F2)

## 一帧里装了些什么

编码器先看单声道波形。采样率为 24 kHz，每 240 个点组成一小块，一秒得到 100 块。时间轴连续三次减半后，每秒剩 12.5 帧，所以一帧对应 80 毫秒。编码器给每帧一个 292 维向量，前 256 维用来选语义码字，后 36 维分别选声学等级。[图 3 与表 1](https://arxiv.org/html/2603.25551v1#S2.F3)

语义分支将向量与 8192 个候选码字逐个比较，选距离最近的一个。声学分支先用 tanh 把每个数压到 −1 至 1，再映射到 0 至 20 并取整。假设某个声学维度的原值是 0.01，压缩后仍接近 0.01，映到编号轴约为 10.10，取整得到 10。原值换成 0.02，也会得到 10。解码器可以查回 10 对应的代表值，却无法知道原值是哪一个。[动手改变一个声学值](/zh-cn/labs/codec-packing)

37 枚编号各有嵌入表，查到的向量相加后只占主干的一个时间位置。两秒钟有 25 帧，共 $25\times37=925$ 枚编号，沿时间推进 25 步。把每帧的 37 枚编号排成串、让主干连续预测 37 次，会改变原模型的计算过程。[语义与声学嵌入的配置](https://huggingface.co/mistralai/Voxtral-4B-TTS-2603/blob/b81be46c3777f88621676791b512bb01dc1cb970/params.json)

## 训练时，哪一部分有标准答案

论文把一份训练样本写成三段。第一段是一位说话人的参考声音，第二段是要朗读的文字，第三段是这位说话人读相应内容的目标声音。参考与目标可以取自同一说话人的不同时间。计算生成损失时只用目标声音的位置。否则模型会被要求重建本应作为提示交给它的内容。

语义头用分类损失学习下一帧的离散编号，声学分支用速度回归学习如何把噪声移向目标声学表示。设想某一维的目标值比当前值小，预测只给“往下”的方向还不够，数值求解时步长和速度一起决定移动多远。推理时，作者采用八次函数评估；最终得到的连续声学值还要离散化，才能与语义编号一起进入下一步。语义头也可以生成专门的结束标记。[流匹配的步长与方向](/zh-cn/course/16-multimodal/flow-matching) · [训练目标](https://arxiv.org/html/2603.25551v1#S3)

## 为什么第一段音频先于最后一个字到达

生成编号和重建波形可以并行推进。生成端攒够一批新帧就交给解码端，同时带上一段历史帧，使解码器处理边界时能接上过去的声音。第一块可播放时，后面整句还可能在生成。因此要分别记录首段可播放时刻、每段是否赶上播放，以及整句的总用时。[服务设置与评测带读](/zh-cn/papers/voxtral-tts)

2603 模型卡列出九种语言、二十个预设声音，并为权重和所附参考声音标注 CC BY-NC 4.0。前面 Voxtral 识别模型的发布许可需要另查。教学实验使用人工编号，读者可以直接核它们经过量化与打包的过程。[固定模型卡](https://huggingface.co/mistralai/Voxtral-4B-TTS-2603/blob/b81be46c3777f88621676791b512bb01dc1cb970/README.md)

<details class="check-question"><summary>两秒的 925 枚编号为什么只占 25 个音频时间位置？</summary>

每一帧的 37 枚编号同时描述一段 80 毫秒的声音。各自查表后相加，形成一个主干输入向量。

</details>

<details class="check-question"><summary>把编号 10 打包再解包，能恢复量化前的 0.01 吗？</summary>

解包能恢复整数 10。因为 0.01 和 0.02 等多个原值都映到 10，精确原值在量化时已经丢失。

</details>

<details class="check-question"><summary>参考录音与目标录音都是同一人，为什么仍然要分开？</summary>

参考录音提供声音条件，目标录音提供这次训练要预测的答案。把参考位置也算入损失会改变任务和分母。

</details>
