# 把 WebM 存成 recording.wav，识别程序到底读到了什么

固定 Electron 转写课的英文 500 行已经通读，包括录音、IPC、云端请求、本地包装库和打包。简中稿的实验先用固定文本验证界面，再整理可修改的现场报告。英文异版则给出两条识别路径的具体代码。其余八种语言各选读 12 个非空行，另对照全部 28 个标题的层级及 17 个围栏的语言标签。[逐份阅读范围](easy-vibe-electron-audio-20261210.jsonl) · [英文固定原文](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/en/stage-3/cross-platform/electron-voice-to-text/index.md)

教程的渲染进程请求 16 kHz 输入，把录音编码成 WebM/Opus。接着主进程给临时文件取了 WAV 后缀，把收到的字节直接写进去。读到这里有两个不同的问题。写盘时有没有转码？实际调用的包装库会不会代为转换？

本次在临时目录生成 1 秒、16,000 个采样的单声道方波，用 FFmpeg 编为 WebM/Opus。把编码结果原样复制到一个以 `.wav` 结尾的文件，核对两个文件字节完全相同。FFprobe 在这个副本内识别出 WebM 容器和 Opus，所报解码流采样率为 48 kHz。这个数值属于构造的编码流，无法据此反推录音设备实际采样率。[复算脚本](easy-vibe-electron-audio-20261210.py)

| 传给哪个入口 | 使用的输入 | 实际结果 |
| --- | --- | --- |
| 固定版本的 `readWav` | 后缀为 WAV 的 WebM 副本 | 读文件头时拒绝，提示期望 RIFF/WAVE。 |
| 同版本的 `convertToWavType` 再接 `readWav` | 同一个错误后缀的副本 | 包装库检查文件头，调用 FFmpeg 转为 16 kHz 单声道 PCM16，替换该临时路径的内容。读取为 16,000 个样本。 |
| 同一转换函数 | 正常命名的 WebM | 另建同名 WAV，原 WebM 字节保留。两种路径解出的 PCM 样本逐字节相同。 |
| 同一转换函数 | 最初生成的合规 PCM WAV | 返回原路径，原文件字节相同。 |

教程没有固定绑定库版本。本次按 npm 发布的 0.4.1 对应 Git 提交 `c3654f9b` 核对。只编译并运行该版输入转换和 WAV 读取函数及其依赖。由此可以解释“错后缀却能工作”的一种具体原因。还核到该版 `nodewhisper` 明确返回字符串，另有返回结构化结果的入口；教程示例却对结果调用 `.map`。只核对接口与前处理，没有启用麦克风、下载模型、运行转写或测中文正确率。[固定转换函数](https://github.com/ChetanXpro/nodejs-whisper/blob/c3654f9bdf9ff47ae3699f5b026e41138338ca6f/src/utils.ts) · [公开返回类型](https://github.com/ChetanXpro/nodejs-whisper/blob/c3654f9bdf9ff47ae3699f5b026e41138338ca6f/src/index.ts#L51-L64) · [运行回执](easy-vibe-electron-audio-20261210.json)

复查时从[小文件清单](../manifests/nodejs-whisper-20261210.json)取得固定文件置于所列缓存。核对了包版本、MIT 许可、类型、上述两个函数和调用位置。项目原有 Node、esbuild、FFmpeg 与 FFprobe 就绪后，在根目录运行 `python -B -X utf8 research/reading/easy-vibe-electron-audio-20261210.py`。脚本只处理自己的临时文件。
