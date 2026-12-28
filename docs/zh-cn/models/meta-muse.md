---
id: model-meta-muse
title: Muse 家族里，谁在思考，谁在交卷
description: 从 Spark 的两种推理模式走到 Glimmer 1.5，核对谁在交卷、谁在起草，再算两种四位权重的实际大小。
kind: model
part: 测试时推理与评测
family: Meta Muse
versions: ["Muse Spark", "Spark 1.1–1.3", "Glimmer", "Glimmer 1.5", "Wonder / Wonder Full", "Spark Open", "Ember"]
order: 334
sourceChecked: 2026-12-28
code: labs/180-card-ballots
prerequisites:
  - id: course-test-time-compute
    title: 同一个模型，多想一会儿能换来什么
    link: /zh-cn/course/11-reinforcement/test-time-compute
related: [paper-muse-spark-evaluation, lab-card-ballots, model-llama-4]
sources:
  - title: Muse Spark 首发研究文
    version: 2026-04-08
    url: https://ai.meta.com/blog/introducing-muse-spark-msl/
  - title: Muse Spark Eval Methodology
    version: 首发六页 PDF
    url: https://ai.meta.com/static-resource/muse-spark-eval-methodology
  - title: Glimmer-30B 的固定配置
    version: cec94fc
    url: https://huggingface.co/meta-models/Muse-Glimmer-30B/blob/cec94fcfd6512f2cfe708138c32533b346ea4f69/config.json
  - title: Glimmer 1.5 模型卡
    version: 4bc2b40，模型结构和量化表
    url: https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa/README.md
  - title: Glimmer 1.5 的 INT4 权重索引
    version: a40eef9，四片
    url: https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4/blob/a40eef960bfbb0afd41ced4ba1fc168f46d968bf/model.safetensors.index.json
  - title: Glimmer 1.5 的 NVFP4 权重索引
    version: 10be8b0，五片
    url: https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-NVFP4/blob/10be8b0abc62ea899ac715f7d9ad29517b203604/model.safetensors.index.json
---

# Muse 家族里，谁在思考，谁在交卷

一份报告说模型答对了 58.4% 的题。你想复核，第一步是找到谁交的卷。是模型单独作答？是它可以查资料时的答案？还是几条思路分别起草、修订，最后合成的一份答案？Muse 的首发资料给这三个问题留下了不同的线索。

## 四月的模型与两种答题方式

