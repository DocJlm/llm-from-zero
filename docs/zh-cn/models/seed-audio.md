---
id: model-seed-audio
title: Seed声音模型：听写、合成、同传和实时对话
description: 用同一段对话区分识别、生成、翻译、全双工和声音场景，沿关键原文追踪机制与评价边界。
kind: model
part: Seed与声音模型
family: "Seed 音频模型"
versions: ["Seed-TTS", "Seed-ASR", "CLASI（LiveInterpret 1.0）、LiveInterpret 2.0", "Seeduplex", "Seed Audio 1.0", "SeedRealtime"]
order: 176
originalTitle: "Seed-TTS: A Family of High-Quality Versatile Speech Generation Models"
originalUrl: https://arxiv.org/abs/2406.02430v1
sourceChecked: 2026-10-27
code: labs/106-speech-generation/seed-audio-v1
prerequisites:
  - id: course-audio-inputs
    title: 声音怎样变成模型输入
    link: /zh-cn/course/16-multimodal/audio-inputs
related: [paper-seed-tts, paper-seed-asr, paper-clasi, paper-seed-liveinterpret, paper-seed-full-duplex, paper-seed-scene-audio]
sources:
  - title: "Seed-TTS: A Family of High-Quality Versatile Speech Generation Models"
    url: https://arxiv.org/abs/2406.02430v1
    version: v1，2024-06-04，18页
  - title: "Seed-ASR: Understanding Diverse Speech and Contexts with LLM-based Speech Recognition"
    url: https://arxiv.org/abs/2407.04675v2
    version: v2，2024-07-10，20页
  - title: "Towards Achieving Human Parity on End-to-end Simultaneous Speech Translation via LLM Agent"
    url: https://arxiv.org/abs/2407.21646v2
    version: v2，arXiv 2024-08-30，PDF首页2024-09-02，28页
  - title: "Seed LiveInterpret 2.0: End-to-end Simultaneous Speech-to-speech Translation with Your Voice"
    url: https://arxiv.org/abs/2507.17527v3
    version: v3，arXiv 2025-07-27，PDF首页2025-07-29，17页
  - title: "Seeduplex官方发布文"
    url: https://seed.bytedance.com/en/blog/introducing-seed-full-duplex-speech-llm-attentive-listening-robust-interference-suppression-enabling-more-natural-interaction
    version: 2026-04-09，全文文字及两静态图
  - title: "Seed Audio 1.0官方发布文"
    url: https://seed.bytedance.com/en/blog/from-speech-to-audio-creation-introducing-the-seed-audio-1-0-audio-creation-model
    version: 2026-07-20，全文文字及三静态图
  - title: "SeedRealtime官方发布文"
    url: https://seed.bytedance.com/en/blog/seedrealtime-audio-visual-full-duplex-llm-released-toward-omni-modal-natural-interaction
    version: 2026-08-05，全文文字；演示音视频另属媒体证据
---

# Seed声音模型：听写、合成、同传和实时对话

## 1. “把蓝杯留在桌上”可以是五种任务

有人对着麦克风说：“把蓝杯留在桌上，红杯交给小林。”把声音变成这行文字，是识别。给定这行文字，让机器用某种声音读出来，是合成。听中文、同时给出英文，是同传。机器说话时又听见“等等，红杯也留下”，需要停止或改口，是实时对话。

如果要求“先有推门声，两个人交谈，远处传来雨声”，目标又变成一个包含角色、台词和环境的声音场景。同样有音频输入或输出，问题和验收方法却不同。

| 任务 | 给模型什么 | 希望得到什么 | 一个容易漏掉的失败 |
| --- | --- | --- | --- |
| 听写 | 声音与可选上下文 | 转写文字 | 把上文提过、实际没说的专名填进去 |
| 合成 | 文字与参考声音或风格 | 波形 | 字没错，但人物音色或语气漂移 |
| 同传 | 还没说完的源语言 | 稳定译文或翻译语音 | 首句很快，后半句积压或遗漏 |
| 全双工 | 持续输入与正在播放的输出 | 继续听、说、停或回应 | 电视声让机器误答，用户打断却没停 |
| 场景生成 | 角色、台词、环境与时间要求 | 多元素声音片段 | 每个声源都有，出现时机却不对 |

这些任务共享[声音输入基础](/zh-cn/course/16-multimodal/audio-inputs)，但不能共用一个“准确率”当总成绩。

## 2. 2024年，先理解听和说的不同瓶颈

[Seed-TTS](/zh-cn/papers/seed-tts)先用语言模型生成语音内容token，再用扩散模块补出声学细节，最后由声码器产生波形。它研究参考音色、表现力、音色转换和强化学习。另一条DiT变体直接生成连续声学潜表示，减少对自回归语音token的依赖。

[Seed-ASR](/zh-cn/papers/seed-asr)反过来处理声音到文字。声学编码器先学习听觉表示，转换器将声音序列接入语言模型。难点不只是谁的词表更大，还包括怎样让语言常识帮助识别，同时不压过真实声音。

把两者想成镜像有助于入门，却不能据此推断它们共享所有参数、码本或训练资料。公开报告没有给出这种统一实现的证据。

## 3. 同传把等待变成模型的决定

离线翻译可以等整句话结束。同传面对“把蓝杯……”，现在开口，还是等“留在桌上”？过早可能猜错，等太久又失去用途。

2024年的[CLASI](/zh-cn/papers/clasi)以输入、检索、读记忆、输出和更新记忆组成循环。它学习只提交已经完整的语义片段，保留尚未完成的尾部；这个版本输出翻译文字。官方后来的发布文把它对应到LiveInterpret 1.0。

