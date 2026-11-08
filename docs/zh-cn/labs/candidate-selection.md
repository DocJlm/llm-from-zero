---
id: lab-candidate-selection
title: 候选里有正确答案，最后会交出什么
description: 在三道手算题上逐条查看解答，比较四种选择规则，下载纯 Python 实验，复算 99 组候选。
kind: lab
part: 推理与评测实验
order: 285
hardware: CPU，Python 3.10 及以上，标准库
code: labs/64-test-time-selection/run.py
prerequisites:
  - id: course-test-time-compute
    title: 同一个模型，多想一会儿能换来什么
    link: /zh-cn/course/11-reinforcement/test-time-compute
related: [model-mathstral, paper-numina-aimo, course-answer-verifiers]
sources:
  - title: Lab64 原创实验与固定候选
    url: https://github.com/DocJlm/llm-from-zero/tree/main/labs/64-test-time-selection
    version: formal-v1，三池精确枚举及独立检查
---

<script setup>
import CandidateSelectionLab from '../../.vitepress/theme/components/CandidateSelectionLab.vue'
</script>

# 候选里有正确答案，最后会交出什么

把 17 本讲义分放到桌上，每张桌子最多放 5 本。三张只能放 15 本，至少需要四张。有六份解答，其中两份交了 3，一份交了 4。其余分别交了 3.4、85 和 12。拿最多票的答案会少准备一张桌子。现在试试按每份解答的评分来选，看哪份会赢。

## 用同一批解答换一次规则

保留默认题目和六个候选，先展开 h1、h3、h4 看推算过程。把“按答案计票”改成“选单条最高分”。然后换到“两节自习有多长”，保留相同的选择规则，再看 a4 的高分是否可靠。网页中的候选文字、预设评分和选中的记录都来自下载包对应的固定实验。

<CandidateSelectionLab />

前两条规则分别找票数最多的答案、分数最高的一张解答纸。第三条先把同一答案的结果评分相加，再从总分最高的一组选一条。第四条把一份解答的各步评分相乘，选乘积最大的一条。步骤分数是这份材料的人为设定。即使两个步骤都写着 0.9，其乘积 0.81 也需要额外的概率假设，才能解释成整份解答正确的概率。

自习题的 a3 写了两个错误算式，末尾却碰巧写对了 43。另一条 a4 的推理漏算休息，但人工设定的评分最高。参考答案只在选择结束后用来判分。如果先用它挑出正确候选再交卷，实验回答的就成了另一个问题，即“候选里**最多有多少题能答对**”。

## 为什么恰好有 99 组候选

每道题有六个带编号的槽，分别取 1、3、5、6 个。只考虑选中了哪些编号，每一档依次有 6、20、6、1 种取法。以取三个为例，第一个编号有六种选法，接下来五种、四种；每组的三个编号共有六种排列，要除去重复，得到 $6\times5\times4/6=20$。因此每题 33 组，三题共 99 组。四条规则在每组上都执行一次，总共留下 396 个选择结果。

先对同一题的等大子集等权平均，再对三题等权平均。每题取三个时，含正确答案的比例为 23/30，按票数选对的比例为 9/20。把六个槽全用上，每题都有一份正确答案，按票数却只答对三题中的一道。这里所有组合均已穷举，换一次随机种子不会改变分数。移到真实模型后，生成池本身会随提示和采样随机性变化，需要重新设计重复试验。

## 解压后在 CPU 上重算

[下载 Lab64 候选选择实验包](/labs/candidate-selection/lab64-selection.zip)。解压后进入含有 run.py 和 fixture.json 的 lab64-selection 目录，在此打开终端。Python 3.10 及以上即可。第一条命令把结果写入新目录，第二条从输入重新计算并核对保存的报告。再次运行时请更换目录名和核验文件名，便于保留第一次的结果。

~~~shell
python -B run.py --out my-run
python -B verify_saved.py --run-dir my-run --record my-check.json
~~~

打开 **my-run/report.json**，先找 pools → handout-tables → rows。找到包含 h1 至 h6 的记录，分别查看 choices 里的 plurality 和 max_outcome。前者选中 h1，后者选中 h4。再到 macro_by_k 查看不同候选预算的汇总。fixture.json 中的原始文字能解释选错在哪里。脚本会拒绝覆盖旧目录，失败时可查看本次目录中的 failure.json；完整生成后还应查看第二条命令的核验结果。

## 扩展到真实模型时保留什么

先用 CPU 固定题号、题集版本、参考答案、单位转换、平票和弃答规则。把少数题留作开发集调试计票器，另外保留一份隔离的评测集。单 GPU 先对每题每个候选使用独立标识和可复查的采样设定，保存提示、完整生成、实际输入和输出长度，以及中止原因。评分器读同一份已存候选，保存其版本、输入和分数；评测程序最后才接触参考答案。

若权重与单条缓存能装入一张卡，多 GPU 可以各自持有相同权重，按题号分任务。每张卡写自己的结果，汇总时对每个“题号、种子、候选号”检查重复与缺失，重试只补缺项。若连单条都装不下，则需另设分片推理实验，记录并行方案、每卡峰值和通信。两种安排都分别测量生成、评分以及等待的耗时。Lab64 的“生成槽”和“评分调用”只用来解释固定算法花了哪些步骤，没有真实设备吞吐的单位。

<details class="check-question"><summary>只选自习题的 a6，它写到一半便结束。这条候选还花了一个槽吗？</summary>

花了一个生成槽，有效票数为零。此实验会交出空答案。NuminaMath 的比赛程序在空票时返回 0，两个程序对同一情况有不同的输出约定。
</details>

<details class="check-question"><summary>为什么不能把最后选到 a3 算作推导过程正确？</summary>

最终答案评分只核对数值和单位。a3 的中间等式可以分别重算，末行答对没有修正前面的算术错误。
</details>

<details class="check-question"><summary>在同一题里增加五份相同的错解，还能把它们当五次独立证据吗？</summary>

程序会记五张票。它们若来自同一份复制或同一个错误提示，彼此依赖；候选个数本身没有证明独立性。保留来源或采样标识，才能调查票数为何集中。
</details>

再去看 [Mathstral 的三条 MATH 成绩](/zh-cn/models/mathstral)，或沿 [NuminaMath 的工具反馈与计票代码](/zh-cn/papers/numina-aimo) 追踪真实实验的差别。
