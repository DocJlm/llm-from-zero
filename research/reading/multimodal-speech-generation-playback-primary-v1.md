# 1610播放时钟：限定来源阅读

2026-10-16。W3C《Web Audio API》2021-06-17推荐标准仅选读六条定义/方法；不是整规范通读，也没有操作浏览器或音频设备。官方固定URL：https://www.w3.org/TR/2021/REC-webaudio-20210617/ 。

ef037c下载原HTML，2592313B/SHA3cbf9bd1d80ee85616498eedeaedbb034843b676a7c30b01ffa17b0dfc945540；原版权段随快照保留在.references/multimodal-speech-generation/webaudio-rec-20210617，不提交上游HTML或复制实现代码。aaad87完整读六个选定dt条目及其参数/步骤，合计9379B提取文本；相邻历史MDN兼容信息不采用。0e9e2e首次打印在Windows GBK输出勾号时失败，显式UTF-8后重新提取/阅读，没有重新下载或据首次失败标已读。

| 条目 | 具体观察 |
|---|---|
| currentTime | 音频图时间坐标，不能直接当设备发声时刻。 |
| baseLatency | 只涵盖输出链一段，不是端到端延迟。 |
| outputLatency | 设备输出估计，与模型耗时分开。 |
| getOutputTimestamp | 对应两个时钟；邻近转换仍是估计。 |
| start | 按音频坐标调度，并有调用状态约束。 |
| stop | 调度停止、后次调用可替代；不代表撤回已发声音。 |

文件与片段HTML行范围见manifests/multimodal-speech-generation-playback-primary-v1.json及同名阅读JSONL。没有新增整篇论文、完整规范或Datawhale阅读数。

第6节和B采用上述时钟区别；所有20ms量子、320ms内容、乱序/取消/尾部政策及手算时刻均由作者另行定义，不称W3C强制行为或Moshi真实播放日志。Moshi v2/固定服务与streaming文件沿用此前完整或注明范围阅读，不新增通读次数。B当前只有执行前规格/事件材料，暂无运行结果。
