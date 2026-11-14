---
id: model-meta-muse
title: Muse 家族里，谁在思考，谁在交卷
description: 从首发 Spark 的两种推理模式走到后续托管版本与开放权重，按日期和证据理解模型、工具与交卷方式。
kind: model
part: 测试时推理与评测
family: Meta Muse
versions: ["Muse Spark", "Spark 1.1–1.3", "Glimmer", "Wonder / Wonder Full", "Spark Open", "Ember"]
order: 334
sourceChecked: 2026-11-14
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
