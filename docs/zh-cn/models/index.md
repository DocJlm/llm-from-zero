---
id: navigation-models
title: 模型家族专题
description: 追踪模型的关键演进，理解架构、数据、训练方法与公开证据。
kind: navigation
order: 2
outline: false
---

# 模型家族专题

想看看模型怎样长大？用 [Pythia 的训练检查点](./pythia)，比较同一句话在不同时刻的预测。

<ContentDirectory kind="model">

::: details 该从哪个家族开始？

同样是语言模型，研究者要解决的问题可能很不一样：有人希望在有限显存里运行，有人关心长文本，有人想观察能力是在训练的哪一步出现的。

读专题时，先看它要回答什么问题，再看架构、数据和训练方法如何配合。参数量只描述了模型的一部分；比较结果还要检查数据量、计算量、后训练方式和评测条件。没有公开的细节会保留为未知。

每个专题连接相关原文与实验。沿历史学习，可以先看 [GPT 的前三步](./gpt-early)：先预训练再做任务微调，与参数不动、只在输入里增加示例，分别改变了什么？

如果想观察训练过程，可以从 [Pythia](./pythia) 开始：它保存了许多训练检查点，适合把“模型是怎样长成的”变成一个可以检验的问题。

[OLMo 1与2](./olmo-history)进一步把数据、训练代码和中间权重放到一起：归一化改在哪一层、最后一段训练用了什么数据，都有线索可查。再读[OLMo 3与3.1](./olmo-3)，沿着数据选择、长上下文和后训练检查点，追踪不同回答方式是怎样形成的。

[Llama 1到3.3](./llama-history)适合串起模型规模、指令训练和小模型压缩：部署成本为什么会反过来影响预训练选择，聊天模型究竟监督哪些位置？接着读[Llama 4](./llama-4)，用路由公式、注意力可见范围和图像表示，检查新架构的计算与内存取舍。

