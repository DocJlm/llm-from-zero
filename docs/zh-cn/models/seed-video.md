---
id: model-seed-video
title: Seed视频：从首帧运动到联合音画与参考编辑
description: 以连续动作解释Seedance的版本演进，区分公开架构、产品能力、评价合同和训练数据摘要。
kind: model
part: Seed与多模态
family: "Seedance"
versions: ["Seedance 1.0", "Seedance 1.5 Pro", "Seedance 2.0", "Seedance 2.5 数据披露"]
order: 175
originalTitle: Seedance Technical Reports
originalUrl: https://arxiv.org/abs/2604.14148v1
sourceChecked: 2026-10-27
code: labs/152-turning-boat/seed-video-v1
prerequisites:
  - id: course-flow-matching
    title: 从噪声走向数据，速度该怎样学习
    link: /zh-cn/course/16-multimodal/flow-matching
related: [paper-seedance, paper-seedance-audio-video, paper-seedance-evaluation]
sources:
  - title: Seedance 1.0
    url: https://arxiv.org/abs/2506.09113v2
    version: v2，2025-06-28，26页
  - title: Seedance 1.5 Pro
    url: https://arxiv.org/abs/2512.13507v3
    version: v3，2025-12-23，11页
  - title: Seedance 2.0
    url: https://arxiv.org/abs/2604.14148v1
    version: v1，2026-04-15，26页
  - title: Seed透明度入口
    url: https://seed.bytedance.com/transparency
    version: 2.0与2.5训练数据摘要，各v1.0，2026-07-31
---

# Seed视频：从首帧运动到联合音画与参考编辑

## 1. 一段十秒钟的要求里藏着多少件事

“甲推门进来，拿起蓝杯，说‘轮到你了’，然后把杯子交给乙，走出房间。”如果只看一张截图，人物和蓝杯都正确，仍不能判断这段视频完成了要求。杯子可能凭空换了主人，声音可能来自乙，也可能所有动作都做了，却把交杯放在说话之前。

先把请求拆成可观察的约束：谁做动作，物体在何处，事件先后，声音属于谁，以及原参考中哪些东西必须保留。接下来比较模型版本，就能问清每一代解决了哪一类困难。

Seedance是Seed的视频生成路线。它与[Seed图像路线](/zh-cn/models/seed-image)共享生成、条件控制和评价这些问题，但视频新增了时间上的一致性。本文沿三份固定版本技术报告读到2.0，再单独介绍2.5产品与数据披露；不把后者补写成尚未公开的训练实现。

## 2. 1.0先把视频变成能够训练的序列

逐个像素处理长视频很昂贵。1.0用因果VAE压缩空间和时间，再在潜表示上训练生成主干。首帧单独处理，使一张图也能进入这一表示；后面的帧按时间倍率压缩。这里的“因果”描述编码时的时间依赖，不意味着整段生成只能逐帧自回归。

空间层处理一帧内的布局与文本条件，时间层连接帧间信息。交替使用它们，是用结构降低全时空注意力的负担。看似相同的角色能否在下一镜头保持，仍依赖数据、表示与训练，不能由“用了时间注意力”直接推出。

[1.0带读](/zh-cn/papers/seedance)用1帧、5帧和121帧手算这张账，并解释条件帧、mask和Refiner各自的作用。

## 3. 文本到视频与图像到视频提供的信息不同

只给“蓝杯”时，模型还要选择杯子的具体形状。给了参考首帧以后，杯子的外观已有答案，难点转为让它动起来并继续保持身份。因此T2V与I2V不能混用一个输入合同。

1.0通过清晰条件帧、零填充与二值mask表达图像条件。mask告诉模型哪些位置确实给了信息。一个已知的黑色画面与一个缺失的画面都可能有零值，若没有额外标记，二者无法区分。

在[转弯小船实验](/zh-cn/labs/turning-boat)中，首帧还包含文字未给出的转弯位置。文字组是有意减少信息的对照；比较时要先说清这一点，不能把结果统称为同信息条件下的架构胜负。

## 4. 多镜头要求把“发生什么”绑定到“何时发生”

“进门、拿杯、说话、出门”是一组有顺序的事件。如果描述只有“房间里两个人和一个蓝杯”，即使每帧都合理，也缺少训练顺序的明确条件。1.0报告讨论逐镜头描述、连续叙事以及提示扩写等环节。

提示扩写可以把简短请求变得具体，但也会增加新约束。读者应分别检查原请求、扩写文本和输出：扩写时若把蓝杯改成红杯，后续生成严格遵守扩写仍是端到端失败。不能只用扩写后的文字给自己评分。

## 5. 1.5让声音成为生成任务的一部分

给无声画面后配音乐，和联合生成说话、动作与环境声，评价目标不同。1.5 Pro报告描述联合音画生成路线，并强调同步、多语言、声音要求和表现力。公开材料没有给出足以复现的完整支路形状、token率与联合损失公式。

可以理解公开框架，却不能凭一张概念图猜出每层实现。[音画带读](/zh-cn/papers/seedance-audio-video)用原创事件时间轴解释三个独立错误：整体延迟、人物错配、事件顺序颠倒。校正延迟只解决其中一个。

## 6. 2.0把参考、编辑、续接放进同一个任务谱系

2.0报告覆盖文本/图像生成、参考驱动任务，以及编辑、续接和组合任务。此时“支持视频输入”还不够具体：输入是供模仿动作，还是要保留的原片？输出是新片段，还是在原结尾继续？声音是否也是条件？

设计测试时，先冻结这些角色。例如“保持甲的外观，把举杯改成挥手”至少有外观保持与动作修改两项。只复述人物外观会漏检编辑是否发生；只检测挥手会放过人物被换掉。联合通过需要同一请求同时满足两者。

