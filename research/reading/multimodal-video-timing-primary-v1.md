# 视频时间轴：采用的原始接口合同

2026-10-17。先解决1611的帧、时间和抽样，不把获取源文件当成阅读。固定[FFmpeg fa5a6055422a9e38905de9274e63f245cef96c57](https://github.com/FFmpeg/FFmpeg/tree/fa5a6055422a9e38905de9274e63f245cef96c57)，对应现有N-116328-gfa5a605542-20240718命令行程序，不声称这是最新版。cd3c31取得八源文件和提交元数据；版本命令与两个可执行文件身份在manifest，未解码或生成媒体。

## 实际读到哪里

41ae01读取ffmpeg.texi五段、ffprobe.texi四段；41fc1b读取三个结构头文件的指定字段、ffprobe.c打印和区间读取段，以及LICENSE.md前120行；ebd164补读五段滤镜文档、许可末9行、ffprobe区间例子末6行与itsoffset/itsscale20行。确切行范围以同名JSONL为准：只有LICENSE.md129行全文；七份文档/代码均是部分阅读，未读其他编解码器、容器实现、滤镜实现或整仓库。网页当前文档只作入口定位，采用合同按上述固定版本。

### 文件、包与帧

[ffmpeg.texi](https://github.com/FFmpeg/FFmpeg/blob/fa5a6055422a9e38905de9274e63f245cef96c57/doc/ffmpeg.texi#L88)的处理图把解封装得到的压缩包和解码后的画面分开。课堂应先给一排实际画面，再揭开文件层；不能从包数直接命名帧序号，也不能把图片列表中第一个元素说成媒体从零秒开始。

[packet.h](https://github.com/FFmpeg/FFmpeg/blob/fa5a6055422a9e38905de9274e63f245cef96c57/libavcodec/packet.h#L517)中PTS/DTS以所属stream的time_base计量，允许未提供时间；duration=0表示未知。[frame.h](https://github.com/FFmpeg/FFmpeg/blob/fa5a6055422a9e38905de9274e63f245cef96c57/libavutil/frame.h#L483)把帧PTS、触发返回该帧的包DTS及启发式best_effort_timestamp分开。后者不是摄像机采集时刻的真实性证明；本书须保存字段来源，不能悄悄用推估值补成原始值。

### 秒、起点和帧率

[AVStream字段](https://github.com/FFmpeg/FFmpeg/blob/fa5a6055422a9e38905de9274e63f245cef96c57/libavformat/avformat.h#L777)说明time_base是秒的有理单位；start_time可能未知，duration可能由码率/文件大小估计，nb_frames也可能未知。avg_frame_rate是平均量；r_frame_rate注明是推测的基准，不是每帧相同间隔的证明。AVFormatContext起点/时长与AVStream字段还不是同一个单位。

写作例子保留整数PTS和分数单位，先计算p×a/b，再减一个共同参考起点。音轨与视频各自减自己的第一帧会抹掉原相对偏移。这里解释的是媒体时间坐标，不把它推定为拍摄日期、现实事件的瞬时边界或声卡时钟。

### 探测、截取和改写是不同动作

[ffprobe文档](https://github.com/FFmpeg/FFmpeg/blob/fa5a6055422a9e38905de9274e63f245cef96c57/doc/ffprobe.texi#L149)明确show_entries不按请求字段顺序输出，程序应按JSON键取值；show_packets/show_frames分属包/帧。read_intervals的seek不精确，`%+duration`以实际找到的起点算终点，`%+#N`数包而非画面。

[ffprobe.c](https://github.com/FFmpeg/FFmpeg/blob/fa5a6055422a9e38905de9274e63f245cef96c57/fftools/ffprobe.c#L2920)确认打印帧PTS和best_effort时都使用stream.time_base。本版本read_interval_packets先用包PTS（缺时用DTS）判断区间，再驱动解码，最后冲刷缓存。故区间选项不能代替对解码后画面的精确时间筛选。show_frame仅读到视频字段段落，不声称全部函数已审。

ffmpeg输入`-r`会重建恒定间隔时间；输出编码`-r`可能增删帧。`fps_mode=passthrough`仍不能保证muxer不调整时间；copyts也有这条边界。输入-ss通常先seek到较早可寻址点，再在默认accurate_seek转码路径解码丢弃前段；streamcopy语义不同。示例命令必须说明是在探测、转码还是改写时间，不能以同一个“抽帧”覆盖三者。

### 抽样政策要留下原坐标

[filters.texi](https://github.com/FFmpeg/FFmpeg/blob/fa5a6055422a9e38905de9274e63f245cef96c57/doc/filters.texi#L14353)的fps会重复/丢弃帧，默认取近整，另有起点和尾端政策；select的n、pts、t分别是计数、tick和秒。trim筛选边界而不重置时间；setpts会改写PTS；settb改变时间单位。教材自己的nearest/区间采样不是这些滤镜的逐字实现，必须独立命名合同，记录请求时间、选中源帧、真实PTS及误差。

“相同帧数”不保证看见同一事件；“重复图片”可能对应不同有效时间。设四个均匀时间槽，逐槽选择最近源帧时，短暂闪灯可能完全不在输入内；在线选择还须禁止未来帧。时序评价先核模型实际收到的证据，不能用没有送入的画面责怪模型，也不能因未抽中就断言事件不存在。

## 许可与阅读复用

LICENSE.md全文区分默认部分、启用GPL/version3及外部库组合；当前工具配置含enable-gpl和enable-version3。只保存版本信息/身份，不分发工具二进制或复制上游实现。本记录不是对第三方重新分发方案的法律审计。

Datawhale start-mllm固定e167d64已有2026-09-19全文记录。99ea43仅定点复看第一章7—11、28—32和第五章139—143的视频提及；7cd7c4读取第三/五章原台账。第三章一度猜错文件名，后通过文件清单定位“多模态生成架构”，没有因此声称本批通读。它们提供架构和评测教学观察，不足以支持视频时间合同。Qwen2-VL旧全文/代码笔记已复查：视频处理器此前只读1—160行且未运行视频，后续须补读真正采用部分；旧Qwen3-VL记录也只是定点核查，不作完整报告阅读。

本批新增唯一Datawhale全文0、论文全文0、媒体执行0。下一步冻结作者时间表/采样反例与CPU检查合同；实际编码解码、视频架构原文、长视频/定位评测、真实模型资源设计另行完成。