2025年的[LiveInterpret 2.0](/zh-cn/papers/seed-liveinterpret)进一步生成翻译语音，并研究单轮与整段奖励。除了译得对，还要控制什么时候发声、说多久、前后信息是否连贯，以及输出声音如何保持说话者特征。

## 4. 会流式输出，还不等于会同时听说

一个系统可以很快逐块合成声音，却在播放时完全不接收新话语。流式合成回答的是“输出如何尽早送出”，全双工回答的是“输出期间如何继续理解输入并决定动作”。

Seeduplex的2026年发布文把注意力放在干扰抑制、用户是否结束、打断和对话节奏。SeedRealtime随后增加连续视觉与时间信息：不仅听见“这个”，还要知道用户正指着哪个对象，以及现在是否应该主动发话。[全双工带读](/zh-cn/papers/seed-full-duplex)用同一个房间里的三种声音说明这些判定。

这些发布文提供产品机制说明和提供方评价，未公开全部支路、训练损失和服务配方。理解问题的结构，不需要虚构这些细节。

## 5. Seed Audio把一句台词扩展成一个场景

“甲低声说话，乙接着回答，窗外持续下雨。”这不只是把两句文字分别送进TTS再拼接。模型还要组织人物、距离、背景声、重叠和时机。

Seed Audio 1.0公开描述以语言模型安排场景语义控制、以扩散模块生成高保真声学潜变量的框架。人物台词支持100ms粒度的提示时间控制，单次片段可达两分钟并支持续接。这些单位分别说明控制与生成长度，不能读成100ms响应延迟，也不表示每种音效都有同样的时间精度。

[场景音频带读](/zh-cn/papers/seed-scene-audio)把文字造音色、条件音频生成和多语言文字到音频三组评价分开。输入条件不同，不能把一张图的相对提升扣到另一张图的绝对比例上。

## 6. “更像人”需要拆成可以检查的事实

说得像同一个人、文字更正确、韵律自然、对话节奏合适，是四个不同目标。一个模型可能为了降低识别错误而读得过慢、过分清楚，客观转写成绩提高，听感却变差。它也可能只翻译最容易的半句，首词很快，重要信息却没交付。

本组带读保留这些反例：TTS的DiT变体不是每种语言WER都更好；CLASI标题成绩与完整领域集不同；LiveInterpret的语音评分比文字评分多了听觉条件；全双工图中的分数差不能直接当相对百分比。

“接近人类”必须跟着任务、样本、评分规则和对照条件。它不能自动推出所有声音任务都已解决。

## 7. 用三种可操作例子连接机制

先在[上下文听写交互](/zh-cn/papers/seed-asr#context-speech)改变上文权重，看低声学概率的词怎样被推到前面。再在[语义提交交互](/zh-cn/papers/clasi#interpretation-commit)保持首句时间相同，改变后续等待和遗漏。最后在[奖励交互](/zh-cn/papers/seed-liveinterpret#speech-reward)发现少说一半也可能拿满时长奖励。

这些例子用明确数字解释机制，不替代真实声音。进一步实验把[参考音色](/zh-cn/labs/reference-voice)和[音画时钟](/zh-cn/labs/beat-preservation)中的身份与时间合同接过来，再分别设计识别、同传和播放测试。

## 8. 自己复算并设计模型实验

下载[Seed声音原创伴随包](/labs/seed-audio/seed-audio-v1.zip)。解压进入目录，运行`python -B run.py --out outputs/my-run`，再运行`python -B verify_saved.py outputs/my-run`。它提供公开数值和原创反例的有限检查；数据来源、固定答案与完整实验设计均在包内。

实验设计把CPU算术、可公开实现的替代模型、真实服务评价与多GPU资源测量分层。新增训练/服务入口的实现状态在DESIGN.md明确列出；闭源模型没有公开的训练接口，不能用一个相似小模型冒充它的复现。声音质量需要真实材料和听评，不能由事件表或程序通过自动获得。

## 检查你能否解释这个例子

<details class="check-question">
<summary>同一段波形送入模型，为什么不能只说这是“音频任务”？</summary>

还要明确目标输出。转写、翻译、参考音色条件和场景续接使用波形的角色不同；输入相同不等于评分合同相同。

</details>

<details class="check-question">
<summary>播放一块、生成下一块，就算全双工吗？</summary>

这只能证明输出可分块。全双工还需要在播放期间持续理解输入，并正确处理发话对象、结束、干扰和打断。

</details>

<details class="check-question">
<summary>CLASI的文字译文读得流畅，能说明其语音输出自然吗？</summary>

不能。该版本输出文字，语音到语音在报告中仍属后续方向。文字与语音质量须分别取得证据。

</details>

<details class="check-question">
<summary>100ms控制粒度和两分钟输出能推算实时率吗？</summary>

不能。前者是台词提示的时间粒度，后者是片段长度。实时率还需要实际生成耗时和硬件、批次等条件。

</details>

<details class="check-question">
<summary>音色相似度提高时，其他声音能力一定提高吗？</summary>

不一定。发音、自然度、跨句变化和指令遵循仍可变差。音色嵌入只是一个投影，不能代替完整听感。

</details>

<details class="check-question">
<summary>伴随包算术全部通过，可以给Seed模型贴复现成功吗？</summary>

不能。它验证固定数据和机制反例，没有运行这些模型。模型质量、声音听评、端到端延迟和训练都要各自记录。

</details>
