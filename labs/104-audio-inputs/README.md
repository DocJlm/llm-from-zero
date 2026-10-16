# Lab104：声音输入里的采样、窗口与长度

先观察一个可检查的现象：`tone_1k_16k.wav` 与 `relabel_8k.wav` 的PCM载荷完全相同，后者只改文件头里的采样率。重新读文件后，时长从1秒变成2秒，按各自采样率解释的DFT主峰从1000Hz变成500Hz。给数组换标签不会替你完成重采样。

本实验是1608的配套，当前完成**原创基础材料与CPU数值检查**。真实重采样、固定Whisper前端桥接、连续/离散音频表征比较尚在制作。完整计划见 [DESIGN.md](DESIGN.md)。此处保存程序实际输出；没有声称跑了语音识别、听感评价或声码器。

## 已有文件

- `make_materials.py`：生成13个原创PCM16 WAV，不调用模型、网络或录音设备。
- `materials/reference-v1/manifest.json`：逐文件采样率、声道/布局、有效采样帧、时长、整体与PCM载荷SHA；同目录13个WAV为实际材料。
- `analyze_materials.py`：重新读WAV，测量信号/时间窗，并检查有手算依据的关系。频谱由NumPy计算，明确采用周期Hann、FFT400、hop160；不是在调用Whisper。
- `results/reference-v1/checks.json`：10组首次检查全部通过，Python3.13.7/NumPy1.26.4/CPU的实际结果。各检查写出expected/observed，不只有“通过”。

## 自己运行

在仓库根目录、装有NumPy的Python环境中执行。下面用新目录保护已冻结的reference-v1；不要覆盖旧结果。脚本会拒绝已存在的输出目录。

```powershell
python -X utf8 labs/104-audio-inputs/make_materials.py --out labs/104-audio-inputs/materials/my-run
python -X utf8 labs/104-audio-inputs/analyze_materials.py --materials labs/104-audio-inputs/materials/my-run --out labs/104-audio-inputs/results/my-run
```

两步完成后打开 `checks.json`，先看 `passed`，再对照每组 `expected/observed`。不通过时保留文件和环境信息，不要修改参考值来追求绿色。

| 检查 | 具体观察 | 推论范围 |
|---|---|---|
| B01 身份 | 13个WAV/载荷SHA、形状、采样率、长度全部与清单一致 | 文件与数值可追溯，不代表听感已评审 |
| B02 标签 | 同载荷，时长1/2秒、DFT主峰1000/500Hz | 只改采样率标签改变了时间解释 |
| B03 混叠 | 3kHz与5kHz余弦以8kHz采样，量化后载荷相同，主峰均3000Hz | 这些采样值无法区分这两个原信号 |
| B04 声道 | 左右各有RMS约0.35355，等权平均严格为0 | 此例有相消；不是所有下混都会如此 |
| B05 相位 | `x`和`-x`波形不同，功率谱最大差0 | 功率丢掉了这一相位区别，不能说所有相位问题都无解 |
| B06 顺序 | 整段幅度谱相对最大差约1.14e-16，局部主峰400→2000与2000→400 | 这里是半周期循环移位；不能推广到任意片段排序都保持谱 |
| B07 窗 | 1秒居中101帧、去末帧100帧、不居中98帧；补至30秒后去末帧3000帧 | 计数依赖明确边界规则；拒绝200点是本实验合同 |
| B08 PCM | 归一化端点-1与32767/32768；过载正弦有6000个值落在上下限 | 饱和后不能靠除以32768恢复过载峰形 |
| B09 对数 | 作者功率数得到静音-1.5、单独微弱项-1.5、混批-1、大功率例2 | 三步代数不构成[-1,1]硬限幅；未执行真实mel前端 |
| B10 补齐 | [2,4]均值3；加两个0后1.5；加两个-20后-8.5 | 补值不等于忽略；这只是池化算术，未运行注意力模型 |

`sample_frames` 指各声道同时采样的时刻数，`scalar_samples=sample_frames*channels`。解码布局始终为 `[time, channel]`，显式选择/混合声道后才得到一维数组。这里所有声音由解析式或作者整数生成，不含人的语音和个人信息。

WAV可以供读者自行试听，但本批记录 `auditory_review=false`；程序测量和人工听过是不同证据。`pcm_extremes` 只有5个样本，`short_200`只有12.5ms，是数值边界材料，不是有意义的听感样本。不把这些纯音的ASR输出当成自然语音理解分数。

## 来源与修改关系

素材和生成/分析代码是本书原创。Hann/STFT计数的对照使用 [PyTorch 2.9 STFT](https://docs.pytorch.org/docs/2.9/generated/torch.stft.html) 与 [Hann window](https://docs.pytorch.org/docs/2.9/generated/torch.hann_window.html) 的明确参数约定；代码用NumPy独立实现，不假装具有库全部功能。

B09采用 [Whisper固定release audio.py](https://github.com/openai/whisper/blob/31243bad24cc746f07d4c8bfdd2d974872cb1803/whisper/audio.py#L154-L157) 的数学操作，在作者给定功率上用NumPy演算。上游代码MIT，本批没有把整份上游代码复制进Lab。原快照、SHA和限定阅读范围见 `research/manifests/multimodal-audio-whisper-v1.json` 与 `research/reading/multimodal-audio-whisper-v1.md`。
