---
id: paper-voxtral-3
title: 带读 Voxtral 3，术语找全了还会错在哪
description: 拆开指定语言、发言人匹配、热词提示和合成发音四种比较，复核九张图的分母和评分者。
kind: paper
part: 语音识别与语音合成评测
originalTitle: Voxtral 3
originalUrl: https://mistral.ai/news/voxtral-3/
order: 311
sourceChecked: 2026-11-14
prerequisites:
  - id: course-speech-recognition
    title: 从声音帧到一段转写
    link: /zh-cn/course/16-multimodal/speech-recognition
related: [model-voxtral-3, lab-speaker-assignment, paper-voxtral-realtime, paper-voxtral-tts]
sources:
  - title: 发布文与图表数据
    url: https://mistral.ai/news/voxtral-3/
    version: 2026-10-20
  - title: MeetEval 说话人匹配
    url: https://github.com/fgnt/meeteval/blob/bd4e1a878dcd40ead241e0e55466315405f85bde/meeteval/wer/wer/cp.py
    version: 固定 bd4e1a8
---

# 带读 Voxtral 3，术语找全了还会错在哪

仓库交接要提到两种货品，代码分别是 jade 和 amber。字幕把两个代码都写了出来，却在末尾多写一个没有人说过的 opal。只检查“该找的术语找到了几个”，它仍然得满分。读 Voxtral 3 发布文的关键术语图时，先找清楚它统计了什么，再决定还缺哪一项检查。[发布文的转写评测](https://mistral.ai/news/voxtral-3/)

## 重叠柱里的两个高度能相加吗

发布方在 Earnings-22 材料上向系统提供术语提示，还混入随机数量的干扰词，范围是 0 至 100 个。对 Small 而言，无提示时的召回率是 81.4%，有提示时是 94.6%。两条柱子画在同一位置，表示两种条件下的绝对值；露出的那一截表示 $94.6-81.4=13.2$ 个百分点。图上没有给出每个干扰词被误抄了多少次。要查“模型会不会把给过的词硬写进去”，应保留参考中没出现的提示词，再检查它们有没有出现在候选里。[自己加一个干扰词](/zh-cn/labs/speaker-assignment)

## 字抄对了，为什么分人转写仍会扣分

发布文用 cpWER 比较分人转写。它先将同一人说过的词按先后接起来，再给候选中的说话人找一套总词错最少的对应关系。整场都把甲叫成 X 不影响归属；只把甲的一句话挪给乙，却会让甲少一段、乙多一段。检测“谁在几秒开始说话”还需要时间边界。没有这些边界，也能先检查词和说话人是否配对正确。[MeetEval 的匹配实现](https://github.com/fgnt/meeteval/blob/bd4e1a878dcd40ead241e0e55466315405f85bde/meeteval/wer/wer/cp.py)

图中 Small 为 18.4%，Mini 为 18.6%，是五个公开数据集上的宏平均。AMI 与 AISHELL 使用 30 分钟版本以便不同服务处理。这个差值没有给出具体哪一段录音改进，也不能直接当作“18.4% 的说话时长判错”。再往下看 Artificial Analysis 图，它汇总另外三个数据源并使用加权指数。两个纵轴即使都提到词错率，也不能跨图比较高低。[原图与图注](https://mistral.ai/news/voxtral-3/)

## 两张 FLEURS 图用了哪批语言

离线识别图取七个系统共同支持的 45 种语言，分别比较事先告知语种和自动判断语种。日、韩、泰、中按字符计错，其余按词计错。Small 在这两种条件下是 4.0% 和 4.1%。实时识别图换成了 35 种语言，其中日、韩、中按字符计错，而且图内有一个离线基线。即使认出了相同的模型家族，也要先对齐输入、评测语言、流式条件和计分单位。[实时识别如何计分](/zh-cn/papers/voxtral-realtime)

## 发音评测是谁在听

合成部分的四幅散点图把价格和质量分别放在横轴与纵轴。以发音控制图为例：300 句英文各含一个罕见或生造词，一半容易、一半难，每个系统使用两种声音。自动裁判拿到目标音标再听合成片段，Voxtral 的纵坐标是 86.83%。多语图则选用了 377 条提示，先按语言计算 1–5 分的裁判均分，再把 11 个语种的均分等权平均。另一张英文表现力图用了 237 条提示。它们各自能支持的结论取决于提示的选择和裁判任务。2603 报告里请真人在两段声音中选择的胜率，需要单独看。[2603 盲听设置](/zh-cn/papers/voxtral-tts) · [Voxtral 3 的模型与会话](/zh-cn/models/voxtral-3)

<details class="check-question"><summary>提示前后召回率差 13.2 个百分点，能否算出多抄了几个无关词？</summary>

需要无关提示词列表和逐条候选转写。仅有目标词被找回的比例，不能推算无关词的误报数。

</details>

<details class="check-question"><summary>甲、乙的标签整场对换，为什么 cpWER 仍可能为零？</summary>

标签名称没有固定身份含义。若用同一套一对一映射即可还原每个人的完整词序，最小匹配代价就是零。

</details>

<details class="check-question"><summary>多语图的 377 条提示是不是每条都占总体分数的同一权重？</summary>

图注先求各语言均分，再在 11 种语言间等权。只有各语言提示数等条件相同时，才与逐提示等权完全一致。

</details>
