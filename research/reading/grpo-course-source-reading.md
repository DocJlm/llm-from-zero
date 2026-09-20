# 1106 设计阶段：实际读取与证据范围

2026-09-20，作者 /root/olmo_lab_review/llama2_appendix。本批只设计章节和有限机制实验，不执行数值程序、模型、采样或训练，不创建Lab目录，不修改任何旧冻结。

## 本轮完整阅读的研究文字

| 文件 | 实际范围与进入设计的要点 |
|---|---|
| grpo-primary-deepseekmath-notes.md | 全文；原GRPO仍用奖励模型，old/reference/current分工，式3逐回答再逐token平均；std/epsilon未披露；过程奖励与结果奖励不同。原论文30页全文是root此前完成，本人没有本轮新增30页通读。 |
| grpo-primary-arithmetic-review.md | 全文；current/old加权k3数值和固定样本梯度不相同；10项既有检查/4坐标结果只引用，不重跑。 |
| grpo-primary-arithmetic-plan.md | 全文；核既有二动作KL、[0,0,1,1]标准差和长度例的适用范围，避免本轮重复同一实验。 |
| drgrpo-primary-handoff.md | 全文；历史实验、固定Oat入口、样本std与常数长度分母、未公开条件。 |
| drgrpo-primary-notes.md | 全文；三种分母、含自身均值系数、模板/统计证据、实际代码与论文身份不同。 |
| drgrpo-root-independent-intake.md | 全文；root已采纳“错误回答所在组还要有正确回答”的开场条件。 |
| drgrpo-independent-handoff.md | 全文；独立九有序对推导、原表疑点与范围。 |
| drgrpo-independent-review.md | 全文；按回答/全token/固定长度的差异，含自身均值不严格无偏，不能从标准差阴影推出显著性。 |
| drgrpo-independent-derivation.md | 全文；九有序对手算与一般G交叉项证明；本设计另选固定G=4和三分支，不把旧结果改称新实验。 |
| drgrpo-primary-check-design.md | 全文；既有G=2分布、G=8标准差和表值检查，避免再做一套完全相同运行。 |
| dapo-primary-handoff.md | 全文；会议23页与arXiv16页身份分开，动态采样实际批量、microbatch分母、长度罚分与mask差别。 |
| dapo-primary-notes.md | 全文；四项方法、式8/12单问题组分母、acc过滤先于最终长度奖励、公开实现dual-clip及预算、原论文评测/成本边界。 |
| dapo-root-review.md | 全文；root限定原页/代码抽核，四项技巧属于1106；不把配方比较写成因果加法。 |
| dapo-primary-arithmetic-design.md | 全文；11项已有算术边界，本轮不重复数值运行或调整它们。 |

上述14份均读到末尾，工具没有截断。阅读笔记不等于本人又读完上游论文和源码；本轮目前没有打开新的上游原页/图、没有通读上游仓库。原始论文事实暂由已冻结研究与其精确出处支持；写正式章时若需超出这些结论，必须局部回核并另记。

另读取 research/curriculum-reinforcement.md 中1101—1112设计、初始资料入口及进展段落（rg返回的实际行段），未另声明该文件全文。目录查询未发现既有62-*目录，本轮仍不创建或占用Lab62；编号由root最终决定。

## 必须进入1106的已知条件

- 原始DeepSeekMath的结果监督组优势与过程监督后缀步骤和不可合写。省掉critic不等于省掉reward model；原算法reference还会在外层迭代更新。
- 全组同分的居中优势为0。两个错误回答要有共同负优势，必须所在组还有较高奖励回答；有KL或附加项时，零优势不代表总损失必为0。
- 本实验选择样本std加epsilon，明确是本书约定。总体/样本标准差和epsilon放在sqrt内外都不能省略。G=1样本std未定义，本实验拒绝，不仿造某框架的fallback。
- 同batch的完整序列和/B与全token和/N只差整体倍数；逐回答先除长度改变同batch内权重；跨batch随机N又可能改变期望方向。
- 条件独立同题采样、固定G、当前等于采样策略、未clip时，含自身组均值只有(G−1)/G倍原score梯度；LOO关系不自动扩展为所有GRPO全程无偏。
- DAPO仍广播最终奖励。动态采样改变有效题目分布和生成预算；按acc过滤不等于按最终shaped reward方差过滤。
- Clip-Higher与dual-clip不是同一项；长度罚分与截断loss mask也不是同一项。论文展示式与特定公开实现分别列。
- 不复制历史“更省算力/获得推理”的宽泛宣传。0训练机制例不能测长回答增长、熵坍塌、成绩、墙钟或GPU费用。

本轮后续产物均是待root审阅的设计。手算预期可以写入fixture，但不得将其记作程序通过或实际训练结果。

