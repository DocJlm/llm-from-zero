---
id: paper-granite-4
title: 带读 Granite 4.0，图里的内存算了什么
description: 对照八幅官方图的坐标、图例和脚注，把理论内存、单卡总吞吐与任务正确率放回各自的测量条件。
kind: paper
part: 模型架构与系统测量
originalTitle: "IBM Granite 4.0: hyper-efficient, high performance hybrid models for enterprise"
originalUrl: https://www.ibm.com/new/announcements/ibm-granite-4-0-hyper-efficient-high-performance-hybrid-models
order: 320
sourceChecked: 2026-11-14
code: labs/175-hybrid-history
prerequisites:
  - id: course-inference-kv-cache
    title: 留下K/V以后，哪些计算可以省下来
    link: /zh-cn/course/13-inference-deployment/kv-cache
related: [model-granite-4, lab-hybrid-history, course-selective-state-spaces]
sources:
  - title: IBM Granite 4.0 发布文
    url: https://www.ibm.com/new/announcements/ibm-granite-4-0-hyper-efficient-high-performance-hybrid-models
    version: 2025-10-02
  - title: H-Micro 原始配置
    url: https://huggingface.co/ibm-granite/granite-4.0-h-micro/blob/d5f01a3ea75f088947be3aae039f4ad52837dfde/config.json
    version: 固定 d5f01a3
  - title: 混合模型与动态缓存实现
    url: https://github.com/huggingface/transformers/blob/47b0e478f324b54f177ea7998a0791870fdd0324/src/transformers/models/granitemoehybrid/modeling_granitemoehybrid.py
    version: Transformers 4.57.3
---

# 带读 Granite 4.0，图里的内存算了什么

同一篇 IBM 发布文，一张图给 H-Tiny 标了 7 GB 和 15 GB，另一张图又给它标了 22.0 GB。先别把数值抄到一张表里。第一张的两幅小图分别是一个会话、32K 上下文，以及八个会话、128K 上下文；第一图脚注还写了 FP8 和理论估计。第二图的条件是 FP16、八个会话、64K 上下文。同名模型可以出现在不同实验里。[IBM 原文及图注](https://www.ibm.com/new/announcements/ibm-granite-4-0-hyper-efficient-high-performance-hybrid-models)

## 沿着横轴问三个问题

内存图估算的是在给定工作负载下容纳模型所需的内存。要看其中有多少随词元增加，可以另写一个只算历史张量的算式。设长度为 $T$，权重所占空间不因为 $T$ 翻倍而翻倍，逐位置的键值却会。仅凭一张给定长度的整机估算图，解不出权重和历史各占多少。[模型页里的逐层推导](/zh-cn/models/granite-4) · [自己给对话加一个位置](/zh-cn/labs/hybrid-history)

吞吐图换了问题。横轴是批大小，纵轴是单张 H100 每秒处理的**总**词元数。脚注描述的任务约含 22K 个输入加输出词元。批大小为 8 时的一秒工作总量，并不能告诉某个用户等第一个输出等了多久。一般能力散点图又换了坐标，一边是基准平均准确率，一边是指定 BF16、64K 长度和批 8 的内存估计。只有先确认坐标，才知道两点的左右、上下分别说明什么。[吞吐图与一般能力散点](https://www.ibm.com/new/announcements/ibm-granite-4-0-hyper-efficient-high-performance-hybrid-models)

## 同一个名字出现在哪几项任务里

IFEval 图比较按要求作答的表现，H-Small 标为 0.89，Micro 标为 0.85。RAG 图纵轴写的是 MTRAG 的平均准确率，H-Small 和 Micro 分别标为 73、72。工具调用散点把 BFCL v3 准确率与当时的托管价格放在两轴，价格脚注限定了日期和输入输出混合比例。三个任务的样本、指标和单位都不同。若自己的用户只关心根据文档回答问题，应先查与该任务相符的那幅图和它的评测材料。[IFEval、工具调用与 RAG 三幅图](https://www.ibm.com/new/announcements/ibm-granite-4-0-hyper-efficient-high-performance-hybrid-models)

## 最后一张结构图怎样回到配置

沿箭头读混合结构图：先走 5 个 Mamba2 块，穿过一层注意力，再依次走 9、9、9、4 个 Mamba2 块，三段 9 后各有一层注意力。于是总层数是 $5+9+9+9+4+4=40$。照此顺序在 H-Micro 的配置中逐层查找，可以定位四处注意力。再看专家配置，会发现 H-Micro 没有路由专家；示意图中的专家分支要和具体型号配起来。公告还区分了训练中出现过的最长样本（512K）与有任务验证的上下文范围（128K）。[混合结构图](https://www.ibm.com/new/announcements/ibm-granite-4-0-hyper-efficient-high-performance-hybrid-models) · [固定配置](https://huggingface.co/ibm-granite/granite-4.0-h-micro/blob/d5f01a3ea75f088947be3aae039f4ad52837dfde/config.json)

<details class="check-question"><summary>H-Tiny 的 15 GB 和 22.0 GB 能否直接相减来算缓存增长？</summary>

两图的精度、上下文条件不同，而且给的是整机估算。要测增长，应固定其他条件只改长度，记录相同类型的缓存。

</details>

<details class="check-question"><summary>批量为 8 时的总吞吐量能直接换算成用户的首词延迟吗？</summary>

还需要请求排队、预填充与首步解码所用的时间，吞吐图没有单列这些量。

</details>

<details class="check-question"><summary>在训练材料中见过 512K 的样本，可以说发布文验证了 512K 的各项任务效果吗？</summary>

作者给出的任务验证范围到 128K。训练样本长度和经过评测的有效长度分别需要证据。

</details>
