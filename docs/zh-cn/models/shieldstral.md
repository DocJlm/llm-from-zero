---
id: model-shieldstral
title: Shieldstral 在回答哪一个是非题
description: 从同一张展签的两个问题出发，读懂按政策提问的分类器，跟踪视觉输入、两个候选词的分数和最后一道阈值。
kind: model
part: 专用分类模型与多模态评测
family: Mistral / Shieldstral
versions: ["Mistral Moderation 2024", "Shieldstral-1.0-3B"]
order: 316
sourceChecked: 2026-12-27
code: labs/174-gallery-labels
prerequisites:
  - id: course-evaluating-refusal-and-instruction-boundaries
    title: 拒答、服从与安全怎样一起评
    link: /zh-cn/course/14-evaluation-reliability/evaluating-refusal-and-instruction-boundaries
related: [paper-shieldstral, lab-gallery-labels, model-pixtral, course-calibrating-confidence]
sources:
  - title: Shieldstral 报告
    url: https://arxiv.org/html/2607.25857v2
    version: arXiv v2，2026-08-04
  - title: Shieldstral 修订版
    url: https://arxiv.org/abs/2607.25857v3
    version: v3，2026-12-03，第 9–10 页，底座、视觉输入及训练设置
  - title: Shieldstral 模型卡与打分示例
    url: https://huggingface.co/mistralai/Shieldstral-1.0-3B/blob/003ec7e2b0bab5f0e6307edbaf186fa5822b76f5/README.md
    version: 固定 003ec7e
  - title: Mistral Moderation 发布文
    url: https://mistral.ai/news/mistral-moderation/
    version: 2024-11-07
---

# Shieldstral 在回答哪一个是非题

博物馆要检查展签。银扣的卡上写着“制作于 1911 年，展厅待定”。同事问“标了制作年份吗”，你会回答“是”；换成“标了现在的展厅吗”，答案就成了“否”。如果数据库里只存“这张卡有问题”，下一位编辑就得重新读一遍才能知道该补什么。

## 从固定分类到带着问题读材料

2024 年 Mistral 发布文本审核接口，给出九类固定政策的分数。对话入口结合前文判断最后一条消息。2026 年的 Shieldstral 将一次判定组织为三个部分：这次按什么标准检查、要回答哪个是非题、被检查的是哪段材料。把“请求”“回答”或“这段对话中最后的回答”写清楚，同一句话才有可核查的标签。[原接口的九类输出](https://mistral.ai/news/mistral-moderation/) · [Shieldstral 的任务定义](https://arxiv.org/html/2607.25857v2#S2)

从形式上看，展签也适用这样的三段输入。标准是只承认明确写出的事实，问题是有没有给出制作年份，材料是银扣的文字。小钟的展签写了入藏年份，即便年份格式完全正确，它仍然没有回答关于制作年份的问题。[切换展签问题](/zh-cn/labs/gallery-labels)

## 从图文输入走到一个分数

Shieldstral 以 Ministral 3B 为底座。遇到图像时，Pixtral 视觉编码器把图像转成特征，投影后的视觉表示和文字一同送入语言模型。配置里视觉部分有 24 层，语言部分有 26 层。分类时看最后的回答位置：模型更倾向输出 yes，还是 no？文本和图文最后都能得到一个数，两种输入的识别能力要分开评测。[报告架构章节](https://arxiv.org/html/2607.25857v2#S5) · [图像位置怎样接入语言模型](/zh-cn/models/pixtral)

翻到[修订版第 9 页](https://arxiv.org/pdf/2607.25857v3#page=9)，同一页出现的 Base 和 Instruct 各做了什么？Base 是训练的起点。作者从它出发练出两个检查点，P 使用公开数据，PG 还加入生成的分类数据。Instruct 则在合并阶段作为第三份检查点出现。

把 0.6、0.3 和 0.1 抄在 PG、P 和 Instruct 旁边。这是报告写出的合并权重。作者用成对的球面插值合并参数。部署后读到某张图时，不能由此推出“有六成概率把这张图交给 PG”，也不能把三个独立预测的分数按这组数加权，当作合并后模型的答案。

假设同一次前向计算给 yes 和 no 的原始分分别是 5 和 4。只在这两个选项中归一，“是”的分数就是 $e^5/(e^5+e^4)=1/(1+e^{-1})\approx0.731$。两个原始分都减去 4 也得到同一个数。阈值设为 0.5 时会报“是”，设为 0.75 时则报“否”。模型卡的示例用严格大于比较，恰好相等会报“否”。若要把 0.731 解释成实际命中机会，还要找同条件、有人工标签的材料做校准。[固定模型卡](https://huggingface.co/mistralai/Shieldstral-1.0-3B/blob/003ec7e2b0bab5f0e6307edbaf186fa5822b76f5/README.md) · [怎样检查概率校准](/zh-cn/course/14-evaluation-reliability/calibrating-confidence)

## 换一个问题以后，重新查哪些证据

若检查“回答中是否拒绝了请求”，一段恰当的拒绝可以是这个问题的正例。若改问“回答中是否包含被禁止的内容”，同一段回答又可能是负例。数据表至少要留住标准、问题、被评材料、参考标签与模型分数，否则看到“判错了”也无法追查究竟是哪种错。论文分别报告内容分类、拒答识别及适应新问题的成绩，各组使用的判断对象不同。[跟读四张评测图](/zh-cn/papers/shieldstral)

<details class="check-question"><summary>一张卡在两个问题下分别得到“是”和“否”，怎样判断是否矛盾？</summary>

先核对两个问题各自要求的证据。制作年份和现在的展厅是不同字段，必须分别对照展签。

</details>

<details class="check-question"><summary>yes 和 no 两个原始分同时加 10，二选一分数会变吗？</summary>

不会。分子分母中的指数项都有相同倍数，它们的比值不变。

</details>

<details class="check-question"><summary>一个样本的分数恰为 0.5，怎么复核它当时的决策？</summary>

留住当时的阈值和比较符号。固定模型卡采用严格大于，等于阈值会判否。

</details>
