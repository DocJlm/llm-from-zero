# Lab104：声音输入里的采样、窗口与长度

先观察一个可检查的现象：`tone_1k_16k.wav` 与 `relabel_8k.wav` 的PCM载荷完全相同，后者只改文件头里的采样率。重新读文件后，时长从1秒变成2秒，按各自采样率解释的DFT主峰从1000Hz变成500Hz。给数组换标签不会替你完成重采样。

本实验是1608的配套，当前完成**原创基础材料、真实重采样、固定Whisper前端及两者的连接**，另有wav2vec2连续表示/量化目标、EnCodec残差量化/码率的作者算例和原整数打包器检查。完整计划见 [DESIGN.md](DESIGN.md)。此处保存程序实际输出；没有声称跑了语音识别、听感评价或神经声码器。

接续新增8组长度/输入合同检查，读取旧保存结果并做作者注意力、池化和分片场景演算，见本页末。正文九节与六完整解答已完成作者审校并接入正式页，8处交互与限定本地网站验收通过；见research/audio-inputs-integration-v1.json。

首版复核把上述 13 个信号实际送入固定 Whisper tiny 声音编码器，六组对照保存可复算的 log-Mel 和末层向量。1608 页面可试听并切换两段信号，实验包从该节下载。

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

## 真重采样与原版前端

新增的执行前规格为 [FRONTEND_SPEC_V1.md](FRONTEND_SPEC_V1.md)。本阶段8组重采样、13组原版前端、4条保存结果连接全部通过，记录分别在`results/resample-v1/report.json`、`results/frontend-v1/report.json`和`results/resample-frontend-v1/report.json`。原A层不重跑、不覆盖。

| 路径 | 实际做了什么 | 需要的工具 |
|---|---|---|
| `resample_probe.py` | 固定FIR真重采样，比较抽点、边界延拓、长度取整和显式卷积参考 | SciPy1.16.3、NumPy |
| `whisper_frontend_probe.py` | 校验原audio.py/utils三行helper/mel矩阵/许可后，在隔离包名下执行原前端 | CPU Torch、NumPy、FFmpeg、固定源文件 |
| `resample_frontend_bridge.py` | 读取已保存的实际重采样数组，显式float64→float32，再取raw/padded特征 | 同一固定前端；不再重跑重采样 |

先取得四个小型前端源文件和许可；获取脚本仅使用Python标准库，不下载模型权重。已有文件必须与固定SHA一致，否则拒绝覆盖。

```powershell
python -X utf8 labs/104-audio-inputs/fetch_whisper_frontend.py --out .references/multimodal-audio/whisper/code
```

在装有SciPy1.16.3与NumPy的环境运行重采样，在装有CPU Torch与NumPy、PATH可找到FFmpeg的环境运行前端。下面每个输出目录都应是新的；两个环境也可以是一个同时满足依赖的环境，但应保留它自己生成的版本记录。

```powershell
python -X utf8 labs/104-audio-inputs/resample_probe.py --materials labs/104-audio-inputs/materials/reference-v1 --out labs/104-audio-inputs/results/my-resample
python -X utf8 labs/104-audio-inputs/whisper_frontend_probe.py --source-root .references/multimodal-audio/whisper/code --materials labs/104-audio-inputs/materials/reference-v1 --out labs/104-audio-inputs/results/my-frontend
python -X utf8 labs/104-audio-inputs/resample_frontend_bridge.py --source-root .references/multimodal-audio/whisper/code --resample-results labs/104-audio-inputs/results/my-resample --out labs/104-audio-inputs/results/my-bridge
```

这次重采样报告记录Python3.13.7/NumPy1.26.4/SciPy1.16.3；原版前端报告记录Python3.13.7/NumPy2.3.5/Torch2.9.1+cpu。跨环境的连接保留源数组身份和类型转换误差，不假装它们出自同一环境。下载器本批校验的是已存在的四个原件，没有为此重复下载。

读结果时，注意以下区别：

