---
id: model-claude-repairs
title: Claude 修代码，差四题的两份成绩有多像
description: 从 Claude 3.5 更新版到 Claude 4，在同一批 500 题上逐题对照四份提交，分清工具、并行候选和计分分母，再追踪系统卡里的 42 题和 45 题。
kind: model
part: 软件工程代理与评测
order: 394
family: Claude
versions:
  - Claude 3.5 Sonnet 更新版、3.7 Sonnet
  - Claude Opus 4、Sonnet 4
  - Opus 4.1、Haiku 4.5、Sonnet 4.6 的困难子集报告
  - Claude Opus 与 Sonnet 的 5.5、5.6 终端评测
sourceChecked: 2026-12-26
code: labs/165-repair-submissions/compare_verified.py
prerequisites:
  - id: course-comparing-uncertain-scores
    title: 小幅领先值得相信吗
    link: /zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores
related:
  - model-claude-vision
  - model-devstral
  - course-agent-control-loop
  - paper-swe-test-scope
  - lab-repair-submissions
  - paper-claude56-score-units
  - lab-repeat-trials
sources:
  - title: Claude Opus 5.6 and Sonnet 5.6 System Card
    url: https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=224
    version: 2026-12-21，第 218、224–225 页。12 月 26 日增核 Terminal-Bench 4.1，前述修复任务按 12 月 11 日记录。
  - title: Claude SWE-Bench performance
    url: https://www.anthropic.com/research/swe-bench-sonnet
    version: Claude 3.5 Sonnet 更新版，工具与分数表
  - title: Claude 3.7 Sonnet and Claude Code
    url: https://www.anthropic.com/news/claude-3-7-sonnet
    version: 2025-02-24，附录的评测工具与 11 个题号
  - title: Introducing Claude 4
    url: https://www.anthropic.com/news/claude-4
    version: 2025-05-22，发布表与评测附录
  - title: SWE-bench Verified 的 Tools 提交
    url: https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified
    version: 固定 40f164d5 的四份提交，按题号配对
  - title: SWE-bench Verified 公开题集
    url: https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/c104f840cc67f8b6eec6f759ebc8b2693d585d4a
    version: 固定 c104f840，题号、仓库和难度
---

<script setup>
import ClaudeRepairPairs from '../../.vitepress/theme/components/ClaudeRepairPairs.vue'
</script>

# Claude 修代码，差四题的两份成绩有多像

你维护着一套软件，每天收到用户的报错。现在有两份修复记录。面对同一批 500 个问题，甲修好 366 个，乙修好 362 个。如果团队从甲换到乙，**原来修得好的问题，有几个会失去解决办法？**

四个是最乐观的猜法。它要求乙修好的 362 个问题恰好全在甲的记录里。要查清这件事，得先给每张报错单找回编号。

## 两份名单相减，为什么会有两种答案 {#pair}

SWE-bench Verified 给每道题一个代码库、一段问题描述和一个待修的版本。模型可以在工具的帮助下看文件、改代码、运行命令，最后提交一组文件修改，称作补丁。评测程序在修补后检查要求的行为和原有功能。公开提交的 `resolved` 列表记录被判为解决的题号。这里把“解决”限定在这份记录上，现实用户的需求还得另外确认。

先看 [Opus 4 的结果](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20250522_tools_claude-4-opus/results/results.json)和 [Sonnet 4 的结果](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20250522_tools_claude-4-sonnet/results/results.json)。把题号排成 500 行。一个题号在甲的解决名单里，就在第一列记 1，否则记 0。对乙重复一次。每一行只可能是 11、10、01 或 00。

<ClaudeRepairPairs />

开头的问题只需读“仅甲解决”这一格。把甲换成乙，会失去 **27** 个原来能过的问题，同时得到 **23** 个以前没过的问题。两份名单的总数相差 $27-23=4$，判定发生变化的却有 $27+23=50$ 个，占十分之一。换成“只看 45 道长题”，这回甲也多解四题。看看“仅乙解决”变成了多少，就知道这次的四题有什么不同。

