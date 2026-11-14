---
id: model-granite-41-42
title: Granite 怎样接着一条桌位记录作答
description: 跟踪 Granite 4.1 与 4.2 的底座、分词编号和最后一条用户消息，弄清楚模型看到的历史如何随模板而变。
kind: model
family: IBM Granite
versions: ["Granite 4.1 3B/8B/30B", "Granite 4.2 3B/8B/30B"]
part: 对话模型与推理训练
order: 322
code: labs/176-reading-room-turns
sourceChecked: 2026-11-14
prerequisites:
  - id: course-chat-templates-labels
    title: 一段对话怎样变成训练样本：角色、模板与回答标签
    link: /zh-cn/course/10-finetuning/chat-templates-and-labels
related: [model-granite-4, paper-granite-41-42, lab-reading-room-turns, course-reasoning-model-pipeline]
sources:
  - title: Granite 4.1 技术博客
    url: https://huggingface.co/blog/ibm-granite/granite-4-1
    version: 核至 2026-11-14
  - title: Granite 4.2 技术博客
    url: https://huggingface.co/blog/ibm-granite/granite-4-2
    version: 核至 2026-11-14
  - title: 固定的 4.2 对话模板
    url: https://huggingface.co/ibm-granite/granite-4.2-3b/blob/4e9c275e232f10211ec88644d106a1f6a1b60e06/chat_template.jinja
    version: 4e9c275
---

# Granite 怎样接着一条桌位记录作答

读者问“三号桌今天空闲吗”，阅览室系统送回“三号桌空闲”。要请助手说出最后一句话，程序必须先交代清楚：哪句话是谁说的，桌位查询做到哪一步，接下来轮到谁说。同一份消息列表，交给两个版本的 Granite，排出来的实际输入就会不同。

## 先认底座，再认输入格式

Granite 4.0 首发既有普通注意力模型，也有交替使用 Mamba2 和注意力的型号。4.1 的三个尺寸采用稠密、仅解码器的 Transformer。4.2 在相应的 4.1 基座上后训练。3B、8B、30B 各自有 40、40、64 层；相同尺寸的配置写着相同的层数，并不能告诉你应用该怎样拼接消息。还要查看与版本一起发布的分词器和聊天模板。[4.0 的混合结构](/zh-cn/models/granite-4) · [4.1 技术博客](https://huggingface.co/blog/ibm-granite/granite-4-1) · [4.2 技术博客](https://huggingface.co/blog/ibm-granite/granite-4-2)

以 3B 版本为例，整数 100256 在 4.1 词表中表示填充，在 4.2 词表中表示一条消息的起始标记。100257 在两份生成配置中都能结束生成，解码成的标记却也改了名字。如果从旧服务里只导出编号数组，直接送给新服务，连消息从哪里开始都可能解释错。应当保留原消息，用目标版本的模板和分词器重新编码。[4.1 模板](https://huggingface.co/ibm-granite/granite-4.1-3b/blob/c0650403e44e78ec0262dab1c90914c65b196c4e/chat_template.jinja) · [4.2 模板](https://huggingface.co/ibm-granite/granite-4.2-3b/blob/4e9c275e232f10211ec88644d106a1f6a1b60e06/chat_template.jinja)

## 为什么只留下本轮的标记

设第一轮助手留下过程标记 CARD-OLD，并给出公开回答“桌号是三号”。第二轮查询桌位时，它又带着 CARD-NEW 和一条调用记录。两个标记都是为实验手写的短串。4.2 模板默认按**最后一条用户消息**划界：已结束的助手回合可以裁去过程文字，先前给读者的答复仍在；当前用户问题以后、工具返回以前的标记可以保留。从卡片的先后关系能看出原因：当前循环还要接着已有查询完成这次回答。[并排查看两个版本的输入](/zh-cn/labs/reading-room-turns)

给 4.2 选直接作答，会在下一条助手前缀里放一对已经闭合的过程标记；默认方式留下打开的标记；低开销方式则在最后一个用户问题后加上文字提示。在阅览室已有工具返回的例子里，默认方式和直接作答都得到 120 个输入词元，末尾编号却不同。两者长度差是 $120-120=0$，内容仍然有别。前缀显示模型从哪里接着生成，回答会写多长、能否答对，还须实测生成。[固定模板中的生成分支](https://huggingface.co/ibm-granite/granite-4.2-3b/blob/4e9c275e232f10211ec88644d106a1f6a1b60e06/chat_template.jinja)

## 能输出工具格式，要经过哪些训练

4.2 的三种尺寸都参加了基础强化学习。作者还为 8B 和 30B 安排了与环境多轮交互的训练，3B 走另一条路径到偏好对齐。三种尺寸可以接受同一类输入格式；训练阶段和评测覆盖却各有边界。实际记录桌位的应用还要把助手写出的调用交给程序处理，并把返回值放回对话，模板本身只负责组织已有消息。[沿两张训练图读版本差别](/zh-cn/papers/granite-41-42)

<details class="check-question"><summary>编号 100256 能独立证明某位置是填充吗？</summary>

先查产生该编号的分词器版本。这里的 4.1 与 4.2 对它有不同定义。

</details>

<details class="check-question"><summary>4.2 默认裁掉旧的过程标记，读者上一轮得到的答复也要删吗？</summary>

实验中“桌号是三号”仍写入输入，裁剪针对的是上一轮的过程字段。

</details>

<details class="check-question"><summary>模板能写出桌位工具的调用格式，能据此知道桌子是否空闲吗？</summary>

还要由实际数据源返回桌位状态。实验给定的是人工返回值。

</details>
