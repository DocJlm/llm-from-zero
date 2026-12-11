---
id: lab-repair-submissions
title: 该交哪份补丁，怎样计算修复率
description: 给同一问题保留三次尝试，逐个查看文件改动和测试返回值，区分可交付修复与事后候选覆盖。
kind: lab
part: 代码代理与评测实验
order: 291
hardware: CPU，Python 3.10 及以上，标准库；工具调用模型另有单卡和多卡设计
code: labs/165-repair-submissions
prerequisites:
  - id: course-agent-control-loop
    title: 多走几步以后，怎样让过程停得下来
    link: /zh-cn/course/15-applications/agent-control-loop
related: [model-devstral, paper-devstral-agents, lab-stock-infilling]
sources:
  - title: 原创补丁交付实验与逐项结果
    url: https://github.com/DocJlm/llm-from-zero/tree/main/labs/165-repair-submissions
    version: 固定六道题、十八份候选及两种变更对照
  - title: OpenHands 推理驱动
    url: https://github.com/OpenHands/OpenHands/blob/dc8fc45e94e32498b026a6b6ea91aa0dcb2aa689/evaluation/benchmarks/swe_bench/run_infer.py
    version: 固定提交的迭代及聚合段
---

<script setup>
import RepairSubmissionLab from '../../.vitepress/theme/components/RepairSubmissionLab.vue'
import TestStatusLedger from '../../.vitepress/theme/components/TestStatusLedger.vue'
</script>

# 该交哪份补丁，怎样计算修复率

窗口叫号时，2 号应该在 10 号之前。可如果票号存的是文字，直接比较第一位字符，10 号会排在 2 号前。编辑者改了三次。你负责交付，能看到每次改了什么、编辑者是否宣布结束。评卷人手里的那张边界用例，要等交卷以后才揭晓。

## 先选交付规则，再打开测试

先保留“票号排序”和“按信号交付”。依次打开三次尝试，看哪份补丁真的通过，再把规则切到“已试候选覆盖”。两种规则看过的候选编号完全相同，为何得分会变？下方每个实际返回值来自 CPU 对相应函数的调用。六道问题的候选改法和最后动作由教材预设。

<RepairSubmissionLab />

票号题的第一份改动为每个票号指定整数排序键，返回时还保留原字符串。它通过全部四项检查，但最后动作是继续编辑。第二份把票号按文字倒序排列，留下一个非空补丁。第三次没有改动。交付时回退到最近一次非空的第二份。这道题在“已试候选覆盖”下得一分，在“按信号交付”下得零分。把问题换成“预约时段”，还可以找到相反的意外：第一份宣布完成，结束时刻的行为修好了，开始时刻却被错误排除。

## 怎样从一题算到六题

先逐题决定会查看哪些候选，再决定要交哪份，最后读取测试判定。即使一题从头到尾没有改动，也留在六题的分母里。设第 $i$ 题最终交付的候选编号为 $s_i$，第 $j$ 份是否通过记为 $r_{ij}$。空交付记为零。若改问“尝试集合 $A_i$ 中有没有正确答案”，同一行就要从 $r_{i,s_i}$ 改成 $\max_{j\in A_i}r_{ij}$。

| 怎样查看与计分 | 实际纳入的候选次数 | 成功题数 / 总题数 |
| --- | ---: | ---: |
| 每题只交第一次的结果 | 6 | 2/6 |
| 非空且主动结束便停；交最后一份非空补丁 | 13 | 3/6 |
| 在上行已经尝试的候选中寻找任一通过者 | 13 | 4/6 |
| 三份都检查，只需一份通过 | 18 | 5/6 |

最后两行使用事后判定。若真实系统在交付前只能运行一套较弱的可见测试，它便可能选到能过可见测试、却在保留边界上失败的改法。回到[报告中的三轮和四候选实验](/zh-cn/papers/devstral-agents)，可以对照作者给哪一项实验用了哪种规则。

## 在自己的目录里重放

[下载补丁交付 CPU 实验包](/labs/repair-submissions/repair-submissions.zip)。用 Python 3.10 或以上版本。解压后进入含 run.py 的 repair-submissions 目录，运行以下两行。

~~~sh
python -B run.py --out my-run.json
python -B verify.py my-run.json
~~~

第一条命令在临时目录逐次写入教材提供的函数并运行。六个原始版本和十八份候选共 24 次，每次检查四个输入。每份候选都从本题的原始版本开始，前一次留下的修改不会带到下一次。第二条命令从逐项返回值重算每个分子，在新的临时目录重放整组函数，再核对报告。它检查改法是否通过已有行为和边界用例，同时检查最终选出的编号是否符合规则。

