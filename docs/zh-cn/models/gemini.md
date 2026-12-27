---
id: model-gemini
title: Gemini：从看图听话，到读长材料和完成多步任务
description: 沿Gemini关键版本拆开多模态、长上下文、推理预算和工具系统，解释各阶段公开的训练方法与仍然未知的细节。
kind: model
part: 多模态与推理模型
order: 116
family: Gemini
versions:
  - Gemini 1.0、1.5、2.0与2.5
  - Gemini 3 Pro、3 Flash、3.1 Pro、3.5至3.8 Flash
  - Gemini 4 Argon、Carbon、Hydrogen、Neon 及音频与生成分支
  - Gemini Helium、Transcribe 1 与 Transcribe Live 1、Live 1 与 Live Duplex 1
sourceChecked: 2026-12-27
prerequisites:
  - id: course-decoder-block
    title: 完整的微型解码器
    link: /zh-cn/course/06-transformer/decoder-block
  - id: course-language-model-evaluation
    title: 损失与困惑度
    link: /zh-cn/course/05-text-language/perplexity
related:
  - paper-gemini-1
  - paper-gemini-1-5
  - paper-gemini-2-5
  - paper-gemini-3
  - lab-gemini
  - model-gemma-history
  - resource-memory-ledger
sources:
  - title: Gemini 模型卡目录
    url: https://deepmind.google/models/model-cards/
    version: 2026-12-27 增核 12 月通用、转写与对话分支
  - title: Gemini Helium 模型卡
    url: https://deepmind.google/models/model-cards/gemini-helium/
    version: 2026-12-18，依赖、输入输出和 GraphWalks 表头与数值
  - title: Gemini Helium 评测方法
    url: https://storage.googleapis.com/deepmind-media/gemini/gemini_helium_model_evaluation.pdf
    version: 2026 年 12 月，第 2、3 页的推理档位与长上下文条件
  - title: Gemini Transcribe 1 与 Transcribe Live 1 模型卡
    url: https://deepmind.google/models/model-cards/gemini-transcribe-1/
    version: 2026-12-10，批量与流式的输出及说话人限制
  - title: Gemini Live 1 模型卡
    url: https://deepmind.google/models/model-cards/gemini-live-1/
    version: 2026-12-16，依赖与输入输出
  - title: Gemini Live Duplex 1 模型卡
    url: https://deepmind.google/models/model-cards/gemini-live-duplex-1/
    version: 2026-12-16，连续输入输出与主要优化语言
  - title: Gemini 4 Carbon 评测方法
    url: https://storage.googleapis.com/deepmind-media/gemini/gemini_4_carbon_model_evaluation.pdf
    version: 10 月成绩；PDF 第 4、5 页，GraphWalks 方法与汇总
  - title: Gemini 4 Neon 评测方法
    url: https://storage.googleapis.com/deepmind-media/gemini/gemini_4_neon_model_evaluation.pdf
    version: 11 月成绩；PDF 第 4、6 页，GraphWalks 方法与汇总
  - title: Gemini 4 Audio 模型卡
    url: https://deepmind.google/models/model-cards/gemini-4-audio/
    version: 2026-12-02；模型依赖与输入输出
  - title: Chrome 端侧摘要文档
    url: https://developer.chrome.com/docs/ai/summarizer-api
    version: 2026-12-10 核对模型就绪与运行上下文
  - title: Gemini 1.0技术报告
    url: https://arxiv.org/pdf/2312.11805v5
    version: v5，2025-05-09，叙述1.0历史模型
  - title: Gemini 1.5技术报告
    url: https://arxiv.org/pdf/2403.05530v5
    version: v5，2024-12-16
  - title: Gemini 2.5技术报告
    url: https://arxiv.org/pdf/2507.06261v6
    version: v6，2025-12-19
  - title: Gemini 3.8 Flash模型卡
    url: https://deepmind.google/models/model-cards/gemini-3-8-flash/
    version: 2026-09-02发布，2026-09-20核对
---

# Gemini：从看图听话，到读长材料和完成多步任务

假设学习助手已经能回答文字问题。接下来，读者会提出几种很不一样的要求：拍下草稿，找出算错的那一步；上传一段课，解释老师为什么改口；把一个学期的笔记放进来，比较前后两种定义；最后，按这些材料出题、执行测试、修改讲义。

