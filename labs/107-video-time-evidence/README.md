# Lab107：从视频时间轴到可回看的证据

## 三种抽帧条件的完整模型作答

2026-11-15。用固定 Qwen3-VL-2B-Instruct 对 D02 的 13、8、4 帧输入逐项生成，均为单线程 CPU FP32、eager 注意力、贪心解码。三个原始回答都是 B，并均生成结束标记。按各自可见的画面，参考依次是 B、C、C。输入数组、提示、生成 token 与停止原因保存在 research/first-edition-review/part16-video-record。第一次在工作盘上载入模型后，首个请求因分页开销中断。保留该次记录，随后在 SSD 上逐块核验同一份 FP32 权重并完成三项。

1611 第 3 节提供实际帧、模型时间文字与回答的切换，以及视频时间证据下载包。从包内 START.txt 进入，可单独复核时间轴、媒体、三个结构实验、处理器或整个 D02。公开权重和上游来源由程序根据固定身份另行获取。下文按日期保留各阶段的范围。

2026-10-17：A/B/C1/C2/C3已有各自有限运行，D完整实验设计114作业保持未执行。视频章八节98主小节与六完整解答已合并，并完成分段作者语义审校；最新严格静态v18通过291公式/73显示、32来源、八正文内链。七个交互与[正式1611](../../docs/zh-cn/course/16-multimodal/video-time-evidence.md)已接入并通过作者本地网站验收；最新记录为[video-integration-acceptance-v1.json](../../research/video-integration-acceptance-v1.json)。旧实验和失败记录不重跑、不改写；完整路线见[1611设计](../../research/reading/multimodal-video-intake-design-v1.md)。

| 层 | 要回答的问题 | 当前状态 |
|---|---|---|
| A 精确时间与采样 | 同一7帧序列为什么会漏掉短事件；时间/重复/分母怎样保留 | 首次标准库实跑23/23、22/22；原输入/预期保持，候选映射/误差/分母完整保存 |
| B 真实短媒体 | 编码、解码、帧重排、seek和轨道起点实际留下什么 | 七路线首次7/7；158原产物、九PNG目视与三CLI保护核对通过，未播放或运行模型 |
| C 视频模型采用实现 | 视觉时间组、位置、掩码和训练标签如何组织 | C1正常10/拒绝8、C2完整重试17/限制3/拒绝14、C3正常11/限制2已核；各自区分实际执行、作者条件与全模型未验证范围 |
| D CPU至多GPU完整设计 | 如何控制时长、采样、序列和资源比较模型 | D_SPEC与两JSON已固定三模型路线、材料、114作业、计时/评价/训练/恢复；27项设计检查通过，完整模型/新素材未执行 |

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


## C2：Qwen3-VL输入合同与实际运行

[C2_QWEN3VL_SPEC_V1.md](C2_QWEN3VL_SPEC_V1.md)、作者生成器和两个JSON是在执行前冻结的原件，actual_results=null继续保留。172032个参照值和58项标准库材料检查不是模型运行结果。

首次results/qwen3vl-c2-first-v1因写results.json发生OSError而中止：保存11项完整输出，报告另有1项通过但输出未落盘，其余未运行。原14文件和错误不改写。修复结果保存方式后，在新results/qwen3vl-c2-retry-v1完成17/17正常用例、3/3指定上游限制、14/14项目拒绝，共176项细节核对；48文件含34份逐例结果，均与汇总一致。完整边界见[实际运行记录](../../research/reading/multimodal-video-qwen3vl-c2-runtime-v1.md)。

需要固定本地2B模型小文件、匹配源码及已安装的Transformers4.57.3、CPU PyTorch、TorchVision、NumPy与tokenizers。程序核身份并启用离线模式，不自动下载权重或安装依赖。选择本Lab results下未使用的新目录：

~~~sh
python labs/107-video-time-evidence/qwen3vl_c2_probe.py --output labs/107-video-time-evidence/results/my-qwen3vl-c2-run
~~~

已有首轮目录、已有重试目录、results外路径和python -O四项已实际拒绝，两个目录62文件保持不变。元数据与数值张量分开保存，正常项核对全部像素、token、位置和有限组件输出；指定原生异常和本项目error_code分别检查。O01缺辅助方法、O02采样参数冲突和O03截断丢视频token是被记录的限制，不能解释成这些功能全部可用。

本轮仅调用真实处理器与有限方法；A01为宽4/单头、作者指定全部权重的原生注意力组件，没有完整2B前向、模型训练或语义视频回答。本段记录C2的执行范围；后续C3见下文。CPU至多GPU完整模型实验设计D与章节验收仍继续。


## C3：TimeSformer有限核心与训练边界

