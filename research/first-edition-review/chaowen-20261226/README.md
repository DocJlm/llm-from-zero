# 两份新讲解怎样与原实验分开

## 2026-12-26 结论

教材不需要配音。这一对候选只保留本次已经完成的技术试验，未获新版人工听核，不用于网页和读者包。停止补录和试听。声学帧实验可以完全依靠程序生成的无语音信号。下方生成步骤和来源供追溯旧试验。

[导入核对](workspace.py)在两个新建的本机 Lab114 工作库分开执行，[核对结果](workspace.json)逐字节相同。四张图的五个视图保持一致，两段新音频都无法通过旧摘要。每个工作库实际执行两次识别，重试复用原记录。替换派生字段或沿用旧版引文均被拒绝。原讲解的“又處於90”和更正中的“六改為七”都能在各自新转写里准确定位。第一句是识别错误，恰好说明字面定位不能判断原意。隐藏更正后读取返回 redacted。没有改用这组结果替换原书的转写或听核。

[输入检查](processor.py)用已核对摘要的固定 Phi-4-multimodal-instruct 处理器、分词器和[独立特征算法](../../phi-vision-pages-v1/check-input-processors.py)，在 CPU 上分别处理再合批。两次[结果](processor.json)一致。两段分别有 1875、1600 帧，实际音频占位符为 235、200 个。批内第二条的特征末端补 275 帧，文字开头补 35 位。按各自的掩码取出后与单独处理一致。没有加载 Phi-4 权重或跑生成。上述数值仅适用本次候选。

复核时在下方准备工作完成后，将 OMP_NUM_THREADS、OPENBLAS_NUM_THREADS、MKL_NUM_THREADS、HF_HUB_OFFLINE 都设为 1，使用 `.venv-asr/Scripts/python.exe -I -B -X utf8 "$src/workspace.py" $dir` 与 `python -I -B -X utf8 "$src/processor.py" $dir`。后者还需[固定的预处理快照](../../manifests/microsoft-phi-input-processors-20261114.json)。运行会新建独立工作库并写出两份检查结果。

2026-12-26。沿用 [Lab114 的两段原创脚本](../../../labs/114-multimodal-evidence/material-b-v1/speech-scripts.json)，按字标注读音，在本地 CPU 上用独立语音重新合成。没有把 Huihui 录音送给合成器，没有复刻它的音色。旧版录音、[听核](../../../labs/114-multimodal-evidence/material-b-v1/material-review-v2.json)、历史转写与网页仍保持原样。此处为候选声源的离线验证，未发布。

## 来源与署名

