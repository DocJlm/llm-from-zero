---
id: paper-devstral-agents
title: 带读 Devstral，234 道题是怎样修好的
description: 沿着原报告三张表，复算 812 次尝试和 500 道题的分母，对照公开代码找出哪一份补丁会交付。
kind: paper
part: 软件工程代理与评测
originalTitle: "Devstral: Fine-tuning Language Models for Coding Agent Applications"
originalUrl: https://arxiv.org/abs/2509.25193v1
order: 290
sourceChecked: 2026-11-08
prerequisites:
  - id: course-agent-control-loop
    title: 多走几步以后，怎样让过程停得下来
    link: /zh-cn/course/15-applications/agent-control-loop
related: [model-devstral, lab-repair-submissions, course-agent-control-loop]
sources:
  - title: Devstral 技术报告
    url: https://arxiv.org/pdf/2509.25193v1
    version: v1，图 1–4、表 1–3
  - title: OpenHands 推理驱动
    url: https://github.com/OpenHands/OpenHands/blob/dc8fc45e94e32498b026a6b6ea91aa0dcb2aa689/evaluation/benchmarks/swe_bench/run_infer.py
    version: 报告指定提交 dc8fc45
  - title: SWE-bench Verified 提交记录
    url: https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified
    version: 固定 40f164d
---

<script setup>
import RepairWeights from '../../.vitepress/theme/components/RepairWeights.vue'
</script>

# 带读 Devstral，234 道题是怎样修好的

