# 两个通过率都能算回来，为什么仍要看评分程序的版本

2026-12-26。Datawhale [旅行助手扩展课的表格](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra12-旅行助手后训练实战.md#L369-L385)列出四候选重排后的两个数字。规划软指标通过率为 80.6%，重算预算软指标通过率为 68.2%。回看同一课[指标分解图](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra12-旅行助手后训练实战.md#L335-L339)，规划通过似乎已经要求重算预算贴合。要是第一列要求更多，为何反而有更多人过关？

## 先按分组复算

沿课程所引项目找到[四候选评估记录](https://github.com/nameless0120/helloagents-trip-planner/blob/62f67a6a0c7ebab8a622aad3eca2805aa35ad9ea/training/docs/后训练产物/04_Rerank阶段/02_DPO多候选Rerank最终选择/报告/评估记录.md#L13-L38)。记录把普通题和难题分开，分别列 200 和 300 条。假设两列每一组都用全部题作分母，且每题只算一次，可以由表中的百分比反推下面的分子。

| 表中列名 | 普通题 | 难题 | 合起来 |
| --- | ---: | ---: | ---: |
| planner soft | 200 × 86% = 172 | 300 × 77% = 231 | 403 ÷ 500 = 80.6% |
| recomputed budget soft | 200 × 79% = 158 | 300 × 61% = 183 | 341 ÷ 500 = 68.2% |

直接平均 86 和 77 会得到 81.5，给两组同样的权重。逐题合并时，题多的组占比更高。上面反推的计数只验证表内算术，无法替代历史逐题结果。两列相减是 62，也不能直接说有 62 份计划因为哪条规则而掉分。要这样判断，至少得对齐每个请求的两份判定。

## 相邻的两次提交

检查同一个项目的两个 Git 目录。第二次提交的唯一父提交就是第一次。两份目录里的评估记录和汇总程序各自逐字节相同，规则文件发生了变化。

| 提交时间，UTC | 对应的文件与观察 |
| --- | --- |
| 2026-05-22 09:52:32 | [首次出现这份评估记录的目录](https://github.com/nameless0120/helloagents-trip-planner/blob/62f67a6a0c7ebab8a622aad3eca2805aa35ad9ea/training/docs/后训练产物/04_Rerank阶段/02_DPO多候选Rerank最终选择/报告/评估记录.md)里，[评分程序](https://github.com/nameless0120/helloagents-trip-planner/blob/62f67a6a0c7ebab8a622aad3eca2805aa35ad9ea/training/scripts/eval/eval_rule_metrics.py#L406-L457)已有普通软通过和重算预算软通过两个字段。二者都要求硬通过、景点和餐饮多样性。最后分别看预算偏好与重算预算贴合。此文件没有 `planner_soft_pass`。 |
| 2026-05-22 11:54:35 | [下一份评分程序](https://github.com/nameless0120/helloagents-trip-planner/blob/a8150d5c5a1442d18b93acd71639557f5599105e/training/scripts/eval/eval_rule_metrics.py#L406-L464)另有 `planner_soft_pass`。它包含重算预算软通过所需的全部条件，还检查餐饮金额尺度与重算后的用户预算约束。 |
| 本轮固定的较晚版本 | [3535587c4 的规则](https://github.com/nameless0120/helloagents-trip-planner/blob/3535587c4b8c570f814b1eef77b91e34621ba3bd/training/scripts/eval/eval_rule_metrics.py#L405-L441)仍有上述三组软条件。这里只对照了有关列表和判定表达式。 |

第一份目录的[报告生成程序](https://github.com/nameless0120/helloagents-trip-planner/blob/62f67a6a0c7ebab8a622aad3eca2805aa35ad9ea/training/scripts/planner/eval/generate_full_report.py#L44-L52)列出了普通软通过与重算预算软通过。该处没有写明评估记录里的英文标题究竟对应哪个原始字段。文件所在提交的时间也不证明评测时运行了该提交。故不能倒推“旧表肯定用了普通软通过”，同样不能拿后来新增的字段直接解释旧表。

## 怎样检查包含关系

把硬通过和六项条件各当成一个独立开关，枚举 128 种组合。只复算逻辑关系，未运行上游程序。

- 比较原有两种条件，普通软通过而重算未过的组合有 4 种，反过来也有 4 种。
- 比较后来增加的规划条件与重算条件，规划通过而重算未过的组合为 0 种，反过来有 6 种。
- 这些次数只刻画布尔关系。独立开关未必都能由真实行程产生，不能据此估计模型表现。

只要同一批行、同一分母、同一版新规则都成立，第一列便不应高于第二列。还有一个容易忽略的细节。[汇总函数](https://github.com/nameless0120/helloagents-trip-planner/blob/a8150d5c5a1442d18b93acd71639557f5599105e/training/scripts/eval/eval_rule_metrics.py#L925-L932)按字段是否存在选行。设两条手写记录的宽条件一真一假，窄条件只在第一条有值且为真。对有值的行分别计数，就得到宽条件 1/2、窄条件 1/1。这个例子说明要把每列的分母一起查，未证明原报告实际缺字段。

原评估记录列出了输出目录。本轮固定的上游文件树中没有找到能逐条对回这次运行的完整打分输出。因此只确认列名、记录、条件和分组算术之间的差异，保留运行版本、缺失值和字段映射的疑问。参照本书[比较分数时的样本和不确定性](../../docs/zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores.md)。

## 阅读与可复核范围

[本轮逐图记录](hello-agents-metric-versions-20261226.jsonl)记录[扩展章第十课](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra10-Agent自进化.md)的 16 个位置和第十二课的 15 个位置。原表 2317 为离线渲染的 SVG。另核第十课分项合计、[全参对照表](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra12-旅行助手后训练实战.md#L240-L250)的七个差值以及[外部参照](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter/Extra12-旅行助手后训练实战.md#L389-L405)的五对数值。外部模型评估版本不同，未作为统一排名。图表均为上游示例，未训练模型或调用外部服务进行评测。

[程序](hello-agents-metric-versions-20261226.py)接[上轮图像复核](hello-agents-context-20261226.md)。固定目录、文件标识、长度、摘要和复算结果在[清单](../manifests/hello-agents-metric-versions-20261226.json)。本轮读了上述评分条件、指标汇总和比较记录的对应部分，未通读外部项目。上游通过 GitHub 公开的提交、树和文件对象接口读取，源码只存仓库外。复查使用本地应用数据目录中 `llm-from-zero/.references/trip-evaluation-20261226` 的 heads.json、tree.json 和按文件对象号保存的原件，并沿用前一表的课程与预览目录。执行 `python -B -X utf8 research/reading/hello-agents-metric-versions-20261226.py`。两次清单相同。

Datawhale [项目说明](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/README.md)标 CC BY-NC-SA 4.0。未在所查旅行助手项目固定文件树中定位到独立 LICENSE 文件，未复制其源码和图片。本次复查的 31 个位置已经登记过。相邻提交的字段比较补充[原有的包含关系检查](hello-agents-travel-20261214.md)。

统计范围见[六批复查与原 79 表的逐行对照](systems-media-repeat-20261226.md)。本批清单的 progress 从原第 68 表起算，只用于还原复查过程。
