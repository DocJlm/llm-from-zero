# Lab105：从声音位置到转写序列

首版复核另在四段有署名的 LibriSpeech 朗读和两段已听核的中文合成讲解上实跑原生 Whisper tiny，英语另用 wav2vec 2.0 对照。生成时钟与静音条件、原始候选、逐帧 CTC logits 和评分均随 1609 的读者包提供。这批素材单独登记；D 层原定的自录材料和 GPU 设计仍保留原状态。

2026-10-16。A1的12组CTC算术/真实CPU损失、A2的6组前缀解码核对已完成；B1完成14项规则功能检查，另确认1项CPU DTW缺陷和1项前缀边界；B2最终v2完成16项控制检查（24作者场景/46回调）；C层17项作者评测检查完成，含225对穷举及11对文字的24组政策比较。D完整模型实验设计已落盘，实际模型未运行。九节六答案已完成作者审校，1609正式页含八交互；本地构建/浏览器验收完成，见research/asr-integration-v1.json。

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

语言任务编号、Unicode分组、1501个时间戳符号、首步空格/EOT屏蔽、时间戳配对/总质量、温度和排序均有具体输入输出。词表结构解析不算逐条阅读；normalizer执行也不等于已经完成WER/CER评测。B1未运行完整decode/transcribe/find_alignment，后续B2的限定范围另述；权重、训练、GPU和听感均未运行。

## B2：原长录音控制函数的作者回放

`whisper_control_probe_v2.py`调用未修改的原transcribe选定分支，前端由作者计数矩阵替代，decode由有界脚本候选替代。它检查原循环/切片/补齐、温度选项清理、阈值等号与None、skip、时间戳分段/seek、提示重置与clip选择。没有波形或神经模型；候选文字和分数是作者输入。

执行前两版规格分别为`WHISPER_CONTROL_SPEC_V1.md`与`WHISPER_CONTROL_SPEC_V2.md`。首次v1为15检查/24场景/46回调；审查后显式补齐场景的without_timestamps并增加参数传递检查，v2为16/16，原15观察和全部控制结果保持。两版源与`results/whisper-control-v1/`、`results/whisper-control-v2/`均冻结，不覆盖初次记录。当前采用v2。

关键反例是“段落结束10秒，下一窗口却从30秒开始”，以及高温候选先被skip后没有执行后面的历史重置。全部温度用完后仍可返回质量阈值未通过的最后候选；空文本也可能来自空段或整窗跳过。完整原前端/神经解码/语言检测/词时间/幻觉静音启发式均未运行。回放候选不承诺经原底层生成规则产生，L14专门是瞬时段清理的异常输入。

## C：编辑距离、标准化、覆盖与时间算术

`TRANSCRIPT_METRICS_SPEC_V1.md`先冻结17检查；`asr_metrics.py`为原创单位代价DP/编辑脚本与材料汇总，`transcript_metrics_probe.py`用独立全路径枚举核225对短序列，并调用原Whisper标准化器比较11对作者文字的24种政策。80d267一次17/17通过，6份产物在`results/transcript-metrics-v1/`。

所有文字、时长字段、失败标记、尝试和词时间都是作者材料，没有真实音频或模型结果。编辑距离不裁剪超过100%的值；空参考保留插入数、比例null。全清单未覆盖时只报告子集分数和覆盖，不把缺失变成空返回；缺失计罚仅作为显式附加政策。按最早或最后成功尝试选择应另列条件，不按参考得分挑最好结果。

五材料/六尝试算例：最早成功覆盖4/5材料、12/20秒、11/15参考单位，子集错误3/11，正式全清单比例null；macro仅非空参考行，为1/15。显式空输出与缺失/失败分开。词边界和区间并集另算，不由正确文字代替，也不把重试/重叠时长当独立覆盖。详细观察与边界见`research/reading/multimodal-asr-metrics-v1.md`。

## D：完整模型实验设计

`MODEL_PROTOCOL_V1.md`与`model-plan-v1.json`固定原生Whisper tiny/源码31243bad、期待权重SHA、参考配置、环境门槛、9个CPU/单卡/多副本/批处理/政策条件和计时评分规则。`materials-plan-v1.json`给12项待录制/生成计划，`run-record-template-v1.json`为测量空模板。默认只交设计，不下载权重或开云GPU。

