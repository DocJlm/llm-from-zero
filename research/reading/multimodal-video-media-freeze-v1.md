# Lab107 B素材与媒体执行前冻结

2026-10-17，父dab70f0e2a6021c7ec9fd701e8c12dcbe27d086c由d9b3a5核洁净=origin/main。A23+22和前三节候选保持，不因B开始而重跑。

9c6e18新增固定FFmpeg提交的demuxers/muxers/encoders三文字快照及六份本地帮助，随后补NUT/s16le帮助。bea92d/655021实际选读三个新文件636行，加既有filters的atrim/format115行；合751行，全部为局部阅读。db423d/cec3dd/655021核采用帮助条目，ebe790逐项落12条记录。没有论文或Datawhale新增全文、工具安装或媒体执行。来源见manifests/multimodal-video-media-primary-v1.json和reading/multimodal-video-media-primary-v1.jsonl，快照仍不提交。

采用rawvideo时明确RGB24、96×64和25fps，原始字节本身没有头；原s16le也不带时间戳，媒体索引必须另留。libx264rgb接受RGB，本B选QP12有损重排路线，要求真实B帧/包倒序及逐帧误差；FFV1路线必须逐RGB字节相等。音画共时钟用NUT，逐流有理time_base仍以实际探测为准。concat的文件边界、atrim的时间/样本区别及MP4时基作为采用前核查，未冒称整个规范/编码器通读。

3b6719由作者生成器写四种完整RGB状态、13帧CFR序列、含显式终点标记的8帧VFR序列、26880个48000Hz单声道PCM样本，共7原始文件。素材是几何图形与20ms合成方波，没有真人内容、模型图像/声音或外部视频。文件中不画答案标签，模型以后也不接收state/content_id。

575aa2独立按坐标优先级逐一检查24576个像素位置，按样本分段核26880个PCM值，核颜色面积/逐帧身份、共同时间/裁剪/差值以及命令数组，70条材料关系通过。它没有调用生成器的绘制函数，没有运行编码器、解码器、探测器或播放器。此结果是素材自洽检查，不是B七条媒体路线通过。

MEDIA_SPEC_V1.md与media-plan-v1.json固定B01无损CFR、B02含终点标记的指定PTS、B03有损重排、B04非零音画起点、B05分别归零、B06共同裁剪/重置、B07seek与精确筛帧对照。B02完整文件八帧不能隐藏最后E0；duration作为实际观察，不将改PTS误当全部持续时间已改。B03每帧MSE≤36/任一通道误差≤32预先固定；B04/B05/B06音频逐字节比对，分别归零预期造成50ms偏移。B06保留整帧后的尾时长不伪装恰好0.25秒。B07不预设seek必须正确或必须出错，实际集合与全解码精确集合分别展示。

冻结对象是规格、计划、作者素材生成器及7原始文件，共10件；README是维护文件。身份及70项检查保存在video-media-freeze-acceptance-v1.json。本次actual_results仍null，正式1611仍无，网站235+7未构建。下一步编写媒体核对器，用新目录记录完整首轮命令/原stderr/ffprobe/解码字节和PNG目视结果；失败保留，不改输入/阈值迎合实跑。
