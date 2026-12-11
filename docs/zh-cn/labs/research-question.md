---
id: lab-research-question
title: 先数清楚，你究竟比较了什么
description: 用八题作者算例比较题目与父材料权重，保留超时、未运行和条件分母，并完成一页研究约定。
kind: lab
part: 独立研究实验
order: 129
prerequisites:
  - id: course-formulating-research-questions
    title: 先写清楚，这次研究要回答什么
    link: /zh-cn/course/17-independent-research/formulating-research-questions
  - id: course-python-install-environments
    title: 安装 Python、运行文件与隔离依赖
    link: /zh-cn/course/02-computer-python/python-install-environments
related:
  - course-comparing-uncertain-scores
  - lab-multimodal-evidence-assistant
hardware: Python标准库和CPU即可；读者端计数与选题，附小层实测记录
code: labs/115-research-question/README.md
sources:
  - title: Improving Reproducibility in Machine Learning Research
    url: https://jmlr.org/papers/v22/20-303.html
    version: JMLR2021正式20页；采用主张与证据范围，不采用其问卷数据作为本实验数据
---

<script setup>
import AdapterReload from '../../.vitepress/theme/components/AdapterReload.vue'
</script>

# 先数清楚，你究竟比较了什么

同一组结果，按题目平均得到3/8，按父材料平均却得到1/3。这里没有换模型，改变的是“每个观察位置应占多大分量”。先把这件事算清楚，再决定自己的研究要平均谁。

本实验的八题全部是作者计数设定。A和B只是两条件的名字，没有实际运行检索器或模型。超时也只是数据中明确标出的情形，不能从本实验报告得出某个模型的成功率、速度或稳定性。

## 1 准备文件与Python

下载[Lab115练习包](/labs/115-research-question/research-question-v1.zip)，解压后保留`labs`目录结构。在解压根目录打开终端，需要Python 3.12或更新版本；程序只用标准库，不必安装模型框架。仓库中已有相同文件的读者可以直接在仓库根目录操作。

先打开`labs/115-research-question/author-cases-v1.json`。P1包含Q1、Q2；P2包含Q3、Q4；P3包含Q5—Q8。每题同时列出A与B，避免两条件只保留各自成功的题。

单独下载的[作者题表](/labs/115-research-question/author-cases-v1.json)和[研究卡](/labs/115-research-question/study-question-v1.json)方便检查内容；[文件校验值](/labs/115-research-question/SHA256SUMS.txt)用于确认版本。它们不是运行成绩证明。

## 2 运行前先写下手算

原表中，A成功3题，B成功6题。B的Q6设为超时，没有答案质量判断，按预先声明的端到端任务政策贡献0。逐题B减A为：

~~~text
Q1  Q2  Q3  Q4  Q5  Q6  Q7  Q8
 0   1  -1   1   1   0   0   1
~~~

全部八题等权：差值合计3，除以8，得到3/8。三份材料内部的平均差分别为1/2、0、1/2；若材料各占同样权重，再平均得到1/3。

B完成了7题，其中6题成功，所以完成比例是7/8，完成后的成功比例是6/7。全部计划问题上的成功比例仍是6/8。把三项写在纸上，避免只记一个最好看的百分比。

## 3 保存一次实际计数

在解压或仓库根目录运行，输出路径必须尚不存在：

~~~powershell
python -X utf8 labs/115-research-question/summarize_v1.py --input labs/115-research-question/author-cases-v1.json --output labs/115-research-question/results/my-count
~~~

程序在新目录保存原输入字节、当前脚本副本与`report.json`。报告中的`question_weighted_difference`应为`3/8`，`equal_parent_difference`应为`1/3`；B的`task_success`用约分形式写成`3/4`，与6/8相同。

保留`input_sha256`和原输入可以确认计算使用了哪份题表。它们不能证明这些题真的被模型回答过，也不能判断人工给出的成功标签是否合理。这个程序只负责所声明的计数合同。

若再次使用同一个输出目录，程序会拒绝，已有结果保持原样。给下一次练习换一个新目录名，方便比较两次到底改了什么。

## 4 把一个超时位置改成尚未运行

先将作者题表另存为`my-cases.json`。只找到Q6的B，把`state`从`timeout`改为`not_run`，`success`仍为`null`。不要修改A或其他七题。

~~~powershell
python -X utf8 labs/115-research-question/summarize_v1.py --input my-cases.json --output labs/115-research-question/results/my-unresolved-count
~~~

