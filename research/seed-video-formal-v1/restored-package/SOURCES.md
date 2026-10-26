# 固定来源与修改范围

本项目原创程序、机制反例与设计；2026-10-27由research/seed-video-primary-v1两份检查整理为独立目录，只增加显式输出路径和保存记录复核，不复制上游模型源码。

|来源|版本|采用内容|
|---|---|---|
|[Seedance1.0](https://arxiv.org/abs/2506.09113v2)|v2，2025-06-28|首帧VAE形状、空间/时间连接、条件mask、训练与耗时背景|
|[Seedance1.5 Pro](https://arxiv.org/abs/2512.13507v3)|v3，2025-12-23|联合音画公开框架；完整支路与联合损失未知|
|[Seedance2.0](https://arxiv.org/abs/2604.14148v1)|v1，2026-04-15|28表历史数值、80支持标记、任务/量表/范围限制|
|[Seed透明度入口](https://seed.bytedance.com/transparency)|2.0与2.5各v1.0，2026-07-31|两份训练数据摘要的区间与下限|

tables-extracted-v3.json与numeric-anchors.json逐字节保留研究夹具；expected-mechanisms.json中登记两者SHA256，reference-run/manifest.json登记全13个源文件摘要。研究来源的上游快照、文件清单和实际阅读记录分别在项目.references、research/manifests/seed-video-primary-v1.json及research/reading/seed-video-primary-v1.md。独立包不依赖这些目录。

原创时间轴、80ms容差、48位置连接、成本与失败重叠集合均为教学构造；不是官方参数或媒体质量。数据摘要属于提供方声明，没有独立审计其真实语料。报告选择帧只作静态观察，没有因此增加动态视频或音频听核记录。

本包不含PDF、上游网页/插图、权重或上游代码；报告数值用于带出处的技术分析，未改变原资产许可，也不暗示原团队背书。
