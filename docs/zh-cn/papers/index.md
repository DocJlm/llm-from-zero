---
id: navigation-papers
title: 论文与博客带读
description: 从研究问题、方法和公式读到实验、附录与配套代码。
kind: navigation
order: 3
outline: false
---

# 论文与博客带读

一条曲线升高了，是方法更好，还是用了更多数据？先选一篇，找到作者做比较时固定的条件。

<ContentDirectory kind="paper">

::: details 第一次读论文，先查哪几项？

一张曲线往上走，可能说明方法有效，也可能只是模型更大、数据更多或评测条件不同。读论文，就是把这些可能性逐一分清楚。

带读会从作者的问题开始，解释方法和关键公式，再检查基线、图表、消融和附录。能对应到源码的地方会指出具体位置；作者的解释、实验直接支持的结论和仍需验证的推测会分别说明。

不需要一开始就把全文每个符号都读懂。先写下一句你想核查的结论，再沿着它找到实验设置和证据。读完以后，试着设计一个更小的实验，看看自己是否真正理解了方法。

读 [Transformer 的图 1 和表 3](./attention-all-you-need)，把“请关门”译到一半，看看八个头能查哪些位置。再把八头改成一头，算算少了多少权重。

读[TinyStories原文](./tinystories)，沿生成材料、评分、重叠与神经元图，判断每项观察能支持多大的结论。

在 [MiMo-V2.6 图 13](./mimo-v2-6#fixed-prefix)里沿一次学生错答区分固定历史与新续写，再看两张表分别给哪次训练计数和打分。

:::

::: details 训练、奖励与推理

从[原始GLM](./glm)把缺词句子变成输入、标签与位置编号，再检查多层信息路径和论文比较条件。

沿[GLM-130B训练记录](./glm130b)，区分梯度缩放与参数更新、最终配置与中间恢复，以及量化结果的适用条件。

[ChatGLM家族报告](./chatglm)把服务、开放模型和工具系统放在一起。沿着版本身份、缓存、评测分母和工具证据，读清每项结论的条件。

[GLM-4.5带读](./glm45)从奖励怎样连到梯度开始，核对平均方式、长交互和图表证据。

[GLM-V带读](./glmv)把平均保留组数、凑齐概率、倍率EMA与跨域证据拆开核对。

[GLM-5带读](./glm5)比较重要性权重是否求导，拆开硬mask、PPO和CISPO。

[Bebop带读](./bebop)从残差校正检查接受率目标、条件前缀与熵的适用边界。

:::

::: details 稀疏注意力、声音与视频

[MiniMax‑01带读](./minimax01)从三步状态、分块与信息丢失反例，读到长上下文训练与评测分母。

[MiniMax‑M1/CISPO带读](./minimax-m1-cispo)用一个概率比区分停止梯度、裁剪与长度分母。

[MiniMax‑M2/Forge带读](./minimax-m2-forge)用窗口取样和共享前缀，追踪系统改动是否改变训练目标。

[MSA带读](./minimax-msa)从选块预算讲到KL教师和LSE合并，并区分质量与效率证据。

[MiniMax Speech 带读](./minimax-speech)把 24 种语言的词错率逐行相减，再看按语言和按词汇总的差别。

[MiniMax H3 带读](./minimax-h3)用帧数尺追踪十秒倒计时，分开请求、时长检查和编码器内部的补位。

[MiniMax Music3 带读](./minimax-music3)从模型清单和九份文件头复算五个组件的存储量，检查模型卡上的 8B 指什么。

[MaxProof带读](./maxproof)从共同盲点和局部修补，追到候选池、比较括号与最终选择。

:::

::: details 混元系列的报告与源码

[Hunyuan-Large带读](/zh-cn/papers/hunyuan-large)沿来源、归一化、存储和损失的调用链，检查报告与发布实现各自支持什么结论。

[A13B带读](/zh-cn/papers/hunyuan-a13b)把报告版本、训练阶段、模式边界和表格分母逐项对齐。

[TurboS带读](/zh-cn/papers/hunyuan-turbos)从层数约束、状态贡献、教师标签和表格分母读原文，不把未公开规则补成配置。

[Hy3发布材料带读](/zh-cn/papers/hunyuan-hy3)把30/40项表、模板版本和训练分母放回各自条件，不用一张曲线替代因果证据。

[Hy4原文带读](/zh-cn/papers/hunyuan-hy4)沿固定配置、主干实现、模板与评测脚注逐项核对，不用一张总表代替消融。

[OCR1.0](/zh-cn/papers/hunyuan-ocr10)从不同任务奖励入手；[OCR1.5](/zh-cn/papers/hunyuan-ocr15)继续看异常拼写、训练分母和长输出草稿。

继续阅读：[混元图像家族](/zh-cn/models/hunyuan-image)、[HunyuanDiT带读](/zh-cn/papers/hunyuan-dit)、[Image 3.0带读](/zh-cn/papers/hunyuan-image30)与[改一格，留住其他格](/zh-cn/labs/preserve-edits)。先备概念见[潜空间生成](/zh-cn/course/16-multimodal/latent-image-generation)、[Diffusion Transformer](/zh-cn/course/16-multimodal/diffusion-transformer)、[flow matching](/zh-cn/course/16-multimodal/flow-matching)与[统一多模态](/zh-cn/course/16-multimodal/unified-multimodal)。

继续阅读：[混元视频模型](/zh-cn/models/hunyuan-video)、[HunyuanVideo带读](/zh-cn/papers/hunyuan-video)、[Video 1.5带读](/zh-cn/papers/hunyuan-video15)与[纸船转弯实验](/zh-cn/labs/turning-boat)。先备概念见[视频生成](/zh-cn/course/16-multimodal/video-generation)、[视频时间证据](/zh-cn/course/16-multimodal/video-time-evidence)与[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。

:::

</ContentDirectory>
