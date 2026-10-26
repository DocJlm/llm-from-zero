# 来源与修改

2026-10-27，整理自research/seed-audio-primary-v1。计算程序、向量/事件/奖励反例、设计及记录复核为本项目原创。没有复制上游模型源码或打包论文、网页、图像、声音和权重；报告数值用于注明来源的技术分析，不改变原资产许可，也不暗示原团队背书。

|来源|固定版本|本包采用范围|
|---|---|---|
|[Seed-TTS](https://arxiv.org/abs/2406.02430v1)|2024-06-04 v1|所选WER/SIM/SER、相对延迟和方法边界|
|[Seed-ASR](https://arxiv.org/abs/2407.04675v2)|2024-07-10 v2|帧拼接、概率混合/MWER和所选评价数值|
|[CLASI](https://arxiv.org/abs/2407.21646v2)|2024-08-30 v2|语义提交、RealSI范围、VIP指南和检索ICL指标|
|[LiveInterpret2](https://arxiv.org/abs/2507.17527v3)|2025-07-27 v3|单轮/多轮奖励、KL乘法、消融、VIP/SVIP|
|[官方声音索引](https://seed.bytedance.com/en/blog_list/audio)|2025/2026博客，逐篇URL/SHA在source-identities.json|同传、Seeduplex、Seed Audio、SeedRealtime的文字披露与静态图；不含动态媒体评价|

numeric-anchors.json逐字节保留已修正页码的研究夹具。checks_mechanisms.py沿用14组计算，只把原上游快照定位检查改成明确的研究出处说明、设置独立输出路径；未把未分发资料假装成包内已核。expected-mechanisms.json相应只调整这一证据范围字段，其他已运行结果保留。

研究记录曾修正7处页码、方言基线名、Android/iOS列名及一个半分舍入检查；原始失败都保留在研究目录。来源自身的TTS情绪标签/合成WER方向、ASR方言文本、同传图表顺序、SVIP延迟边界和全双工百分比尺度疑点继续保留，没有修补成理想答案。

原创α、声学阈值、帧向量、固定候选、严格端点例、c/l/KL控制增益和质量分不是官方模型参数。无模型调用、训练、GPU、音频试听或视频观看；算术与语义回放不计声学质量。
