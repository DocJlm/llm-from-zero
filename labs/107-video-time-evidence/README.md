# Lab107：从视频时间轴到可回看的证据

2026-10-17：A处理器已首次实跑，23/23用例、22/22拒绝边界通过；结果在results/first-run-v1。B七条真实编码/解码路线已首次7/7通过并复看九PNG；视频章前四节及5.1—5.20候选已写，现53小节并通过静态v9。TimeSformer与VideoMAE采用范围已读；C1已首次实跑10/10正常用例、8/8拒绝，13产物保存；三CLI保护检查通过，不是整模型复现。第5节现代视频余项、第6—8节、C/D及正式接入继续。先读[TIMELINE_SPEC_V1.md](TIMELINE_SPEC_V1.md)；完整章节制作路线见[1611设计](../../research/reading/multimodal-video-intake-design-v1.md)。

| 层 | 要回答的问题 | 当前状态 |
|---|---|---|
| A 精确时间与采样 | 同一7帧序列为什么会漏掉短事件；时间/重复/分母怎样保留 | 首次标准库实跑23/23、22/22；原输入/预期保持，候选映射/误差/分母完整保存 |
| B 真实短媒体 | 编码、解码、帧重排、seek和轨道起点实际留下什么 | 七路线首次7/7；158原产物、九PNG目视与三CLI保护核对通过，未播放或运行模型 |
| C 视频模型采用实现 | 视觉时间组、位置、掩码和训练标签如何组织 | TimeSformer/VideoMAE采用范围已读；C1首次10/10及8/8通过：实际上游mask与本项目CPU张量合同分开记录；其余模型和现代视频路径继续 |
| D CPU至多GPU完整设计 | 如何控制时长、采样、序列和资源比较模型 | 待固定真实模型、处理器、材料、评价与训练方案；不默认执行下载或收费作业 |

A的状态和时间是作者构造。A中保存的content_id是内容等价标签，不能称图像摘要或模型识别结果；B另行生成了实际像素并保存其摘要，两种身份不能混用。来源快照在.references，版本和实际阅读范围在research/manifests与research/reading；不随仓库提交上游代码或工具二进制。

A的JSON不是ffprobe原始结构。B的桥接须保留原输出：例如FFmpeg的duration=0表示未知，转入本合同时应明确记为null，不将原0当成已知零时长；转换记录与原值同时保存。未来模型输入不传作者state、content_id或答案标签，原始时间坐标可按实验政策提供，避免把验证真值泄漏给模型。


## 运行A

只使用Python标准库。从仓库根目录执行，输出必须是本Lab结果目录下尚不存在的新目录：

```sh
python labs/107-video-time-evidence/timeline_probe.py --output labs/107-video-time-evidence/results/my-timeline-run
```

不要使用python -O。核对器会先验证四份执行前原件身份，之后保存输入、预期、规格和本次源码副本，再执行处理器。已有目录、仓库外路径与优化模式已实际拒绝，原first-run-v1未被覆盖。

results.json保留23项实际输出，report.json记录逐项比对和22个真实异常原因。输入两JSON的actual_results=null仍是冻结时状态，不能回写为成功；实际成功证据来自独立结果目录。23+22的范围没有覆盖所有可能的视频输入，尤其不是FFmpeg或模型的性能/语义测试。

详细运行与章节检查见[本轮记录](../../research/reading/multimodal-video-timeline-runtime-v1.md)。四槽全部成功却没有灯亮证据；八槽只有5个不同源帧；50ms容差为7/8。这些值对应作者时间表，不是识别率。B的实际像素和媒体结果见下文及独立运行记录，不能从A的时间表推定。


## B执行前材料

[MEDIA_SPEC_V1.md](MEDIA_SPEC_V1.md)与media-plan-v1.json固定七条媒体路线。materials-v1保存4种RGB状态、13帧/8帧序列与合成PCM，已按全部坐标/样本核对。冻结时只完成原始材料生成，actual_results=null保持；随后真实编码/解码结果单独保存在results/media-first-v1，没有回写原计划。未播放音视频。