它们都可以表现成聊天，却需要不同能力。第一项要读图，第二项要处理声音和时间，第三项要在长材料里找对证据，第四项还要使用工具并维护任务状态。Gemini 的演进适合把这些问题连起来看。

## 先认清三个名字

**Gemini 模型**是产生预测的模型。**Gemini 应用或服务**还包括界面、搜索、文件处理、工具、过滤和账户功能。同一模型放进不同系统，能完成的任务也会不同。

**Gemma**则是另一个提供开放权重的家族。两者在研究和技术上有关联，不能把 Gemma 的公开层数、词表、专家配置填进 Gemini 的未知处。想在自己的电脑上查看权重、修改实现，可以沿[Gemma 专题](/zh-cn/models/gemma-history)做；看见 Gemini 的 API 名称，不意味着能下载它的全部训练权重。

“Nano、Flash、Pro、Ultra”也不是统一的参数刻度。例如1.0报告披露了 Nano 两个型号约1.8B和3.25B的参数量，却没有公布 Ultra、Pro 的对应数值。后来的 Flash 架构还发生了变化，不能把某一代的性质永久套给这个名字。[1.0报告第3—6页](https://arxiv.org/pdf/2312.11805v5)

## 第一条变化：输入不再只有文字

文字先变成 token，再变成向量。图像、音频也需要变成模型能处理的表示，但表示过程不同：图像有空间位置，声音有采样率和时间，视频还要保留帧的先后。

以拍题为例，模型至少要完成三件事：识别图上的符号，理解它们之间的关系，再按照问题要求生成回答。把照片转成OCR文字，确实能解决一部分问题；但箭头指向、辅助线、擦除痕迹可能在这一步丢失。因此，多模态模型会学习视觉表示与语言任务之间的联系。

Gemini1.0采用解码器Transformer，并从训练阶段处理多种模态。报告说明了图像表示、视频帧序列和音频前端；“原生多模态”并不表示所有模态都不需要编码器。预训练模型展示过交错图文输出，而附录里的后训练API模型卡只列文字输出。**模型内部能学某种表示，与某个服务端点开放什么功能，需要分别查。**[1.0报告第3—4、16—20、71—73页](https://arxiv.org/pdf/2312.11805v5)

训练目标仍可从熟悉的条件预测理解。把已经得到的图像表示记为 $v$，问题记为 $q$，文字答案为 $y_1,\ldots,y_T$：

$$
\mathcal L=-\sum_{t=1}^{T}
\log p_\theta(y_t\mid v,q,y_{<t}).
$$

这不是公开的 Gemini 完整总损失，而是图文问答训练的一种基本写法。它说明视觉信息怎样影响文字预测：答案每个位置都以图像、问题和前面的答案为条件。编码器是否更新、哪些位置计算损失、各种任务怎样混合，还要看具体配方。

## 第二条变化：把更多材料放到同一次计算里

1.0报告讨论32K上下文。1.5把研究重点推进到百万级甚至更长序列：正文给出Pro在特定合成检索中处理10M token的实验，Flash的相关实验达到2M。它们是带任务、采样和表示条件的研究结果，不能直接当作任意API额度或所有任务的可靠长度。[1.5报告第10—16页](https://arxiv.org/pdf/2403.05530v5)

长上下文可以让学习助手同时看到旧定义、修订说明和新例子。这时参数并没有因为上传笔记而更新；模型是在当前输入里使用材料。下一次不再提供材料，也没有把它存入外部记忆，就不能假定模型仍然记得。

而“能放进去”之后，仍有三层检查：

| 检查 | 学习助手的例子 | 常见误判 |
|---|---|---|
| 找到一条 | 找出第8课的作业要求 | 找到一次，就认为整本都理解了 |
| 区分相似条目 | 找出第8课第二次修订的要求 | 把旧版当新版，内容看上去仍很像 |
| 整合与执行 | 合并三次修订，生成符合全部约束的练习 | 每条都能检索，却在组合时遗漏一条 |

1.5报告自己也观察到，单条检索表现很好时，多条同时检索和容易混淆的多轮记录仍会明显变难。长上下文不是一个脱离任务的百分比。完整分析见[1.5带读](/zh-cn/papers/gemini-1-5)。

长输入还有成本。普通全注意力的分数计算随序列长度近似平方增长；逐步生成时，KV缓存又随已保存位置增加。具体模型可能采用更高效的注意力、分片和缓存方案，但闭源型号未披露的实现不能由窗口长度反推出来。对自己的助手，先比较“完整材料”和“按问题检索材料”的准确性、延迟及总费用，再决定怎样组织输入。

## 2.0把实时输入、输出和工具接得更紧

2024年12月的2.0 Flash Experimental发布说明，把原生工具使用、流式音视频输入和图像／语音输出放在一起。模型经过工具使用训练，可以配合搜索、代码执行和自定义函数；Live API还考虑了打断与语音活动检测。发布时新输出模态只对早期测试者开放，不能理解为当时所有开发者都能使用全部功能。[2.0开发者发布说明](https://developers.googleblog.com/the-next-chapter-of-the-gemini-era-for-developers/)

对学习助手，这意味着“边听课边提问”需要协调输入流、回答和中断，“出题后检查”需要执行工具再取回结果。发布博客里的软件任务成绩还使用了大量候选及筛选，适合作为系统能力证据，不能当单次裸模型正确率。具体训练配方仍未完整公开。

## 第三条变化：同一个问题，可以花不同的推理预算

2.5报告把推理训练、可调思考预算和工具任务放到了更显眼的位置。这里有两个时间点：**训练时**让模型学会更有用的中间推理和解题行为；**使用时**允许它花多少计算来回答当前问题。后者不一定修改参数。[2.5报告第3—8页](https://arxiv.org/pdf/2507.06261v6)

多花计算可以有几种做法：延长一条推理过程；生成多个候选再选择；并行探索不同假设；调用工具获得新证据。它们的成本与失败方式不同。多数候选都沿同一条错误思路走时，投票可能更加确信错误答案；工具输出有问题时，更长推理也可能反复围着错误证据打转。

2.5公开了SFT、奖励模型、可验证或生成式奖励，以及强化学习等方法类别。它还说明使用教师的稀疏概率分布进行蒸馏。但专家数、奖励系数、稀疏分布保留多少项、完整RL算法等细节没有公布。这里可以学习训练设计，不能据“用了RL”就补写为PPO或GRPO。

## 架构变化应该按版本记

| 版本 | 本组资料明确披露的重点 | 不应补猜的部分 |
|---|---|---|
| 1.0 | 多模态解码器Transformer；Nano规模与蒸馏路线 | Ultra/Pro总参数、完整各层配置 |
| 1.5 Pro | 稀疏MoE、长上下文训练与评测 | 专家数、每token选几个专家 |
| 1.5 Flash | Dense；并行attention/FFN；从Pro接受在线蒸馏 | 精确层数、优化器全部配置 |
| 2.0 Flash | 工具使用训练；实时多模态与新输出路线 | 完整训练算法、全部开放接口与研究能力是否一致 |
| 2.5 Pro／Flash | 两者均为MoE；推理后训练；稀疏分布蒸馏 | 路由细节、完整奖励与训练超参 |
| 3 Pro | 新的多模态MoE基座；多步推理数据与RL | 完整参数量、数据配方、实现源码 |
| 3 Flash及后续增量 | 各版卡描述其依赖、能力与服务限制 | 把“基于上一版”自动展开成完整蒸馏或继续训练配方 |

1.5 Flash的Dense说明在报告附录模型卡，2.5两类模型的MoE说明在新报告正文。仅看“Flash”一个词会错过这个变化。[1.5报告第105—107页](https://arxiv.org/pdf/2403.05530v5)、[2.5报告第2—5页](https://arxiv.org/pdf/2507.06261v6)、[3 Pro模型卡](https://deepmind.google/models/model-cards/gemini-3-pro/)

MoE的基本想法是每个位置只调用部分专家。假设有 $E$ 个专家，每次选 $k$ 个，那么专家参数总量和当前计算所用参数量可以相差很大。但未被选中的专家仍需要存放；路由和跨设备搬运也有代价。这个通用解释不能当成 Gemini 内部 $E,k$ 的数值。

## 3系列怎样读，才不会只剩型号表

截至本章核对日期，已经读到3 Pro、3 Flash、3.1 Pro和3.5—3.8 Flash各版卡及评测方法。3 Pro是新的基座；后续卡提供的更多是增量说明和结果，公开程度并不等于完整技术报告。

几个变化值得回到原文：3.1的推理与代码评测；3.5到3.6的长上下文、研究工程任务；3.7到3.8的工具、视频与交互任务。同时，部分旧基准被更严格的数据集替换，部分成绩使用多次平均，有的则取三次中的最大部分分。不能沿着版本号把它们画成一条“能力不断上升”的无条件曲线。[3系列带读](/zh-cn/papers/gemini-3)

例如3.8方法中的OSWorld2.0是三次运行取最大部分分，使用500步预算、1080p画面和批量工具。这个值既不是单次成功率，也不是每次都完整完成任务的比例。模型卡中对安全指标的平均概述，也不能抹去其中个别项目的退步。[3.8评测方法](https://deepmind.com/models/evals-methodology/gemini-3-8-flash)

## Gemini 4 怎样处理同一份教材 {#gemini-four-tasks}

你给学习助手一份有插图的讲义，想让它找出哪两节互相引用。如果输出是一份文字说明，可以先看 Argon、Carbon、Hydrogen 和 Neon。它们都接受文本、图像、音频和视频，模型卡把输入和输出合计的窗口写为最高 1M token。Argon 是新训练的多模态稀疏 MoE 基座，Carbon 基于 Argon，Hydrogen 和 Neon 都由 Carbon 适配而来。发布日期排成一列，训练依赖却在 Carbon 处分叉。模型卡披露的这层关系还推不出每层专家数或具体蒸馏配方。[Argon](https://deepmind.google/models/model-cards/gemini-4-argon/) · [Carbon](https://deepmind.google/models/model-cards/gemini-4-carbon/) · [Hydrogen](https://deepmind.google/models/model-cards/gemini-4-hydrogen/) · [Neon](https://deepmind.google/models/model-cards/gemini-4-neon/)

窗口也要看怎么用。Hydrogen 和 Neon 的卡片把默认同步输出上限写为 64K，后台长生成另列最高 1M，输入和输出仍共享窗口。把一整本书塞进请求时，已经占用的位置会挤掉能留给答复的位置。要估算可交付的最长答复，先核输入占用，再核所用调用方式的输出限制。

12 月 18 日的 [Helium 模型卡](https://deepmind.google/models/model-cards/gemini-helium/)又把这条分支延长了一步。Helium 从 Gemini 4 Hydrogen 适配而来，仍接受文字、图像、音频和视频。默认同步生成的上限提高到 128K，后台长生成另列最高 1M，输入输出合用最高 1M 的窗口。假设讲义和问题放好后只剩 20K 位置，即使切到后台，也只能在这 20K 之内作答。若想让它写出更长的逐章讲解，可以分章提问，但要另存跨章引用，免得下一章找不到前面的定义。

换一个任务。老师边翻幻灯片边纠正一个数字，助手需要当场用语音回应。Gemini 4 Live 可以接收音频、图像、视频和文字，Live Translate 的输入栏只列音频。两者均列 128K 上下文和音频、文字输出，输出上限列为 64K。这组模型主要基于 3 Pro，并引入 4 Hydrogen 的扩展能力。若要交付带声音的演示视频，Omni 1.2 Flash 的输出才与这个要求直接对应。若要编辑一张配图，Nano Banana 3 的卡片列出图像和文字输出，它由 3.6 Flash 适配，并借用其他模型的部分能力。给模型选任务时，先把学生最后应该看到或听到的东西写出来。[Gemini 4 Audio](https://deepmind.google/models/model-cards/gemini-4-audio/) · [Omni 1.2 Flash](https://deepmind.google/models/model-cards/gemini-omni-1-2-flash/) · [Nano Banana 3](https://deepmind.google/models/model-cards/nano-banana-3/)

### 同样写着 Live，学生拿到的是字幕还是回答？ {#gemini-live-tasks}

一堂 40 分钟的课，老师先说“六题有依据”，随后更正为“七题”。整理笔记、做直播字幕和当场追问，最终要交付三种不同的东西。

| 学生想拿到什么 | 该看哪张卡 | 先查哪条限制 |
|---|---|---|
| 课后逐字稿，能回到更正的时间点 | Transcribe 1 | 批量转写最长 8 小时，窗口最高 1M，文字输出最多 256K。区分至多 8 位说话人的条件更窄，只涵盖短于 15 分钟的录音 |
| 上课时不断出现的字幕 | Transcribe Live 1 | 接收音频和文字，窗口最高 32K，输出是最多 8K 的文字转写。若想听到答复，还需另接对话与发声环节 |
| 看着投影回答学生的问题 | Live 1 | 接收声音、图像、视频和文字，窗口最高 128K，可输出声音和文字，输出栏列 64K |
| 助手说话时，学生插话改数字 | Live Duplex 1 | 生成时能同时接收连续的音视频流，窗口最高 64K，输出栏列 64K。主要针对英语优化，中文插话要另外检验 |

两款转写模型由 Gemini 3 Pro 适配。两款对话模型主要基于 3 Pro，也用到了 4 Hydrogen 的扩展能力。只凭名称里的 Live，无法判定能否合成回答，也无法断定两张不同日期的卡片用了同一份权重。[转写两款](https://deepmind.google/models/model-cards/gemini-transcribe-1/) · [Live 1](https://deepmind.google/models/model-cards/gemini-live-1/) · [Live Duplex 1](https://deepmind.google/models/model-cards/gemini-live-duplex-1/)

**把录音切成四个 10 分钟的片段，再把每段的“说话人 1”拼起来，能得到老师的全部发言吗？** 试想前两段都是老师先讲、学生再问，第一段标成 1、2，第二段标成 2、1。逐段允许改一次编号，两段都能完全对上。若全程只允许选一次“哪个编号是老师”，无论选 1 还是 2，四句里都只对两句。判断是谁改了数字时，要跨片段核对身份。刚好 15 分钟也不满足“短于 15 分钟”。

再换成现场对话。助手一边说“六”，一边收到“改成七”，旧声音可能还留在扬声器的播放队列里。可以分开记录它何时收到更正、何时停播旧回答、下一句用的是哪个数字。继续看[转写和说话人归属](/zh-cn/course/16-multimodal/speech-recognition#speaker-evidence)与[打断时的播放队列](/zh-cn/course/16-multimodal/speech-generation-dialogue#cancel-speech)。

### 沿两条引用找全下一层 {#graphwalks-f1}

把讲义当作一张有向图。A 引用 B、C，B 引用 D，C 引用 D、E，E 又引用 A。从 A 出发，按最少经过的引用次数分层。第一层是 B、C，第二层是 D、E。两条路都到 D，答案里只写一次。

<details><summary>只找到了 D，这一题得多少分？</summary>

如果要求集合完全相等，得 0 分。如果按节点算 F1，报出的一个节点是对的，精确率为 1。应找的两个节点只找到一个，召回率为 1/2。两者的调和平均数是 2/3。若又报上 B，正确节点仍只有 D，精确率降为 1/2，召回率仍为 1/2，F1 就是 1/2。同一个模型回答可以得到部分分，即使它漏了一个必需节点。

</details>

这个小图可以帮助读一项长上下文成绩。Google 的 Carbon 方法说明取 GraphWalks 中长度为 256K 至 1M token 的 200 道题，报广度优先搜索的 F1。10 月结果表中，Carbon 为 96.2%，Argon 为 84.2%。11 月的 Neon 表在同名一行列出 95.2%。把 96.2% 乘以 200 不能还原“完整答对几题”，因为表里记录的是集合部分分。比较模型时，还要保留测试时间、任务子集和计分规则。[Carbon 方法与结果](https://storage.googleapis.com/deepmind-media/gemini/gemini_4_carbon_model_evaluation.pdf) · [Neon 方法与结果](https://storage.googleapis.com/deepmind-media/gemini/gemini_4_neon_model_evaluation.pdf) · [Lab42 的部分分练习](/zh-cn/labs/gemini)

12 月的 [Helium 表](https://deepmind.google/models/model-cards/gemini-helium/)在同一行列出 Helium 的 86.8% 和 Hydrogen 的 58.5%，相差 **28.3 个百分点**。[评测方法第 2、3 页](https://storage.googleapis.com/deepmind-media/gemini/gemini_helium_model_evaluation.pdf)说明，这一项由发布方计算，取 256K 至 1M 范围内的 200 题，报广度优先搜索的 F1。通常给每个模型选得分最高的推理档位。表里没有逐题答案，也没有说明这里如何跨题汇总。不能把分差说成“多答对了约 57 道题”，更不能只凭题量和长度范围就断定几个月用的题目逐一相同。

回到五个节点。第一题问离 A 恰好两步的节点，第二题问恰好一步的节点。每题的 F1 用“命中数的两倍”除以“报出的个数加应找的个数”。先切换两份卷子，再在甲卷第二题多选一个错误节点，观察哪项总分会变。

<GraphLayersLab />

甲卷先拿满分，再得零分。乙卷两题各拿一半。两卷逐题平均都得 50%，但只有甲卷完整答对了一题。若先汇总计数，甲卷得 4/7，乙卷得 4/8。现在给甲卷第二题再添一个错误节点，第二题仍然零分，汇总分却从 4/7 降到 4/8。这里刻意对照两套教学算法，未替发布方指定汇总方式。可以到 [Lab42 逐行复算](/zh-cn/labs/gemini#graph-score-check)。

### 讲义能离线打开，摘要也能算吗 {#nano-readiness}

假设断开来源服务器后，讲义仍能打开，词汇表也能查，但点击“生成摘要”没有返回文字。前两项说明缓存保留了相应资料。由浏览器提供的 Gemini Nano 还要在当前环境中可用。Chrome 的页面可以先查询 `Summarizer.availability()`。返回 `downloadable` 时，用户操作可以触发首次下载。`downloading` 表示还在准备。`available` 表示可创建相应会话。`unavailable` 则要为当前条件提供其他阅读途径。后台工作线程和显示页面能访问的接口也可能不同。[Chrome 摘要接口](https://developer.chrome.com/docs/ai/summarizer-api) · [四种就绪状态](https://developer.chrome.com/docs/ai/get-started)

要比较摘要质量，先保留实际送入模型的同一段讲义，等收到生成结果，再逐句判断它是否保留了老师更正的数字。只显示了本地规则摘取的首段，就只给规则摘取记一次结果。实验表中可以分别记录“读到了材料”“生成了摘要”“摘要中的数字正确”，这样就能定位失败发生在哪一步。

## 读者可以在什么条件下实践

| 条件 | 能完成的学习 | 应记录的代价 |
|---|---|---|
| 普通CPU，无账户 | 本书评测小实验；实现检索、投票、指标与协议对照 | 输入大小、程序输出、规则的能力边界 |
| 本地开放权重模型 | 用同一份学习材料评价生成、检索与微调 | 权重、KV、激活、精度、上下文与运行时间 |
| 获得Gemini服务访问 | 使用当时可用端点测试图文、长输入或工具流程 | 精确模型ID、时间、提示、媒体处理、调用和token账单 |
| 研究训练系统 | 从公开小模型和训练代码研究多模态或MoE机制 | 参数/数据/优化器/并行和算量，不能用Gemini未知规模填预算 |

本章不把Nano历史4bit载荷当作现成可自由下载的模型文件。也不把百万上下文的API体验等同于在一张显卡上重建同样模型。资源估算的方法见[显存账本](/zh-cn/resources/memory-ledger)，本组的CPU入口在[实验页](/zh-cn/labs/gemini)。

## 用自己的话检查是否理解

<details><summary>1．上传一学期笔记后，助手能回答里面的问题。这能证明它被微调了吗？</summary>

不能。材料可能只进入当前上下文，或被检索系统取出后加入提示。要确认微调，需要看到权重更新过程或相应训练产物。可以在不提供笔记的新会话测试，但单个正确答案仍可能来自原有知识，不能单凭结果判定训练发生过。

</details>

<details><summary>2．为什么不能说所有Flash都是Dense模型？</summary>

1.5 Flash的模型卡说明Dense，2.5报告则明确Pro和Flash都用MoE。名字表示产品或家族定位，不是永久不变的结构合同。

</details>

<details><summary>3．“1M输入、64K输出”是否说明可以无限维持长期任务？</summary>

不说明。这是对应型号的长度限制，实际还受到消息组织、媒体表示和接口规则影响。长期任务需要保存状态、筛选历史、检查工具结果；窗口内也可能出现遗漏、混淆和错误记忆。

</details>

<details><summary>4．已经生成32个候选，再选择共识答案，会节省这些候选的计算吗？</summary>

不会。候选已经算过，成本已经发生。可以研究提前停止或自适应采样，但那是另一个需要实现和验证的策略，不能把它算作普通事后投票自带的收益。

</details>

<details><summary>5．想学习Gemini的MoE，是不是先填一组猜测的专家数才能讲清？</summary>

不需要。先用明确的教学配置解释路由、专家计算、负载与通信，再把报告公开的信息放回相应位置。示例配置必须标为示例，Gemini没有公开的数值保持未知。

</details>

<details><summary>6．拍题助手换了OCR和图片缩放方式，正确率提高了，可以全部归功于新模型吗？</summary>

不可以。至少需要同模型比较旧新前处理、同前处理比较旧新模型。若两者不能交叉组合，就如实报告整个系统的差异及限制。图片中可读的信息发生变化，本身就会改变结果。

</details>
