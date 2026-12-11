---
id: model-tinystories
title: TinyStories模型专题：先认清拿到的是哪一个小模型
description: 从故事条件、GPT-Neo结构、词表与位置参数、发布文件身份到完整输出评测，建立一条可以复查的小模型研究路径。
kind: model
part: 开放训练与研究型模型
order: 121
family: TinyStories / TinyStories-Instruct
versions:
  - 原报告v2，2023-05-24
  - 作者名下14个发布项的固定配置，2026-10-21核查
sourceChecked: 2026-12-11
code: labs/125-tinystories-audit/README.md
prerequisites:
  - id: lab-count-model-parameters
    title: 不下载模型，也能把参数数清楚
    link: /zh-cn/labs/count-model-parameters
related:
  - lab-tinystories-audit
  - model-pythia
  - paper-tinystories
  - course-small-language-model-project
  - resource-memory-ledger
sources:
  - title: TinyStories原报告
    url: https://arxiv.org/abs/2305.07759v2
    version: 27页正文与全部24个编号图表；不把图表当成本书重跑
  - title: 作者模型发布列表
    url: https://huggingface.co/roneneldan
    version: 2026-10-21获取14项TinyStories模型；逐项固定revision、config及文件元数据
  - title: TinyStories-1M配置
    url: https://huggingface.co/roneneldan/TinyStories-1M/blob/77f1b168e219585646439073245fe87e56b3023e/config.json
    version: 配置全文，另对回固定存档中的字段与形状
  - title: TinyStories-33M模型卡
    url: https://huggingface.co/roneneldan/TinyStories-33M/blob/2ad0a164221b7c4d21cac7c46aec74f6f98dbfc8/README.md
    version: 模型卡全文；其超参与许可文字只按该发布项采用
  - title: 对应GPT-Neo实现
    url: https://github.com/huggingface/transformers/blob/04ab5605fbb4ef207b10bf2772d88c53fc242e83/src/transformers/models/gpt_neo/modeling_gpt_neo.py
    version: 4.28.1构造范围及绑定权重相关实现；4.28.0同文件字节一致；非全源码通读
  - title: TinyStories-1M 固定发布文件
    url: https://huggingface.co/roneneldan/TinyStories-1M/tree/77f1b168e219585646439073245fe87e56b3023e
    version: 77f1b168，核权重存档、张量形状与逐层掩码
  - title: TinyStories-1Layer-21M 固定发布文件
    url: https://huggingface.co/roneneldan/TinyStories-1Layer-21M/tree/0d983335d1447a805aa0f4c0c440e257a0a87f44
    version: 0d983335，流式核完整文件与每 8 MiB 分块的 SHA-256
  - title: TinyStories-2Layers-33M 固定发布文件
    url: https://huggingface.co/roneneldan/TinyStories-2Layers-33M/tree/f9cb5b1e9f9664843c179b9f7115d610c6df1be0
    version: f9cb5b1e，流式核完整文件与每 8 MiB 分块的 SHA-256
  - title: TinyStories-Instruct-1M 固定发布文件
    url: https://huggingface.co/roneneldan/TinyStories-Instruct-1M/tree/91a21569cfb24446d543b05b7f6f273c84d028b5
    version: 91a21569，核权重存档、张量形状与逐层掩码
  - title: TinyStories-Instuct-1Layer-21M 固定发布文件
    url: https://huggingface.co/roneneldan/TinyStories-Instuct-1Layer-21M/tree/1132ffe264bcb45bd0cb86c370f41e7442fdcef1
    version: 1132ffe2，流式核完整文件与每 8 MiB 分块的 SHA-256
  - title: TinyStories-Instruct-2Layers-33M 固定发布文件
    url: https://huggingface.co/roneneldan/TinyStories-Instruct-2Layers-33M/tree/aa1f924af0f074107f4332bad240a57fd17b02af
    version: aa1f924a，流式核完整文件与每 8 MiB 分块的 SHA-256
---

# TinyStories模型专题：先认清拿到的是哪一个小模型

假设你找到两个下载页面，一个叫TinyStories-1M，另一个叫TinyStories-Instruct-1M。你准备比较它们是否更会听指令。真正开始之前，有几件事必须弄清：两个页面是否指向不同的权重，输入条件怎样书写，模型究竟按什么结构构造，以及“听指令”在这里具体指什么。

