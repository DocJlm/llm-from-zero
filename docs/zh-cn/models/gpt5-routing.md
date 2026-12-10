---
id: model-gpt5-routing
title: GPT-5 首发系统，谁来决定这道题走哪条路
description: 从首发系统卡的模型名称和路由器入手，区分一次对话的整体成绩、被选分支的成绩、推理预算和可见回答的篇幅。
kind: model
part: 推理模型与系统评测
order: 369
family: OpenAI GPT
versions:
  - GPT-5 首发系统，2025 年 8 月
  - GPT-5 System Card，arXiv v1
sourceChecked: 2026-12-10
prerequisites:
  - id: model-openai-reasoning
    title: o1 与 o3 的作答预算和工具条件
    link: ./openai-reasoning
related:
  - lab-answer-routing
  - course-training-controlled-experiments
  - course-test-time-compute
  - model-gpt4-to-omni
sources:
  - title: Introducing GPT-5
    url: https://openai.com/index/introducing-gpt-5/
    version: 2025-08-07，统一系统、选择信号、使用限额后的处理
  - title: GPT-5 System Card
    url: https://openai.com/index/gpt-5-system-card/
    version: 2025-08-07 网页，系统角色、API 与产品范围、模型对应表
  - title: OpenAI GPT-5 System Card
    url: https://arxiv.org/abs/2601.03267v1
    version: v1，封面与 PDF 物理第 5 页，正文页码 4，表 1
  - title: Introducing GPT-5 for developers
    url: https://openai.com/index/introducing-gpt-5-for-developers/
    version: 2025-08-07，推理预算、CharXiv 的工具条件与可见回答篇幅
---

# GPT-5 首发系统，谁来决定这道题走哪条路

同学向学习助手发来两条请求。第一条是“把这三个标题按日期排序”，第二条是“给这两份互相矛盾的记录找出能被原文支持的一句”。前者也许很快就能完成；后者可能需要翻材料、核对时间和重新判断。假设系统能把请求送给不同的回答者，最后的成绩就取决于两件事：各个回答者会做哪些题，以及系统把哪道题交给了谁。

## 系统卡表 1 为什么列了六个名字？ {#model-roles}

2025 年 8 月的 GPT-5 发布材料描述了一个统一系统。较快的模型承担许多日常请求，深度推理模型负责更难的问题。实时路由器根据对话类型、复杂度、工具需求和用户明确表达的意图选择模型。作者还列出用于改进路由器的信号，包括用户主动换模型、对回答的偏好和测得的正确性。限额达到后，剩余请求由较小版本处理。页面没有给出生产路由器的权重，也没有逐请求的分配日志。[首发说明](https://openai.com/index/introducing-gpt-5/)

翻到系统卡表 1，先读两列的含义。作者把 GPT-4o 与 `gpt-5-main` 对应，把 o3 与 `gpt-5-thinking` 对应，把 o4-mini 与 `gpt-5-thinking-mini` 对应。另有 main-mini、thinking-nano 和 thinking-pro 的条目。这张表用来说明产品或能力定位的承接关系。要判断两代模型是否共享层、沿用哪个训练检查点，还需要另有权重或训练材料。

同一页说明，当时的 API 可直接访问推理模型及其较小版本；ChatGPT 的 thinking-pro 使用并行测试时计算。把一次自动选择后的 ChatGPT 回答，与直接指定一个 API 模型得到的回答作比较时，应记录两边入口和可控条件。[首发系统卡网页](https://openai.com/index/gpt-5-system-card/) · [PDF 表 1，物理第 5 页](https://arxiv.org/pdf/2601.03267v1#page=5)

## 要求写长一点，和给更多推理预算

开发者发布文分别介绍了推理预算和 `verbosity`。后者影响默认回答的详细程度；明确的输出要求也会影响结果。例如，可以要求只交三个标题，也可以让助手解释排序依据。读到一篇长解释，只能直接量出可见答案更长；单凭字数还不知道用了哪条路线、内部花了多少计算。

发布文比较了不同任务受推理预算影响的情况。简单的长上下文检索在低档以上获益较小，CharXiv 图表推理的变化更明显。文中还特别标明，CharXiv 这次评测允许使用 Python。复现实验要记录输入、工具条件、档位和判分方法。把“回答更详细”当作“计算更多”的直接观测，会漏掉其中几项。[开发者发布文的预算与篇幅段落](https://openai.com/index/introducing-gpt-5-for-developers/)

## 为什么分支各自的平均分不能直接拼起来？ {#conditional-route}

设 $R_i$ 是给第 $i$ 个请求所选的路线，取短路或长路；$s_{i,R_i}$ 是这次选择得到的得分。系统的题均成绩是

$$
\bar s=\frac1n\sum_{i=1}^{n}s_{i,R_i}.
$$

如果有四道题，只有一道走长路，那么长路上测到的分数只占系统平均的四分之一。另外三题要用它们实际走的短路成绩。若长路专接难题，即使它改善了这些题的结果，长路这组题的平均分也可能比短路低。比较两组日志只能回答“各自接到的请求表现怎样”；要量出切换路线带来的差异，可以对同一批请求保存两路输出，再在离线表上替换选择规则。

[双检查点路由实验](../labs/answer-routing#matched-budget)用了第七编两个实际训练过的小模型。先按输入长度配对，再决定每对中的哪一个请求看长上下文。两种分配让长路接到同样多的请求，连输入位置数之和也一样，仍能分别算出逐目标损失和命中数。这个小实验检验的是分配规则，模型和数据都来自本书。[原先的上下文对照](../course/07-first-training/designing-controlled-experiments)

## 读者练习

1. 只拿到一个总准确率和“30% 的请求走长路”，能还原每条分支在同一批题上的成绩吗？试着固定这两个数，把一道原本容易的题和一道困难的题互换路线，写下还缺哪些观测。
2. 查表 1，解释 `gpt-5-thinking-pro` 中“并行测试时计算”能支持什么结论。能否据此得到每题并行多少份、用哪个评分器、需要多少 GPU？对每个数写下证据位置，缺失项留空。
3. 把“请详细写出五段解释”改成“只交最终数字”，同时固定模型、题目和推理档位。要区分输出篇幅、运行等待与正确性，至少应记录哪三类量？
