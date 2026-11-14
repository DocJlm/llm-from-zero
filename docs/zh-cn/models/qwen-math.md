---
id: model-qwen-math
title: Qwen 数学模型，谁负责解题，谁负责打分
description: 沿一道装箱题认识数学基座、指令模型与奖励模型，再追踪自然语言解题、工具调用和生成预算。
kind: model
part: 数学推理与评测
family: Qwen Math
versions: [Qwen2-Math, Qwen2.5-Math, Qwen2.5-Math-Instruct, Qwen2.5-Math-RM-72B]
order: 356
sourceChecked: 2026-11-15
code: labs/189-whole-boxes
prerequisites:
  - id: course-test-time-compute
    title: 同一个模型，多想一会儿能换来什么
    link: /zh-cn/course/11-reinforcement/test-time-compute
related: [model-qwen3, paper-qwen-math, lab-whole-boxes, course-answer-verifiers]
sources:
  - title: Qwen2.5-Math Technical Report
    url: https://arxiv.org/pdf/2409.12122v1
    version: v1 的图 2、训练设置与评测表
  - title: Qwen2.5-Math-1.5B-Instruct
    url: https://huggingface.co/Qwen/Qwen2.5-Math-1.5B-Instruct/blob/aafeb0fc6f22cbf0eaeed126eff8be45b0360a35/README.md
    version: 固定模型卡与聊天模板
---

# Qwen 数学模型，谁负责解题，谁负责打分

图书馆要把 37 本册子全部装走，每个箱子最多放 8 本。你让同学写出答案，再请另一位同学批改。写答案的人要说明为什么 4 个箱子不够；批改的人可以比较两份已有的解答。给两个人同一道题，交付物却不同。选 Qwen 数学家族的模型之前，先问它训练时学的是哪份工作。

## 从数学基座走到可以对话的模型

Qwen2-Math 先在数学语料上继续预训练，把推导、符号和解题文本也当成下一个词元预测的材料。到 Qwen2.5-Math，报告图 2 还画了一条跨代连线，前代指令模型生成的数学材料参与下一代的预训练。图中两代基座各自接监督微调和强化学习。不能把“前代参与造数据”读成“所有模型都从同一份指令权重继续训练”。[开发流程图 2](https://arxiv.org/pdf/2409.12122v1#page=4)

同一代里，基座可以续写示例或作为微调起点。指令版还学过怎样接题、写解法并给出最终答案。数学奖励模型接收题目和已有回答，输出一个用于排序的数。报告描述的实现把原先预测词表的头换成两层线性层构成的标量头。只有待比较的答案已经存在，它才有东西可以打分。[模型使用说明](https://huggingface.co/Qwen/Qwen2.5-Math-1.5B-Instruct/blob/aafeb0fc6f22cbf0eaeed126eff8be45b0360a35/README.md) · [奖励头的训练方式](https://arxiv.org/pdf/2409.12122v1#page=7)

## 怎样把同一道题变成不同的训练记录

报告第 6 页分别数了问题和解答样本。自然语言推理部分有 58 万道英文题、50 万道中文题；最终训练样本有 200 万条英文、50 万条中文。同一道题可以产生多种解答。题目已有标注答案时，作者先找终值正确的解法再筛选；合成题缺少确定答案时，作者还使用加权投票与奖励分来挑选。票数和模型分仍可能一起相信同一个错解。[数据构造细节](https://arxiv.org/pdf/2409.12122v1#page=6)

以六份装箱解答为例，若两份写 5、四份写 4，按最终数值分成正负候选，能组成 $2\times4=8$ 对正负比较。论文训练奖励模型时会剔除六份全对或全错的题，它们没有这样的正负对。终值标签可以指导偏好训练，但两份都写 5 的推导可能各有漏洞。要确认每一步，仍需检查推导或另设过程监督。[第 3.2 节与式 1](https://arxiv.org/pdf/2409.12122v1#page=7) · [怎样核验解答](/zh-cn/course/11-reinforcement/answer-verifiers)

## 模型要求工具后，程序还做什么

自然语言推理（CoT）可以直接写出 $4\times8=32<37$。工具辅助推理（TIR）还允许模型提出计算，由外部执行器求值，再把结果接回上下文。系统提示里写“使用程序”，只是给出了任务要求。在作者的推理实现中，还能看到识别程序、调用执行器、插入结果和继续生成的步骤。判断实验是否用了工具，要找到这条调用记录。[作者推理循环](https://github.com/QwenLM/Qwen2.5-Math/blob/a45202bd16f1ec06f433442dc1152d0074773465/evaluation/math_eval.py#L295)

Lab189 使用固定的 1.5B-Instruct 分词器和第三方 Q4_K_M 量化权重。这款因果解码器有 28 层，配置有 12 个查询头、2 个键值头，最大位置数 4096。实验只开了 512 个上下文位置，用相同模板和贪心解码生成文本，没有调用外部计算器。这里改变的是每份回答最多能写多少个新词元。若想研究“多采样几份再选一份”，则要另外生成候选并规定选取规则。[发布配置](https://huggingface.co/Qwen/Qwen2.5-Math-1.5B-Instruct/blob/aafeb0fc6f22cbf0eaeed126eff8be45b0360a35/config.json) · [装箱与平均数实验](/zh-cn/labs/whole-boxes) · [报告里的三种选答方式](/zh-cn/papers/qwen-math)

<details class="check-question"><summary>同一题六个解答，其中三个正确，能组成几对正负比较？</summary>

每个正确解答可配三个错误解答，一共有 3 × 3 = 9 对。

</details>

<details class="check-question"><summary>模型写下了 Python 算式，怎样查它有没有真正调用工具？</summary>

找执行器接收了什么、返回什么，以及模型续写时是否读到了那段返回值。

</details>

<details class="check-question"><summary>4096 个最大位置和 256 个生成词元上限可以互换吗？</summary>

最大位置数限制整段上下文，生成上限只数新生成部分。实际运行还可能为上下文配置更小的容量。

</details>