2026 年 4 月 8 日，Meta 将 Spark 作为 Muse 系列首个模型发布。研究文把它描述为原生多模态推理模型。看一幅图时，它可以把图中的信息与文字问题一起处理；在有工具的评测里，还可以把一段计算交出去，再利用返回的结果作答。复核一项成绩，要知道当时给它哪些输入，是否允许用工具，以及按什么规则收取答案。[首发研究文](https://ai.meta.com/blog/introducing-muse-spark-msl/)

Thinking 和 Contemplating 的差别能从交卷处看出来。后者安排多个候选，经过修订与聚合后才提交最终答案。在 Humanity’s Last Exam 有工具一行，报告给 Thinking 记 50.4，给 Contemplating 记 58.4，相差 $58.4-50.4=8.0$ 个百分点。总分表无法告诉我们究竟哪几题被改对，又有几题从对改错。[首发评测方法，第 5–6 页](https://ai.meta.com/static-resource/muse-spark-eval-methodology) · [同一组候选怎样选答](/zh-cn/labs/card-ballots)

## 同一模型系列的接口和用途怎样改变

首发时 Spark 的 API 是面向部分用户的私有预览。7 月 9 日的 1.1 发布文才把 Meta Model API 列为公共预览。8 月 5 日发布的 Spark 1.2 为终端开发工具 Muse Code 提供模型；8 月 20 日的另一篇文章讨论让模型读取画面、检查自己生成的页面。比较两个版本的工具次数时，还要固定任务与运行环境。9 月 2 日的 1.3 发布文说，在 Meta 工程师所做的比较中，相对 1.2 约少用 20% 工具调用、25% 词元。这两个百分数有各自的分母，不能相加成一次任务的加速率。[Spark 1.1](https://research.meta.ai/blog/introducing-muse-spark-meta-model-api) · [1.2 多模态说明](https://research.meta.ai/blog/multimodal-intelligence-of-muse-spark-1-2) · [1.3 发布文](https://research.meta.ai/blog/introducing-muse-spark-1-3)

10 月 12 日的 Wonder 系列发布文同时列 Wonder 和 Wonder Full，并分别说明当日可用的入口。11 月 9 日公布 Ember 时，Meta 明确写到其训练使用了 Wonder Full，面向需要反复执行的任务。由这条关系可以确认训练中用到了谁；学生到底有多少层、训练每一步怎样配比，需要另有配置与方法支持。[Wonder 发布文](https://research.meta.ai/blog/muse-wonder) · [Ember 发布文](https://research.meta.ai/blog/muse-ember)

## 能拿到权重的分支，可以沿结构多查一步

8 月 10 日公布的 Glimmer 面向本地设备。固定 30B 配置把文字和视觉部分分开：文字塔有 52 层，其中 39 层采用长度 2048 的滑动窗口，13 层使用全注意力。视觉塔有 50 层，37 个窗口层与 13 个全注意力层。视觉塔编号 47 和 49 的层都使用全注意力，因此简单地说“每四层一次”会漏掉末层。读配置里的层型列表，再读权重索引里的层号，可以核实两份资料是否指向同一套网络。[Glimmer 发布文](https://research.meta.ai/blog/introducing-muse-glimmer-open-agentic-model) · [固定配置](https://huggingface.co/meta-models/Muse-Glimmer-30B/blob/cec94fcfd6512f2cfe708138c32533b346ea4f69/config.json) · [权重索引](https://huggingface.co/meta-models/Muse-Glimmer-30B/blob/cec94fcfd6512f2cfe708138c32533b346ea4f69/model.safetensors.index.json)

10 月 15 日公布的 Spark Open 走了另一条路。卡片列出约 816B 总参数、每词元约 42B 激活参数，语言部分 62 层、256 个路由专家，每次选 8 个。专家启用比例 $8/256=1/32$，而注意力、词嵌入等还有自己的参数账，所以 1/32 不能当作整模型激活比例。四月 Spark 的报告没有给出同样的层级配置；比较时应写全版本名。Glimmer 和 Spark Open 的许可证也分别列在各自仓库中。[Spark Open 模型卡](https://huggingface.co/meta-models/Muse-Spark-Open-816B-A42B/blob/4c0e167c8b7a18e1dd5ca76763ecb5d53c6a9601/README.md) · [带读首发评测](/zh-cn/papers/muse-spark-evaluation)

### 本地模型起草时，怎样借用已读文字 {#glimmer-drafter}

Glimmer 的多模态评测同时包括静态截图定位和实际桌面操作。前者的最后一次落点、后者的任务结束状态，各有评分方法。[一次点击怎样变成一分](/zh-cn/papers/glimmer-grounding)

假设主模型已经读完一句话。草稿助手要猜后面的文字，可以取主模型读这句话时留下的中间结果。Glimmer 的助手配置列出五个层号，分别是 1、13、25、37、49。对同一个文字位置，每层提供 6656 个数，按特征方向首尾相接，一共有 33280 个数。助手用一个线性变换把它们合成 6656 个数，接着做归一化。五层的线索仍对应同一个文字位置。权重文件头给这张变换表记下了 6656 行、33280 列。[助手配置](https://huggingface.co/meta-models/Muse-Glimmer-30B-assistant/blob/c676cce91658f9568aaf264a416211e2782735b7/config.json) · [固定实现中的合并步骤](https://github.com/huggingface/transformers/blob/6a9193deabe4ffcf495726897e3f2e651b8bbead/src/transformers/models/muse_glimmer_assistant/modeling_muse_glimmer_assistant.py#L295-L311)

这份助手配置的草稿块大小为 16。读速度报告时还需要问，这 16 个位置里，目标模型平均连续接受了多少个，提出和验证一块各花了多久。只知道块的大小，还算不出每秒最终交付多少个词元。[助手模型卡](https://huggingface.co/meta-models/Muse-Glimmer-30B-assistant/blob/c676cce91658f9568aaf264a416211e2782735b7/README.md) · [推测解码中的接受与验证](/zh-cn/course/13-inference-deployment/speculative-decoding)

<details class="check-question"><summary>首发有工具的两种模式差多少？</summary>

按报告两格显示的精度，58.4 减去 50.4，差 8.0 个百分点。

</details>

<details class="check-question"><summary>Glimmer 的第 49 号视觉层为什么容易漏数？</summary>

从零编号，它是最后一层。除了每四层的全注意力层，配置还单独把末层列为全注意力。

</details>

<details class="check-question"><summary>Spark Open 的 816B 可以填入首发 Spark 的参数栏吗？</summary>

能从卡片核对的是 10 月开放权重版本，首发版本的层数和总参数需要单独的来源。

</details>

## Glimmer 1.5 的两份四位权重，为什么相差十多亿字节？ {#glimmer-storage}

你想给本地模型留出磁盘空间。下载目录里有 INT4 和 NVFP4 两个版本。都是四位，先任选一个估算另一个，差得多吗？

先取文字主干第 0 层的查询投影 `q_proj`。它把 6,656 个输入数变成 4,096 个输出数。原矩阵里有 4,096 × 6,656 个数。每个 BF16 数两字节，共 54,525,952 字节。四位打包后，一个字节放两个数，两版主体都只需 13,631,488 字节。差别藏在旁边几张小表里。

| 取一行，沿 6,656 个输入分组 | 每行几组 | 还要存什么 | 连主体共多少字节 |
| --- | ---: | --- | ---: |
| INT4，每 256 个一组 | 26 | 每组一个缩放量和一个偏移量，各两字节 | 14,057,472 |
| NVFP4，每 16 个一组 | 416 | 每组一个一字节缩放量，整张矩阵再存一个四字节缩放量 | 15,335,428 |

把第一行复算一次。分组记录合计 $4096\times26\times(2+2)=425984$ 字节。第二行的组更多，光是每组一个字节就要 $4096\times416=1703936$ 字节。这里读的是文件中实际出现的数组，代码里的激活精度和运行时缓存另算。[发布方的量化说明](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa/README.md) · [INT4 索引](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4/blob/a40eef960bfbb0afd41ced4ba1fc168f46d968bf/model.safetensors.index.json) · [NVFP4 索引](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-NVFP4/blob/10be8b0abc62ea899ac715f7d9ad29517b203604/model.safetensors.index.json)

### 从一个矩阵核到整个下载

每个 safetensors 文件开头有八个字节，告诉你后面的说明有多长。说明里列着各张量在数据区的起止位置。逐个用终点减起点，再加上每个文件的开头和说明，能核对下载大小。这里只数主模型目录的权重文件。

| 版本 | 数据区合计 | 文件头合计，含长度字段 | 文件总字节 |
| --- | ---: | ---: | ---: |
| BF16，12 片 | 59,553,253,376 | 179,376 | 59,553,432,752 |
| INT4，4 片 | 16,019,885,056 | 351,536 | 16,020,236,592 |
| NVFP4，5 片 | 17,401,086,400 | 343,496 | 17,401,429,896 |

两份四位文件相差 1,381,193,304 字节。只抄索引的 `metadata.total_size` 会多算 351,536 字节，因为这次 INT4 填的是数据区大小，NVFP4 填的是文件总长。第一张表解释了一处差异的来源。要解释整份差额，还得检查其他层和视觉部分的存法。

磁盘装得下，读长文时还得算缓存。[文字配置](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa/config.json)有 13 层全注意力、39 层窗口为 2,048 的局部注意力。先假设一条序列，键和值都用 BF16，局部层只保留窗口。每层每个词元需要 2 份 × 2 个键值头 × 128 维 × 2 字节 = 1,024 字节。读满 1,048,576 个位置，全局层合计 13 GiB，局部层合计 78 MiB。这个统一精度的算例便于比较，发布方的两套量化方案给全局缓存另定了精度。要估运行峰值，还需加工作区、批量和其他模块。回到[显存指南](/zh-cn/resources/memory-ledger)换自己的条件算。

[1.5 的助手](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-assistant/blob/f8417c127ef82fd30337acd210ea2a89c9f9f65c/config.json)单独发布，仍列出 1、13、25、37、49 和大小为 16 的草稿块。若也下载它的 BF16 权重，另加 5,544,328,424 字节。层号相同不能保证两代助手可以互换。

<details class="check-question"><summary>为什么直接相减会恰好多出 INT4 的文件头？</summary>

用完整的 NVFP4 文件大小减去较小的 INT4 数据区，减数少算了四片文件头，所以差额偏大。若只比较张量大小，就改用两边的数据区。

</details>
