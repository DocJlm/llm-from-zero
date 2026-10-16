# Lab105：从声音位置到转写序列

2026-10-16，分层实施中。A1的12组CTC算术/真实CPU损失、A2的6组前缀解码核对已完成；B1完成14项原Whisper规则功能检查，另确认1项CPU DTW缺陷和1项前缀截断边界行为。B2长音频控制、C层转写评测与D层完整模型实验设计仍待。这些结果不等于语音识别模型通过。

## A层现在能检查什么

`ctc_math.py`用NumPy实现路径折叠、log域前后向、类别后验与logits梯度；beta只包含未来发射，与原论文包含当前发射的定义不同。`ctc_probe.py`用独立groupby穷举、中心差分及PyTorch2.9.1+cpu交叉核对。全部输入概率由作者指定，没有声学模型产生它们。

执行前冻结的规则在`CTC_SPEC_V1.md`。首次执行71781f，12/12通过；5dfe25/a19e41完整读取保存报告。Python3.13.7/NumPy2.3.5/Torch2.9.1+cpu，CPU float64、1线程。原始结果在`results/ctc-v1/`，包括输入、27条路径、状态表与绑定SHA的report。

- “看书”五条路径质量0.42，loss0.8675005677047232；所有27条路径聚合为9种标签、总质量1。
- 后验与穷举最大差3.33e-16；中心差分logits梯度最大差2.12e-10；PyTorch梯度最大差1.67e-16。
- 两步[.6,.4]反例：最优路径是两个blank，空标签总质量.36；“看”总质量.64。
- 补齐到4行却保留有效长度3时loss不变、尾行梯度0；误记长度4时loss变为4.5698030421508。
- 两目标长度2/1时，mean1.0019837415665904，普通样本均值1.2188588834927712，总标签归一化0.8125725889951808，各有不同分母。
- 两步对齐“看看”不可达：默认inf/本次NaN梯度；zero_infinity=True给0损失/0梯度，不能当成正确识别。
- 空目标核CPU算子；2000步空目标直接乘积下溢0，logDP仍给有限loss1386.2943611198225。

## A2：前缀合并与有限beam

执行前规格为`CTC_DECODING_SPEC_V1.md`，脚本`ctc_decoding.py`。2722a8一次运行6/6通过，报告与逐步质量表保存在`results/ctc-decoding-v1/`。程序读取A1冻结的概率表与穷举产物，不重跑旧12项；每个前缀分别保存blank/非blank结尾的log质量，合并后才剪枝，不把保留项重新归一化。

两步[.6,.4]的完整/beam2选“看”0.64，beam1选空0.36。另一作者表逐帧贪心为“看书”0.32，beam1却把多个路径合并为“看”0.48；完整标签质量是0.515。把唯一保留项归一化为1不代表识别正确率100%。没有运行声学模型或外部语言模型。

## B1：实际Whisper规则与已发现边界

源码固定v20250625/31243bad24cc746f07d4c8bfdd2d974872cb1803，原MIT文件随取源保留，缓存不上Git。规格`WHISPER_RULES_SPEC_V1.md`先冻结；`whisper_rules_probe.py`从未修改的原包调用真实tokenizer、输出过滤/选择/排序、CPU DTW、中值滤波、normalizer和标点合并。所有logits、候选、代价矩阵与WordTiming是作者输入。

48cab4一次运行，`results/whisper-rules-v1/report.json`保存14功能检查、W11缺陷诊断和W16边界观察。W11矩阵`[[0,0],[1,0]]`上原CPU DTW返回成本1，而独立最短路成本0；该项为conformance=false，不能算DTW功能通过。W16的prefix预算计算为0时，原`[-0:]`切片保留全部前缀。没有修改上游行为来消除这两个结果。

语言任务编号、Unicode分组、1501个时间戳符号、首步空格/EOT屏蔽、时间戳配对/总质量、温度和排序均有具体输入输出。词表结构解析不算逐条阅读；normalizer执行也不等于已经完成WER/CER评测。完整decode/transcribe/find_alignment、权重、训练、GPU和听感均未运行。

## 自己运行A层

建议另建专用Python环境并安装匹配的CPU PyTorch与NumPy。脚本锁定本次两个包版本；改变版本应建新实验条件，不覆盖旧证据。

```powershell
python -m pip install numpy==2.3.5
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python labs/105-speech-recognition/ctc_probe.py --output labs/105-speech-recognition/results/my-ctc-run
```

输出目录若存在会拒绝覆盖。有限性/形状/目标类别等拒绝规则属于本作者入口，不是原生算子的全部验证承诺。Python版本/CPU wheel可用性需在实际环境核对；不同操作系统不能仅凭命令存在宣布安装或复现成功。程序没有下载模型权重，也没有运行ASR、训练、GPU或听感评测。

前缀实验只需上述环境中的NumPy和仓库内A1产物：

```powershell
python labs/105-speech-recognition/ctc_decoding.py --output labs/105-speech-recognition/results/my-ctc-decoding-run
```

## 自己运行B1

在专用环境中使用同版本CPU Torch/NumPy，再补足以下依赖；本次证据来自Windows/Python3.13.7。源码采集工具只从固定官方提交取manifest列出的17个源/数据文件，逐份核字节与SHA，不下载检查点。已有文件如果身份不符会拒绝，不覆盖它。

```powershell
python -m pip install tiktoken==0.12.0 numba==0.62.1 llvmlite==0.45.1 more-itertools==10.8.0 regex==2026.9.29 tqdm==4.70.1 requests==2.34.2
python labs/105-speech-recognition/fetch_whisper_sources.py
python labs/105-speech-recognition/whisper_rules_probe.py --output labs/105-speech-recognition/results/my-whisper-rules-run
```

本次使用的`.venv-asr`只读复用既有CPU依赖，新增四个wheel；这是维护环境做法，不要求读者复制旧机器绝对路径。wheel来源/校验值见`research/manifests/multimodal-asr-runtime-v1.json`。38d34d实际检查采集工具的已有缓存分支，17项通过；缺文件下载分支未运行。再次运行实验须用新输出目录，原始结果保持冻结。

## 来源与后续

ICML2006作者托管论文、PyTorch2.9接口与当前2.9.1+cpu Python包装层已读，来源与SHA在`research/manifests/multimodal-asr-ctc-v1.json`；未读原生C++/CUDA内核。Whisper采用文件的11份/3398行完整阅读与限定数据解析见`research/reading/multimodal-asr-whisper-code-v1.md`及同名manifest/JSONL，原27页论文和旧三源码阅读复用。本文实验脚本与CTC教学实现为原创，原Whisper代码未修改。后续范围见`DESIGN.md`与`research/reading/multimodal-asr-intake-design-v1.md`。