原生检查点只核HEAD200/75572083字节，实际权重SHA和运行结果仍null；原生MIT与HF参考卡片元数据分别保留。HF配置/源mel矩阵结构核查不等于原生权重或模型推理验证。计划采用3.13.7基线，原README预计范围3.8—3.11，因此完整模型smoke是实际执行前门槛，不由A/B/C通过外推。

02917c仅静态核对12材料/9条件/计划分片与测量空值，非GPU实验。完整来源与范围见`research/reading/multimodal-asr-model-plan-v1.md`。223f97另执行了正文练习4的新CPU损失代码块，两loss及补齐零梯度正确；没有重跑旧Lab或神经模型。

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

在专用环境中使用同版本CPU Torch/NumPy，再补足以下依赖；本次证据来自Windows/Python3.13.7。源码采集工具从固定官方提交取得规则实验清单内的 17 个文件，以及完整听写需要的 4,271 字节 Mel 滤波器，逐份核验字节数与 SHA。模型权重单独准备。已有文件如果身份不符会拒绝，不覆盖它。

```powershell
python -m pip install tiktoken==0.12.0 numba==0.62.1 llvmlite==0.45.1 more-itertools==10.8.0 regex==2026.9.29 tqdm==4.70.1 requests==2.34.2
python labs/105-speech-recognition/fetch_whisper_sources.py
python labs/105-speech-recognition/whisper_rules_probe.py --output labs/105-speech-recognition/results/my-whisper-rules-run
```

本次使用的`.venv-asr`只读复用既有CPU依赖，新增四个wheel；这是维护环境做法，不要求读者复制旧机器绝对路径。wheel来源/校验值见`research/manifests/multimodal-asr-runtime-v1.json`。38d34d实际检查采集工具的已有缓存分支，17项通过；缺文件下载分支未运行。再次运行实验须用新输出目录，原始结果保持冻结。

B2沿用相同环境和缓存，另用新目录保存自己的回放：

```powershell
python labs/105-speech-recognition/whisper_control_probe_v2.py --output labs/105-speech-recognition/results/my-whisper-control-run
```

输出包含作者场景、逐次回调/最终返回与报告。不要把其中由作者指定的avg_logprob、no_speech_prob或文字当作模型实测；具体边界见`research/reading/multimodal-asr-control-v1.md`。

C层沿用同一环境与固定源码缓存：

```powershell
python labs/105-speech-recognition/transcript_metrics_probe.py --output labs/105-speech-recognition/results/my-transcript-metrics-run
```

本次Python3.13.7的Unicode数据库为15.1.0、regex为2026.9.29；比较单位和标准化版本都是实验条件。原始输入、中间字符串、单位数组、编辑脚本、选择的尝试和所有尝试同时保存。输出目录若存在则拒绝覆盖。

## 来源与后续

ICML2006作者托管论文、PyTorch2.9接口与当前2.9.1+cpu Python包装层已读，来源与SHA在`research/manifests/multimodal-asr-ctc-v1.json`；未读原生C++/CUDA内核。Whisper采用文件的11份/3398行完整阅读与限定数据解析见`research/reading/multimodal-asr-whisper-code-v1.md`及同名manifest/JSONL，原27页论文和旧三源码阅读复用。本文实验脚本与CTC教学实现为原创，原Whisper代码未修改。后续范围见`DESIGN.md`与`research/reading/multimodal-asr-intake-design-v1.md`。


## Seed声音原创伴随包

[seed-audio-v1](https://github.com/DocJlm/llm-from-zero/blob/main/labs/106-speech-generation/seed-audio-v1/README.md)增加14组可运行有限核查和独立保存记录复核，覆盖上下文概率、语义提交、奖励平顶与历史表格。DESIGN.md冻结B1/B2材料、划分/对照、C真实媒体/盲听/计时和D CPU至多GPU资源与恢复；新增B/C/D入口尚未实现或执行。原代码、材料和结果不重写，不把算术通过当新的语音模型成绩。
