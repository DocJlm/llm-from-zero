---
id: model-granite-early
title: 早期 Granite 从哪个检查点继续训练
description: 沿 13B 的底座与指令分支、3.0 的稠密与专家架构，再到 3.1–3.3 的上下文和对话设置，追踪能由资料验证的版本变化。
kind: model
part: 企业语言模型与数据配比
family: IBM Granite
versions: ["granite.13b v1/v2", "Granite 3.0", "Granite 3.1", "Granite 3.2", "Granite 3.3"]
order: 325
sourceChecked: 2026-11-14
code: labs/177-label-mixture
prerequisites:
  - id: course-continued-pretraining
    title: 换一批材料接着训练，怎样知道得到了什么
    link: /zh-cn/course/08-data-pretraining/continued-pretraining
related: [model-granite-4, paper-granite-early, lab-label-mixture, course-mixture-of-experts]
sources:
  - title: Granite Foundation Models
    version: 2024-05-31 修订版
    url: https://www.ibm.com/downloads/documents/us-en/10a99803c92fdb35
  - title: Granite 3.0 Language Models
    version: 固定 5960b7f
    url: https://github.com/ibm-granite/granite-3.0-language-models/blob/5960b7fb3308588bf5f86348278ec9d6015ab647/paper.pdf
  - title: Granite 3.3 的文本、语音与适配器版本说明
    version: 3.3 发布文
    url: https://www.ibm.com/new/announcements/ibm-granite-3-3-speech-recognition-refined-reasoning-rag-loras
---

# 早期 Granite 从哪个检查点继续训练

如果一份模型卡写“用了一万亿个词元”，另一份写“两万五千亿个”，能把两者相加当成这次训练的总量吗？先找出权重的来历。如果第二个数字已经包含第一段训练，把它们相加就会重复计数。

## 底座的进度与对话模型的起点

IBM 的早期报告把 13B 指令版与对话版都追溯到一个底座。报告概述写，首发的 instruct.v1 与 chat.v1 使用底座约 1T 词元时的检查点。较晚分支又看了约 1.5T，累计约 2.5T。训练配置段落同时把 v1 底座的训练总量写作 1.25T。若问题是“首发对话版从哪开始”，应引用明确描述所取检查点的那一段。若要还原 v1 训练结束的精确步数，则要保留两段的口径，以及原文未给出的逐步记录。[13B 报告，第 1、4–5 页](https://www.ibm.com/downloads/documents/us-en/10a99803c92fdb35)

当时的 13B 用多查询注意力和学习得到的绝对位置嵌入。后来的 3.0 报告另列四种配置。2B、8B 是稠密模型，40 层；两种专家模型分别为 24 层和 32 层，每层从 32 或 40 个专家中选 8 个。表格把总参数与每个词元激活的参数分别列出。只看名字里的 3B，会遗漏激活参数约 800M 这条影响计算量的信息。[3.0 报告，表 1](https://github.com/ibm-granite/granite-3.0-language-models/blob/5960b7fb3308588bf5f86348278ec9d6015ab647/paper.pdf) · [怎样看专家参数账](/zh-cn/course/09-modern-architectures/mixture-of-experts)

## 一直叫 8B，哪些字段变了

四份 3.0 至 3.3 的 8B 指令模型配置都列 40 层、32 个查询头、8 个键值头。3.0 的配置上限为 4096 个位置，3.1 改成 131072，同时旋转位置编码的基数从 10000 变成 10000000。最大位置数之比是 $131072/4096=32$。要判断模型能否从长文末尾准确找回一句话，还得对照不同输入长度的答题结果。[3.1 的固定配置](https://huggingface.co/ibm-granite/granite-3.1-8b-instruct/blob/4009206d5fc95d2e65a7b7633e159d6e97e25d35/config.json)

3.2 的 8B 模型卡说明它从 3.1 的 8B 指令版继续训练，并示范了在模板中打开或关闭思考。3.3 的 8B 指令卡则以 3.3 的 8B **底座**为起点。3.3 发布文还介绍了独立的语音识别模型，以及面向 3.2 文本模型的适配器。因此一句“用了 3.3”交代不清输入该是声音还是文字，也交代不清是否需要额外适配器。复现实验时写上完整仓库名、版本和实际输入形式。[3.2 模型卡](https://huggingface.co/ibm-granite/granite-3.2-8b-instruct/blob/610d8c6ee9c84ce51f6dfd7bc5c0215d95d49695/README.md) · [3.3 发布说明](https://www.ibm.com/new/announcements/ibm-granite-3-3-speech-recognition-refined-reasoning-rag-loras)

## 更换训练材料时用什么来选

3.0 的团队没有只按手头材料的大小拼接语料。他们训练小模型比较不同配比，还给每个资料来源准备自己的参照模型。直觉上，票根的下一枚章本来就容易猜，展签的下一枚可能很难；单看谁损失大，可能把材料本身的难度当成配比的问题。先在各来源内部比较，再决定把各来源的差怎样合起来，就能说明这次选择主要照顾了谁。[原报告的两个阶段](/zh-cn/papers/granite-early) · [自己试十五个配比](/zh-cn/labs/label-mixture)

<details class="check-question"><summary>首发 13B 对话模型用底座早期检查点，这与底座最后共训练了多少词元有什么关系？</summary>

前者是取走权重时的进度，后者是底座训练截止时的累计量。取走检查点后，底座仍可以继续训练。

</details>

<details class="check-question"><summary>专家模型每次选八个专家，可以把未选专家从模型总参数中删去吗？</summary>

它们仍属于模型，别的词元可能选中。只有核算某个词元的激活开销时才按所选专家计算。

</details>

<details class="check-question"><summary>3.3 发布文介绍了语音能力，能据此往 3.3 文本指令模型直接传录音吗？</summary>

需要查看相应语音模型的输入协议。发布文同场介绍了多个独立产物。

</details>
