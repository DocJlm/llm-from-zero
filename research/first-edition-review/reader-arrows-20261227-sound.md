# 声音示例、负例和视频轨道的实际分布

与[本轮读者提交](reader-arrows-20261227.md)使用同一份预演产物。网页、下载包、内层成员和 Git 历史的计数不能混用。同一份声音在网页和 ZIP 各放一次会留下两个位置。

## 从名字查到内容

[核对程序](reader-arrows-20261227-sound.py)按两个分发目录的文件数与字节总和核对，进入 5,078 个 PK 容器、1 个 tar 以及 27 个其余 gzip 流。按扩展名和文件头分别看，候选 WAV 位置为 1,871 个，符合 WAV 标记并能按头部读取样本的有 1,864 个。另有 58 个 FLAC 位置。识别到 3 个 MP4、2 个 MKV 位置，合并相同内容后是 4 份视频，FFprobe 读到的流均为视频。既有[素材配对](media-lookup-20261227.md)按站点文件和 ZIP 首层成员查相同内容，与本次递归范围不同。

七份有 WAV 扩展名却不含 WAV 头的文件都在 Lab153 的当前完整包。逐项将包内短字符串与生成它们的程序行核对，确认是故意构造的反例。以下文件名按实验原目录定位，回执中记录了对应包内程序与行号。

| 来源 | 位置数 | 测试条件 |
| --- | ---: | --- |
| [协议检查](../../labs/153-beat-preservation/check-protocol.py#L54) | 1 | 把坏输入写回去后重算摘要，测试是否还会检查音频本身。 |
| [评分检查](../../labs/153-beat-preservation/check-evaluation.py#L26) | 2 | 两个版本各损坏一个编辑输出。 |
| [生成恢复检查](../../labs/153-beat-preservation/check-generation-state.py#L71) | 3 | 改动已完成的输出，另有两种改动源文件的条件。 |
| [参考检查](../../labs/153-beat-preservation/reference.py#L34) | 1 | 与短音频、错误采样率和双声道分开的损坏样本。 |

因此“能按 WAV 读取”也不等于“通过该实验的信号要求”。本轮静态查包，没有重新执行这些生成任务。

## 一千七百零五个位置怎样核清

[Lab153 的生成程序](../../labs/153-beat-preservation/build-data.py)给每个场景保存四秒、8 kHz、单声道的 16 位声音。先核当前包数据清单中 6,952 个位置的长度和 SHA-256，再对回 768 个场景、32 个模板和 6,144 条请求。训练、开发、测试分别使用 24、4、4 个互不重叠的模板，对应 576、96、96 个场景。

每个场景有一道只读视频的生成题，另有七道用该场景原音的编辑题。逐条核对了 768 份原音与七倍的 5,376 条编辑输入、场景编号、划分和任务类型。768 份原音的文件摘要互不相同。其余 937 个 WAV 名称中，32 处和原音字节相同，898 处有 WAV 头但与这 768 份都不同，7 处是上面的反例。898 不是不同声音数，整个包 1,705 处内容合并后只有 847 个完整文件摘要。这里未评判听感、同步好坏或模型能力。

## 读者可以从哪里确认出处

- 朗读实验使用 [OpenSLR SLR12](https://www.openslr.org/12/) 的 test-clean 选段。项目页标示 CC BY 4.0。对照[原件声明](../../docs/public/labs/clock-asr-samples/SOURCE-LICENSE.txt)、[人员与变更](../../docs/public/labs/clock-asr-samples/CREDITS.txt)及[使用记录](../../docs/public/labs/clock-asr-samples/samples.json)。四段各三种处理的文件和 PCM 摘要、采样率与[既有转换回执](media-lookup-20261227-materials.json)逐项相同。12 份文件以及三份说明分别在网页与 speech-clock.zip 各一份。核查所依据的[CC BY 4.0 第 3 节](https://creativecommons.org/licenses/by/4.0/legalcode.en#s3a)涉及署名、来源、许可和变更提示。仍需按具体材料区分适用范围。
- 语音生成实验使用本书文字及两种预置声线。对照[固定模型卡](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh/blob/01e7505bd6a7a2ac4975463114c3a7650a9f7218/README.md)与[项目仓库](https://github.com/hexgrad/kokoro)。这两处提及模型与权重的许可。本次没有找到由它们单独给这些具体输出出具的分发说明，未把权重声明改写成对声线或输出的额外授权。模型讨论列表未取得，不能据此断言该处是否另有声明。与[原记录](part16-voice-record/lesson.json)相符的 FLAC 为 29 份，含 zf_001 的 17 份和 af_maple 的 12 份。它们与[合成说明](../../docs/public/labs/generated-speech/CREDITS.txt)在网页和 speech-generation.zip 中各有一份。未产生新讲解录音。
- 其他声音包括[采样实验](../../docs/public/labs/104-audio/ORIGIN.md)、[画声位置](../../docs/public/labs/141-av-layout/SOURCES-v1.txt)、[分层表示](../../docs/public/labs/142-music-hierarchy/SOURCES-v1.txt)、[参考信号](../../docs/public/labs/143-reference-voice/SOURCES-v1.txt)与[节拍](../../docs/public/labs/153-beat-preservation/SOURCES.md.txt)。本次按位置和摘要分组，不把同一实验内所有文件笼统判定为已许可。视频预览可对照[取帧说明](../../docs/public/labs/video-selection/CREDITS.txt)。

程序重读本地 16 份旧讲解对照。历史扫描、分包逐字节核查和分包内识别为 WAV 后读取的 PCM 都没有命中对应完整原件。没有试听，也没有尝试辨认讲者。查到的容器、样本、声明位置和反例见[合并回执](reader-arrows-20261227.json)中的 sound，历史另见 historyScan。