还可以对照 3.7 Sonnet 和 Sonnet 4。后者多解 46 题，其中有 64 道是新增的，另有 18 道从解决变成未解决。若这 18 道集中在你维护的项目里，单凭总数做选型就容易吃亏。题目来自 12 个仓库，同一仓库的多道题可能依赖相同模块。要外推到新项目，请接着做[按来源成组比较的练习](../course/14-evaluation-reliability/comparing-uncertain-scores)。

## 从 3.5 到 4，模型手边的工具变过几次 {#tools}

[读图专题](./claude-vision)中的 3.5 Sonnet 是 2024 年 6 月的版本。到了 10 月，Anthropic 在介绍更新版的[研究文章](https://www.anthropic.com/research/swe-bench-sonnet)里把早期版本的 33% 和更新版的 49% 并列。先看工具那一节，里面藏着一个可以在纸上重演的错误。

假设项目在 `/repo`。助手先看到 `src/price.py`，随后为检查用例把当前目录切到 `/repo/tests`。若编辑工具从当前目录寻找 `src/price.py`，它会去找 `/repo/tests/src/price.py`。要求工具接收绝对路径 `/repo/src/price.py`，这次目录变化便不会把它带到另一处。一个模型可以读懂问题、提出正确修改，最后仍因路径弄错而交不出补丁。文章给了工具改动的例子，未给出只改路径规则能带来多少分的对照。

[3.7 的评测附录](https://www.anthropic.com/news/claude-3-7-sonnet)说明，在常规运行中，助手可以用命令工具、按文字替换的文件编辑工具和计划工具，整个过程放在一个会话里。[Claude 4 附录](https://www.anthropic.com/news/claude-4)只保留前两种工具。两版的这项常规评测都关闭了扩展思考。能用某项功能、评测时打开了该功能、从中得到了多少收益，分别需要产品说明、运行配置和对照实验来回答。

现在给同一道题更多计算时间。并行试几种改法，先淘汰把仓库内可见测试弄坏的补丁，再由内部评分模型从余下候选里挑一个。隐藏的评分用例不会提前告诉选择者哪份能过。到 [Lab165](../labs/repair-submissions) 看看票号排序题，第一份已经改对，最后交出去的却可能是第二份。这能解释为什么“试过一份对的”和“交了一份对的”值得分开记录。

## 70.3% 减去哪个数才有意义 {#denominator}

先按发布材料抄表。两列的区别包含重试、过滤与选择。右列花更多计算量，也用到了评分模型。

| 发布表中的型号 | 常规流程 | 更多计算量 | 两列的题数 |
| --- | ---: | ---: | --- |
| 3.7 Sonnet | 62.3% | 70.3% | 500 和 489 |
| Opus 4 | 72.5% | 79.4% | 都是 500 |
| Sonnet 4 | 72.7% | 80.2% | 都是 500 |

为什么第一行的题数变了？在 Anthropic 当时的内部环境中，有 11 道题连原项目给出的参考修改也没能通过测试。常规成绩把这 11 题留在分母中，按失败处理。高计算量的成绩把它们剔除了。3.7 的附录还给出同样 489 题上的常规成绩 **63.7%**。于是，在相同题集上比较两套流程，差距是 $70.3-63.7=6.6$ 个百分点。拿表面上的 8 个百分点讲并行计算的收益，会连题集变化也算进去。

再看刚才交互里用的**公开提交**。以下四个分子直接数各自的解决名单。最后一列是本书对四份存档做的一次统一过滤，拿掉 3.7 附录列出的同一批 11 个题号。

| Tools 存档 | `attempts` 字段 | 全部题号 | 去掉这 11 题 |
| --- | --- | ---: | ---: |
| [3.5 Sonnet 更新版](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20241022_tools_claude-3-5-sonnet-updated) | 2+ | 245/500 | 240/489 |
| [3.7 Sonnet](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20250224_tools_claude-3-7-sonnet) | 2+ | 316/500 | 311/489 |
| Opus 4 | 1 | 366/500 | 361/489 |
| Sonnet 4 | 1 | 362/500 | 358/489 |

选 3.7 Sonnet 做甲，依次试三种范围。全部题上是 316/500。那 11 个题号里有 5 个在这份存档的解决名单里，包括 `psf__requests-2317`。删掉 11 题得到 $311/489\approx63.6\%$。把 11 题全判失败得到 $311/500=62.2\%$。两种做法给出的分数都与公告略有差别。仅靠 `attempts` 字段也还原不出内部评测每题试了几次、用了哪一份补丁。

一个简单的整数检查能帮你及时停下来。若每题只判一次对错，500 题等权，每多过一题就涨 0.2 个百分点。要报出 72.5%，相当于过了 362.5 题。即便考虑四舍五入，362 题是 72.4%，363 题是 72.6%。因此，不能把公告这列数字解读成一次这样的整数计数。多轮求平均可以出现小数，确切的轮数和汇总办法仍需要运行说明来确定。这里也没有足够信息从分差反推参数量、训练数据配比或训练成本。

## 修复项过了，为什么还要读一张远程图片 {#remote-image}

从那 11 个题号中抽出 `matplotlib__matplotlib-20488`。先读 [3.7 Sonnet 的评分表](https://swe-bench-submissions.s3.amazonaws.com/verified/20250224_tools_claude-3-7-sonnet/logs/matplotlib__matplotlib-20488/report.json)。要求修好的那一项已经过了。还要保持的 111 项旧行为中有 110 项通过，余下一项检查用 HTTPS 读取图片。

打开[同次测试输出](https://swe-bench-submissions.s3.amazonaws.com/verified/20250224_tools_claude-3-7-sonnet/logs/matplotlib__matplotlib-20488/test_output.txt)，第 420 行尝试读一张远程图片，第 445 行收到 HTTP 403，第 667 行的失败摘要能对回评分表里的名字。四份公开提交都留下了相同的失败现象。只看修复项会给这题一分，按原有要求四份都得零分。日志能说明请求被拒绝。谁拒绝了它、参考补丁在当时的内部环境中为何没过，还需要其他证据。

把 11 题乘以四份提交，应该有 44 个组合。按题号找到 42 份报告，其中两份没有逐项测试表。另两个地址没有取到报告，提交总表分别列为没有生成和没有日志。剩下的 40 份逐项表里，19 份全部满足要求，8 份只在修复组有失败，5 份只在回归组有失败，还有 8 份两组都有失败。这里的 19 是“提交与题号”配对的数量，同一个题号可以贡献多次。[用固定文件核对这 44 格](../labs/repair-submissions#trace-output)

在[区分两种解释的练习](/zh-cn/labs/failure-evidence#_6-填写一项能区分解释的检查)里，可以用一份功能相同、内部命名不同的实现做对照。若公开行为检查都过了，只有查名字的那项失败，下一步该回到题面找哪一句要求？

## 系统卡里，16.45 道为什么和 15.4 道差不多 {#hard}

遇到“平均修好几题”，先把分母补上。系统卡是模型发布时说明评测和风险的文档。下表只看各卡关于困难子集的一段。

| 型号与原文位置 | 报告的平均解决题数 | 读这行时要留意什么 |
| --- | --- | --- |
| [3.7 Sonnet，第 30 页](https://www-cdn.anthropic.com/9ff93dfa8f445c932415d335c88852ef47f1201e.pdf#page=30) | 9.65/42 | 20 次尝试的平均数。附近的 10 轮出现在阈值说明中 |
| [Claude 4，第 106–107 页](https://www-cdn.anthropic.com/07b2a3f9902ee19fe39a36ca638e5ae987bc64dd.pdf#page=106) | Opus 16.6/42，Sonnet 15.4/42 | 这一行可以先比较同一分母 |
| [Opus 4.1，第 22 页](https://www-cdn.anthropic.com/9fa30625273bafdf5af82c93719d7ca606485a16.pdf#page=22) | 18.4 道 | 这段用上一代的 16.6/42 作参照 |
| [Haiku 4.5，第 38 页](https://www-cdn.anthropic.com/7aad69bf12627d42234e01ee7c36305dc2f6a970.pdf#page=38) | 16.45/45 | 同段还提到 Sonnet 4 的 15.4/42 |
| [Sonnet 4.6，第 112–113 页](https://assets.claude.com/bbd8ef16d70b7a1665f14f306ee88b53f686aa75.pdf#page=112) | 21.7/45 | 先确认任务集合，才能继续做逐题比较 |

把第四行里的两组数除完，分别约为 36.6% 和 36.7%。原本看着差了一整道，换成比例后方向都变了。两组题是否一样难，依然没有答案。

交互里的 45 道长题用公开题集的难度标签挑选。预计修复要 1 至 4 小时的有 42 道，超过 4 小时的有 3 道。这是人的估时分类。3.7 排除的那 11 道全落在另两档，没法解释这里少掉的 3 道。光凭同样写着“42”，也不能确认旧系统卡恰好取了前一档。想核对两份困难集，第一件要索取的材料仍是两边的题号。

## 看到 73.0%，怎样找回题号 {#ten-trials}

打开 [Claude 5.6 系统卡第 218 页](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=218)。先把上面 500 道修复题的名单收起来。这一行叫 Terminal-Bench 4.1，考模型在终端里完成任务。每个型号都面对 66 道题，每题做十次。一次任务中可以连续读文件、执行命令和检查结果。

沿着同一行从 5.5 读到 5.6。Opus 从 69.2% 到 73.0%，增加 3.8 个百分点。Sonnet 从 68.8% 到 67.9%，减少 0.9 个百分点。只写“新版本进步了”，会漏掉哪一列？

<details class="check-question"><summary>把 3.8% 乘以 66，能写成多解决了约两三道新题吗？</summary>

把每题的十次成功率加起来，再取两版之差，用显示值近似得到 $66\times0.038=2.508$。这个量可以由很多题各多答对一次累积而来。也可能有些题进步、另一些退步。想找出过去十次都失败、这次至少成功一次的题，还要两版按题号配对的记录。

</details>

再读[第 224 页的运行条件](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=224)。Opus 5.6 的一部分请求曾交给另一个模型处理。跟着[带读区分请求、作答和题目](../papers/claude56-score-units#ten-runs)，再用[七十道题的模拟成绩单](../labs/repeat-trials#move-one)把同样的总分分给不同的题。

## 亲手重建这张表 {#exercise}

[下载四份提交的复算包](/labs/claude-repairs/claude-repairs.zip)，解压后从含 `labs` 与 `research` 的目录打开终端。用 Python 3.10 或更新版本运行下面一行。它只读包内合计数，无需联网。

~~~sh
python labs/165-repair-submissions/compare_verified.py --pair sonnet37 sonnet4 --scope omit
~~~

在输出里找 `left_only` 和 `right_only`。它们分别是 16 和 63。想知道这些数怎样得来，可以打开 `verified-counts.json`。按文件开头的四个型号顺序，`0101` 表示只有第二和第四份提交解决了该题。对你挑出的两列逐组累加，就能重建上面的四格。要从原题号自行生成并核对这些计数，按 [Lab165 的第二个实验](../labs/repair-submissions#verified)下载固定文件。

<details class="check-question"><summary>有一个事后能挑中正确补丁的选择者，Opus 4 和 Sonnet 4 合起来最多覆盖多少道？</summary>

两边都通过的 339 题只算一次，加上两边独有的 27 和 23，得到 389/500。这个 77.8% 是看完判定后的并集。真要交付还要在看不到隐藏答案时从两份补丁里选一份。

</details>

<details class="check-question"><summary>两份提交都没有解决某题，能由此判定它们都不懂题意吗？</summary>

得先读题面、测试和运行记录。有些测试要求题面没说的函数名，有些又检查了另一种行为。接着读[两道真实题的测试范围](../papers/swe-test-scope)，看看一份补丁里的七条断言究竟对应几项评分记录。

</details>
