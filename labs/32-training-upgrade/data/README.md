# 开发语料快照 v1

2026-09-20，从本书Lab30原创 `data/notes.jsonl` 派生，保留全文与id。原train的16篇仍为train；原validation/test的各4篇都改为development。`source_split`保留旧划分供追溯。

Lab30的验证和测试已经被作者及读者看过，不能在本次实验继续声称有未见测试集。Lab32不计算或挑选“最终测试成绩”，只报告固定开发对照。该快照与两份配置在开始训练前固定，见configs/predeclared.json的数据/配置SHA。

字符词表仍只由train构建，开发未知字符仍映射UNK并保留原文；不是使用开发文本扩词表。全部是同一教学主题的原创材料，不代表真实中文分布。Lab30源文件与日志只读，Lab32没有修改它们。