- 内部误差与边界误差分开。3k音调升采样的内部最大绝对误差约0.000996，边界约0.338991；有限输入的零延拓并不保证端点幅值保持。
- 48k混合音降至16k时，直接抽点产生4k折回；固定滤波后这项幅度在指定内部区间下降约67.83dB。它是材料/参数特定的观察。
- 48001点降3倍得到16001点；不能把ceil舍入导致的小于一个新采样间隔的时长差写成额外录音。
- 原版前端静音结果是-1.5；NaN/Inf可以传播成整个非有限矩阵，float64也会在当前矩阵乘法处失败。输入包装器拒绝这些情况，原始返回/异常仍保留。
- 原版前端的全局截断会让安静片段受同次调用里的响片段影响；同shape的波形补零和特征补0也有明显差异。保存差值不等于测了模型识别效果。
- `resample_frontend_bridge.py`的4条连接保留16000/16001的有效采样数、100个raw帧和补波形后的3000帧；没有运行编码器。三种窗口支持mask的100/97/102分别对应不同定义，不是可随意互换的“有效长度”。

新来源/阅读与运行记录见 `research/manifests/multimodal-audio-frontend-v1.json`、`research/reading/multimodal-audio-frontend-v1.md`。SciPy原件保留BSD许可及上游子文件声明；Whisper原件保留MIT。依赖源快照仍在`.references/`，不随仓库提交。实际生成的原创数组、处理结果与校验值保留在Lab。

## 连续表示和量化目标的作者算例

[REPRESENTATION_SPEC_V1.md](REPRESENTATION_SPEC_V1.md)规定了12个小问题，`representation_arithmetic.py`实际一次运行全部通过，完整作者输入和结果在`results/representations-v1/`。只需NumPy，不导入fairseq，不下载权重。

```powershell
python -X utf8 labs/104-audio-inputs/representation_arithmetic.py --out labs/104-audio-inputs/results/my-representations
```

先看C01–C03：七层valid卷积的步距为320点、几何覆盖400点，16k点/480k点分别49/1499个位置；另用输入位置集合逐层传播核对支持区间。C04将重叠的训练mask取并集；C05把整数码本索引、拼接向量、投影后的q分别保存。

C06–C09用作者指定的logits/噪声/向量，区分温度放置、hard前向与soft替代梯度、对比温度和重复负目标。C10–C11比较先平均再取熵和两种多样性目标；C12说明全局统计可以改变未修改的局部输入。这些是数学检查，不是训练出的声音特征或模型效果。

采用来源为已全文/页图读完的wav2vec2正式12页论文与8页补充，另核fairseqv0.12.2限定实现；范围和原文疑点在`research/reading/multimodal-audio-wav2vec2-v1.md`。代码参照来自2022 release，不冒充2020原实验提交。codec另按下面的来源和检查记录，不能用本组结果替代。

## 残差量化、码率与真实整数打包

[CODEC_SPEC_V1.md](CODEC_SPEC_V1.md)先规定12组条件，`codec_arithmetic.py`随后一次执行，全部命中预设关系，报告在`results/codec-v1/report.json`。其中Q12是**确认上游短读缺陷的诊断**，不是该功能通过；总体命中数也不是神经声码器质量评测。

`fetch_codec_binary.py`只获取固定MIT提交的`binary.py`和LICENSE；已有文件先查SHA，不覆盖异版。当前运行验证了本地已有原件，没有为验证下载器而重复联网。脚本不下载权重、不安装包。随后实验直接按文件加载这个标准库模块，不导入EnCodec包入口或其PyTorch测试函数。

```powershell
python -X utf8 labs/104-audio-inputs/fetch_codec_binary.py --out .references/multimodal-audio/encodec/code-main
python -X utf8 labs/104-audio-inputs/codec_arithmetic.py --source-root .references/multimodal-audio/encodec/code-main --out labs/104-audio-inputs/results/my-codec
```

输出目录必须是新的。需要NumPy；本次为Python3.13.7/NumPy1.26.4。源码读取和原函数执行的范围与作者算术分别记录，不要求CPU Torch。

| 组 | 可复查结果 | 解释边界 |
|---|---|---|
| Q01–Q02 | RVQ索引[1,2,1]，误差.32/.02/约零；另一个码本反例.04→.64 | 作者码本，不是模型学得的码；不能无条件声称多层必改善 |
| Q03/Q05 | 75/150位置每秒与各码本档位；320/321/24000/24001点对应1/2/75/76几何帧 | 帧数从padding规则推导，没有执行编码器 |
| Q04 | 原8×10bit打包得到10B，hex 00fcff3f000100f89f00，独立位参考与往返相同 | 只保证此作者整数的布局；错误展开顺序会打乱码本/时间 |
| Q06–Q07 | 作者一秒24k容器254B；按两秒48k重叠分段的作者容器1593B | 实际写出字节，但码和scale由作者给定，不能冒充压缩音频 |
| Q08–Q10 | 理想14/16bit；梯度相消/滞后/参数变换；ST残差链的零梯度与尺度改变 | NumPy/标量数学，不是LM熵编码、autograd或训练实测 |
| Q11 | 5种非法值先被作者包装器拒绝；截短EOF、坏头异常；3bit补位额外0 | 需要符号数与入口合同；不声称原pack本身验证了数值范围 |
| Q12 | 请求9B、底层每次最多3B，原_read_exactly提前返回6B | 缺陷复现；正常实验容器使用完整BytesIO，不是网络流式读取验收 |

