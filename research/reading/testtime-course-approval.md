# 1110/Lab64批准与集中修改

2026-09-20。root已全文读outline、handoff、experiment-design、fixture、reading-intake，核18候选/树/链/hint及手算，批准集中合入下列约束后一次冻结并实施：

- `labs/64-test-time-selection/`实现，完整候选`research/reading/testtime-course-1110.md`；其余仅testtime-course-*维护路径，不改docs/Git/旧冻结。
- run/verify两个CLI首部用非assert的__debug__ guard拒绝-O。
- driver逐项持有并保存机制及存储检查，不能最后一项失败时丢此前通过项。
- verify核快照SHA但不import任意report目录代码，使用可信现行/明确历史模块重放。
- 保持23机制+7行为范围；如实计运行、重放、失败，旧报告与冻结不改。

本次仅fixture的status改为approved-design-before-execution，18候选与分数/树/链/预算数值原样；正文outline/handoff/设计状态与上述执行约束集中更新。Lab63初版已冻结，但本实验不依赖它。冻结发生在任何Lab64数值程序运行前。