打开 my-run.json，找 ticket-order 的 attempts。diff 中以单个减号开头的代码行来自旧文件，以单个加号开头的代码行是新文件内容。每个 tests 项下有 inputs、actual 和 expected。先把一处失败的实际输出抄下来，与期望逐项比较，就能找到是哪两个票号颠倒了。

## 只改最后一个动作会怎样

复制实验目录，在 cases.json 的 ticket-order 中保留第一份排序表达式，把紧随它的 edit 改成 finish。给新输出取名 changed.json，再运行同样两条命令。第一份现在主动结束并有改动，系统可以直接提交。六题交付成功数从 3 变为 4，实际纳入尝试从 13 减为 11；三份都检查时的覆盖仍是 5。另做一次对照，从原始文件出发，只把第二份表达式改为 null，保留第一份的 edit。会用完三次机会，最后回退到第一份；全组仍纳入 13 次。两个对照都能把交付成功数变为 4，但发生的过程不同。

## 用 500 个真实题号复算两份提交 {#verified}

[下载题号复算包](/labs/claude-repairs/claude-repairs.zip)。它独立于上面的六题实验。解压后进入含 `labs` 和 `research` 的文件夹，用 Python 3.10 或更新版本先做两次离线对照。

~~~sh
python labs/165-repair-submissions/compare_verified.py
python labs/165-repair-submissions/compare_verified.py --pair sonnet37 sonnet4 --scope omit
~~~