## 7. 2.5增加的是哪些公开信息

[2.5发布文](https://seed.bytedance.com/en/blog/one-take-creation-flexible-referencing-introducing-seedance-2-5)介绍一镜到底与灵活参考等产品能力。单次最长30秒和多轮续接描述的是不同长度口径；产品页“延长两次”与发布文“多轮”也应分别保留。不能据此承诺某个接口今天无限续接。

这些页面帮助我们理解任务入口，却不能推出未公开的参数量、训练卡数、潜变量尺寸或具体损失。本文的架构推导固定归属于1.0及1.5的已公开范围，2.0的详细数表按报告版本引用。当前产品限制还应以使用时的官方界面为准。

## 8. 读评价先看分母，再看高分

2.0表2中，美学均分从1.5的3.19升到2.0的3.67，可用比例却由96.93%降到96.32%。二者可以同时为真：中间档样本提高，少量样本仍跌到低档。

表25另有“支持哪些任务”的勾叉。可见20行的支持数为20、9、13、10；正文还提到两项全不支持而采用22项口径。这是覆盖范围，不能与质量分直接相加。[评价带读](/zh-cn/papers/seedance-evaluation)会把均分、门槛、联合成功与覆盖率分别算清。

## 9. 训练数据摘要回答什么，没回答什么

官方透明度入口提供2.0与2.5各自的训练数据摘要。两份摘要采用区间或下限：例如文本token落在十亿至十万亿的范围，图像数量超过十亿，音频与视频各超过一百万小时。大范围披露并不是精确规模表。

两个版本都写“超过一百万小时”，既可能增长，也可能减少或相同。视频中的音轨还可能同时进入音频类别，不能把两类时数相加当作独立录制时数。数据截止、报告公开、区域发布和市场提供日期也不是同一个时间字段。提供方对数据处理的说明按其声明引用，不冒充独立审计。

## 10. 从读报告走到自己能验证的实验

先做[首帧与动作实验](/zh-cn/labs/turning-boat)，再做[节拍保留实验](/zh-cn/labs/beat-preservation)。前者检测静止画面为何能骗过简单的帧差指标；后者用真实PNG与短音WAV检验时间、事件身份和选择性修改，不能外推自然对话质量。

[原创伴随包](/labs/seed-video/seed-video-v1.zip)用标准库复核11组机制与数据区间问题。它包含已核历史表格和独立固定答案，另在DESIGN.md完整冻结新的训练、服务评价与多GPU方案。新增B/C/D入口属于设计，未实现或执行；有限算术通过不会给模型质量加分。

读者可继续主线[视频时间证据](/zh-cn/course/16-multimodal/video-time-evidence)、[视频生成](/zh-cn/course/16-multimodal/video-generation)与[统一多模态](/zh-cn/course/16-multimodal/unified-multimodal)，把“一个系统接受很多模态”与“每个模态都按同一时间合同完成任务”联系起来。

## 检查你是否能把证据用对

<details class="check-question">
<summary>一张漂亮截图为什么不能证明十秒请求完成？</summary>

截图不能显示事件顺序、跨帧身份与声音归属。至少要按整个请求检查动作、保持和时间。

</details>

<details class="check-question">
<summary>因果VAE是否说明生成主干只能逐帧生成？</summary>

不能。VAE编码的时间依赖与生成主干的采样方式是不同层次的设计。

</details>

<details class="check-question">
<summary>文字组不知道转弯位置，能否直接归因于架构弱？</summary>

不能。它是弱信息对照；须先区分输入信息差异，再讨论同信息组之间的架构差异。

</details>

<details class="check-question">
<summary>2.5产品页能补全1.5联合损失公式吗？</summary>

不能。版本与证据种类都不同；产品能力不提供缺失的训练实现。

</details>

<details class="check-question">
<summary>两份摘要都超过百万小时，能算增长率吗？</summary>

不能。缺少精确分子分母，且音视频类别可能重叠。

</details>

<details class="check-question">
<summary>伴随包通过后可以宣布复现Seedance吗？</summary>

不能。它验证固定历史数值和原创反例，没有调用或训练Seedance，也没有自然视频质量结果。

</details>


## 继续阅读Seed声音机制与同传

[Seed声音专题](/zh-cn/models/seed-audio)区分听写、合成、同传、全双工与场景生成。[Seed-TTS](/zh-cn/papers/seed-tts)解释音色解耦，[Seed-ASR交互](/zh-cn/papers/seed-asr#context-speech)展示上下文与声学冲突，[CLASI交互](/zh-cn/papers/clasi#interpretation-commit)比较首词、全程等待和遗漏，[LiveInterpret奖励交互](/zh-cn/papers/seed-liveinterpret#speech-reward)检查只追时长的漏洞。

[全双工带读](/zh-cn/papers/seed-full-duplex)继续到播放期间的收听与打断，[场景音频带读](/zh-cn/papers/seed-scene-audio)连接人物、台词和环境声。下载[声音原创伴随包](/labs/seed-audio/seed-audio-v1.zip)，解压运行`python -B run.py --out outputs/my-run`，再用`python -B verify_saved.py outputs/my-run`核保存记录。

包内14组有限核查使用242个所选公开数值及原创反例；DESIGN.md另给上下文学习、读写策略、真实媒体评价与CPU至多GPU完整增量设计。B/C/D新增入口尚未实现或执行，既有实验结果保持各自范围。


## 继续阅读Seed空间机制

生成运动可以为关节估计提供先验，但不是对真实机构的测量。[Seed3D2.0带读](/zh-cn/papers/seed3d-2)区分部件、关节与物理验收，[Seed空间路线](/zh-cn/models/seed-spatial)把视频、资产与几何重建的任务边界接起来。
