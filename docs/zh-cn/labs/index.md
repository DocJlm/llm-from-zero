---
id: navigation-labs
title: 实验手册
description: 用小规模实验连接公式、代码和实际观察。
kind: navigation
order: 4
outline: false
---

<script setup>
import courseLabs from '../../.vitepress/theme/data/course-labs.json'
</script>

# 实验手册

在 CPU 上[训练一个参数](./one-parameter)，看预测怎样接近正确答案。随课实验的链接会直接带你到课文里的操作位置。

<ContentDirectory kind="lab" :companions="courseLabs">

::: details 先做哪一个实验？

没有 GPU 也可以开始。先[训练一个参数](./one-parameter)，再[数清模型参数](./count-model-parameters)，接着[比较真实模型的训练检查点](./checkpoint-observer)。这三个实验分别回答：训练改了什么、模型有多大、训练过程怎样影响预测。

实验页会交代环境、依赖、数据、运行命令和预期观察。看到结果不一样时，先核对版本、数据和配置。换一个随机种子、延长训练时间或增加数据量，都会改变你正在比较的条件。

读到第三编时，可以拿[同一批段落试遍 70 种分法](./document-splits)，也可以[下载第三编的六个 CPU 实验](/labs/math-ml/math-ml-v1.zip)，从数组练习一直做到早停。另有[第三编深入练习包](/labs/math-deeper/math-deeper-v1.zip)，配合第 303 节的投影与 PCA、第 305 节的后验预测，以及第 314 节的约束优化与混合模型。

