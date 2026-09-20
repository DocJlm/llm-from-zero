# Lab57 / 1009 设计批准记录

2026-09-20，root通过协作消息确认已完整读设计、章节提纲、fixture及生成器，批准按固定输入实现Lab57及完整1009。

批准范围：`labs/57-model-merging/`、`research/merging-lab-*`、`research/reading/merging-lab-*`、`research/reading/merging-drafts/combining-adapted-models.md`。不包含正式docs、其他Lab、旧冻结包、提交或部署。

保持9参数、3份人为构造来源、25条验证候选记录、17个可选命名候选、12个最终比较项、固定seed与失败记录；不得因效果改输入/预算/选择条件。输入JSON原字节未变：SHA256 `69c1a10f927ed068d09b71b19804308a66cefdf32ed4ee8e98fcdaafa530fe54`。

root要求将设计TIES边界的“k=0/k=1”改为“keep=0/keep=1”，避免与保留个数混淆，已只改这两处措辞；不是算法或数据变更。p=1/4枚举的线性输出方差17/3经root独立确认。

先冻结设计与原页使用记录，再开始实现。此批准不表示Lab结果、代码检查或1009正文已完成；当前fixture中的proposal状态保留原始设计事实，实施状态由新运行记录另写。