- 中文声源为 [Piper 超文中等质量版](https://huggingface.co/rhasspy/piper-voices/blob/6992629d6fdfcf57cbf19cae34e747a532a390f6/zh/zh_CN/chaowen/medium/MODEL_CARD)，一位说话人，22,050 Hz。固定模型的 SHA-256 为 `83a5268616ad0aa2d3e2b67158824b5e23b24e0973473ce28859c059457b824e`。模型卡标注中文数据来自 [OHF-Voice/voice-datasets 的 chaowen](https://github.com/OHF-Voice/voice-datasets/blob/1692a7c509e35eceb5d3bd6a7581a104629ded0f/README.md)，该数据集声明使用 [CC0](https://creativecommons.org/publicdomain/zero/1.0/)。
- 这份模型卡明确标出从 [hifi_tts_92](https://huggingface.co/rhasspy/piper-voices/blob/6992629d6fdfcf57cbf19cae34e747a532a390f6/en/en_US/hifi_tts_92/medium/MODEL_CARD) 微调。其基础模型从头训练。基础录音为 Cori Samuel，Hi-Fi TTS 第 92 号说话人。Hi-Fi Multi-Speaker English TTS Dataset，NVIDIA Corporation，Bakhturina、Lavrukhin、Ginsburg、Zhang，2021。[数据说明](https://www.openslr.org/109/) · [论文](https://arxiv.org/abs/2104.01497) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。
- 本书自行编写中文内容和音节标注，使用上述模型合成，拼接语句、调整间隔与整体峰值、重采样至 16 kHz，输出单声道 PCM16。没有使用真人原声片段作教材音频，不暗示原作者或机构认可本书。
- [Piper 的说明](https://github.com/OHF-Voice/piper1-gpl/blob/5c537beb366e6bec94f217a8a8953362d68b9922/docs/LICENSING.md)区分引擎、训练资料与模型，项目没有另授模型许可。[训练来源列表](https://github.com/OHF-Voice/piper1-gpl/blob/5c537beb366e6bec94f217a8a8953362d68b9922/docs/COMMERCIAL_USE.md)按数据来源分组，同名旧版可能使用不同基础模型。这里把两层数据来源和署名均保留，不据此把权重标为 CC0，也不将此记录当作法律意见。候选音频随网页或下载包使用时应一并带上来源、上述署名和修改说明。没有随教材提供模型权重、训练数据、上游程序或凭据。

## 同一个数字为何要核第二遍

原先三组按标点分开合成。Whisper tiny 有时把“六除以九”转成了“入除十九”。另一套中文识别在这三组主讲解中也都没有逐字写对这个片段。在同一个识别器上，旧录音作为对照，两段去除脚本中的句号、分号、逗号后与识别文字一致。这里只能判断具体的识别结果，不能仅凭识别文字评断音频中的每个字。

后四组只改变一次送进合成器的文字范围，或在输入中增加标点停顿，保持原有汉字及注音顺序。两组主讲解和一组更正被第二个识别器完整转对，选主讲解 read-d、更正 read-b。前者整段一次合成，后者分三次，数字前留停顿。所选两组在同一环境重新运行，两次生成文件和第二识别器的输出逐字节一致。

| 候选 | 采样点 | 完整帧 | 每八帧一组 | 摘要开头 |
| --- | ---: | ---: | ---: | --- |
| 原讲解 | 300,250 | 1,875 | 235 | 1a7ded328707 |
| 更正 | 256,269 | 1,600 | 200 | 9484588414f4 |

[首轮检查](pilots.json)和[断句对照](comparison.json)保留未选中的结果。两种识别器均未给参考文字提示。选音参考了识别结果，不能把被选中后的符合率当成未见样本准确率。Whisper tiny 在所选素材上仍有错字。合成调用的起止采样点只表示拼接位置，不提供逐字对齐。原用户试听结论仅绑定原件，本次自动核对不计为人工听核。

## 复核

[来源清单](sources.json)固定了原脚本、注音、版本和文件摘要。读过 [拼音拆分与编号](https://github.com/OHF-Voice/piper1-gpl/blob/5c537beb366e6bec94f217a8a8953362d68b9922/src/piper_tts/phonemize_chinese.py#L296-L366)和[推理输入](https://github.com/OHF-Voice/piper1-gpl/blob/5c537beb366e6bec94f217a8a8953362d68b9922/src/piper_tts/voice.py#L656-L684)的相应片段。按本书这两段脚本自行组织编号和输入，声母、韵母和声调后填一个分隔位，标点也单独处理。固定配置为 256 个预留符号位置，映射实际用到 0 至 72。初次把两者混为一谈，已拆成两个检查。使用 [ONNX Runtime](https://onnxruntime.ai/docs/api/python/api_summary.html) 1.23.2、NumPy 1.26.4、SciPy 1.16.3。重采样比为 320/441。程序要求新输出目录，既有运行不能覆盖。

私有工作目录位于项目外，本次使用本地应用数据目录的 `llm-from-zero/voice-check-20261226`。从上述 Piper 语音库固定版本读取中文目录的三个原件，配置另存为 refs/voice.json，模型和 MODEL_CARD 用原名，目录的文件树响应存为 refs/weights-tree.json。英文基础模型卡另存为 refs/base-MODEL_CARD。另把固定 Piper 仓库 docs 下的两份许可说明、src/piper_tts 下 phonemize_chinese.py、voice.py、phoneme_ids.py 以文件原名放在 refs，中文数据仓库的 README.md 另存为 voice-datasets.md。先按清单核文件，本书不自动安装模型。

两个识别环境相互独立。第一套用实验原有的 [.venv-asr 所需版本](../../../labs/114-multimodal-evidence/whisper-model-lock-v1.json)、原生 Whisper tiny 与 [Lab114 接口](../../../labs/114-multimodal-evidence/whisper_adapter_v1.py)。第二套用 [SenseVoiceSmall](https://huggingface.co/FunAudioLLM/SenseVoiceSmall) 的[固定转换版](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/tree/2365baeacb507f821a0c8120fcee3d484dba7a07)，按[模型许可](https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE)单独核对。recognizer 目录保留 model.int8.onnx、tokens.txt 以及 sherpa-onnx 和 sherpa-onnx-core 2.0.4 的两个 Windows wheel，安装到同级 site 子目录。文件摘要见[第二识别器程序](recognize.py)。只对本书样例做本地识别。

在仓库根目录用 Python 3.13.7。以下 `$dir` 指已备好上述输入的项目外目录。各阶段检查退出状态，运行检查脚本时只重读既有文件。

```powershell
$src = 'research/first-edition-review/chaowen-20261226'
python -I -B -X utf8 "$src/synthesize.py" $dir pilot-a default
python -I -B -X utf8 "$src/synthesize.py" $dir pilot-b measured
python -I -B -X utf8 "$src/synthesize.py" $dir pilot-c even
python -I -B -X utf8 "$src/synthesize.py" $dir pilot-b-repeat measured
python -I -B -X utf8 "$src/cadence.py" $dir read-a joined steady
python -I -B -X utf8 "$src/cadence.py" $dir read-b brief steady
python -I -B -X utf8 "$src/cadence.py" $dir read-c marked steady
python -I -B -X utf8 "$src/cadence.py" $dir read-d long steady
python -I -B -X utf8 "$src/cadence.py" $dir repeat-b brief steady
python -I -B -X utf8 "$src/cadence.py" $dir repeat-d long steady
$clips = @('pilot-a','pilot-b','pilot-c','read-a','read-b','read-c','read-d')
.venv-asr/Scripts/python.exe -I -B -X utf8 "$src/asr.py" $dir $clips
$env:PYTHONPATH = Join-Path $dir 'recognizer/site'
python -B -X utf8 "$src/recognize.py" $dir original $clips repeat-b repeat-d
python -I -B -X utf8 "$src/check.py" $dir
python -I -B -X utf8 "$src/compare.py" $dir
```
