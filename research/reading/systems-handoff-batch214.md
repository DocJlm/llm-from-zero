# 系统与应用资料：第 214 批交接

2026-09-20，hello-gpu 固定提交 9abf09618682c9c65ad5dfe288ceb9fa06a8e315。15媒体新记录：14逐张完整静态图面查看（2旧PNG、7概念SVG、5性能SVG），1 code/Roofline PNG按SHA256与第191批docs副本精确去重。7简单SVG完整源码已读；5科学SVG只XML预检及渲染图完整查看，不称glyph路径通读。12SVG均无脚本/外链，Sharp120dpi渲染；图内所有轴、文字、图例和数值实际查看。原正文不重复加篇，602独立正文数不变。

有助本书的观察：

- 新线程索引图逐项对应 block2、thread5 与517，明确逻辑分组不意味着同时执行。旧PNG有7与249重复编号，工厂链容易误导执行顺序；旧图仍是教学图而非装饰，目录README已明确不再由正文使用。
- 新Event图把CPU提交、GPU事件时间戳、CPU等待、elapsed_time读取分开；旧跑步插画“同步后计时”歧义较大，30根柱与秒表没有作为实测引用。预热5次也不保证任何负载稳定。
- 逐次event可以保留样本，单批T/N不能恢复逐次min/median；数据路径图区别分配、传输与launch。linecross表是数组下标而非内存事务；FP32向量加的12Byte是算法有效数据量。
- 五性能图均保留历史硬件/shape/统计范围。Softmax与Attention图是同步修正前；Attention正文237给新HIP数据，但预热/重复数不同且非独占、未重采Triton，不能拼旧图或差分推屏障成本。Matmul grouped与baseline范围重叠，不证明稳定胜出。RMSNorm/Reduction双面板独立坐标不能跨图比柱长，HIP/Triton计时步骤/输入差异需保留。

证据：systems-batch214-gpu-diagram-variants.jsonl、systems-media-context-batch214.jsonl，systems-image-evidence/gpu-batch214-preflight.json、gpu-batch214-render.json。本批只静态阅读和渲染，无上游代码/GPU/模型/API运行。

总审计3461批记录/3500记录路径、3516下载SHA全过，无缺字段/unmapped。6060母集：full_text_read2527、non_tutorial866、duplicate98、partial9、unrecorded2560。媒体2579中2188无逐项记录，正文引用未读下限1366；上下文313已分类/2266待分类。旧原扩展名队列0不代表全语料完成，全部媒体、音视频、PDF、Notebook与外部依赖缺口保留。下一批核读GPU第17章证据汇总图。
