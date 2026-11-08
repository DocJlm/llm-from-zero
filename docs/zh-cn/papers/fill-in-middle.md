---
id: paper-fill-in-middle
title: 带读 FIM，怎样让只向左看的模型补中间
description: 用一行库存代码推导两种训练顺序，沿图 10、图 11 和表 2 分清可见位置、损失分母与功能通过率。
kind: paper
part: 代码生成与训练数据
originalTitle: Efficient Training of Language Models to Fill in the Middle
originalUrl: https://arxiv.org/abs/2207.14255v1
order: 287
sourceChecked: 2026-11-08
prerequisites:
  - id: course-next-token-objective
    title: 输入与标签为何错开一个位置
    link: /zh-cn/course/05-text-language/next-token-objective
related: [model-codestral, course-sequence-packing, lab-stock-infilling, course-tokenizers-bpe]
sources:
  - title: Efficient Training of Language Models to Fill in the Middle
    url: https://arxiv.org/pdf/2207.14255v1
    version: 2022-07-28，v1，正文及附录 A–H
  - title: HumanEval Infilling Benchmarks
    url: https://github.com/openai/human-eval-infilling/tree/88062ff9859c875d04db115b698ed4b0f0395170
    version: 固定任务文件和评测实现
---

# 带读 FIM，怎样让只向左看的模型补中间

拿三张纸条写下 <code>return count </code>、<code>+</code>、<code> 9  # 入库</code>。盖住中间一张。坐在你对面的人如果只能从左往右翻纸，能不能在猜加号前先读到“入库”？可以，把第三张纸挪到第二位，将要猜的那张放到最后。解码器仍然每次只预测下一项，任务却已经成了补全缺口。

