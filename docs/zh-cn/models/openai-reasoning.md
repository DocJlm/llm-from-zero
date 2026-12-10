---
id: model-openai-reasoning
title: 从 o1 到 o3，算力用在一道题的哪一步
description: 沿三次公开发布，区分强化学习训练、单次作答预算、多份候选选答与 Python 工具，再看怎样比较解题能力和可靠性。
kind: model
part: 推理模型与测试时计算
order: 367
family: OpenAI 推理模型
versions:
  - o1-preview 与 o1 研究结果，2024 年 9 月
  - o1 与 o1 pro mode，2024 年 12 月
  - o3 与 o4-mini，2025 年 4 月
sourceChecked: 2026-12-10
prerequisites:
  - id: model-gpt4-to-omni
    title: GPT-4 至 GPT-4o 的发布与测量条件
    link: ./gpt4-to-omni
related:
  - model-gpt5-routing
  - paper-o1-learning-to-reason
  - course-test-time-compute
  - course-reasoning-model-pipeline
  - lab-card-ballots
  - model-gpt-oss
sources:
  - title: Learning to reason with LLMs
    url: https://openai.com/index/learning-to-reason-with-llms/
    version: 2024-09-12，训练与测试计算双图、AIME 2024 段落和 o1-preview 的发布范围
  - title: Introducing ChatGPT Pro
    url: https://openai.com/index/introducing-chatgpt-pro/
    version: 2024-12-05，o1 pro mode、AIME 两张图与四次全对的定义
  - title: Introducing OpenAI o3 and o4-mini
    url: https://openai.com/index/introducing-o3-and-o4-mini/
    version: 2025-04-16，AIME 2025 无工具成本图及允许 Python 的评测段落
---

# 从 o1 到 o3，算力用在一道题的哪一步

你有一道数学题和四张草稿纸。可以用四张纸接着做同一次计算，也可以从头算四遍、把四个答案交给另一人挑。还可以借一台计算器，专门检查乘法。即使三种做法用时相近，拿到的证据也不同。读推理模型的成绩时，先沿着一道题走一遍，看看资源究竟花在了哪里。

## 训练时多算，交卷前多算

2024 年 9 月的 o1 研究文章把两组实验并排放。左图增加强化学习阶段的计算，考察训练过程中的模型在 AIME 数学题上答得怎样。训练更新会改变参数，之后处理别的题也会用到这些参数。右图改变测试时用于解题的计算量，观察一次提交答对的比例。一道题得到更长的作答预算，其增加的开销发生在处理这道题时。

两图的纵轴都标为单次作答准确率，两条横轴都是对数刻度，作者没有标出可换算成 GPU 小时、秒数或 token 数的横轴数值。点的趋势能支持“在所展示条件下增加预算有帮助”。若要为自己的服务定超时，仍须在具体模型、硬件和输入长度下计时。作者公开了大规模强化学习这一训练方向；参数总数、确切奖励函数以及每个点的实际训练预算，无法从这些图恢复。[2024 年 9 月研究文章](https://openai.com/index/learning-to-reason-with-llms/)

同一篇文章还区分了研究结果所列的 o1 和当日开放的早期版本 o1-preview。研究文章的图中两者分别列柱。复述某个点值时，把图上的名字和日期一并写下。[按图核三个采样预算](../papers/o1-learning-to-reason)

## 四次都对，究竟在数什么？ {#four-clean-runs}

2024 年 12 月的发布文描述了使用更多计算来回答困难问题的 o1 pro mode。文中为 AIME 2024 并列给出两种判法。第一种考察一次提交；第二种规定同一道题的四次尝试都正确，该题才得分。下面的数是发布图上的准确率，单位为百分数。

| 模型或模式 | 单次提交 | 四次全对 |
| --- | ---: | ---: |
| o1-preview | 50 | 37 |
| o1 | 78 | 67 |
| o1 pro mode | 86 | 80 |

四次全对一栏里，前两根柱子的底层绘图数据为 36.7 和 66.7，页面把标签取整为 37 和 67。80 表示按这条规则通过的题占 80%。如果手里只有第一列的 86%，把它连续乘四次还不足以推出第二列：不同题难度可能不同，同一道题反复作答也可能总犯同一种错。原文没有给出这张图对应的逐题四次作答表。[2024 年 12 月原图和规则](https://openai.com/index/introducing-chatgpt-pro/)

可以用四道小题检验这个区别。甲、乙两题各答对四次，丙、丁各错四次。换一张记录，每题都答对两次、答错两次。两张记录都是十六次中对八次，但第一张有两道题四次全对，第二张一道也没有。“四次中至少对一次”又分别是两题和四题。用[四题四答练习](../papers/o1-learning-to-reason#four-ballots)逐格改变答案，可以看到究竟是哪一个分母在变。

## 允许 Python 后，评测合同也变了 {#python-on-aime}

到了 2025 年 4 月，o3 和 o4-mini 的发布文展示了另一种花费预算的方式。对于 AIME 2025，页面既有**不调用工具**的图，也有**允许使用 Python 解释器**的结果。无工具图把估计的推理成本放在横轴，分数放在纵轴。o3 和 o1 各有低、中、高三个设置；另一图把 o4-mini 与 o3-mini 放在一起。图上“高”是各自的设置标签，不提供两者使用相同数量 token 的证明。[无工具图与测试说明](https://openai.com/index/introducing-o3-and-o4-mini/)

允许 Python 时，作者给出的单次提交结果为 o3 的 98.4% 和 o4-mini 的 99.5%；八份候选取共识时，两者均为 100%。允许使用解释器，是在解题时多给一种可以执行的操作；共识投票，则是生成候选后决定交哪一个答案。两者改变的环节不同。这个 100% 针对指定题集与配置，更换题目或取消工具后，需要重新测量。[允许解释器的 AIME 2025 结果](https://openai.com/index/introducing-o3-and-o4-mini/)

当系统可以在两条回答路线中自动选择，就还要记录这道题被送往哪一路。[GPT‑5 首发系统的路由问题](./gpt5-routing)

## 怎样自己比较两种做法

选一组有标准答案的题，先固定题号、题面、答案格式和判分器。对每道题分别记录四件事：一次提交允许花多少预算，一共生成几份候选，是否准许使用工具，最后依据什么规则交卷。把生成、工具调用和选答的耗时分别保留，再汇总整道题的等待时间。若还要看四次全对，就把同一道题的四份原答都留下。

只想核算判分规则时，用[展牌答签的离线实验](../labs/card-ballots)即可。它保存了每个位置的答案及空签，可以检查“有正确候选”和“真的交对”之间的差距。若要比较真实模型的预算，沿[第 1110 节](../course/11-reinforcement/test-time-compute)的办法，另外记录样本数、输出长度、评分开销与实际硬件。这两种实验各自回答一个可检查的问题。
