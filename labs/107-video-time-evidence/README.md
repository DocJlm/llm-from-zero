# Lab107：从视频时间轴到可回看的证据

2026-10-17：A处理器已首次实跑，23/23用例、22/22拒绝边界通过；结果在results/first-run-v1。视频章前三节24小节候选已写，B/C/D及正式网站接入继续。先读[TIMELINE_SPEC_V1.md](TIMELINE_SPEC_V1.md)；完整章节制作路线见[1611设计](../../research/reading/multimodal-video-intake-design-v1.md)。

| 层 | 要回答的问题 | 当前状态 |
|---|---|---|
| A 精确时间与采样 | 同一7帧序列为什么会漏掉短事件；时间/重复/分母怎样保留 | 首次标准库实跑23/23、22/22；原输入/预期保持，候选映射/误差/分母完整保存 |
| B 真实短媒体 | 编码、解码、帧重排、seek和轨道起点实际留下什么 | 7条路线、10件原件已冻结；70材料关系核对通过，尚未编码/解码 |
| C 视频模型采用实现 | 视觉时间组、位置、掩码和训练标签如何组织 | 待原文/代码接读与有限检查 |
| D CPU至多GPU完整设计 | 如何控制时长、采样、序列和资源比较模型 | 待固定真实模型、处理器、材料、评价与训练方案；不默认执行下载或收费作业 |

A的状态和时间是作者构造。保存的content_id是内容等价标签，尚未生成像素，不能称图像摘要或模型识别结果。来源快照在.references，版本和实际阅读范围在research/manifests与research/reading；不随仓库提交上游代码或工具二进制。

A的JSON不是ffprobe原始结构。B的桥接须保留原输出：例如FFmpeg的duration=0表示未知，转入本合同时应明确记为null，不将原0当成已知零时长；转换记录与原值同时保存。未来模型输入不传作者state、content_id或答案标签，原始时间坐标可按实验政策提供，避免把验证真值泄漏给模型。


## 运行A

只使用Python标准库。从仓库根目录执行，输出必须是本Lab结果目录下尚不存在的新目录：

```sh
python labs/107-video-time-evidence/timeline_probe.py --output labs/107-video-time-evidence/results/my-timeline-run
```

不要使用python -O。核对器会先验证四份执行前原件身份，之后保存输入、预期、规格和本次源码副本，再执行处理器。已有目录、仓库外路径与优化模式已实际拒绝，原first-run-v1未被覆盖。

results.json保留23项实际输出，report.json记录逐项比对和22个真实异常原因。输入两JSON的actual_results=null仍是冻结时状态，不能回写为成功；实际成功证据来自独立结果目录。23+22的范围没有覆盖所有可能的视频输入，尤其不是FFmpeg或模型的性能/语义测试。

详细运行与章节检查见[本轮记录](../../research/reading/multimodal-video-timeline-runtime-v1.md)。四槽全部成功却没有灯亮证据；八槽只有5个不同源帧；50ms容差为7/8。这些值对应作者时间表，不是识别率。B需建立实际像素和媒体后才能讨论编码/解码结果。


## B执行前材料

[MEDIA_SPEC_V1.md](MEDIA_SPEC_V1.md)与media-plan-v1.json固定七条媒体路线。materials-v1保存4种RGB状态、13帧/8帧序列与合成PCM，已按全部坐标/样本核对。当前只完成原始材料生成；编码、解码和播放都尚未执行，actual_results=null。冻结10件原件后再写核对器，运行记录必须另存新目录。