Bavarian 等人的论文把这一动作放进因果语言模型的训练数据。作者想同时保留两种能力：没有后缀时继续写，有后缀时把两头接起来。为此，训练流中保留普通文档，也混入重新排列的文档。[论文第 1、3 节](https://arxiv.org/pdf/2207.14255v1)

## 先在纸上排出两种顺序

记前缀为 P，缺失的中段为 M，后缀为 S。PRE、SUF、MID 是指示片段位置的特殊 token；EOT 指示样本结束。下面列出完整训练序列。推理时模型只收到竖线左边的内容，竖线本身不占位置。

~~~text
PSM     PRE  P  SUF  S  MID  |  M  EOT
SPM     PRE  SUF  S  MID  P  |  M  EOT
~~~

第一行在前缀后放后缀，再预测中段。第二行采用论文附录 D 实际选用的版本，将后缀提前，前缀紧接要生成的中段。它保留开头相邻的 PRE、SUF，目的是让两种格式更容易共同学习。例如在 PSM 中抽到空前缀时，开头也会出现相同标记。作者还讨论了把三个片段各自加标记的另一种 SPM；只记住三个英文字母并不能唯一确定实际 token 串。[第 7、25 页](https://arxiv.org/pdf/2207.14255v1)

训练时，这篇论文对三段都计算下一个 token 的损失。EOT 也要学，因为生成时必须知道何时停止、把控制权交还给编辑器。在评测时单独取出中段算损失，是在问另一个问题。训练和评测要分别写清哪些位置参与平均。

## 把图 10 的掩码按原文位置读一遍

普通顺序预测中段，只能利用前缀与中段已经生成的部分。把中段挪到最后，它便可以利用前缀、后缀以及已生成的中段。代价也能从矩阵里读出：在 PSM 顺序中预测后缀时，中段还没出现。图 10 先按重排顺序画普通的因果三角，再把行列标回原文位置，正好显示这个交换。模型没有获得从物理序列某个位置偷看下一项的权限。

忽略哨兵和结束项，用概率写出原文顺序的一项分解 $p(P)p(M\mid P)p(S\mid P,M)$。PSM 分解变成 $p(P)p(S\mid P)p(M\mid P,S)$。第三项获得了后文，而第二项少了中间内容。因此，“补中段容易了”与“整篇重排文本更容易预测”并不等价。图 11 在同一批按 50% FIM 训练的代码模型上验证了这个区别：只比较中段，看到后缀时损失更低；比较所有位置，原文顺序的损失更低。[图 10–11](https://arxiv.org/pdf/2207.14255v1)

## 为什么按整行挖洞会误判模型

想象编辑器光标落在变量名 <code>count</code> 的 <code>cou</code> 后面。整行填空只会看到空白行或完整行，未必见过从这个字母开始的缺口。原文表 2 用同样的 medium 模型和 PSM 格式，只改变训练时两个边界如何抽取。随机片段评测中，按行、按 token、按字符取边界，报告的通过率分别为 **0.015、0.102、0.321**。按字符比按行高 30.6 个百分点。换成整行缺口评测，单行得分则分别为 0.586、0.548、0.557。哪组占优取决于光标会落在哪里。[表 2 与附录 C、E](https://arxiv.org/pdf/2207.14255v1)

这会改变数据加载器。在字符级方案里，先选两个文字位置，再分别给三段分词。若先对整篇分词，再只能从 token 边界抽位置，删掉半个原 token 的情况就消失了。长文还会被切成上下文窗口。先按整篇移动片段、然后切窗，可能把 P、S、M 切散。作者的上下文级方案先形成窗口，在文档边界内做转换，最后处理超过窗口的长度。图 7 的功能通过率能区分这两种流程，图 8 的测试损失差却很小。[第 3.2、4.4 节](https://arxiv.org/pdf/2207.14255v1) · [主线的序列打包练习](/zh-cn/course/08-data-pretraining/sequence-packing)

## “预训练时可以一起学”有多大的适用范围

主比较涵盖八个规模，约从 50M 到 6.9B 参数。作者在相同训练 token 预算下比较普通训练与 50% FIM 训练，在自然语言与代码两种数据上检查普通续写损失，还看下游任务。图 1 两组曲线接近，图 2 显示补全测试受益。这个观察回答的是在所测条件下引入填空对原能力的影响。若已经完成普通预训练，再花计算量补学 FIM，成本需要另算。

图 9 给一个已做普通预训练的 XL 模型尝试 16 种微调设置。四档学习率倍率，两种转换比例，两档追加训练期限。作者描述的追近组合是训练前 100B token 后再加 50B，采用 0.9 的转换率和 1.0 倍预训练学习率。图 14 还显示某些高学习率设置在微调初期会先损害普通 HumanEval。观察到参考曲线接近，并不能给另一个团队的模型填上同样的训练比例。[图 1–2、9、14 与表 3](https://arxiv.org/pdf/2207.14255v1)

## 回到作者题包，看看究竟数了几道题

公开仓库由 164 道 HumanEval 原题挖出多种缺口。单行 1033 条，多行 5815 条，随机片段 1640 条，轻量随机版 164 条。四个文件合计 8652 条，父题大量重合。多行文件中，有的父题只派生 1 个缺口，有的派生 435 个。若按所有缺口平均，一道长函数对总分的影响可能远大于一道短函数。若先在每个父题内平均、再对 164 题平均，则问的是随机选一道原题时的表现。[固定题包](https://github.com/openai/human-eval-infilling/tree/88062ff9859c875d04db115b698ed4b0f0395170/data)

随机片段文件里还有 34 条空后缀和 14 条空中段。空后缀允许仅凭前缀续写，空中段则考验能否立即停止。把这些特殊情况单列，会比给一个总分更容易发现模型是否真的用了右侧信息。

评测代码把前缀、候选、中段之后的后缀重新拼成程序，再接测试。固定版本的随机片段加载映射和实际文件名有出入，执行入口也由作者有意关闭；未处理这些条件就无法从该入口得到功能通过率。可先在本书的有限算术检查器里体会三种证据的区别：文字完全相同，代码可以解析，以及代码对给定输入算对。[原评测实现](https://github.com/openai/human-eval-infilling/tree/88062ff9859c875d04db115b698ed4b0f0395170/human_eval_infilling) · [Lab164 补全实验](/zh-cn/labs/stock-infilling)

## 自己核查

<details class="check-question"><summary>预测中段时看到后缀，为什么没有违反因果掩码？</summary>

后缀经过重排，已经位于当前序列位置左边。模型仍看不到尚未生成的中段及结束标记。
</details>

<details class="check-question"><summary>表 2 的 0.321 能当成 Codestral 22B 的成绩吗？</summary>

它来自论文的 medium 模型、特定训练选段和随机缺口评测。Codestral 有自己的模型版本、分词约定和评测资料。
</details>

<details class="check-question"><summary>同一函数挖了十个洞，怎样切分才能检查新函数上的能力？</summary>

先按原函数或更严格的仓库来源划分训练和测试，再在各集合内部派生缺口。已经派生好的文件也可以追溯父题 ID 后整组划分。
</details>

在 [Codestral 专题](/zh-cn/models/codestral) 可以对照真实分词编号，检查论文用的 SPM 与发布模型的输入究竟长什么样。