[C3_TIMESFORMER_SPEC_V1.md](C3_TIMESFORMER_SPEC_V1.md)、作者生成器、输入/独立预期在执行前固定身份，actual_results=null保持。首次结果在results/timesformer-c3-first-v1：11个正常合同、2个指定限制，512个标量或结构叶子均符合预期，15文件完整保存。见[实际运行记录](../../research/reading/multimodal-video-timesformer-c3-runtime-v1.md)。

需要已有CPU PyTorch、固定上游快照与manifest所指的隔离einops0.8.1。程序逐件核SHA，不自动安装或下载；首次只取得并解包了纯Python wheel，没有改全局环境。原AST类/函数体保持不变，旧Iterable接口有明确兼容映射；自动加载权重的入口不执行。

```sh
python labs/107-video-time-evidence/timesformer_c3_probe.py --out labs/107-video-time-evidence/results/my-timesformer-c3-run
```

输出必须是本Lab results下未使用的新目录。已有目录、目录外路径与python -O三项已实际拒绝，首轮产物未变。执行一次保存一次逐例输出，完成后另存汇总；不要为了继续写作重跑已完成案例。

这里包含原小尺寸VisionTransformer完整前向、原Block注意力数值、原采样/累加函数、位置插值语句、标量SGD更新分支与两个原实现限制。没有预训练权重、完整训练入口、真实视频语义评测或GPU执行。Identity归一化、零/恒等参数及CLS编号是作者检查条件。O01复现未使用参数的None梯度异常；O02确认保存两份labels，不能将这两项的“符合预期”理解为上游功能正常。


## D：完整模型、CPU至多GPU的实验设计

[D_SPEC_V1.md](D_SPEC_V1.md)与d-materials-v1.json、d-plan-v1.json定义三条路线：固定Qwen3-VL-2B完整问答/低秩微调，小尺寸TimeSformer从零分类，VideoMAE掩码预训练与迁移/随机初始化对照。按120来源组分开训练/验证/测试；480原片、720平衡观察视图和6长片均是声明材料，新像素/视频尚未生成。114作业的status=not_started、actual_results=null保持，权重只记录上游字节和SHA，未下载。

设计检查v1的25项及修订后v2的27项都保留；v2参数检查阶段的正则变量遮蔽错误及失败源码另存，修正后通过。该检查仅核材料关联、完整分母、配置与算术，不运行模型、媒体生成或优化器。D的依赖安装与完整适配仍应在选择执行路线后按规格核验；不把这里的检查脚本当成完整推理/训练入口。

CPU、单GPU、DDP2/4、FSDP2、尾窗/续训、长视频粗细检索、字幕/倒放对照均有明确条件；无默认云GPU费用。制作要求是完成设计与必要有限核对，不要求把114个模型作业全部执行。参见[资料及设计接收记录](../../research/reading/multimodal-video-d-resources-v1.md)。

exercise-inputs-v1.json另登记六题材料；标准库首次六题核对通过，第一题只读取旧A结果，其余计算作者条件。结果在research/video-exercise-arithmetic-v1.json，不回写actual_results、不重跑既有Lab。

最终设计收据为research/video-d-plan-validation-v3.json，27项通过，绑定最后的D_SPEC说明；先前v1/v2与验证器错误保持。第8节补清进程rank/矩阵秩后静态v2通过，六练习原件与结果不变。


## 八节合并与作者审校

当前统一书稿为research/reading/multimodal-video-course-candidate.md，独立第6/7/8草稿继续保留历史身份。合并与六处语义澄清见[全章作者审校记录](../../research/reading/multimodal-video-whole-chapter-review-v1.md)。时间/媒体、模型有限合同、D计划及六题原件/结果均未重跑；正式1611与七交互已完成构建、宽/窄屏、搜索、收藏及阅读位置恢复检查；本目录旧实验结果未改。

## B01 的三种实际模型输入

2026-11-15。从原 B01.mkv 重新解码 13 帧，与冻结的 RGB 字节完全相同。只在索引 3 看见亮灯。原 D02 的 8 槽选中 1、2、4、6、7、9、11、12，4 槽选中 2、5、8、11，两者都漏过这次闪灯。把三组实际像素送入固定 Qwen3-VL-2B 处理器，分别得到 42、24、12 个视频占位和 158、116、88 个总输入 token。对三份送给视觉塔的张量逐像素反排核对，奇数的 13 帧组确实补了一次末帧，返回的 metadata 也多出末尾的 12。

脚本为 research/first-edition-review/part16-video-input.py，输出到新的 --out 目录，需 C2 所列固定配置、分词器、源码和 CPU 环境。research/first-edition-review/part16-video-record 内保存原时间、可见状态、完整提示和模型输入数组。这次到处理器输出为止，三项 D02 的模型回答仍待生成。
