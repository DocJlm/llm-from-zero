---
id: paper-qwen-math
title: 带读 Qwen 数学报告，同一张表里的三种成绩
description: 在表 2、3、4 上分清基座、单次解码、八份投票和奖励选优，沿式 3 追踪验证器如何影响训练。
kind: paper
part: 数学推理与评测
originalTitle: "Qwen2.5-Math Technical Report: Toward Mathematical Expert Model via Self-Improvement"
originalUrl: https://arxiv.org/abs/2409.12122v1
order: 357
sourceChecked: 2026-11-15
code: labs/189-whole-boxes
prerequisites:
  - id: course-test-time-compute
    title: 同一个模型，多想一会儿能换来什么
    link: /zh-cn/course/11-reinforcement/test-time-compute
related: [model-qwen-math, lab-whole-boxes, course-scoring-text-and-code]
sources:
  - title: Qwen2.5-Math 报告
    url: https://arxiv.org/pdf/2409.12122v1
    version: v1，图 2、式 1–3、表 2–4 与图 3–4
---

# 带读 Qwen 数学报告，同一张表里的三种成绩

打开报告第 11 页，找到表 3 的 MATH 列，再沿着 Qwen2.5-Math-1.5B-Instruct 这一行往下看。自然语言推理一栏有 75.8、80.3、83.9 三个数。同一组权重为什么占了三行？第一行只生成一份答案；后两行各用八份候选，分别通过多数票或奖励模型选出一份。比较两项成绩时，先把解码和选答办法念完整。[原表 3 及表注](https://arxiv.org/pdf/2409.12122v1#page=11)

## 先追踪“答对”怎样进入训练

第 8 页式 3 把规则验证器和奖励模型写在同一式里。设最终答案被规则判作正确时 $v=1$，否则 $v=0$；奖励模型另给一个实数 $m$。训练使用 $r=\sigma(0.5m)+(v-1)$，其中 $\sigma(z)=1/(1+e^{-z})$。取 $m=0$，两种规则判断分别得到 0.5 与 −0.5。这两个数是代入公式手算的例子。[式 3 与训练设置](https://arxiv.org/pdf/2409.12122v1#page=8)

对有限实数，sigmoid 的值介于 0 和 1 之间，所以规则判对的总分在 $(0,1)$ 内，规则判错的总分在 $(-1,0)$ 内。奖励模型还可以在各组内部区分解答。若答案提取器漏掉一份正确解答，错误会传到奖励分的符号上。因此读到“使用验证器”时，值得继续追问哪些写法会被认出。配套实验把三种情况留给读者核查：完整整数、等价小数和写到一半的回答。[比较答案提取规则](/zh-cn/labs/whole-boxes) · [作者评分实现](https://github.com/QwenLM/Qwen2.5-Math/blob/a45202bd16f1ec06f433442dc1152d0074773465/evaluation/grader.py#L73)

## 三张表分别在数什么

| 比较对象 | 表格与条件 | 应读的数字 |
| --- | --- | --- |
| 1.5B 数学基座 | 表 2，MATH 给四道示例再续写 | 49.8 |
| 1.5B 指令版 | 表 3，英文 MATH，零样例、贪心、自然语言推理 | 75.8 |
| 同一指令版 | 表 3，英文 MATH，零样例、贪心、工具辅助推理 | 79.9 |
| 同一指令版 | 表 4，中文三项平均，贪心；自然语言推理与工具辅助推理 | 76.1、73.4 |

从 49.8 到 75.8，模型训练阶段、提示与评测条件都变了，无法把整个差额归到一个因素上。固定指令版和贪心行看，表 3 中 1.5B、7B、72B 的英文 MATH 从 CoT 换到 TIR 分别增加 4.1、1.6、2.2 个百分点。表 4 中文三项平均则分别减少 2.7、0.9、2.8 个百分点。这些是指定表列的差，解释时还应保留语言、题集与指标名称。[表 2](https://arxiv.org/pdf/2409.12122v1#page=10) · [表 3](https://arxiv.org/pdf/2409.12122v1#page=11) · [表 4](https://arxiv.org/pdf/2409.12122v1#page=12)

同一结论还有一个值得实际查阅的版本问题。固定模型卡正文写的三项 MATH TIR 分数为 79.7、85.3、87.8；报告 v1 表 3 对应展示值为 79.9、85.2、88.1。本页计算使用表 3，同时保留卡片来源。现有材料不足以确认差异来自模型、评测改动还是记录口径。[固定模型卡](https://huggingface.co/Qwen/Qwen2.5-Math-1.5B-Instruct/blob/aafeb0fc6f22cbf0eaeed126eff8be45b0360a35/README.md) · [报告 v1](https://arxiv.org/pdf/2409.12122v1#page=11)

## “八份”这个数字在哪一环出现

第 7 页的强化学习选题阶段，作者每题先取八份回答，只保留其中 2–5 份正确的题。第 8 页写训练时每题采样 32 份。到了表 3，Maj@8 或 RM@8 又各用八份候选。选训练题、在训练中计算相对优势、评测时从回答中选一份，三处的分母和用途都不同。若只写“该模型用八条推理”，读者无法重落实验。[训练选题与采样](https://arxiv.org/pdf/2409.12122v1#page=7) · [推理时计算主线](/zh-cn/course/11-reinforcement/test-time-compute) · [Qwen 数学模型专题](/zh-cn/models/qwen-math)

<details class="check-question"><summary>奖励模型分 m 为零，规则验证器判错，式 3 得多少？</summary>

sigmoid(0) 为 0.5，规则项为 −1，总和为 −0.5。

</details>

<details class="check-question"><summary>表 3 的 1.5B 从 75.8 到 83.9，能否表述成单次生成准确率提高 8.1 点？</summary>

83.9 来自奖励模型从八个候选中选优。要比较单次生成，应取两种方法各自的单次解码行。

</details>

<details class="check-question"><summary>怎样引用模型卡与报告里不一致的数值？</summary>

标明每个数字所属的型号、方法、来源和版本，在同一次复算里固定一种来源。差异的原因可以保留待考。

</details>
