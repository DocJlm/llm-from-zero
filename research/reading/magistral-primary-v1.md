# Magistral：v1原文、图表与有限算例

2026-10-29。固定arXiv:2506.10910v1，23页文字全部实际阅读，包含贡献者、参考文献及三页示例；18个含材料的原页实际看图，覆盖16图、6表及公式，并补图1高分辨率。发布博客可见正文和一张静态图已读看，三个嵌入视频未看。新增完整报告信用1，Datawhale和采用源码信用0。

两份journal共45条具体记录。原始/派生快照53份：初次检查点51份原样保留，新增图1局部重渲染及博客原图两份；不是新增53篇报告。论文arXiv分发许可与Small权重Apache2.0分开，原图、PDF与上游文本继续仅存`.references`，不提交。

9组真实标准库检查通过：6表84数值及13缺失单元格、选定3图36标注值，百分点/相对增幅、组合训练的反例、多语与跨域分母、奖励边界、28个正负advantage裁剪情况、组token聚合与序列微批归一、batch尺度及512×16计数。算例没有运行作者trainer、fastText、异步生成器或陈旧KV管线，更不是完整模型/训练/GPU成绩。执行证据关联工具chunk5968f4，脚本及结果SHA另存。

图1基座AIME24多数票写43.3，表2写43.4，差异未解释；保留双方。表2的26.8到73.6是46.8百分点，非相对50%。Small组合训练对SFT有7升1平1降，对纯RL有7升2降；MMMU-Pro Vision的Small从42.4降39.2。内部IFEval版本、AIME选模背景和外部比较设置均保留，不能用宣传概括替代逐项结论。

方法采用还需注意：组reward相同才有零advantage，不能仅按答对/错分组判断；异步中途换权重、不刷新KV是作者的工程选择，其修正解释不是严格等价证明；PCA面上的插值与有限长度区间拟合不等于全空间或无限外推规律。报告称Small3，图10明确Small3.1，具体checkpoint仍须固定模型卡核对。

图14最终A可由原图角度比较支持，但显示的文字理由仍省略必要比较；图15的水分子结论与普遍定义分开；图16没有独立病因标注，不把生成者的E当真值。可见解释提供核查材料，不自动证明忠实性或可靠性。

下一步读取后续版本、固定卡片/协议和实际采用实现，再做原创实验设计与正式页。本批只验收原文阅读与有限检查；Mistral家族、Datawhale逐篇、17方向、旧hydration/大chunk性能和全书公开终验继续。Goal active。

证据：[来源清单](../manifests/magistral-primary-v1.json)、[文字与初次原页](magistral-primary-v1.jsonl)、[后续原页与完成范围](magistral-primary-v1-visual.jsonl)、[数值表](../magistral-primary-v1/numerical-cells.json)、[有限检查](../magistral-primary-v1/finite-checks-v1.json)、[下一步](../magistral-primary-v1/adoption-next.md)。