这些问题比直接复制一段生成代码更有用。代码能返回一段文本，最多说明一次运行成功；把输入、模型和评测对象认错，运行再顺也回答不了原问题。

## 1 这个系列把研究范围缩在故事里

TinyStories用大模型生成词汇和事件较简单的英语故事，再训练更小的语言模型续写。故事仍然包含人物、物品、动作和前后关系，却减少了开放世界百科、程序和多领域文体的负担。这个安排帮助研究者观察：哪些连贯语言行为能够在较小模型上出现。

普通TinyStories学习的是接着文本写下去。Instruct版本把指定词、句子、故事特征或摘要等条件放在故事前面。它主要研究“按这些条件编故事”，并不自动具备通用聊天助手的能力。

可以用三个问题区分用途：

| 想观察的行为 | 给模型什么输入 | 判断时看什么 |
| --- | --- | --- |
| 续写连贯性 | 有人物和未完成事件的故事开头 | 人物身份、事件顺序、前后矛盾、重复与是否收尾 |
| 条件满足 | 固定格式的词、句子、特征或摘要，再接续写位置 | 每一项条件是否实际满足，满足条件时故事是否仍连贯 |
| 组合外推 | 把训练中分别出现过的条件组合起来 | 新组合是否成功，单项条件是否已会；不能直接推广到所有新领域 |

原文的Instruct-OOD研究排除了Summary与Words这一组合，再检查合用时的表现。这里的新颖性在故事条件组合，和突然要求模型写法律意见或控制机器人相距很远。原报告的推理与限制可接着读[TinyStories原文带读](/zh-cn/papers/tinystories)。

## 2 配置里的一串数字怎样成为网络

本专题固定核查的14个配置都保留50257项词表、2048个学习式位置槽、16个注意力头，局部窗口为256。多层配置交替使用global/local注意力；单层配置为global。训练时实际输入多长、哪些词表项有效使用，还要看训练过程，不能只从这几个容量字段反推。

以1M发布配置为例，输入整数编号的形状是[B,L]。B是一批输入条数，L是本次输入长度。查词表后得到[B,L,64]，再加上对应位置向量。8个block依次处理这些表示，最后归一化，再转成每个位置上50257个词表项的分数。这里描述的是固定配置对应的结构，不是本书已经加载该权重完成的前向记录。

在这一实现里，注意力的Q、K、V各用一个无bias的64×64矩阵，输出投影另有矩阵和bias。16头把64个通道分为每头4个；增加头数不等于把隐藏宽度也乘16。

前馈层先把64维变成256维，经过gelu_new，再投影回64维；两次线性层均有bias。每个block还有两次LayerNorm，各自保存缩放和偏移。词嵌入与输出头默认共用参数，因此数唯一参数时只计一次。

注意力的local字段也不意味着“模型只能接收256个token”。它限制相应层的位置可见关系；全局层、位置容量、训练长度和生成总长度是另外几件事。要检查具体输入限制，应同时固定模型实现与调用参数。

## 3 “1M”不能替你数参数

设词表大小为V，位置槽数为T，宽度为d，层数为N。按这些配置和4.28默认绑定权重的构造，每层参数为：

$$
P_{\mathrm{block}}=4d^2+(8d^2)+d+5d+4d=12d^2+10d.
$$

前两项分别是注意力与前馈矩阵，后三项是输出bias、前馈bias和两次归一化参数。总数为：

$$
P=Vd+Td+N P_{\mathrm{block}}+2d.
$$

最后的2d来自最终LayerNorm。1M发布配置的词嵌入有3216448项，位置参数131072项，8个block合398336项，最终归一化128项，总计3745984。

下表把名称与结构分列。普通与同宽深Instruct配置采用同一组结构字段；结构相同不表示权重、训练材料或行为相同。