`authored-cases.json`保存码本、矩阵、概率序列和scale；其余固定输入保留在带SHA的实验脚本中。三个`.bin`是整数/字节容器，没有波形，不能当作听感样本播放。保存源文件与许可身份及实际产物SHA。未执行神经编解码、任何权重、EMA训练、LM/算术编码器或GPU。

参考[EnCodec固定MIT代码](https://github.com/facebookresearch/encodec/tree/0e2d0aed29362c8e8f52494baf3e6f99056b214f)；数学示例为本书原创，原binary.py不修改，完整原件和许可保留在忽略目录`.references/`。旧v0.1.1标签使用不同许可，本实验没有调用它。预印本19页文字/页图已读、十个采用源码文件全文已读；TMLR正式终版对照仍待完成，详见`research/reading/multimodal-audio-encodec-v1.md`。原码本训练的Issue25限制也保留在设计，不把推理接口当成已验证训练配方。

## 长度、mask与输入合同

[LENGTH_CONTRACT_SPEC_V1.md](LENGTH_CONTRACT_SPEC_V1.md)规定8组新检查。`length_contract_probe.py`读取已保存的F13三份mask和4份重采样→前端产物，先核固定报告、NPZ和数组哈希；只需NumPy，不再运行SciPy、Whisper前端或模型。

```powershell
python -X utf8 labs/104-audio-inputs/length_contract_probe.py --results-root labs/104-audio-inputs/results --out labs/104-audio-inputs/results/my-length-contract
```

本次8组通过，实际结果在`results/length-contract-v1/report.json`；Python3.13.7/NumPy1.26.4。新输出仍拒绝覆盖既有目录。

- L01复读三种保存mask计数100/97/102；L02新增局部卷积支持集合传播，得到48/47/51，与简单前缀长度50及总shape1500分开。没有运行神经编码器，Attention后的依赖不能按局部卷积集合解释。
- L03作者注意力在不屏蔽/屏蔽无效key时给出14.451066/17.310586；无效query仍得到15，清零后还要用有效池化分母。全无效key显式拒绝。
- L04用where排除无效NaN后均值为3，直接乘0仍含NaN；全无效、非bool或shape不符的mask拒绝。
- L05导出`saved-input-traces.json`四条真实保存结果的身份与长度链，保留16000/16001点及raw80×100/padded80×3000；不是新的前端执行。L06接受这四条规范波形，拒绝十类作者错误输入；合同不能证明元数据或信号语义本身真实。
- L07是**作者设定的分片场景**，不是GPU日志：3/4材料、7/15秒覆盖，保留OOM重试和缺失项；假定5秒只用于演算吞吐1.4，不能作为性能结果引用。
- L08是给定错误计数的算术：逐条错误率均值31.25%、汇总20%，插入例可达300%；未运行ASR、分词或编辑距离库。

三个新数据文件分别保留作者核心输入、作者卷积mask和从保存数据生成的trace；报告绑定其身份及脚本/规格。来源全文阅读新增Whisper正式论文剩余21页，累计27页文字/原页图闭合，详见`research/reading/multimodal-audio-whisper-full-v1.md`；原初次whisper-v1有限阅读记录保留为历史状态，不将新证据倒填成旧批已完成。

## 网页交互与原始材料

正式正文为 `docs/zh-cn/course/16-multimodal/audio-inputs.md`。`scripts/build-audio-input-examples.py`校验冻结产物后导出教学JSON和9个原创WAV副本到站点；本步骤没有重跑重采样、Whisper前端或模型。网页采用保存的测量与明确标记的浏览器算术，保留JSON复制/展开和来源说明。音频加载/播放检查采用静音，不构成听感评价。导出身份见`research/audio-inputs-interaction-source-v1.json`，浏览器/构建边界见相邻integration与browser记录。
