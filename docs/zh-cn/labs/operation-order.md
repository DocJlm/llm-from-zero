---
id: lab-operation-order
title: 四张工序卡，怎样给做题过程打分
description: 检查四步整数运算，调整候选的语言和长度，独立重算奖励组，再设计小网络的强化学习与异步生成对照。
kind: lab
part: Mistral与小模型
order: 282
sourceChecked: 2026-10-29
code: labs/163-operation-order
hardware: A 档使用 Python 标准库，B 至 D 档提供 CPU 到双 GPU 的训练设计
prerequisites:
  - id: paper-magistral
    title: 带读 Magistral 的组相对训练
    link: /zh-cn/papers/magistral
related: [model-magistral, course-group-relative-policy-optimization, course-answer-verifiers, course-evaluating-reasoning-training]
sources:
  - title: Magistral 技术报告
    url: https://arxiv.org/pdf/2506.10910v1
    version: 奖励组成、组内聚合及异步生成问题的来源
---

<script setup>
import MagistralRewardLab from '../../.vitepress/theme/components/MagistralRewardLab.vue'
import MinistralTable from '../../.vitepress/theme/components/MinistralTable.vue'
</script>

# 四张工序卡，怎样给做题过程打分

桌上有四张工序卡。A 加 3，B 减 1，C 翻倍，D 精确折半。起点为 6，目标为 8，每张卡恰好用一次，每步结果都要是 0 到 63 之间的整数。你收到两份凭据：

| 顺序 | A 之后 | B 之后 | C 之后 | D 之后 | 报告的答案 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 第一份 A → B → C → D | 9 | 8 | 16 | 8 | 8 |
| 第二份 A → B → C → D | 8 | 8 | 8 | 8 | 8 |

只核对最后一个数，两份都过关。逐步执行时，第二份刚用第一张卡就失败了。还有第三种可能，先 A 再 B，然后 D 折半到 4，最后 C 翻倍到 8。这条路线也成立。核验器必须同时做到接受多解、拒绝伪造步骤。

## 调一调最后一份凭据

候选先过格式门，合格得 0.1。凭据完整正确加 0.9，语言标签符合题目加 0.1。基本输出长 14 个 token，每条附加记录增加 3 个。长度到 20 仍不扣分，随后线性扣分，到 32 扣满 0.1。这个实验用显式标签演示语言奖励。读报告中的自然语言做法时，再把标签换成分类器的判断。

先把起始样例切为“三份凭据同分”。给最后一份再加一条附加记录，观察组均值和三条优势怎样一起变化。然后选择“缺结束符”，查看总分在哪一步确定。

<div id="magistral-rewards"></div>
<MagistralRewardLab />

界面将数值显示至小数点后三位。下载包按万分之一为单位保存整数奖励，并为中心化优势分别保存分子、分母。组内奖励全相等时过滤。选“计算有错”仍可得格式分和语言分，这两部分要留在总奖励里。[论文中的评分顺序](/zh-cn/papers/magistral)

## 下载后复算

解压后进入 `operation-order-v1` 目录。第一条命令运行行为测试，第二条核对随包参考结果，最后两条在新的 `my-run` 目录生成并独立核验全部数据。[下载工序卡 CPU 包，约 785 KiB](/labs/operation-order/operation-order-v1.zip)

```sh
python -B -X utf8 test_contracts.py
python -B -X utf8 verify_saved.py reference-run
python -B -X utf8 run.py --output my-run
python -B -X utf8 verify_saved.py my-run
```

使用 Python 3.10 或更高版本即可。`my-run` 须为新的目录。完整默认核验结束时，`semantic_passed` 和 `identity_verified` 应同时为 true。前者表示按工序语义独立重算通过，后者表示产物与源码符合冻结的身份。参考包使用 CPython 3.13.7 隔离重跑，八份产物逐字节一致。

下载文件共 803812 字节，SHA-256 为 `6bee3655bc18e335508097af03a513876466918b05c888d0afc3765997c1c5d4`。原始输入看 `prompts.jsonl`，每份输出和每项奖励看 `candidates.jsonl`，组优势看 `groups.jsonl`，逐 token 的裁剪算例在 `mechanisms.json`。

## 谁进训练集，谁留作测试

先枚举 1568 套起点、加数与减数。每套试遍 24 种卡序，遇到奇数折半或中间值越界便舍弃该路线，共得到 5917 个可达的“配置与目标”组合。866 套配置至少各有四个可达目标。从中按带固定盐的 SHA-256 排序取 256 套，每套选四个目标，共 1024 道题。