一组同学领到 500 张维修单。第一次每张都处理，第二次只重做其中 191 张，第三次又重做 121 张。最后说“修好了 46.8%”。分母该是维修单数，还是工作次数？两者相差 312。这正是读 Devstral 报告表 3 时需要追踪的两个单位。[原文第 6 页](https://arxiv.org/pdf/2509.25193v1#page=6)

## 一条训练样本可以有好几个来回

报告第 2 节从整条轨迹判断修复质量。代理在 SWE-Gym 环境里用 OpenHands CodeAct 执行动作，观察命令输出并继续编辑，最后运行测试判断改动。先用通过第一层启发式筛选的轨迹训练，再用更严格筛过的轨迹微调，然后用更新后的模型采集新轨迹并做策略优化。这样，同样一条“打开某文件”的动作会连同它之前看到了什么、之后发生了什么一起出现。报告没有给出每道筛选的阈值、全部样本量或足以重建训练的超参数。[原文第 2 页](https://arxiv.org/pdf/2509.25193v1#page=2)

训练环境和最终考试要分清。论文的主要评测使用 SWE-bench Verified；OpenHands 在评测时提供 shell 和文件编辑，关闭了网页浏览，也没有用多候选投票。图 1 的开放模型共用工具环境。图 2 汇集了不同工具环境的公开成绩，其中 46.8% 与 23.6% 的差为 23.2 个百分点。若要知道换掉工具环境会造成多大改变，还需要同一模型、相同题集和预算下的成对实验。[图 1、图 2](https://arxiv.org/pdf/2509.25193v1#page=3)

## 表 3 每一行都要除以 500

| 轮次 | 本轮实际尝试的题 | 截至该轮修好的题 | 修复率 |
| --- | ---: | ---: | ---: |
| 第一轮 | 500 | 215 | 43.0% |
| 第二轮 | 191 | 229 | 45.8% |
| 第三轮 | 121 | 234 | 46.8% |

后两轮合计增加 312 次尝试，修好的题数净增 19。把 234 除以 812，会把多做的工作误算成新题。把 19 除以 312 可以描述这组设置下每次额外尝试平均增加多少净修复，但其中有重复题，也可能有原本正确、后来改错的补丁，不能解读为每次重试的独立成功概率。表 3 没有逐轮公布所有题号的进出关系。[表 3](https://arxiv.org/pdf/2509.25193v1#page=6)

## 工具还没看隐藏测试，怎样决定重试

把固定版本的推理驱动和结束判定放在一起读。打开迭代评测后，最多尝试三次。规则往回找最后一次**动作**，因为动作后面可能还有工具返回的观察。补丁非空、最后动作宣布结束，就可以停止尝试。要交付补丁时，从后往前寻找本题最后一份非空改动。如果三轮都没留下改动，上游汇总文件里可能没有这道题，计算总体修复率时仍要把它接回原始题集。[推理驱动](https://github.com/OpenHands/OpenHands/blob/dc8fc45e94e32498b026a6b6ea91aa0dcb2aa689/evaluation/benchmarks/swe_bench/run_infer.py#L814-L949) · [结束判断](https://github.com/OpenHands/OpenHands/blob/dc8fc45e94e32498b026a6b6ea91aa0dcb2aa689/openhands/critic/finish_critic.py)

考虑三次尝试。第一份修好了问题但没有宣布结束，第二份把代码改坏，第三次没有改动。按这个聚合规则会交第二份。只有事后翻查候选测试结果，才知道第一份曾经正确。[用票号排序重放三次尝试](/zh-cn/labs/repair-submissions)

五月公开提交与论文报相同的 234/500，也引用相同 OpenHands 提交号。但提交 README 勾选单次尝试，元数据同样写 attempts=1；论文的表 3 明列三轮。现有记录足以分别引用两处数字，不能据此确认它们来自完全相同的一批轨迹。[五月提交原记录](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20250520_openhands_devstral_small)

用本书的六张维修单核一次。只看第一份补丁，有 2 道通过。按结束动作和非空改动选择，实际交出的补丁有 3 道通过。回头检查这套流程真正走过的 13 次尝试，有 4 道题曾经做对。如果连提前结束后没用到的备选也翻出来，才会数到 5 道。后两个数都用到了选补丁时看不到的结果。[下载并复算六题](/zh-cn/labs/repair-submissions)

## 表 1 和表 2 改了不同的旋钮

表 1 改每轮步数上限。30 步时为 36.8%，50 和 100 步都是 46.8%。步数多了给代理更多搜索和编辑机会，却未必增加净修复。两组分数一样也不能说明修好的是同一批题。作者在本节把温度记为 0，同时引用的重试协议会将后续尝试温度升为 0.1。要复跑这项实验，应记录每轮生效的温度。[表 1](https://arxiv.org/pdf/2509.25193v1#page=4)

表 2 统一最多 100 步，关闭迭代协议，改变采样温度，并计算给定多份候选时至少有一份成功的比例。温度 0.4 下，给一份为 42.4%，给四份为 62.2%。后一个数字回答“手头四份里有没有能用的”，若只能交一份，仍需写清怎样选择。[表 2 和图 3](https://arxiv.org/pdf/2509.25193v1#page=5)

## 为什么还要拿到题号

十二月两份 mini-SWE-agent 提交都有同样 500 个题号。把两份结果按题号相连，可得共同通过 210、大版独过 59、小版独过 72、共同失败 159。于是大版通过 269，小版 282。再换一种分母，每个仓库先算通过比例，然后让 12 个仓库等权，大版约 54.595%，小版约 52.611%。原题集中 Django 有 231 题，Flask 仅 1 题。前一种加权回答“均匀抽一道已有题”，后一种回答“先均匀抽仓库，再在该仓库里抽题”。二者都可以算，读者需要知道问题变了。[固定题集](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/c104f840cc67f8b6eec6f759ebc8b2693d585d4a) · [十二月的两份提交](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified)

把同样的四格用到[两份 Claude 4 提交](../models/claude-repairs#pair)，再取两边解决名单的并集。若上线时只能选一份补丁，怎样判断这个并集能否达到？

### 两道题怎么会改变五百道题的排名 {#sampling-unit}

下面只看十二月的两份提交。先保持全部仓库，展开题数表，找出 `mwaskom/seaborn`。它有两道题，大版修好一道，小版两道都没修好。如果每道题各占一票，这个仓库给大版带来的领先只有 $1/500$，即 0.2 个百分点。如果先抽仓库，再从抽中的仓库里抽题，这个仓库的贡献变成 $\frac{1}{12}\times\frac{1}{2}$，约 4.167 个百分点。

<RepairWeights />

点“去掉 seaborn”。余下 498 题，大版通过 268 题，小版通过 282 题。按 11 个仓库等权，小版这次也领先。再换成去掉只有一道题的 `pallets/flask`。两版都做对过那一道，去掉它会改变两个平均分，却不会改变谁领先。**小仓库的题少，两版在那里的分差有多大同样重要。**

这项操作用来查结论对题集的敏感程度。要报告正式成绩，应事先约定用哪些仓库、怎样加权，并保留所有约定的题。回看 [Codestral Embed 的六类任务](/zh-cn/papers/codestral-embed)，可以试着把“仓库”换成“类别”，把“题”换成“基准”。

## 读完用数字检查

<details class="check-question"><summary>第二轮的 45.8% 能不能乘以 191 来求本轮修好的题？</summary>

不能。45.8% 对应 229/500，是截至第二轮的累计表现。与第一轮相比，已修好的总数净增 14。

</details>

<details class="check-question"><summary>如果能从十二月两版的补丁中事后选一份通过的，最多覆盖多少题？</summary>

210 + 59 + 72 = 341 题，即 68.2%。这样算用了每份候选的最终判定，并没有给出部署时可用的选法。

</details>

<details class="check-question"><summary>图 4 中某些横坐标写着问号，可以从成绩反推参数量吗？</summary>

图中给出了成绩，没有给这些模型的规模。训练数据、模型结构和工具环境都可能影响纵坐标。[图 4](https://arxiv.org/pdf/2509.25193v1#page=7)

</details>

将版本、工具和题号一起放回[Devstral 家族专题](/zh-cn/models/devstral)，可以看到这些不同的统计怎样落到一个真实程序错误上。