| 发布名称中的规模 | 宽度d | 层数N | 头数 | 按固定配置算出的唯一参数元素 |
| --- | ---: | ---: | ---: | ---: |
| 1M | 64 | 8 | 16 | 3745984 |
| 3M | 128 | 8 | 16 | 8278400 |
| 8M | 256 | 8 | 16 | 19702528 |
| 28M | 512 | 8 | 16 | 51987968 |
| 33M | 768 | 4 | 16 | 68514048 |
| 1Layer-21M | 1024 | 1 | 16 | 66155520 |
| 2Layers-33M | 1024 | 2 | 16 | 78748672 |

<TinyStoriesLab mode="parameters" />

这些是配置与源码核算值，不是对下载权重逐张量验过的数字。论文脚注另提最常用约一万个token与512训练上下文；配置里的词表容量和位置容量并不直接回答原训练怎样选择token、保存了哪些张量。不能只凭两组数字不同，就把其中一组偷偷改成另一组。

### 多出的三千多万字节装了什么 {#mask-storage}

你下载了 [TinyStories-1M](https://huggingface.co/roneneldan/TinyStories-1M/tree/77f1b168e219585646439073245fe87e56b3023e)。刚数完的 3,745,984 个参数若都用单精度浮点数，每个占四字节，应该只需 14,983,936 字节。为什么 `pytorch_model.bin` 实际有 48,578,813 字节？打开[同样标作 1M 的指令版本](https://huggingface.co/roneneldan/TinyStories-Instruct-1M/tree/91a21569cfb24446d543b05b7f6f273c84d028b5)，文件大小竟然分毫不差。两个问题可以分开查。

先核第一个。本书分别读取这两个固定版本的文件。下面是每个文件按实际成员长度拆出的账单。两个文件恰好可以共用这一张表。

| 文件里有什么 | 怎样算 | 字节数 |
| --- | --- | ---: |
| 108 组参数 | 3,745,984 个数，每个四字节 | 14,983,936 |
| 八张注意力掩码 | 每张 2048 行、2048 列，每格一字节 | 33,554,432 |
| 八个遮挡分数 | 每层一个四字节数 | 32 |
| 字段说明和版本 | 名称、位置、形状等 15,857 字节，版本另占 2 字节 | 15,859 |
| 存档本身的开销 | 文件总长减去 126 个成员的长度之和 | 24,554 |
| 合计 | 五项相加 | 48,578,813 |

掩码是一张“这一行能看哪些列”的表。先只画四个位置，编号从 0 开始。为了看清变化，暂把局部窗口缩到两个位置，含当前位置。用 1 表示可以看，0 表示不可以看。

~~~text
          整段可见的过去和现在     局部只看最近两格
位置 0          1 0 0 0                1 0 0 0
位置 1          1 1 0 0                1 1 0 0
位置 2          1 1 1 0                0 1 1 0
位置 3          1 1 1 1                0 0 1 1
~~~

左边有十个 1，右边只有七个。若连 0 也逐格存，两边都得写十六格。回到这两个文件，局部窗口宽 256。第 256 行在整段注意力中可以看第 0 至 256 列，在局部注意力中只能看第 1 至 256 列。逐行重建后与文件逐字节对照，每个文件都有四张整段掩码和四张局部掩码，按层交替。每张整段掩码有 2,098,176 个 1，局部掩码有 491,648 个 1。它们各自仍要存 4,194,304 格。

[GPT-Neo 的这段实现](https://github.com/huggingface/transformers/blob/04ab5605fbb4ef207b10bf2772d88c53fc242e83/src/transformers/models/gpt_neo/modeling_gpt_neo.py#L136-L147)把这张表和另一个标量登记成缓冲区。每张表在同一层的十六个头之间共用，文件里没有再乘十六。另一个容易漏看的地方是[输出层的保存规则](https://github.com/huggingface/transformers/blob/04ab5605fbb4ef207b10bf2772d88c53fc242e83/src/transformers/models/gpt_neo/modeling_gpt_neo.py#L662-L676)。模型构造了输出层，存档里却没有单列 `lm_head.weight`。清点文件时不要自行补上第二份词嵌入。

现在可以核第二个问题。两份文件的 16 个缓冲区逐项摘要相同，108 组同名参数的摘要却逐组不同。这说明每组参数都至少有字节不同，还不能说每个数字都变了，更不能从这里判断哪一份更会听指令。要估算运行时占用，还得另看加载方式、计算中的临时张量和[推理缓存](../course/13-inference-deployment/cache-allocation)。

读[资源账本](/zh-cn/resources/memory-ledger)时也应区分：参数、梯度、优化器矩、激活、推理缓存和文件长度各有单位与生命周期。一个“文件几十MB”的描述不能直接成为训练显存承诺。

## 4 发布项的身份比页面名称更具体

本次作者列表返回14个TinyStories发布项，文件元数据中的权重SHA-256却只有12种。两组重名关系值得保留：

- TinyStories-1Layer-21M与TinyStories-Instuct-1Layer-21M声明相同的权重摘要。后者的`Instuct`拼写就是实际仓库名，不能自行补成另一个不存在的地址。
- TinyStories-2Layers-33M与TinyStories-Instruct-2Layers-33M也声明相同的权重摘要。

这两对可以再往前查一步。按四个仓库各自的固定版本，分别完整读取权重文件，每读满 8 MiB 算一次摘要，最后一块按剩余字节算。再对整份文件算一次 SHA-256。

| 两个发布入口 | 每份字节数 | 实际比对 |
| --- | ---: | --- |
| [单层普通](https://huggingface.co/roneneldan/TinyStories-1Layer-21M/tree/0d983335d1447a805aa0f4c0c440e257a0a87f44)与[单层 Instuct](https://huggingface.co/roneneldan/TinyStories-Instuct-1Layer-21M/tree/1132ffe264bcb45bd0cb86c370f41e7442fdcef1) | 268,822,634 | 两个整文件摘要相同，33 个分块也逐一相同 |
| [双层普通](https://huggingface.co/roneneldan/TinyStories-2Layers-33M/tree/f9cb5b1e9f9664843c179b9f7115d610c6df1be0)与[双层 Instruct](https://huggingface.co/roneneldan/TinyStories-Instruct-2Layers-33M/tree/aa1f924af0f074107f4332bad240a57fd17b02af) | 323,394,263 | 两个整文件摘要相同，39 个分块也逐一相同 |

两对都能按同一对里的权重相同来安排对照。若词表、提示包装或解码设置改变，即使参数相同也可能给出不同的答案。这时研究的是使用条件。连同前面两份 1M 文件，十四个发布项中有六个做过权重文件核对，其余八个沿用发布者的元数据。十四项中有十二种**声明摘要**，不据此推断启动过十二次相互独立的训练。

实际可以为每项保留六格记录：仓库ID、revision、配置SHA、权重SHA、分词器来源与revision、输入/解码协议。这个表使“我用的是同一个小模型”变成能够复查的话。

本次只取得1M、3M、33M三份README；其余11项固定revision的README地址返回404。33M卡写有MIT许可文字和训练超参；这不足以替其他发布项补一份许可，也不能把数据集卡上的许可当成模型权重许可。复制、再分发或运行特定对象前，按对象检查实际声明及所需条件。

## 5 一段完整输出怎样变成研究记录

两份小模型卡的示例使用EleutherAI/gpt-neo-125M分词器，并设置max_length=1000。这个参数针对输入加输出的总长度，不应讲成“一定新增1000个token”。固定实验更容易核对的做法，是分别记录输入长度、新增上限、停止token与最终停止原因。

假设模型输出20个词就停了。只保存开头最通顺的一句，会漏掉后面的矛盾；只保存成功样例，又会漏掉无法结束、重复或条件冲突。每个预先登记的提示和采样都应保留原ID、完整输出和状态，再逐项评价。

这里可以采用一个简单的人工记录表：语法是否妨碍理解、人物是否保持一致、事件前后是否相容、每项指令是否满足、有没有重复、怎样停止。先写规则，再看生成，遇到分歧记录原因。没有实际生成的行保留空缺或失败状态，不填想象出来的分数。

温度0通常表示逐步选当步最高分候选。它不保证整段联合概率最高。例如第一步A的概率0.6、B为0.4；第二步在A后最优词的条件概率0.5，在B后为0.9。贪心先选A，最佳完整路径概率只有0.3；从B开始的路径却有0.36。这是本书构造的概率例子，不是TinyStories模型实测。

论文的GPT-4裁判、约50个开头各10次采样、归一化表与重复4-gram截断也有各自条件。后续新模型观察若改用人工评分，应按新协议报告，不能把评分表标题写成“复现原论文GPT-4结果”。

## 6 CPU、单卡与多卡分别解决什么

[Lab125](/zh-cn/labs/tinystories-audit)提供本页参数算式、声明摘要分组与原创测量反例的CPU程序，以及完整后续研究协议。

不需要先租GPU才能学习这个系列。CPU可以先完成配置核算、摘要分组、贪心反例和重叠指标反例。它们回答的是结构与测量定义的问题；不会产生模型能力曲线。

接下来若观察发布模型，应先确定权重身份、许可、分词器与完整提示格式，逐项验证加载和输出。配置计算不能代替这一步。不要为了补齐一张表，把尚未取得的模型结果写成已测。

若研究从头训练，问题还要再缩小。例如：“在固定故事材料和目标token预算下，宽度64、8层与宽度128、2层分别怎样学习？”两者每层矩阵量乘层数恰好相同，但嵌入和线性项不同，总参数与真实FLOPs仍不完全相等。这是一项宽深配置比较，不能称为纯深度效应。

完整设计应冻结训练/验证/确认材料、分词器、有效词表、序列长度、所有模型字段、目标数、学习率与选模规则，并预先安排多个初始化seed。先在CPU上检查分母、保存恢复和失败记录，再在单卡测一条短流程，最后才扩大预算或进程数。普通DDP在每张卡保留完整模型，不会自动把单卡参数显存除以卡数。

[Lab121](/zh-cn/labs/small-lm-project)已有从材料准备到训练、保存、恢复和完整生成的工程链路。它采用原创中文短材料与字节模型的CPU轨道，公开数据轨道固定原版TinyStories子集；这些条件都不同于论文。其去重比较因两条训练流相同而停止，不能换一个标题后继续宣称测到了去重收益。新的宽深问题要另建协议和结果目录。

## 7 六道练习：在下载前就能避免的错误

**练习1：** “Instruct”是否表示可以把任意聊天模板套到模型上？

<details><summary>展开完整解答</summary>

不能。要按训练时的条件语法理解输入。TinyStories-Instruct的核心条件是故事词、句子、特征与摘要。新的聊天模板是一种新的输入条件，其行为必须另测；名称本身不保证通用聊天能力。

</details>

**练习2：** 1M配置16头、宽度64，每头多宽？为什么参数式没有再把Q/K/V各乘16？

<details><summary>展开完整解答</summary>

每头4维。实现先把总宽度d投影为d，再拆成16个头，三个矩阵各为d×d。若再乘16，会把已经包含在总宽度内的通道重复计数。此结论依赖这里的常规多头结构，不能不看实现就套到所有注意力变体。

</details>

**练习3：** 两个页面名称不同、权重摘要相同，怎样设计普通/指令比较？

<details><summary>展开完整解答</summary>

先取得并验证需要的文件身份，不能预先把它们算成两套独立权重。若相同权重只改输入格式，可以研究提示条件变化，须明确共享基座；若问题要求比较两种训练结果，就需要确实不同且训练身份明确的权重，不能用页面名补足。

</details>

**练习4：** 把14个名称直接平均，会怎样影响“系列平均水平”？

<details><summary>展开完整解答</summary>

共享权重的发布项可能被重复加权。要先定义统计对象是页面、权重、训练运行还是使用配置，再按该对象保留身份与权重。去重也不能草率抹掉不同提示条件；应把同权重下的条件单列。

</details>

**练习5：** 输入100个token，max_length为1000，是否最多新增1000个？

<details><summary>展开完整解答</summary>

按这个总长度上限，最多还能新增900个；遇到停止条件可能更少。实际解释还需遵守所用生成实现及其他参数。应保存真实输入数、新增数和停止原因，不能把上限写成一定输出的长度。

</details>

**练习6：** 原文训练context512，发布配置位置槽2048，能否宣布模型可靠处理2048长度的故事？

<details><summary>展开完整解答</summary>

不能。位置容量只是结构允许表示的范围，训练长度说明已知训练条件；更长序列的稳定性、位置使用与生成质量还要用固定题集检查。接受了输入与可靠完成任务是两项不同观察。

</details>
