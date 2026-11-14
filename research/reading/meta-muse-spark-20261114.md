# Muse Spark 首发评测的三个分母

Meta 2026-04-08 的模型研究文把 Muse Spark 称为 Muse 家族的首个模型。产品发布文同一页面另有 05-12 更新，首发私有预览与后来的产品更新需按日期区分。固定首发研究文、产品发布文、首发六页评测方法、七张研究文原图，以及 1.1 发布文与研究索引网页。已查 1.1 文的 07-09 时间、公共 API 预览与上下文描述，研究索引只用来定位分支。其他版本的技术细节和各版评测报告仍待续核。[固定清单](../manifests/meta-muse-20261114.json) · [首发研究文](https://ai.meta.com/blog/introducing-muse-spark-msl/) · [产品发布文](https://about.fb.com/news/2026/04/introducing-muse-spark-meta-superintelligence-labs/)

检查首发研究文能力、预训练、强化学习与测试时扩展段落和原图。预训练图横轴是对数计算量，以留出代码库上的 bits per byte 对齐曲线，纵轴标小者为优；该图支持一个具体目标水平下的比较，无法反推总训练耗资。RL 图左右分别画训练与留出集随步数的变化，实线与虚线给出一次成功与多次中至少成功一次的不同口径。HLE 工具模式图是准确率对对数延迟，图例给出 1、2、4、16 条并行路线；没有提供足以还原每个点具体硬件秒数的横轴刻度。封面图、模式成绩表、缩放图及安全柱图均已区分，未执行产品或测延迟。[首发图与方法](https://ai.meta.com/blog/introducing-muse-spark-msl/)

首发方法 PDF 页图全部 6 页已查看。第 1–4 页核默认尝试次数及例外、题量、工具和评分方法。GPQA 把四次运行取平均，ARC-AGI 2 用 pass@2，ZeroBench 用 pass@5，LiveCodeBench Pro 用多次尝试估计单次表现。这些词不同，分母也不同。第 5 页 Thinking 表与第 6 页 Contemplating 表分别给出有工具的 HLE 成绩 50.4、58.4。第 6 页写明确认最终聚合的答案；这个成绩不能换算成任一内部候选答对就得分。FrontierScience 的比较还存在评估采样次数不同的限定。Lab180 以六张展牌、三十个手写槽和所有大小 1–5 的无放回组合，对照单次正确、至少命中与实际交卷三种分数。未使用真实模型作答或评委。[方法原文](https://ai.meta.com/static-resource/muse-spark-eval-methodology) · [原创实验](../../labs/180-card-ballots/README.md)

另核对两个开放权重分支。Glimmer 首次发布于 8 月 10 日，Spark Open 发布于 10 月 15 日。Glimmer-30B 固定 revision cec94fc 的配置有 52 个文本层（39 个滑窗，13 个全注意力）和 50 个视觉层（37 个窗口，13 个全注意力）；末视觉层编号 49 也是全注意力。权重索引覆盖两分片 1436 个名字，逐层查到两塔全部 102 层的 Q、K、V 投影。配置中的类型决定窗口方式；权重名称仅用来核实层序编号与投影存在。没有下载张量数据。Spark Open 的 BF16 和 NVFP4 两个仓库各保存了带版本的公开卡片与许可证，卡片标明 816B 总参数、42B 激活。两仓固定配置和权重索引当次匿名请求均返回 401，暂未作同等级结构核对。首发闭源版本的参数和路由不能从后来这两份卡片倒推。[Glimmer 配置](https://huggingface.co/meta-models/Muse-Glimmer-30B/blob/cec94fcfd6512f2cfe708138c32533b346ea4f69/config.json) · [采集清单](../manifests/meta-muse-open-20261114.json) · [层号对账](../meta-muse-v1/glimmer-layer-index.json)

对照八份版本发布材料的日期、模型或产品名称、给出指标的段落。8 月 5 日一起公布的命令行产品 Muse Code 与 Spark 1.2 在文中分列；8 月 20 日文章讨论同版本的多模态表现。9 月 Spark 1.3 示例中的约 20% 与 25% 说的是内部工作负载上的工具调用与词元用量。10 月 Wonder 文区分实际推出的版本与 Wonder Full；11 月 Ember 文说明使用了 Wonder Full 的能力训练小模型。这些观察属于已读段落与图表说明，后续发布的附属技术报告需分别核读。[后续发布材料清单](../manifests/meta-muse-releases-20261114.json) · [家族页](../../docs/zh-cn/models/meta-muse.md)