## 运行B

固定工具和原件身份核对后，才会执行七条媒体路线。输出必须是本Lab results下的新目录；保留失败，不覆盖现有记录：

```sh
python labs/107-video-time-evidence/media_probe.py --output labs/107-video-time-evidence/results/my-media-run
```

本版记录了使用的FFmpeg/FFprobe二进制身份。如果工具改变，应建立新实验版本；核对器不会自动下载或安装工具。结果包含实际命令和原stderr、ffprobe、解码RGB/PCM、逐帧误差、时钟差值与PNG。首次运行的九张PNG已实际查看；原报告里的visual_review_complete=false仍保留导出时状态，后续目视在[运行记录](../../research/reading/multimodal-video-media-runtime-v1.md)登记。

FFV1五路线RGB逐字节相同；H.264 RGB路线实际8张B帧，最大通道差2、最坏MSE67/9216。两轨分别归零时，样本和画面都不变却产生50ms偏移；共同裁剪保留对应。B02八帧的duration未给出数值，B07近似区间只取到PTS0，原字段和精确筛选差异均保留。这些是固定素材和命令的结果，不泛化为模型理解率或所有媒体格式的表现。


## C1材料与首次运行

[C1_VIDEOMAE_SPEC_V1.md](C1_VIDEOMAE_SPEC_V1.md)固定VideoMAE掩码数量、tube重复、目标排列、逐通道归一、MSE分母与显示统计量的有限检查。输入/独立预期和作者生成器已保存；actual_results=null保持，后续实际结果另存。执行前22项标准库材料检查保留。随后C1首轮10/10正常用例、8/8拒绝通过，13文件保存于results/videomae-c1-first-v1；完整范围见[运行记录](../../research/reading/multimodal-video-videomae-c1-runtime-v1.md)。

原文26页图文、固定代码2108行采用范围与具体边界见[VideoMAE阅读和冻结记录](../../research/reading/multimodal-video-videomae-primary-v1.md)。C1结果区分实际上游mask生成器与本项目CPU张量合同；重建显示使用原统计量的例子是作者数值，不是真实模型预测。


需要已安装NumPy与CPU PyTorch，并具备输入sources所指向的固定快照；程序先核身份，不自动下载或安装。运行时选本Lab results下未使用过的目录：

```sh
python labs/107-video-time-evidence/videomae_c1_probe.py --output labs/107-video-time-evidence/results/my-videomae-c1-run
```

已有目录、results外路径与python -O均已实际拒绝。M01—M04执行上游24行TubeMaskingGenerator，P01—P06执行本项目CPU float64运算；不构建视频编码器、解码器或优化器。results.json保存完整mask、标签、人工构造预测及数值，report.json保存逐例比对与八个原异常；原输入的actual_results=null不回填。


## C2：Qwen3-VL输入合同的执行前材料

[C2_QWEN3VL_SPEC_V1.md](C2_QWEN3VL_SPEC_V1.md)、作者生成器与两个JSON已保存；actual_results=null保持。17正常项、3上游限制观察、14项目拒绝项分开定义，独立预期包含172032个完整打包参照标量。当前58项标准库材料检查通过，**尚未执行C2处理器、分词器或模型**，也尚无C2核对器可供运行。

固定模型小文件为Qwen3-VL-2B-Instruct的89644892提交、代码为Transformers4.57.3的47b0e478。配置、来源身份、1372行基类选读、分词数据的结构检查及两次作者检查修正见[输入合同记录](../../research/reading/multimodal-video-qwen3vl-contract-v1.md)。

后续先核冻结版本已私有提交，再实现core与runner；首轮使用新results/qwen3vl-c2-first-v1目录。正常项运行真实处理器及有限组件；预设宽4单头注意力和未绑定辅助方法调用均有明确边界，不实例化完整2B模型、不加载预训练权重。完整视频语义推理与训练实验仍单独设计。
