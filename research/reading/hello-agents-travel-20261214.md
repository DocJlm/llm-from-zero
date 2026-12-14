# 规划通过的方案，能比满足必要条件的还多吗

[Hello-Agents 的旅行助手专题](https://github.com/datawhalechina/hello-agents/tree/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Extra-Chapter)有两张可以相互核对的图。一张把规划通过拆成多个条件，另一张列出几个通过率。我沿着它链接的[原始项目](https://github.com/nameless0120/helloagents-trip-planner/tree/3535587c4b8c570f814b1eef77b91e34621ba3bd)检查。15 幅配图逐一与原项目固定树的同名文件比较，Git 对象全部相同。

## 先把百分数换回集合

[评分函数](https://github.com/nameless0120/helloagents-trip-planner/blob/3535587c4b8c570f814b1eef77b91e34621ba3bd/training/scripts/eval/eval_rule_metrics.py#L405-L441)第 410–441 行中，重算预算软通过要求硬通过、景点不重复、餐饮不重复、重算预算贴合。规划软通过又多了餐费尺度和重算后的用户预算约束。对同一条有这些字段的记录，可以从严向宽逐层推出

`planner_soft_pass ⇒ dpo_soft_recomputed_budget_pass ⇒ recomputed_budget_fit_ok`。

抽出固定版本的两组字段和合取表达式，让硬通过和五个条件各取真或假。64 组中依次有 1、4、32 组通过，逐行包含关系全部成立。这些数字只用于检验布尔逻辑。

再看[四候选评估记录](https://github.com/nameless0120/helloagents-trip-planner/blob/3535587c4b8c570f814b1eef77b91e34621ba3bd/training/docs/%E5%90%8E%E8%AE%AD%E7%BB%83%E4%BA%A7%E7%89%A9/04_Rerank%E9%98%B6%E6%AE%B5/02_DPO%E5%A4%9A%E5%80%99%E9%80%89Rerank%E6%9C%80%E7%BB%88%E9%80%89%E6%8B%A9/%E6%8A%A5%E5%91%8A/%E8%AF%84%E4%BC%B0%E8%AE%B0%E5%BD%95.md#L20-L38)中的汇总。下表按上述顺序列出。最后一栏只演算假定三列都以 500 为分母时会得到的数量。

| 四候选版本 | 规划软通过 | 重算预算软通过 | 重算预算贴合 | 假设分母为 500 |
| --- | ---: | ---: | ---: | --- |
| ckpt64 | 80.6% | 68.2% | 73.4% | 403、341、367 |
| ckpt138 | 79.0% | 65.4% | 71.0% | 395、327、355 |

按这个解释，子集反而分别多出 62、68 条，无法同时满足公开的合取规则。另一个计算有一致的结果，ckpt64 的标准组 86% 乘 200 加上困难组 77% 乘 300，得到 403。它解释了第一列合并值，不能消除三列之间的问题。

**缺失字段有何影响？** [汇总代码](https://github.com/nameless0120/helloagents-trip-planner/blob/3535587c4b8c570f814b1eef77b91e34621ba3bd/training/scripts/eval/eval_rule_metrics.py#L893-L909)只统计实际含有该字段的行。用一条三项全过、一条只含后两项且均失败、一条只含末项且失败的自造输入重放，得到 1/1、1/2、1/3。分母不同时不能直接比较百分数。不过公开函数 57–66 行的两处提前返回发生在这三个字段赋值之前。在这条路径中会一起缺失，不能用这个例子直接解释旧表。

仍缺历史逐条结果、当时的指标实现和各列分母。未确定旧报告的简写与当前字段一一对应，也未认定是哪一方有误。外部 MiMo 对照另有评测路径和输出长度差异，不能据此给模型排名。可用于[检索与回答评估](../../docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md)中讨论分母、选择和可比性。

## 冻结输入还要说明去重键

独立检查原项目两份请求清单和摘要。标准组 200 行，困难组 300 行，所有 ID 唯一。分别比较同组和跨组的 JSON，忽略对象字段次序，保留数组次序。以下行号从 1 起算。

- 只去掉 request_id，标准组仍有 200 种。困难组有 298 种，125 与 234、154 与 231 的其他字段分别相同。
- 再去掉 control_spec、request_source 和 date_bucket，困难组有 297 种，还会合并 24 和 174。两种键都没找到标准与困难组之间的完全相同项。

这是两种独立比较，未推断训练集泄漏，也没有据此删掉任何评测输入。要评价哪组更好，需明确是每次请求等权还是每种输入等权。正文里另外一个可以直接核对的例子是预算加总，按所报四项相加为 4,988，填的总数为 5,088。若按纠正后的餐费 1,928 代入，总数又变成 5,168。字段相加与核查明细是两步。

## 证据范围

[图像笔记](hello-agents-travel-20261214.jsonl)也核对智能体演化的四种更新对象、八维权重、记忆分层计数与示意曲线。[Agent Lightning 图](hello-agents-travel-20261214-extra.jsonl)另核执行、存储和算法之间的箭头。没有执行图中的安装、上传或训练操作。Datawhale README 标 CC BY-NC-SA 4.0，外链固定树未见单独的 LICENSE 文件，仅保存摘要、路径、原始项目链接和独立复算。原项目脚本只取特定行，未通读整个项目。

[检查程序](hello-agents-travel-20261214.py)使用本地固定缓存，外链项目文件按[核查清单](../manifests/hello-agents-travel-20261214.json)中的 origin 相对路径放在 `llm-from-zero/.references/hello-agents-travel-20261214/`，tree.json 是 GitHub 递归树的固定返回。运行 `python -B -X utf8 research/reading/hello-agents-travel-20261214.py`。第 76、77 表新增 31 个媒体位置，累计 1,971，余 135。