想知道本地模型怎样起草回答、磁盘需要留多大，可以看 [Muse 的交卷方式与 Glimmer 1.5 的四位权重](./meta-muse#glimmer-storage)。

关心数据如何影响小模型，可以读 [SmolLM](./smollm)；想把总参数、激活计算和历史缓存分开理解，可以读 [DeepSeek-V3 这个架构案例](./deepseek-v3)，再用小矩阵核对它的关键步骤。

想比较预训练、微调和强化学习分别改变了什么，可以沿 [MiMo-7B 的两条训练路径](./mimo-7b)阅读，并检查候选次数、判题规则和生成预算对结论的影响。

接着看 [MiMo-V2-Flash](./mimo-v2-flash)：当模型改用专家网络和混合注意力，长上下文缓存怎样计算，多位教师又怎样影响同一个学生？这需要重新核对结构与实验，不能直接放大7B的数字。

进一步到 [MiMo-V2.5 与 V2.6](./mimo-v2-5-6)，用两个权重文件头核对模型卡的头数，再辨认五个后训练发布件。

想知道自然语言原则怎样变成训练数据，可以读 [Claude 的早期对齐研究](./claude-constitutional)：先看批评与修订，再看两个回答的偏好如何训练奖励模型，最后检查人工评测到底支持什么结论。

同一个家族如何安排不同规模与推理方式，可以看 [Qwen3 首发系列](./qwen3)：从固定配置算参数和缓存，再沿训练分支看蒸馏、思考预算与能力取舍。

[gpt-oss](./gpt-oss) 则把低比特权重的问题摆到了眼前：32个数怎样装进17字节，为什么只选4个专家仍要保存全部专家，以及滑动窗口为何不一定减少当前程序的缓存分配。

:::

::: details 从 TinyStories 到 GLM

从[TinyStories](./tinystories)区分模型名称、结构容量与发布文件身份，并把小模型的故事任务放回明确的研究范围。

[ChatGLM到2024 GLM-4](./chatglm-glm4)把双语对话、KV分组、长窗口与工具格式串起来；先认清固定发布版本，再比较资源和评测。

[GLM-4.5与Air](./glm45)沿着稀疏计算、混合思考和工具协议，区分结构、训练状态与运行条件。

[GLM-V](./glmv)从图像表征、消息协议和视觉工具，读到课程筛样的领域覆盖。

[GLM-5](./glm5)从长任务的等待、概率与版本记录，连接注意力设计与异步训练。

[GLM 5.1到5.2](./glm51-glm52)把长任务预算、跨层索引和MTP加速接在一起。

[GLM-5.3 到 5.4](./glm53#loop-banks)把 78 层展开成 106 次计算，再看同一位置的两份键值怎样一起分配注意力。

:::

::: details 从长文本到声音与视频

[MiniMax‑01](./minimax01)把线性状态、softmax历史缓存与视觉位置预算放在一起，分清长窗口与找对答案。

[MiniMax‑M1](./minimax-m1)接续线性状态模型，解释长回答强化学习中的权重、长度与精度。

[MiniMax‑M2](./minimax-m2)把全层注意力、工具历史与长任务训练接起来，保留首发和系列报告的时间边界。

[MiniMax M2.1到M2.7](./minimax-m2-followups)区分模型、工作流程与评测设置，保留图文冲突和时间分母。

[MiniMax M3到M3.1](./minimax-m3)拆开长任务的注意力、视觉token、量化与草稿解码成本。

[MiniMax H3](./minimax-h3)把参考图片、视频和声音放进同一条序列，核对开放Base、潜在几何与双模态去噪。

[MiniMax Music3](./minimax-music3)把时间帧和码本深度分开，再用连续隐藏状态与分窗Flow合成声音。

[MiniMax Speech](./minimax-speech)从参考声音和目标内容的隔离，讲到可学习条件、潜在密度和评测取舍。

:::

::: details 混元家族的文字、图片与视频

[混元Large](/zh-cn/models/hunyuan-large)把总参数、路由容量和跨层缓存分别算清，再核对公开源码实际怎样保存历史。

[混元Dense](/zh-cn/models/hunyuan-dense)核对同名版本与显式头维；[A13B](/zh-cn/models/hunyuan-a13b)继续比较64选8、快慢模式与完整参数账。

[TurboS](/zh-cn/models/hunyuan-turbos)把混合状态与自主预算分开检查；[T1](/zh-cn/models/hunyuan-t1)继续核底座变化、后训练分母与历史服务条件。

[Hy3规则与草稿](/zh-cn/models/hunyuan-hy3)继续核固定尺寸、两版协议和单层MTP，区分公开进步、实现合同与未知训练细节。

[Hy4选址与四流](/zh-cn/models/hunyuan-hy4)把压缩KV、稀疏选址、跨层位置复用和残差流拆开，说明哪些开销仍然存在。接着在 [Hy4.1 Flash](./hunyuan-hy4#flash-budget) 里多读一个词元，看看有效位置怎样从 2,048 个变成 2,045 个。

[混元文字视觉](/zh-cn/models/hunyuan-ocr)把通用看图问答与OCR1.0/1.5分开，追踪字形、空间位置、结构和忠实转写。

继续阅读：[混元图像家族](/zh-cn/models/hunyuan-image)、[HunyuanDiT带读](/zh-cn/papers/hunyuan-dit)、[Image 3.0带读](/zh-cn/papers/hunyuan-image30)与[改一格，留住其他格](/zh-cn/labs/preserve-edits)。先备概念见[潜空间生成](/zh-cn/course/16-multimodal/latent-image-generation)、[Diffusion Transformer](/zh-cn/course/16-multimodal/diffusion-transformer)、[flow matching](/zh-cn/course/16-multimodal/flow-matching)与[统一多模态](/zh-cn/course/16-multimodal/unified-multimodal)。

继续阅读：[混元视频模型](/zh-cn/models/hunyuan-video)、[HunyuanVideo带读](/zh-cn/papers/hunyuan-video)、[Video 1.5带读](/zh-cn/papers/hunyuan-video15)与[纸船转弯实验](/zh-cn/labs/turning-boat)。先备概念见[视频生成](/zh-cn/course/16-multimodal/video-generation)、[视频时间证据](/zh-cn/course/16-multimodal/video-time-evidence)与[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。

:::

</ContentDirectory>