学第四编时，可以[下载五个神经网络 CPU 实验](/labs/neural-networks/neural-networks-v1.zip)，从四个点的隐藏表示走到[训练、选权重和独立评测](../course/04-neural-networks/checkpoints-and-resume#choose-and-resume)。

读到第十五编时，试着给[两门同名的入门课](./graph-paths)找教室。切换课程编号和查找步数，看看为什么两张真实的通知也能接出一个错误答案。

运行较大实验前，先到[资源对照](../resources/)把需要保存的参数、梯度、优化器状态和缓存分开计算。

用 [Lab190 的三组离线练习](./mimo-evidence-ledger)从投影形状推出 KV 头数、换一段固定历史重答闭馆时间、复算论文表格的比例。

读过矩阵乘法和注意力以后，可以继续做 [MLA、MoE 与 MTP 的缩小实验](./deepseek-mechanisms)。它用 CPU 核对公式、路由和索引，帮助你区分“机制实现正确”与“模型训练有效”。

读过流匹配与视频生成后，可以从[轨迹算例与视频生成实验](./video-generation)开始：先用CPU枚举反例，再设计小模型训练、真实模型比较与多GPU恢复。

继续读到统一理解与生成时，可以让[同一张小图接受问答、重建、生成和编辑](./unified-multimodal)，比较共享参数、信息损失与各任务的失败分母。

把图像与声音接回学习任务时，继续做[可以回看原件的证据笔记](./multimodal-evidence-assistant)，从安装和逐句审核走到换版、撤权与原保存回执。

:::

::: details 怎样把实验做成一份研究？

准备独立研究时，先用[同一份题表核对平均对象和未决结果](./research-question)，再决定实际模型比较的条件。

用[七条待核句与算术练习](./evidence-reading)完成一份可回查的原文阅读记录。

沿[固定实现的小层检查](./replication-target)，把协议、实际运行和允许结论对应起来。

用[四种条件与随机状态练习](./controlled-comparisons)，核对权重、组合差异和实际取数记录。

用[失败证据笔记练习](./failure-evidence)，分开保存观察、解释与下一项检查的结果分支。

用[研究记录包练习](./research-records)，核对来源身份，并分开计算已观察占用与未知部分。

用[小语言模型综合项目](./small-lm-project)，完成原创材料的准备、CPU训练与恢复，并保留全部生成和公开材料的停止决定。

用[能力适配项目](./capability-project)复查同一基座的全量与LoRA结果，保留所有旧题配对、零分母和原始失败。

用[Lab123新材料助手实验](./assistant-research)回看实际选择记录，在新目录完成有限保存重开，并设计CPU至多GPU研究。

用[Lab124报告练习](./research-reporting)区分数值相符与推论成立，按真实记录修改摘要并补齐数据、模型和系统说明。

:::

::: details 小模型、权重与推理机制

用[Lab125](./tinystories-audit)在CPU上核参数与测量口径，再按完整协议设计单卡和多卡研究。

用[Lab126](./glm-blank-infilling)检查填空布局、未来信息的间接路径和困惑度公式，按完整协议设计后续训练。

用[Lab127](./glm130b-gradient-shrink)实际检查前向、梯度与优化器更新，设计共同材料下的单卡和四卡对照。

[Lab128：先认清发布版本，再数KV缓存](./chatglm-context-budget)用标准库CPU小数组核算分组与字节数，并检查模型/tokenizer声明和输出预留。

[Lab129：奖励的平均是零，参数为什么还会动](./glm45-reward-gradients)用真实CPU求导和两处交互，检查长度权重与环境位置。

[Lab130：多采一些答案，就能凑齐训练组吗](./glmv-curriculum-sampling)用精确概率和交互检查采样预算与分母。

[Lab131：同样的权重数值，为什么会反向更新](./glm5-async-credit)可复算五种目标，并检查轨迹编号与分母。

[Lab132：草稿被拒绝之后](./bebop-rejection)精确枚举输出分布，核对梯度与额外token的位置。

[Lab136：线性状态与历史回答](./lightning-state)提供精确分数、严格响应关联和CPU至多GPU训练设计。

[Lab137：截住权重](./cispo-weights)提供数据生成、奖励合同、四目标小模型检查和完整训练设计。

[Lab138：共享前缀](./prefix-requests)核实际请求、祖先mask、每份损失和三路径小模型恢复。

[Lab139：工作流程选择](./workflow-selection)用原创档案、开发集选优与CPU恢复诊断，检查成绩的来源。

[Lab140：因果选块](./sparse-blocks)用原创修订档案、严格CSR和CPU梯度恢复检查证据完整性。

:::

::: details 音画、推理与多模态

[Lab141：音画条件与布局](./av-layout)用原创小车世界检查素材顺序、时钟、两模态梯度与恢复。

[Lab142：层次音乐实验](./music-hierarchy)用原创动机、训练集RVQ与小模型检查深度因果性和跨窗裁切。

[Lab143：参考条件与可逆密度](./reference-voice)检查跨层泄漏、梯度分母、恢复和声音条件适配。

[Lab144：证明候选与独立检查](./proof-population)记录每步证书、裁判分数、真实token预算、恢复与回放。

[Lab145：专家路由与共享缓存](/zh-cn/labs/expert-cache)用原创档案世界核容量、因果性、训练/生成恢复和独立评分。

[Lab146：同题两种输出](/zh-cn/labs/mode-boundaries)提供原创整数世界、严格协议、小模型与训练/生成恢复实验。

[Lab147](/zh-cn/labs/state-budget)用两账本、三模式和原创混合模型，检查完整缓存、训练生成恢复与独立失败评分。

[Lab148](/zh-cn/labs/rule-drafts)用规则撤销与三模式证书，检查主/单/双候选、完整训练状态与待核草稿恢复。

[Lab149](/zh-cn/labs/index-reuse)用跨册档案比较选址复用与四路残差，提供完整CPU训练、生成恢复和独立评分。

[Lab150](/zh-cn/labs/faithful-cells)用原创像素卡片验证完整CPU训练、草稿确认、状态恢复与独立含失败评分。

继续阅读：[混元图像家族](/zh-cn/models/hunyuan-image)、[HunyuanDiT带读](/zh-cn/papers/hunyuan-dit)、[Image 3.0带读](/zh-cn/papers/hunyuan-image30)与[改一格，留住其他格](/zh-cn/labs/preserve-edits)。先备概念见[潜空间生成](/zh-cn/course/16-multimodal/latent-image-generation)、[Diffusion Transformer](/zh-cn/course/16-multimodal/diffusion-transformer)、[flow matching](/zh-cn/course/16-multimodal/flow-matching)与[统一多模态](/zh-cn/course/16-multimodal/unified-multimodal)。

继续阅读：[混元视频模型](/zh-cn/models/hunyuan-video)、[HunyuanVideo带读](/zh-cn/papers/hunyuan-video)、[Video 1.5带读](/zh-cn/papers/hunyuan-video15)与[纸船转弯实验](/zh-cn/labs/turning-boat)。先备概念见[视频生成](/zh-cn/course/16-multimodal/video-generation)、[视频时间证据](/zh-cn/course/16-multimodal/video-time-evidence)与[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。

:::

</ContentDirectory>