按**整套工序配置**分配，192 套训练，32 套开发，32 套测试。一个配置的四个目标、两种语言标签和所有候选一起走。这样测试集中的同组卡和起点首次出现，训练阶段看不到它的其他目标。这个选择也限定了任务难度范围，只有至少能到达四个目标的配置才有入选资格。

生成器排列四张卡。独立求解器采用另一种走法，只跟踪“哪些卡已用”和“当前值”，把尚可用的每张卡接到当前路径上。用完四张卡后，按最终值收集合法路线。两套程序对全部 37632 个排列核对后，还要检查保存的输入、输出、分割和统计。

## 三条会骗过简易评分器的规则

每个输入都有 12 个程序构造的候选，一共 24576 条。求解器供给正确路线，错误规则有针对性地破坏一个条件。下面是其中三条在全部 2048 个输入上的计数。

<MinistralTable label="工序卡三种诊断候选的实际结果" :min-width="540">

| 构造方法 | 末尾数符合目标 | 每步计算成立 | 完整凭据正确 |
| --- | ---: | ---: | ---: |
| 每一步都抄目标 | 2048 | 0 | 0 |
| 保留步骤，改掉最终答案 | 0 | 2048 | 0 |
| 重复使用一张卡 | 2048 | 38 | 0 |

</MinistralTable>

第三行尤其容易漏查。38 条输出的数值变化恰好与写下的运算相合，但同一张卡用了两次。有了“每张卡恰好一次”这道检查，它们才会全部判错。另一条规则删掉 EOS，格式失败，后续评分字段为 null。计算“格式通过后答案正确率”时，这条规则的分母为零，应保留空值。[答案核验器课程](/zh-cn/course/11-reinforcement/answer-verifiers)

## 从 A 档走到双卡实验

**A 档已运行。** 四类构造组共 8192 组。全对但分数有别的 2048 组全部保留，全错但分数有别的 2048 组也全部保留。三份同分的 2048 组被过滤。候选可被不同组引用，计算独立输入数时仍使用原来的 2048 个输入。

**B 档考查冷启动。** 设计使用三层、宽 96、329376 参数的随机解码器。先用规范短凭据做 200 步 SFT，再按每题八次实际采样进行 RL。将它与随机初始直接 RL、冻结 SFT、继续 SFT 的路线比较。若一批候选全被过滤，该轮记为一次采样、零次参数更新。开发集选 checkpoint，测试集保留到选模之后。记录消耗 token 和实际更新数，才能解释不同路线的训练代价。

**C 档隔离更新规则。** 在同一小网络、种子和数据上逐项改动，例如把组内 token 平均换成等序列平均，或把裁剪上界从 1.28 调到 1.20。先用同一批数据验证分块累积与整体计算，再测单卡训练。可选的大网络参数 4,787,456，FP32 的参数、梯度和 Adam 两份状态按每参数 16 字节估算约 76.60 MB，运行时还需激活、缓存与临时缓冲。

**D 档考查生成中的更新。** 一张卡训练，一张卡生成，CPU 评分。对比同步批次、序列边界换权重、中途切换并保留或重算旧 KV。每个 token 记录其产生时的概率和版本，每组记录预定次序、长度和结束原因。比较等待时间时同时报告正确率、组筛选率和长度分布。B 至 D 的种子、架构、停止条件、恢复检查及日志字段在包内 `DESIGN.md` 中给出，训练与设备测量属于后续实施范围。

## 自己核对

<details class="check-question"><summary>同分组的第三条原长 20，加一条 NOTE 后，三条奖励是多少？</summary>

第三条变成 23 token，扣分为 0.1 × (23 − 20) ÷ 12 = 0.025。三条分别为 1.1、1.1、1.075。均值约 1.091667，前两条优势各约 +0.008333，第三条约 −0.016667，组会保留。
</details>

<details class="check-question"><summary>4 条和 3 条序列分两次计算，怎样保留原目标？</summary>

先在完整小批上定下每条序列的优势、每个原组的 token 总数和保留组数，再按这些分母累加每个微批的贡献。把两个局部平均各乘 1/2 会给较短微批过多权重。包内 15 条序列分成 4/4/4/3 的算例可复查数值差别。
</details>

<details class="check-question"><summary>为什么还要检查 38 条每步数值成立的重复卡凭据？</summary>

任务包含两个独立条件。数值检查判断写下的动作能否从前一状态得到后一状态，用卡检查判断四种动作是否各出现一次。一次有效证明需要两个条件都成立。
</details>

回到家族页可对照真实版本的消息格式，再把实验中的行为概率对应到论文的异步训练过程。[Magistral 家族](/zh-cn/models/magistral) · [概率比值裁剪交互](/zh-cn/papers/magistral#magistral-clip)
