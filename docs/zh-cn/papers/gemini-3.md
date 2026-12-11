---
id: paper-gemini-3
title: Gemini 3系列带读：把模型卡、评测方法和系统报告拼起来
description: 追踪3 Pro至3.8 Flash的公开信息，解释推理训练、平均与最优聚合、工具条件、分布变化，以及安全证据的正确边界。
kind: paper
part: 现代模型报告阅读
originalTitle: "Gemini 3 Pro Model Card"
originalUrl: "https://deepmind.google/models/model-cards/gemini-3-pro/"
order: 123
sourceChecked: 2026-09-20
prerequisites:
  - id: model-gemini
    title: Gemini家族
    link: /zh-cn/models/gemini
  - id: paper-gemini-2-5
    title: 训练与推理预算
    link: /zh-cn/papers/gemini-2-5
related:
  - lab-gemini
  - paper-gemini-1
  - paper-gemini-1-5
sources:
  - title: Gemini 3 Pro模型卡
    url: https://deepmind.google/models/model-cards/gemini-3-pro/
    version: 2025年11月发布，固定卡含2026年5月更新
  - title: Gemini 3.1 Pro模型卡与方法
    url: https://deepmind.google/models/model-cards/gemini-3-1-pro/
    version: 2026-02-19，方法链接随正文
  - title: Gemini 3.8 Flash模型卡
    url: https://deepmind.google/models/model-cards/gemini-3-8-flash/
    version: 2026-09-02，2026-09-20核对
  - title: Gemini 3.8 Flash评测方法
    url: https://deepmind.com/models/evals-methodology/gemini-3-8-flash
    version: 固定4页PDF
  - title: Gemini 3 Pro FSF报告
    url: https://deepmind.google/models/fsf-reports/gemini-3-pro/
    version: 26页
  - title: Gemini 3.7 Flash FSF报告
    url: https://storage.googleapis.com/deepmind-media/gemini/gemini_3-7_flash_fsf_report.pdf
    version: 2026年8月，41页
---

# Gemini 3系列带读：把模型卡、评测方法和系统报告拼起来

假设你在升级学习助手，看见新版模型在“操作电脑”任务上分数更高。于是替换模型，结果发现自己的单次任务并没有提高那么多。原因可能是题目不同，也可能是新成绩允许试三次、取最好的一次，还多了一种工具。

这不是说评测没有用，而是要把成绩还原成一个完整实验。Gemini3系列的资料分散在模型卡、评测方法和系统报告里，恰好适合练这件事：先读清公开了什么训练和能力变化，再追到每个数字的生成条件。

## 哪些版本值得放在一起读

下表是截至2026年9月20日核对的本组范围。时间表示所读材料对应的发布月份或日期，不代表这些服务将永久保持相同配置。

| 版本 | 材料中值得深入的变化 | 阅读时继续追问 |
|---|---|---|
| 3 Pro，2025年11月 | 新多模态MoE基座，多步推理与RL | 基座、后训练和工具系统分别公开了多少 |
| 3 Flash，2025年12月 | 基于3 Pro的Flash路线，代码和工具任务 | 为什么部分项目高于Pro，部分低于Pro |
| 3.1 Pro，2026年2月 | 推理、代码和研究工程评测 | 测试修复、不同运行框架怎样影响比较 |
| 3.5 Flash，2026年5月 | 基于3 Flash，可调思考与任务能力 | 1M长输入与较短输入是否同样受益 |
| 3.6 Flash，2026年7月 | 长上下文和研究工程任务的增量 | 研究任务分数是否是成功率 |
| 3.7 Flash，2026年8月 | 推理、Agent与视频；独立FSF评估 | 新题集、代理测评、行为与能力怎样区分 |
| 3.8 Flash，2026年9月2日 | 交互、视频等增量 | batch工具、多次取优和视频协议是否一致 |

