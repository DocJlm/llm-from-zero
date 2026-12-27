---
id: paper-claude56-score-units
title: 带读 Claude 5.6 系统卡，十次作答算几次证据
description: 从同一页上的两行成绩出发，追到第 224 至 226 页，核对每题重复次数、回退影响范围和标准误。再比较两份官方表格里的相对顺序。
kind: paper
part: 推理模型与系统评测
order: 408
originalTitle: "System Card: Claude Opus 5.6 and Sonnet 5.6"
originalUrl: https://www.anthropic.com/document/claude-opus-5-6-sonnet-5-6-system-card
sourceChecked: 2026-12-26
code: labs/203-repeat-trials/repeat_trials.py
prerequisites:
  - id: course-comparing-uncertain-scores
    title: 小幅领先值得相信吗
    link: /zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores
related: [model-claude-repairs, model-gpt6-factuality, lab-repeat-trials, paper-gpt62-system-cards, course-evaluation-contamination]
sources:
  - title: Claude Opus 5.6 and Sonnet 5.6 System Card
    url: https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf
    directoryLabel: "系统卡全文（PDF）"
    version: 2026-12-21，选读第 218 页、224–226 页的 8.5、8.6 节与表中两行。分配示例为原创。
  - title: Introducing Claude Opus 5.6 and Claude Sonnet 5.6
    url: https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6
    version: 2026-12-21，核对发布页中不同列组合下的测试名称与表值
  - title: Introducing GPT-6.3 Astra
    url: https://openai.com/index/introducing-gpt-6-3-astra/
    version: 2026 年 12 月，发布页开头的成绩表。按同一行找回列标题。
---

# 带读 Claude 5.6 系统卡，十次作答算几次证据

老师拿来两摞答卷，一摞 660 份，另一摞 700 份。每摞都是每道题答十次。看见第二摞更厚，你会觉得第二份平均分更稳定吗？

打开[系统卡第 218 页](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=218)，在左侧找到两行相邻的测试。第一行叫 Terminal-Bench 4.1，下一行多了 Science，版本号也换成 0.1。先只看 Opus 5.6 这一列。把 73.0% 和 79.3% 记在纸上，旁边各空两格，准备填“有几道题”和“怎样估计误差”。

## 在第 225 和 226 页各找一个“十次” {#ten-runs}

[第 224 页第 8.5 节](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=224)说明第一项有 66 道题。翻页，找到重复次数和总次数。每道题做 10 次，所以每个模型总计 $66\times10=660$ 次。作者把各次试验当作独立观测来报告标准误。

继续往下读到第 8.6 节，第二项换成 70 道科学研究任务。读到[第 226 页](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=226)，找到第二个 10。这次是 $70\times10=700$ 次。紧接着作者写明，计算标准误时按任务分组。

把空格填好，再看右边的 Sonnet 5.6 一列。

- **第一摞**有 66 题，按次独立估计。Opus 5.6 的标准误为 1.7 个百分点，Sonnet 5.6 为 1.8 个百分点。
- **第二摞**有 70 题，按题分组。对应的标准误变为 4.0 和 4.4 个百分点。

先复算一个容易检查的量。将第一项视为独立、同分布的对错题，可以用报告给出的近似正确率做一次估算。

$$
100\sqrt{0.73\times0.27/660}\approx1.73.
$$

保留一位小数，接近报告中的 1.7。这个近似能帮助理解数量级。报告里的题分精度和作者内部使用的完整计算过程，还需要另外的证据。

<details class="check-question"><summary>把 0.73 换成 0.793、把 660 换成 700，会得到 4.0 吗？</summary>

算出来约为 1.53。这里仍把 700 次回答当作独立同分布的二值试验。第二项按题分组，同一道题十份结果之间的关系也影响误差。还要看每道题各答对几次，只有平均数无法重建原报告的 4.0。

[移动 555 个正确结果](../labs/repeat-trials#move-one)，看一份显示 79.3% 的成绩单能对应多少种题分。实验只借用了题数和重复次数，未取得原评测的逐题结果。两摞答卷的任务也不同，不能把标准误的变化全部归给分组。

</details>

## 一次试验里为什么会有许多次请求

设想模型要在终端里找出程序出错的原因。它先读文件，下一步运行测试，再决定要改哪行。一次试验可能要向模型发出多次请求。

在[第 224 页](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=224)再找 Opus 5.6 的那一段。触发服务端回退时，请求会交给另一个模型继续处理。报告分别给出两个比例，按请求数计为 15.2%，按受到影响的试验次数计为 13.5%。

用一个很小的例子辨认这两个分母。三次试验分别发出 2、3、5 次请求。只有第三次发生过回退，共涉及它的两次请求。按请求算是 $2/10$，按试验算是 $1/3$。把 15.2% 直接乘以 660，就把请求的比例和试验的数量混在了一起。

实验设置也值得单独抄下来。第 225 页写明，作者预置所需材料，限制互联网访问，部分工具可以查固定的离线页面。还说明了推理档位、运行工具和长上下文处理方式。换一套工具或去掉回退，再沿用原数字，就漏掉了参与答题的系统条件。

## 同一对模型，为什么两张表的顺序相反 {#two-tables}

回到第一行。用手指先指住列标题，特别留意 **Opus 5.5** 和 **Opus 5.6**。下面只比较前者与 GPT-6.3 Astra。两张表都出现了 67.3%，但另一格不一样。

1. [OpenAI 发布页开头的表](https://openai.com/index/introducing-gpt-6-3-astra/)中，GPT-6.3 Astra 为 67.3%，Opus 5.5 为 65.8%。按前者减后者，差 **+1.5 个百分点**。
2. [Anthropic 系统卡第 218 页](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=218)中，GPT-6.3 Astra 仍为 67.3%，Opus 5.5 为 69.2%。同样相减，差 **−1.9 个百分点**。

现在能说谁复现失败了吗？第 224 页已把 Astra 这一格注明为 OpenAI 报告值。两张表里都能找到它，也只说明同一个数字被引用了。要解释另外两格的差异，还要核实它们各自的任务版本、运行工具、算力预算、失败处理和逐题记录。没有这些材料时，保留两份对照。

<details class="check-question"><summary>在科学任务上，79.3% 比 78.9% 高了 0.4 个百分点，能否直接宣布有稳定优势？</summary>

回到第 218 页第二行，79.3% 来自 Opus 5.6，78.9% 来自 GPT-6.3 Astra。这 0.4 个百分点是两个报告值之间的算术差。缺少两边的逐题分数、运行配对和完整评测条件，连配对差值的标准误都还没有算出来。也不能用某个模型单独的标准误代替差值的标准误。回到[成对的成绩怎样比较](/zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores)，先列出每道题上两边的得分，再决定如何保留共同来源和重复运行。

</details>

接着看[Claude 的两份修复名单](../models/claude-repairs#pair)，再读 [GPT-6.3 的两位评分者](../models/gpt6-factuality#astra63-judges)。前者要对上题号，后者要对上同一份回答。
