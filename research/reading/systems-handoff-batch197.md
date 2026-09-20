# 系统/应用研究交接：第197批

2026-09-20。194–197新增41个母集路径记录。未运行上游、未调用付费模型、未改书稿或发布；完整资料/媒体审校仍未完成。

## 本轮完成

- 194：GPU中英图16路径，11张静态图实际逐张看，5个英文路径与中文下载字节完全相同。分清整卡/芯片/SM/程序层级；完整die结构和销售SKU启用规模不能互换，延迟表不是无条件常数。
- 195：benchmark中英图16路径，11张逐图看，5个字节重复。时间轴、双轴吞吐、分位数、能力榜单、分类图均结合正文引用上下文。
- 196：请求旅程与采样4张解释图、中英2张封面、1张交流群二维码均实际静态查看。二维码只按README上下文判社群入口，没有解码或入群；封面上的装饰曲线不作为实验数据。
- 197：2份GIF全部解码栅格已按时序查看，但没有在播放器实时播放，故台账仍保留partial，`frame_visual_review_complete=true`、`real_time_playback_performed=false`。Ring共12帧/6秒，3张原像素接触图全看；Learning共157帧/15.7秒，102种不同完整像素在26张接触图全看，55帧有完全相同RGB像素SHA映射。所有解码帧alpha=255已核，去重不丢透明状态。原GIF未改，读取副本与完整帧序/时长/像素哈希在`systems-gif-evidence/index.json`。

zero-to-sglang母集67媒体现均有逐项记录：48教学静态图、14字节重复、3非教程封面/邀请、2动画partial。该仓库没有“无记录媒体”不代表实时播放或外链站点验收完成。

## 对本书的价值与疑点

1. 中英benchmark图5-4脚注N是生成token总数，却将首个token之后的TPOT写成`(tn-t1)/N`，应为`N-1`（N>1）。正文200token例子正确按199个间隔，图文冲突。自己的3个时间戳250/275/300ms反例给25ms，而图式为50/3ms；保存于`systems-sglang-benchmark-arithmetic.json`。TTFT箭头没对齐t0/t1、把首采样强塞decode、把TTFT全称prefill也需避免。课程应明确计时点和首token边界。
2. Artificial Analysis截图的费用轴是每Intelligence Index任务的加权美元成本；旁文说每token成本，二者不同。不同截图版本也不一致。只读历史截图、指标与条件，没有转写成当前模型存在性/价格/排名保证。
3. GPU执行图的“所有线程执行同一指令”需限定warp内活跃线程，不是全GPU锁步；图中每scheduler下不同数据类型管线也不是永久只支持一种类型。global/local/shared的逻辑作用域与物理位置、生命周期需要分开。
4. Ring GIF确实区分“已经参与计算”与“当前显存驻留”。但TP头区间、CP rank与KV块包含哪些head没说完整；Q×KV只是缩写，图不能替代online softmax或完整并行布局推导。
5. Learning GIF实际只录外站chapter07第4–7步：请求6分配5页（13/35/60/82/104）、请求5归还14页（41free）、请求7再用8页（1/17/29/44/45/61/77/114），最后按空闲页与所需页比较准入。64GB余量、vLLM16token/SGLang1token每页是动画设定/历史描述；分页仍需考虑末页浪费、预留池、共享引用、前缀cache保留。撤回最新请求也不是所有实现的必然规则。没有把这些截图事件当运行中的allocator日志。

## 最新覆盖

固定11仓库母集6060；下载3323，SHA失败0；批记录3268，加39短稿为3307记录路径；独立完整教程仍602。full_text_read2341包括代码/配置/媒体；duplicate97、non_tutorial864、partial5、unrecorded2753。

媒体2579；无逐项记录2380（2368图像类含其他未核GIF、12音视频）。其中至少1344由独立正文引用。已按实际上下文分类121，2458仍待分类。2份新GIF虽完整栅格已看，仍有明确实时播放未完成标记；另3项早期遮挡截图继续partial。不能通过记录数量清零这些差异。

全母集审计、旧队列刷新、显式上下文合并均已实际运行。`all_reading_complete=false`和`image_audio_video_review_complete=false`。13个Notebook PNG、200HTML、8JS输出仍只有前期结构盘点，未经逐项查看/执行部分不自动通过；39短稿、9不完整上游稿、2损坏Notebook格式、未固定外部依赖保留原清单。

下一步仍是hello-gpu其余关键图、RAG/Agent原理图与正文所依赖截图；实时动画播放及Notebook富输出另保留明确范围。阅读属于教学观察，不沿社群入口/业务领域材料拓展课程或产品审计。

文件：`systems-batch194–197*.jsonl`与对应`systems-media-context-batch194–197.jsonl`，`systems-sglang-benchmark-arithmetic.json`、`systems-sglang-gif-metadata.json`、`systems-gif-evidence/`；最新统计以`systems-corpus-audit-summary.json`和`systems-media-context-summary.json`为准。