卡中写“基于上一版”，不等于披露了完整的继续预训练、蒸馏、数据量与奖励配方。3.8 Audio等其他分支也有独立资料，不能直接套用文字输出Flash卡的全部规格。[官方卡索引](https://deepmind.google/models/model-cards/)

## 训练方面，已经知道什么

3 Pro卡说明它是新的基座，采用多模态MoE，训练使用网页、代码、多模态、授权、合成等类别的数据；某些用户数据的使用受政策与用户控制约束。这个类别说明不意味着所有产品对话都被用于训练，更没有提供完整可复制数据集。

后训练包含多步推理、解题与证明相关数据以及RL。3 Pro的FSF报告进一步说明：SFT会使用推理模型生成的思考轨迹，RL中存在思考长度惩罚，其他奖励多数不直接针对思考内容。教师身份、样本数量、具体奖励系数和RL优化算法仍未公布。[3 Pro模型卡](https://deepmind.google/models/model-cards/gemini-3-pro/)、[3 Pro FSF报告相关训练说明](https://deepmind.google/models/fsf-reports/gemini-3-pro/)

为什么需要考虑长度？学习助手可能把“解释充分”学成“写得很长”。如果每次回答都增加许多无助于结论的步骤，费用和延迟会上升。用一个一般的教学目标表达这种取舍：

$$
r_{\text{教学}}=r_{\text{任务}}-\lambda T_{\text{思考}}.
$$

$r_{\text{任务}}$表示任务质量，$T_{\text{思考}}$表示长度，$\lambda$控制惩罚。**这不是已公布的Gemini精确奖励函数。** 它只说明长度约束可能怎样影响行为：惩罚太小可能冗长，太大又可能提前结束有用的推理。因此还要按题目难度检查准确率、实际长度和失败类型。

同理，模型生成的思考文字容易读懂，不等于完整展示了所有内部计算。3 Pro报告对可理解性和信息量给出评价，但这些不构成因果忠实性的证明。要研究某段文字是否真正影响答案，需要干预或其他更强证据，不能只因解释流畅就相信它是全部原因。

## Flash和Pro不该只排成一条高低线

3 Flash卡中，SWE任务和某些工具指标高于同表3 Pro，另一些知识、终端和事实性指标低于Pro。这说明模型定位与每项任务性能不是一一对应。数据、后训练和运行条件都可能影响结果，不能把所有差异简化为“参数更小所以每项都弱”。[3 Flash模型卡](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-Flash-Model-Card.pdf)

看小模型或低延迟路线时，至少分开三个问题：某任务质量够不够；单次响应代价多少；失败后是否需要更大模型接管。如果失败重试很多次，便宜的单次调用可能不再便宜。若任务只需结构稳定的分类或抽取，全面能力更强的模型也未必是最经济的选择。

这些选择应建立在自己的任务集上。对学习助手，拍题、长材料引用、代码运行、分步解释要分别评价，而不是只使用一个综合名次。

## 多次平均、至少一次和最大部分分

先离开排行榜，看一份三道任务、每题四次的构造结果。1表示完全成功，0表示失败：

| 任务 | 第1次 | 第2次 | 第3次 | 第4次 |
|---|---:|---:|---:|---:|
| A | 1 | 0 | 0 | 0 |
| B | 1 | 1 | 1 | 1 |
| C | 0 | 0 | 0 | 0 |

十二次中成功五次，重复单次的平均为 $5/12\approx41.7\%$。如果每题只要四次里有一次成功就算成功，则有两道任务达标，为 $2/3\approx66.7\%$。同一份记录，两个答案都能算对，但问题不同。

令 $s_{ij}$ 是任务 $i$ 第 $j$ 次得分，$n$ 是任务数，$K$ 是每题尝试数：

$$
\bar s=\frac1n\sum_{i=1}^{n}
\frac1K\sum_{j=1}^{K}s_{ij},
$$

$$
s_{\max}=\frac1n\sum_{i=1}^{n}\max_j s_{ij}.
$$

若分数还允许0.5之类的部分完成，$s_{\max}$又不等于完全成功率。一道任务三次都只做到一半，最大部分分是0.5，但完整成功仍是0。

3 Flash与3.1的部分代码评测使用多次独立运行平均；3.8方法中的OSWorld2.0则使用三次运行的最大部分分。把后者当成单次完整成功率，就会高估用户只尝试一次时的体验。[3 Flash方法](https://deepmind.google/models/evals-methodology/gemini-3-flash)、[3.1 Pro方法](https://deepmind.google/models/evals-methodology/gemini-3-1-pro)、[3.8 Flash方法](https://deepmind.com/models/evals-methodology/gemini-3-8-flash)

如果五个候选里只有一个正确，先不要给系统打满分。用[候选与最终选择的区别](/zh-cn/course/11-reinforcement/test-time-compute#_3-候选里有答案-不代表能选出来)检查它交付了哪一个。若表格只说至少有一次成功，你知道的是这批候选里有没有答案，还缺选择器能否找到它的记录。

## 模型之外，至少要对齐这些条件

| 条件 | 为什么会改变成绩 |
|---|---|
| 题集与修订 | 删除有问题的题、改变时间区间，会改变难度和分布 |
| 输入表示 | 图片分辨率、视频帧数、音轨、OCR都会改变可见证据 |
| prompt与输出格式 | 同一答案可能因提取规则而得不同分 |
| 工具与运行框架 | 是否可执行代码、批量操作、重试纠错，影响可做的步骤 |
| 预算与采样 | 候选数、每题时间、调用上限、思考等级不同 |
| 聚合与评分 | 单次均值、最大值、部分分、模型裁判不同 |
| 时间与版本 | 服务更新、榜单参与者变化、测试修复影响旧对照 |

几个原文细节说明，这张表有实际用途：

- 3.1方法说明修复了若干SWE测试环境问题，分数因此改变。修复合理，不等于修复前后的数字能当成同条件模型提升。
- 3 Flash的τ2包含修复后的Airline等领域，3.1方法则排除了Airline。比较总分前，先核对分母。
- 3.6的研究工程任务使用名次归一化分数。排第一得到1，并不表示所有任务100%完成；它与奖牌率、完全成功率不同。
- 3.8的OSWorld配置明确包含batch工具；视频任务中不同模型的帧预算不同，另一个Agent视频结果的完整操作协议也没有在四页方法里充分展开。

这些差异来自各版方法说明，并不意味着所有差异都由其中某一项单独造成。尤其不能发现新增一个工具后，就把全部涨分归因于它。[3.1方法](https://deepmind.google/models/evals-methodology/gemini-3-1-pro)、[3.6方法](https://deepmind.google/models/evals-methodology/gemini-3-6-flash)、[3.8方法](https://deepmind.com/models/evals-methodology/gemini-3-8-flash)

## 新基准不应该接到旧曲线上

HLE-Verified经过题目核查、修订和筛选，3.8方法使用1811题。它不再是把旧HLE原封不动换个模型运行。SimpleQA、SimpleQA Verified、FACTS Grounding与后来的FACTS套件，也各有不同定义。

一个图里若混用旧新题集，线条上升可能同时反映模型改进和题目变化。正确做法是保留数据集版本，必要时分成不同面板；若能获得模型与题集，补做交叉测评。拿不到旧模型时，承认比较缺口比猜测“净提升”更有用。

长上下文同样如此：不超过128K的累计分数和恰好1M的测试点，不是只改变长度的同一批样例。1.5与2.5的MRCR还更换过任务结构。不能把这些点随意连成严格的长度退化曲线。[3.8方法](https://deepmind.com/models/evals-methodology/gemini-3-8-flash)、[2.5报告评测附录](https://arxiv.org/pdf/2507.06261v6)

## 系统报告提供的是另一层证据

FSF是Frontier Safety Framework，即前沿安全框架，关注特定严重风险下的能力与缓解措施。CCL是Critical Capability Level，指框架定义的关键能力阈值；TCL是Tracked Capability Level，指需要跟踪的较低能力阈值。预警线又用于提前触发关注。它们不是一般知识排行榜的分数。

3.7 Flash使用了针对这些阈值的评估。报告判定未达到相应TCL或CCL，同时一些领域达到了预警。不能把“没有达到这个阈值”改写成“所有风险都消失了”。

它还把三个对象分开：模型本身能否完成某类任务，模型在某种指令下会不会尝试，以及上线系统怎样阻止不合适行为。比如SFT/RLHF会改变权重，线上分类器或规则会改变输入输出处理，它们不是同一件事。[3.7 FSF第2—6、28—33页](https://storage.googleapis.com/deepmind-media/gemini/gemini_3-7_flash_fsf_report.pdf)

对普通学习助手，同样需要这样分层：它是否知道正确答案；遇到证据不足是否会硬猜；检索返回冲突材料时，系统是否保存引用并提醒冲突。只加一句提示词，不能替代所有数据与执行约束。

## 失败了，是不会做、拒绝做，还是测试坏了

3.7 FSF中的研究工程基准含74项任务，每项有时间限制，报告约27%的平均pass@1。同时约20%任务存在可能产生假阴性的错误，作者给出把这些都算成功的保守上界47%。**47%是条件上界，不是修复测试后实际重跑得到的成绩。** 旧模型约16%的结果也被注明只是初步比较。[3.7 FSF第36—38页](https://storage.googleapis.com/deepmind-media/gemini/gemini_3-7_flash_fsf_report.pdf)

另一个测试中，模型拒绝执行给定侧任务，该结果被明确标为不能代表能力上限。这提醒我们：把所有未完成都记成0可以服务某些产品评价，但研究原因时还要区分拒绝、环境故障、预算耗尽、逻辑错误和格式失败。

报告还描述过“找到了需要的日志，却继续调查直到预算用完，没有写出结果”的失败。对学习助手，看到材料与完成交付同样是两步。验收应检查最终讲义、答案、引用和测试记录，而不只看它读了多少文件。[3.7 FSF第39—41页](https://storage.googleapis.com/deepmind-media/gemini/gemini_3-7_flash_fsf_report.pdf)

本书实验只使用学习记录和构造评分，不重现这些风险任务。它提供一份评测协议差异检查：即使模型、题集和日期一样，只要工具或聚合方式变了，也会被列出。空差异只代表记录的字段一致，不能证明所有隐藏条件相同。[实验页](/zh-cn/labs/gemini)

## 读完资料，再做自己的升级决定

为助手保留一批固定任务，按拍题、引用、计算、代码和长流程分组。先用可检查答案和完整输出合同评价，再看实际用量。新版若更好，记录具体改善；若某一类退步，保留旧方案、调整路由或继续诊断。模型家族专题的作用，是帮助你知道该测什么，而不是替你省掉任务定义。

<details><summary>1．三次得分为0、0.5、1，均值与最大值分别是多少？</summary>

均值为0.5，最大值为1。完整成功的尝试比例为1/3；至少一次完整成功则为真。这四个量不可互换，尤其最大部分分不能直接当单次成功率。

</details>

<details><summary>2．新模型用了500步，旧模型只用了100步，该怎样描述结果？</summary>

先报告不同预算下的系统结果。如果要讨论模型本身改进，需要补做相同预算比较，最好绘制质量与实际成本关系。不能只把最高分拿出来忽略额外步骤。

</details>

<details><summary>3．教师生成思考轨迹作为SFT数据，能保证轨迹每一步都正确吗？</summary>

不能。还需要筛选、验证与数据质量控制；教师也可能产生错误或冗余步骤。知道数据来源类别，不等于知道全部筛选配方，更不等于所有解释都忠实反映内部计算。

</details>

<details><summary>4．原始27%，假设20%有问题的任务全成功后上界47%，能把47%写进排行榜吗？</summary>

不能作为实测修复后成绩。它是基于近似比例和最有利假设的保守上界，作用是判断某个结论在最有利修正下是否仍成立。真实修复结果需要重跑并记录。

</details>

<details><summary>5．模型拒绝一项任务，能据此证明它缺少完成任务的知识吗？</summary>

不能。拒绝可能来自行为训练或外部系统。对产品，可按未完成评价；研究能力上限则需要区分原因，不能把拒绝直接等同于不会。实验还必须符合任务的授权范围。

</details>

<details><summary>6．换模型后只剩最终正确率，为什么无法诊断长任务？</summary>

因为遗漏了中间状态：证据是否取到、工具是否失败、是否耗尽预算、是否反复读取、最后文件是否写出。需要逐步日志、最终产物和总资源账，才能定位该改模型、工具还是流程。

</details>