第一行比较 Opus 4 和 Sonnet 4。看输出里的 `both`、`left_only`、`right_only` 和 `neither`，把 339、27、23、111 加起来，应正好是 500。第二行换成 3.7 Sonnet 和 Sonnet 4，同时去掉公告里列出的 11 个题号。保持这个组合，只把 `omit` 换成 `fail`，看看增加的 11 个计数去了哪一格。用[配对表](/zh-cn/models/claude-repairs#pair)核答案。

这一步用的是按四份提交是否解决汇总的计数。要从原始题号开始，在独立 Python 环境里安装读取 Parquet 表格所需的 PyArrow，再运行下面两行。第一条运行脚本的命令会联网，按清单取得约 2.14 MB 的公开数据。第二次会重新核对已下载的文件，全程可以断网。

~~~sh
python -m pip install pyarrow==22.0.0
python labs/165-repair-submissions/compare_verified.py --fetch
python labs/165-repair-submissions/compare_verified.py --recount
~~~

程序先校验题集和提交文件，再从每道题的编号查它属于哪些解决名单。六种两两组合各用四种范围，24 个结果都和直接对题号集合求交、求差的结果对照。它还会读出[两道题的测试清单](/zh-cn/papers/swe-test-scope#zero)，独立计算求根例子，检查结果与包内记录是否相符。若校验失败，先查报错指向的文件，用 `--fetch --cache fresh-inputs` 另建目录取回固定版本。随后重算也要加 `--cache fresh-inputs`。这里没有下载模型、执行第三方补丁或重跑上游评测。

## 一次导入错误为什么记成十项失败 {#ten-names}

打开 [Pylint 4551 的测试输出](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-sonnet/logs/pylint-dev__pylint-4551/test_output.txt)，从第 534 行的收集错误读到第 542 行。程序没找到 `get_annotation`，还在收集测试时就停下了。打开[这一次的评分报告](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-sonnet/logs/pylint-dev__pylint-4551/report.json)，却能在 `FAIL_TO_PASS` 的 `failure` 里数到十个名字。为什么会多出九个？

可以把它想成点名。老师手上有张十人名单，记录员还没开始点名，电脑就关机了。老师拿到空记录后，照着名单逐一查找，凡是查不到的都记在缺席栏。十个缺席记号来自同一次中断。要查明实际到场人数，还得找别的证据。

四份 Tools 提交在这道题上都出现了这类导入错误。下图先还原共同的计分结果。再切到“首项缺失”和“首项跳过”。两次都有九项明确通过，观察第一项和分母怎样变化。除第一种外，选项都是为理解规则构造的输入。

<TestStatusLedger />

这里用的是[固定版本的评分函数](https://github.com/SWE-bench/SWE-bench/blob/1f99135f07a7b25122983fd8d3abf9667be2a25e/swebench/harness/grading.py#L23-L33)。它依次查每个名字，把找不到的记为失败。已经记录为跳过的名字则不进入两栏。设成功、失败各有 $s,f$ 项，通常返回 $s/(s+f)$。当两栏都为空时，[这个版本直接返回 1](https://github.com/SWE-bench/SWE-bench/blob/1f99135f07a7b25122983fd8d3abf9667be2a25e/swebench/harness/grading.py#L174-L209)。这道题还恰好没有要保留的回归项，另一组也返回 1。

<details class="check-question"><summary>“全部跳过”和“全部通过”都显示已解决，怎样给读报告的人说清差别？</summary>

分别写出 10 项要求中实际有几项明确通过、跳过和缺失。全部跳过时是 0、10、0，全部通过时是 10、0、0。前者的成功组和失败组都是空的。若自己设计验收规则，可以给这种情况单列“没有有效结果”，并保留原评分供核查。四份历史输出中没有出现这个全跳过例子。

</details>

## 对着原始输出查一行 {#trace-output}

[下载评分记录实验包](/labs/scoring-evidence/scoring-evidence.zip)，解压后从含 `labs` 和 `research` 的目录打开终端。用 Python 3.10 或更新版本，不装其他包也能读本书核过的汇总。第一次先不加 `--case`，输出末尾的 `line_numbers` 可以帮你在四份提交中寻找出错行。

~~~sh
python -X utf8 labs/165-repair-submissions/score_logs.py
python -X utf8 labs/165-repair-submissions/score_logs.py --case MISSING
python -X utf8 labs/165-repair-submissions/score_logs.py --case SKIPPED
~~~

读 `logged` 时只数十个指定名字里有各自记录的项。读 `denominator` 时把计入成功的 `passed` 和计入失败的 `failed` 加起来。最后再看 `resolved` 给出的判定。在这两个例子里，日志多记了一项，计分分母反倒少了一项。

要独立核实汇总，可在单独的 Python 环境中取回原件。下面先装读表工具，再取回约 3.16 MB 的 79 个固定文件。最后一条命令可以离线执行。它先检查文件内容，再从已核对的 SWE-bench 源码载入选定的解析和计分函数，逐名比较判定。历史输出只当文字读，里面的命令不会执行。

~~~sh
python -m pip install pyarrow==22.0.0
python -B -X utf8 labs/165-repair-submissions/score_logs.py --fetch
python -B -X utf8 labs/165-repair-submissions/score_logs.py --replay
~~~

| 找到哪个文件 | 建议先查什么 |
| --- | --- |
| `research/reading/swe-grading-20261211.json` | 两道题各七个构造对照。试着解释同一个名字先记失败后记通过，与顺序相反时结果为何不同 |
| `research/reading/swe-output-20261211.json` | 四份提交各两题。沿 `lines` 找到[求根题真正计分的断言](/zh-cn/papers/swe-test-scope#scored-line) |
| `research/reading/swe-omissions-20261211.json` | 从 44 个组合中找出[读图失败的四次运行](/zh-cn/models/claude-repairs#remote-image) |

还有一个格式差别。新版解析入口先要求一对测试输出起止标记。3.5 更新版与 3.7 的四份旧日志里没有这对标记，所以本实验另把整段文字交给对应解析函数。Claude 4 的四份日志可以由带标记的入口直接处理。两种读法都能把两组测试的成功名、失败名逐个对回当时的评分表。原先用的评分代码版本仍然未知。

## 换成真正的代码代理

先给一份固定的小仓库、原始提交、任务文字、允许的编辑工具和可见测试。隐藏用例放在评测器中。每次尝试从相同提交恢复，记录有效模型版本、提示模板、停止动作、调用数、补丁摘要和最终判定。单卡先跑一条短轨迹，按权重和活跃上下文估计可容纳的并发数。多卡能放下多个副本时按题号分工；需要分片时先确定每个副本占用的卡，再按副本分题。聚合时从完整题号表接回输出，单列基础设施失败，禁止同一题因重试而在分母中出现两次。下载包中的 DESIGN.md 给出扩展设置。这里的六题结果只来自预设候选的 CPU 执行。[真实题目与模型环境](/zh-cn/models/devstral)

## 自己核对

<details class="check-question"><summary>把始终没有非空补丁的标签题删掉，交付修复率会怎样？</summary>

成功数仍是 3，分母从 6 缩成 5，结果会从 50% 变成 60%。删掉困难题后，统计回答的已经是另一个问题。

</details>

<details class="check-question"><summary>已试候选中有正确补丁，为什么交付仍可能失败？</summary>

票号题第一份正确，第二份错误且非空。最后一次没有改动，规则按时间回退到第二份。隐藏测试能在交付后指出错误，却没有参与此前的选择。

</details>

<details class="check-question"><summary>为什么不能拿 3/6 预测某个 Devstral 型号能修好多少真实问题？</summary>

六题的候选是事先写好的。这里验证选择、停止和评分逻辑；模型找到文件、调用工具和生成候选的能力，需要在保留的真实题目和固定环境中另测。

</details>
