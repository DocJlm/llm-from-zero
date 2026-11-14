---
id: paper-starcoder2
title: 带读 StarCoder2，补对一行代码怎样计分
description: 从代码仓库的两次抽样，到表 16 的单行完全匹配，复算三个语言列的差值，再区别仓库级补全的评测条件。
kind: paper
part: 代码与评测
originalTitle: "StarCoder 2 and The Stack v2: The Next Generation"
originalUrl: https://arxiv.org/abs/2402.19173v1
order: 354
sourceChecked: 2026-11-15
code: labs/188-code-hole
prerequisites:
  - id: course-scoring-text-and-code
    title: 答案怎样从文本变成分数
    link: /zh-cn/course/14-evaluation-reliability/scoring-text-and-code
related: [model-bigcode, lab-code-hole]
sources:
  - title: StarCoder 2 and The Stack v2
    url: https://arxiv.org/pdf/2402.19173v1
    version: v1，第 16 页 §5.1、第 30 页 §7.5、第 31 页表 16 与 §7.6.1
---

# 带读 StarCoder2，补对一行代码怎样计分

翻到 PDF 第 31 页，表 16 中，7B 在 Java 一列拿到 81.1，15B 只拿到 60.5。先别急着据此选模型，试着回答两个问题。这里的“对”究竟要求字面相同，还是运行后得到相同结果？两种型号接受过同样比例的填空训练吗？[原表 16](https://arxiv.org/pdf/2402.19173v1#page=31)

## 第 16 页，一段空缺怎样进训练流

论文先把同一仓库的文件放到一起，文件顺序随机。可以在文件之间看到文件分隔符，有些样本还带仓库名和路径。再看第 5.1 节末尾的示例。第一个文件原样保留，第二个文件出现前缀、后缀、中间三个标记。仓库名留在自己的位置。在预测某份文件的中间段时，已有文件和本文件右侧内容都可能提供线索。[第 5.1 节](https://arxiv.org/pdf/2402.19173v1#page=16)

选仓库和选代码块是两次抽样。先用 50% 的概率选中一个仓库样本，然后在选中的样本里，对各个可变换块以 50% 概率做填空变换。对这样的一个块，两步都发生的概率为 $0.5\times0.5=0.25$。同一仓库的块共享第一步选择；按词元计算变换占比，还要知道块的长度和切分位置。上面的比例描述训练设计。后文专门报告了一个型号的实际执行偏差。[第 16 页的 FIM 段](https://arxiv.org/pdf/2402.19173v1#page=16)

## 第 30 页，先把计数单位念出来

第 7.5 节从 Java、JavaScript、Python 解答中取出一行，让模型根据两侧补回。每道题采样 20 次，温度 0.2、top-p 0.95，报告平均完全匹配率。举个可以自己算的小例子，某题 20 次有 3 次命中字面参考，那么这一题有 $3/20=15\%$ 的样本命中；若只问“这批候选里有没有命中”，答案却是有。即使得到同一批输出，两种计数也回答不同问题。[原设定](https://arxiv.org/pdf/2402.19173v1#page=30) · [主线的代码评测](/zh-cn/course/14-evaluation-reliability/scoring-text-and-code)

| 表 16 的模型 | Java | JavaScript | Python |
| --- | ---: | ---: | ---: |
| StarCoder2-3B | 75.0 | 73.0 | 59.1 |
| StarCoder2-7B | 81.1 | 77.5 | 61.1 |
| StarCoder2-15B | 60.5 | 54.7 | 48.4 |
| 7B 减去 15B，百分点 | 20.6 | 22.8 | 12.7 |

作者说明，训练实现的问题使 15B 在大部分训练期间接受填空变换的比例低于预期。这给出了一个具体的混杂因素。要检验参数规模本身的作用，需要同时对照训练语料、变换比例、训练量和评测设置。表 16 没有提供一个把 15B 的比例单独修好、其他条件不变的实验。[原文结果说明](https://arxiv.org/pdf/2402.19173v1#page=30)

## 往下读一节，同样叫补全，题目已经换了

紧接表 16 的 RepoBench 是仓库级下一行预测。作者用模型生成中的首个非空、非注释行作为预测，报告编辑相似度、完全匹配等指标，并区分本文件或跨文件线索。这里的上下文构造和预测提取规则不能倒填给前一节的单行填空。配套实验保留两种顺序的代码、原样模型输出和逐例执行结果，你可以直接看一行文本匹配与三个测试用例提供了哪些不同证据。[RepoBench 设置](https://arxiv.org/pdf/2402.19173v1#page=31) · [代码填空实验](/zh-cn/labs/code-hole) · [BigCode 家族](/zh-cn/models/bigcode)

<details class="check-question"><summary>如果只说“随机取一半”，会漏掉哪一步？</summary>

既要决定是否选这个仓库样本，还要在入选后决定是否变换其中的代码块。

</details>

<details class="check-question"><summary>表 16 的 JavaScript 列，7B 比 15B 高多少？</summary>

77.5 减 54.7 得 22.8 个百分点。原表的量是平均完全匹配率。

</details>

<details class="check-question"><summary>把一行代码改成等价写法，还能得到同一个完全匹配分吗？</summary>

只有评测所用的文本比较仍判相同才可能得分。可以另加执行测试，检查等价行为覆盖的输入范围。

</details>
