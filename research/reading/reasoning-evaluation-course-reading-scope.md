# 1112 实际阅读范围

2026-09-20。阶段记录，可在本章写作中追加；没有把链接、索引、他人笔记或旧审校算作本轮原论文通读。

## 本轮已完整阅读

- `research/curriculum-reinforcement.md`：完整本编方案。教学观察：有限机制校验、奖励可信度、覆盖面和可用模型是不同层级，1112 应把前三章证据串联而非扩大训练预算。
- `docs/zh-cn/course/11-reinforcement/answer-verifiers.md`：当前完整 518 行，含 12 节与六题。教学观察：格式可用与终答正确、步骤正确分开；未知输出不当数学错误证明；36 固定诊断例不能变成模型准确率。
- `docs/zh-cn/course/11-reinforcement/test-time-compute.md`：当前完整 550 行，含六题。教学观察：固定池覆盖、具体选择策略、部署成本分开；重复子集不增加模型训练次数；选择器和 pilot 成本不能隐去。
- `docs/zh-cn/course/10-finetuning/checking-retained-abilities.md`：完整 448 行。教学观察：本章已有配对、知识组相关、三类随机性、单侧置信界、选模与保留消融，1112 引用而不重复完整基础教程。
- `research/reading/retention-review-statistical-check.md`、`retention-review-design.md`：完整。前者是他人标准库复算记录，不是本轮执行；1010 的小样本置信界不能直接套 Lab65 同源改写题。
- `research/reading/testtime-course-chapter-source-scope.json`：完整来源范围表。这里只读了作者范围记录，不表示本轮重读所列原页。
- `research/reading/math-foundations-evaluation-notes.md`：完整。原有划分和校准教学足够承接本章，暂不增加新的库和统计实验。

## 继承的真实阅读与后续来源

本代理在此前有界审校中已完整读过 Lab63 实现/保存包、Lab64 六源码/保存包、1108 Lab65 固定设计和恢复合同、1109 章节及其部分来源。那些实际范围和限制分别保留在 `verifier-independent-*`、`testtime-independent-*`、`rl-training-independent-*`、`reasoning-pipeline-independent-*`；本轮不会将这些旧范围计作新增实验或新增原文通读。

本轮刚用检索定位 R1 奖励劫持相关笔记，尚未在此记录中宣称新增原页阅读。后续若采用原图观察，会定点核相应保存页并注明页码。Lab65 实际训练结果尚未接收；只有设计预审，不能从设计推测结果。

## 执行与边界

截至本阶段只有文件读取和文字检索；没有执行模型、训练、FD、作者 CLI、保存验证器或新统计模拟。新原创算术若需要，按提纲最多六组、一次标准库固定输入核算，并单独保存输入/输出和真实运行范围。最终交接另绑定章节、所采用来源与报告的实际 SHA-256。