现在B仍已知有6个成功，但Q6最终可能成功或失败。因此B的范围为3/4至7/8；减去A的3/8，差值范围为3/8至1/2。最终点估计应为空。这个范围来自未取得的结果，不是抽样置信区间，也没有把未知题的成功概率设为一半。

在[课程互动](/zh-cn/course/17-independent-research/formulating-research-questions)中，还可以把这个位置暂设为完成且成功、完成但未成功，核对两种结局正好落在上述范围两端。所有切换都只是作者例子。

### 换一张没有超时的表，试着让领先方互换 {#weight-reader}

[下载反转与输入预算练习包](/labs/weight-reversal/weight-reversal.zip)。在新的目录解压，进入能看见 `labs` 的那一层。原练习包继续用于前面的超时与未运行检查。这个补充包让你把[课堂上的八题答卷](/zh-cn/course/17-independent-research/formulating-research-questions#weight-reversal)带到终端。

按 Q1 到 Q8 排列，A 写作 `11000000`，B 写作 `00001110`。每格都已完成，成功记 1，未成功记 0。B 的第六位为 1。保留开头的零，否则八道题就对不上了。

~~~powershell
python -B -X utf8 labs/115-research-question/compare_weights.py --census
python -B -X utf8 labs/115-research-question/compare_weights.py --a 11000000 --b 00001111 --reserved 81 --output my-count.json
~~~

找到 `labels` 里的 `question` 和 `parent`。第一条应得到 `1/8` 和 `-1/12`。第二条把 B 的 Q8 也改成成功，得到 `1/4` 和 `0`。试着换成网页上自己改出的两行数字，用新的文件名保存。程序会拒绝覆盖原文件。

第一条命令附带的 `census` 通过组合计数核对所有填法。方向相反有 464 种，只有一种权重算出平手的有 11,162 种。把这两类混在一起会夸大反转次数。

## 5 错误怎样帮助你检查记录

| 记录问题 | 程序为什么拒绝 | 应该修什么 |
| --- | --- | --- |
| 重复题ID | 同一观察位置可能被重复计数 | 核题目身份，不能为提高权重随手复制 |
| 题目缺A或B | 失去同一计划题的配对位置 | 补实际状态，未运行就记未运行 |
| complete但没有布尔判断 | 已完成不等于已经判定 | 完成审核或使用更完整的状态设计，不填假标签 |
| timeout却填写success=false | 把未得到答案改成了已判错 | 保留null，由任务政策映射端到端失败 |

这些检查不能证明整项研究没有问题。题表里若把一个错误答案人工标成成功，计数程序不会自动发现。研究问题、输入策略、评分依据与数据代表性仍需另外核查。

实验提供的八项检查核手算、未运行范围、重复/缺失、标签约束和全超时/全未运行边界。首次结果还验证已有输出目录不被覆盖；它们不属于模型实验。

## 6 把研究卡中的空缺补成可执行决定

`study-question-v1.json`提出的是另一件工作：在共同上下文预算下，比较前两段与前四段输入策略。状态仍为`design_only`，实际结果为空。作者计数表没有为这项模型研究提供结果。

真正运行之前，需要决定并保存：具体材料与问题、父材料分组、模型与分词器版本、各段怎样装入512-token上下文预算、实际完整输入、输出与解码设置、评分准则、资源限制与失败/重试规则。

例如，四段都放不下时，是按顺序放入完整段、截断末段，还是每段分配相同预算？三种选择会产生不同输入，不能只在配置里写“4”就认为条件已经完整。共同预算也不保证实际token数或耗时相同，这些量仍需记录。

把每项决定写成别人能照做的内容，再检查哪些决定已经受开发结果影响。研究卡是帮助暴露缺口的工具，不是只要字段齐全就自动合格的申请表。

### “前四段”究竟送进去几段？

同一个补充包会算出 `budget_example`。这项演算和上面的成功标签互相独立。假定四段按固定排序分别长 150、160、122、90 个 token。指令、问题、分隔符等合计占用的长度用 `--reserved` 指定，已经计入 512 的上限。按顺序装入各段，放不下时保留能放下的前缀，后续段不再填入。

| 预留长度 | A 保留的两段长度 | B 保留的四段长度 | 第三段最后一个 token |
| ---: | --- | --- | --- |
| 79 | 150、160 | 150、160、122、1 | B 看得到 |
| 80 | 150、160 | 150、160、122、0 | B 看得到 |
| 81 | 150、160 | 150、160、121、0 | B 看不到 |

试跑 `python -B -X utf8 labs/115-research-question/compare_weights.py --reserved 79`。只看 `kept`，你会发现第四段只留下一个位置。再把 79 改成 202，剩下的 310 个位置刚好装下前两段，A 和 B 提供的段落内容就相同了。

如果必要条件恰在第三段最后一个 token，预留从 80 增到 81 就会改变 B 能读到的证据。请把这个边界写进自己的研究卡，再列出你会怎样留存每道题实际送入的内容。这里的长度是人为指定的，程序没有调用分词器。真正运行前，仍需用选定的模板和分词器核对完整输入。

再练一次缩小问题。把“模型会不会记住训练材料”改写成“在同一模型的两个检查点上，对同一批前缀，多少条后续文字能逐字接对”。从[公开检查点的安排](/zh-cn/models/pythia#_154-个检查点怎么数出来)选两个时刻，按[实验里的比较单位](/zh-cn/papers/pythia#第一遍先找比较单位)写明它们是不是来自同一次训练。这决定了能否把两行成绩当作两次独立重复。

## 7 完成这次练习后交什么

交出两份输入、两份真实计数报告和自己的说明：为什么3/8与1/3都算对；为什么6/7不能替换6/8；为什么未运行范围不是置信区间。再附一页自己的研究约定，区分主要结果、辅助结果与暂时不能得出的结论。

计数只需CPU。把这八行数据搬到GPU不会增加研究证据；后续真实训练或助手综合项目才需要完整的CPU、单GPU与多GPU条件设计。此处先把研究问题和结果口径固定下来。

## 8 哪一个输入能揭开重复相加 {#find-repeat}

有人说“我把适配后的模型存起来，再读回来，答案没变”。他只试了一个输入。现在你接手，怎么挑第二个输入，能让这句话更经得住检查？

先把模型缩到只收两个数、只交一个数的一层。沿用[低秩适配](/zh-cn/course/10-finetuning/lora-low-rank-updates)的记号，原权重叫基座，写作 (2, −1)。输入 (a, b)，基座给出 $2a-b$。适配时再加 $a+2b$。这个小例子中，矩阵 A 先算 $a+2b$，B 乘以 0.5，最后的缩放系数 2 又将它乘回来。偏置为零。

我们要查的具体问题是，允许评估时合并，把评估状态的整层字典装入同配置的新 LoRA 层，能否保留恰好一份增量。先别看最后一列，算一算输入 (2, −1) 和 (3, 1) 时各会得到什么。

<AdapterReload mode="probe" />

第一行输入让增量正好为零。少加、加一次、加两次都得到 5。再试 (3, 1)，基座和增量各是 5，三种路径就分别给出 5、10、15。勾选把 B 置零，这时换任何输入都看不出重复相加。只有能让几种解释给出不同预测的测试，才有机会排除其中一种。

写一张自己的研究卡。标明保存前的状态、读入对象、主要输入、用来检查判分的对照和允许的误差。可把“每行都对上才算这一组相符”作为判据。四行输入共享同一组参数，重复观察五次，也不会变成二十次独立训练。

接下来去[找出哪些信息真正写进了文件](/zh-cn/labs/evidence-reading#early-dictionary)。想同时看原始约定，可以下载[权重读回复算包](/labs/adapter-reload/adapter-reload.zip)，打开 `labs/117-replication-target/adapter-reload/plan.json`。这份小层实验与前面的检索研究卡分开保存。

<details class="check-question"><summary>只查输入 (2, −1)，见到 5 能排除哪一种错误？</summary>

排除不了漏加和重复相加。若怀疑接收方把基座的第一个数从 2 改到 3，这一行却有用。它会把结果从 5 推到 7。能不能发现问题取决于你怀疑哪一种改动。

</details>

<details class="check-question"><summary>B 为零时四行都对，可以删掉非零组吗？</summary>

保留零组能检查没有数值增量时基座是否还正常。要查分支被重复执行的影响，得让分支有机会改变结果。因此还要保留非零组。

</details>

<details class="check-question"><summary>只准再选一个输入，为什么 (1, 0) 也能用？</summary>

它单独读出了第一个权重。基座给 2，一份增量是 1。少加、正常、多加的答案依次是 2、3、4。

</details>
