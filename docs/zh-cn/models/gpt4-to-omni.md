---
id: model-gpt4-to-omni
title: 从 GPT-4 到 GPT-4o，转成文字时会丢掉什么
description: 用两段文字相同的录音，追踪转写、语言模型与合成之间的交接，再读懂发布材料中的响应时间和能力范围。
kind: model
part: 语言模型的历史演进
order: 365
family: OpenAI GPT
versions:
  - GPT-4，2023 年技术报告 v1
  - GPT-4o，2024 年 5 月发布文与 8 月系统卡
sourceChecked: 2026-12-10
prerequisites:
  - id: model-gpt-early
    title: GPT 的前三步与上下文学习
    link: ./gpt-early
related:
  - model-openai-reasoning
  - paper-gpt4-scaling
  - course-speech-generation-dialogue
  - lab-multimodal-evidence-assistant
  - course-inference-benchmark
  - model-gpt-oss
sources:
  - title: GPT-4 Technical Report
    url: https://arxiv.org/abs/2303.08774v1
    version: 2023-03-15，v1，摘要与第 2、3 节
  - title: Hello GPT-4o
    url: https://openai.com/index/hello-gpt-4o/
    version: 2024-05-13，模型输入输出、旧语音模式、端到端训练及首发开放顺序
  - title: GPT-4o System Card
    url: https://cdn.openai.com/gpt-4o-system-card.pdf
    version: 2024-08-08，第 1 页，引言及训练数据范围
---

# 从 GPT-4 到 GPT-4o，转成文字时会丢掉什么

老师请你听两段录音。第一段里，小李独自说“交了”。第二段里，小李说“交了”的同时，小吴也在说话。假设转写程序给两段都只写下“交了”。老师接着问：“有没有两个人同时开口？”如果你手里只有这两个字，两份输入就完全一样了。即使给你一本更大的字典，也找不回被省略的时间重叠。

[早期 GPT 的实验](./gpt-early)让我们比较过怎样用文字描述任务、给出示例。现在多问一步：到模型作答时，究竟还有哪些证据留在输入里？

## 2023 年，图片和文字可以一起成为问题

设想一张签到表，同一行里左格是姓名，右格是提交次数。只留下“张、李、2、3”四段文字，会丢掉谁对应哪一格。把原图连同“李交了几次？”一起提交，模型还有机会使用行列位置。GPT-4 技术报告描述的输入可以是图像与文字，输出是文字。能接收图像是接口性质；要判断它是否读对这张表，还得逐行核答案。

报告把 GPT-4 描述为用下一个 token 预测进行预训练的 Transformer 类模型，后来使用人类反馈强化学习。它列出公开与获许可的数据来源类别。模型大小、硬件、总训练计算量和足以重建训练集的明细都留有空白。要读它的训练规模实验，可以拿较小模型与大模型的**相对计算量**作比较；要预订机器从头训练同款模型，这份报告给不出设备清单。[GPT-4 原报告，第 2 节](https://arxiv.org/pdf/2303.08774v1#page=2) · [两张外推图的带读](../papers/gpt4-scaling)

## 2024 年，语音在哪一步变成了文字？

2024 年 5 月的发布文回顾了旧语音模式。第一步从声音转出文字；第二步由 GPT‑3.5 或 GPT‑4 读文字、写回复；第三步合成声音。第一步若没有写下谁和谁同时开口，第二步就从相同的记录开始推断。最后换一种悦耳的嗓音，并不会给中间模型补回这条证据。

GPT‑4o 的发布文和系统卡描述了另一条路径。作者说文本、视觉与音频一起端到端训练，由同一网络处理。问题里的语音可以直接作为模型输入，同时说话、语气和背景声因而有机会影响回答。是否实际用了其中某个线索，还要做对照。例如，把说话文字保持不变，只改变两个人的起声时间，记录模型是否随证据改变判断。这是可以实施的实验设计，本节的两段录音场景是教学假设。[GPT‑4o 发布文](https://openai.com/index/hello-gpt-4o/) · [系统卡第 1 页](https://cdn.openai.com/gpt-4o-system-card.pdf#page=1)

读发布文时还要记下日期。作者描述的模型输入包括文字、音频、图像和视频，输出包括文字、音频和图像。2024 年 5 月 13 日公告中，ChatGPT 先开始推出文本与图像能力，新语音模式安排在接下来的数周分批测试。这回答了两个不同的工程问题：模型设计支持哪些信号，当时的用户能从哪个入口提交它们。[发布时的开放安排](https://openai.com/index/hello-gpt-4o/)

## 最快 232 毫秒，平均 320 毫秒，那么最慢的一批呢？ {#voice-wait}

旧语音模式配 GPT‑3.5、GPT‑4 时，作者给出的平均延迟分别为 2.8 秒和 5.4 秒。GPT‑4o 响应音频输入最快为 232 毫秒，平均为 320 毫秒。232 和 320 来自不同统计量。这些发布数字没有逐请求记录，不能直接算出第 95 百分位，也不能拆出转写、排队和合成分别耗时多久。[原始数字](https://openai.com/index/hello-gpt-4o/)

自己造十次等待来试试。下面两组都能满足“最快 232、平均 320”，单位都是毫秒。把等待时间从短到长排序，采用最近秩定义，第 95 百分位取第 ⌈0.95×10⌉ 个数，即第十个数。

~~~python
from math import ceil
from statistics import mean

samples = [[232] + [320] * 8 + [408], [232] * 9 + [1112]]
for times in samples:
    ordered = sorted(times)
    p95 = ordered[ceil(0.95 * len(ordered)) - 1]
    print(min(times), mean(times), p95)
~~~

两行分别打印 `232 320 408` 和 `232 320 1112`。第二组九次很快，第十次很慢，均值仍与第一组完全相同。这里的两列原始等待时间都是本书构造的。若要给自己的语音助手定延迟目标，可以在同一计时边界保存每条请求的耗时，再到[第 1311 节](../course/13-inference-deployment/benchmark)比较分位数、失败请求和测量条件。

到了 o1 的数学评测，回答一次能花多少计算，与同一道题可以交几份候选，又成了两项不同的约定。[从 o1 到 o3 的作答预算](./openai-reasoning)

## 读者练习

1. **转写中找到“6除以9”，能确认整句话说对了吗？** 打开[多模态证据助手实验](../labs/multimodal-evidence-assistant#transcript-reader)，查 B5 的字符区间，再抄下命中之后的两个字。能定位字符和能支持整条主张，需要分别记录。这个实验使用课程保存的转写。
2. **怎样检验模型真的利用了说话重叠？** 先固定两人的文字、音色、响度与问题。一组分开说，一组在指定区间同时说。在两组上分别记录回答及其所引的时间证据。还可以加一组只给相同转写文字的条件，观察作答是否还能追随时间改变。
3. **一次产品更新的得分更高，已经能证明回答更可靠吗？** 对照[第 1006 节的真实更新复盘](../course/10-finetuning/preferences-and-reward-models#feedback-and-agreement)，把用户反馈和事实正确性分别列在表里，再写出各自的分母。
