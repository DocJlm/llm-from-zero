# Lab105 D：CPU至多GPU的完整模型实验方案

2026-10-16。**本文件冻结实验设计，不表示已经运行模型。** 配套`model-plan-v1.json`、`materials-plan-v1.json`与`run-record-template-v1.json`分别保存模型/条件、录制计划和空记录模板。默认不下载权重、不录音、不创建云资源；A/B/C既有无权重结果不重跑。

## 1. 要回答的问题与采用边界

比较同一组材料在CPU、单GPU、不同精度及每卡独立副本下的覆盖、文字误差、时长和内存；另立低层批处理与解码政策对照。问的是条件变化怎样影响结果，不预写“更快几倍”“达到某个WER”。这是一组教学比较；若应用另有质量/延迟目标，应在看输出前冻结独立验收阈值。

主后端为原生openai-whisper，固定提交`31243bad24cc746f07d4c8bfdd2d974872cb1803`/版本20250625，多语言`tiny`。不将同名转换模型、英文专用tiny.en或默认turbo悄悄替换进来。所用预处理/分词/解码/长音频代码与本章研究保持同版。

- 原生检查点URL：`https://openaipublic.azureedge.net/main/whisper/models/65147644a518d12f04e32d6f3b26facc3f8dd46e5390956a9424a650c0ce22b9/tiny.pt`。
- **期待**SHA-256：`65147644a518d12f04e32d6f3b26facc3f8dd46e5390956a9424a650c0ce22b9`，来自固定源的模型表。本次HEAD返回200、Content-Length75572083；没有下载正文，实际文件SHA仍为空。
- 原生[README](https://github.com/openai/whisper/blob/31243bad24cc746f07d4c8bfdd2d974872cb1803/README.md)声明代码和权重采用MIT，原[LICENSE](https://github.com/openai/whisper/blob/31243bad24cc746f07d4c8bfdd2d974872cb1803/LICENSE)保留在上游缓存。参考HF仓库卡片的apache-2.0字段单独记录，不拿它覆盖原生发布物身份。
- HF官方`openai/whisper-tiny`的参考revision为`169d4a4341b33bc18d8881c4b69c2e104e1cc0af`。其config给80Mel、声音位置1500、d_model384、两侧各4层/6头、文字位置448、词表51865。本方案将这些作为加载后的预期断言，**未把读JSON当成读过原生checkpoint内部维度**。
- 原生mel_filters.npz为4271B，SHA`7450ae70723a5ef9d341e3cee628c7cb0177f36ce42c44b7ed2bf3325f0f6d4c`；数组80×201/128×201，float32。只解析源资产，未执行声学前端。

模型源与计时API记录见`research/manifests/multimodal-asr-model-plan-v1.json`。HF config与generation_config的默认强制编号并不相同，且记录了不同的Transformers开发版本；本书不把它们拼成原生解码默认值，也不承诺HF后端行为相同。

可选执行时将权重放到本Lab的`local-data/weights/tiny.pt`，源录音和标准录音分别放到`local-data/audio/source/`与`local-data/audio/canonical/`。这个本地目录及两种模型虚拟环境已加入忽略规则，当前未创建或填入数据；不要把权重和个人录音随研究记录提交。可公开的原创产物按许可单独接收。

## 2. 环境准备与加载前停线

以配套JSON规定的Python版本和Torch2.9.1为实验条件；新建独立模型环境，保留A/B/C环境。CPU与GPU分别使用官方[历史版本页](https://pytorch.org/get-started/previous-versions/)列出的cpu和cu126索引。GPU驱动是否支持所选wheel，需要在实际机器检查，不能由“有NVIDIA显卡”推断成功。

以下是**执行阶段的安装形式**，本次未运行；先核Python版本，再在专用环境执行：

```powershell
python -m venv .venv-asr-model
.\.venv-asr-model\Scripts\python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
.\.venv-asr-model\Scripts\python.exe -m pip install numpy==2.3.5 tiktoken==0.12.0 numba==0.62.1 llvmlite==0.45.1 more-itertools==10.8.0 regex==2026.9.29 tqdm==4.70.1 requests==2.34.2
.\.venv-asr-model\Scripts\python.exe -m pip install --no-deps git+https://github.com/openai/whisper.git@31243bad24cc746f07d4c8bfdd2d974872cb1803
```

GPU条件使用另一环境，将Torch索引换为`https://download.pytorch.org/whl/cu126`；不要把它当CPU环境的无记录升级。无需为本实验附带安装torchvision或torchaudio。保存pip安装报告、全部已解析依赖/哈希、Python精确补丁号、操作系统、Torch/CUDA构建、驱动、设备名称及源码commit。依赖解析、实际导入路径或模型smoke不通过时，标记该条件未就绪。

默认只接受16kHz、单声道、无压缩PCM16 WAV。可用标准库wave读字节，以`int16.astype(float32)/32768.0`转换；按数组调用原transcribe，从而不依赖隐含的文件转码。若原录音格式不同，先独立转换、保存原件和转换命令/工具版本，再冻结标准WAV。这里不提供一个会静默改变采样率的读入器。

加载前完成以下实质检查：

1. 本地文件确实叫tiny.pt，字节SHA与期待值一致；缺失或不符就停止，不在计时中自动下载。
2. 原生包来自固定commit，实际使用的源/分词资产与清单一致；正式包应包含mel_filters.npz，不把当前只供规则实验的部分缓存当完整安装。
3. 采用alias tiny和已核验的本地cache加载，保留该alias对应的alignment heads；不能在词时间条件下把任意路径加载与alias加载不加区分地混用。
4. 调用model.eval；检查model.dims与JSON内十个期待字段逐项相同。实际权重身份、维度和包身份形成新运行记录。
5. 先跑声明的smoke子集；保存失败和输出。只有完成真实smoke，才有该软件/设备组合的模型运行证据。

## 3. 材料从计划变成已冻结输入

材料计划共有12项：8条原创中英文短录制提示、1条连续长录音、数字静音与作者噪声各1条，以及ZH02的10dB噪声派生。文件路径、校验值、实际点数和时长目前全部为空；它们不是已经存在的录音集。

短录音脚本用于提醒读什么，不自动成为参考。录制后对完整音频人工核对漏读、重复、口头修正、数字和API/JSON等混合文字的写法，再冻结参考与原始录音SHA。长录音目标65—90秒是录制范围，不是实测时长；保留连续波形，不在30秒处剪断来迎合模型。

数字静音和噪声按JSON配方生成，记录随机数算法/种子、量化/裁剪规则与实际文件身份。它们没有语音来源，参考为空；不称真实环境静音或背景噪声。噪声派生保留父材料ID、混合增益、实际SNR与量化后数据；父材料与派生版不是两个独立说话样本。

所有材料先通过格式/有限值/点数检查。实际秒数由`num_samples/16000`计算；给C层整数毫秒字段时记录舍入政策并保留原点数。RTF使用未舍入秒数。若短材料超过30秒，拒绝加入低层短批处理集合，不直接截掉超出部分。

自己录制须保留本人或相关说话者的使用许可；要再分发时另外确认授权。不得用第三方公开视频的“可播放”状态代替可再分发许可。这里不要求读者把个人声音公开。

冻结输入清单后才生成模型输出。任何音频/参考修订产生新版本，不在比较过程中原地覆盖。空参考、缺失文件、损坏文件、过长文件都有状态，不能为了分数好看临时删掉。

## 4. 条件矩阵：每次明确改了什么

全部条件的具体选项在model-plan-v1.json。基础高层条件为显式语言zh/en、transcribe、温度0、无beam/best_of、sample_len224、无初始提示、不携带前文、关闭三种质量阈值、word_timestamps=False；请求无时间戳格式但保留原token/段对象，不假定提示等于硬屏蔽全部时间戳。

| 条件 | 材料 | 主要变化 |
|---|---|---|
| CPU_SMOKE_F32 | ZH01/ZH02/EN01/SIL01 | CPU、1线程、FP32，确认完整流程 |
| CPU_FULL_F32 | 全12项 | 扩大为已声明完整集合 |
| GPU1_F32 | 全12项 | 单GPU、FP32，尽量保持基础语义选项 |
| GPU1_F16 | 全12项 | 只把fp16选项打开，核文字差异与内存/时间 |
| GPU2_REPLICAS_F32 | 全12项 | 每GPU一个完整副本，跨材料分片 |
| GPU4_REPLICAS_F32 | 全12项 | 同上，四进程/四设备 |
| GPU1_QUALITY_POLICY_F32 | 全12项 | 递增温度/阈值/时间戳/前文政策，不能说只改硬件 |
| GPU1_LOWLEVEL_BATCH_F32 | 除长录音的11项 | 低层decode，按语言同批，batch1/4/8 |
| CPU_WORDTIME_F32 | ZH02/EN01 | 要求人工作词时间参考，开启原词时间路径 |

FP16选项不意味着每个算子或所有参数常驻都一定是半精度；记录实际参数/输入dtype及后端设置。温度0也不保证跨设备逐token一致，浮点与内核差异仍需用实际输出核对。记录随机种子20261016、CPU线程、SDPA/TF32/确定性设置和CUDA可用性，不把CPU统计返回的零冒充GPU内存测量。

质量政策条件的变化与硬件变化分开分析。源表中的默认CLI选项也不自动等于这里的显式条件。词时间条件保留B1发现的CPU DTW反例，不预先宣称时间准确；原结果、人工边界、配对方式与已知限制并存。

低层批处理先逐文件pad/trim到30秒并各自计算log-Mel，再堆叠特征，避免把不同材料共享一个全局归一化最大值。它与高层整段处理不是同一管线；batch1/4/8只在这一低层条件族内比较。长录音不会被偷截为一个短窗口。

## 5. 多GPU调度与失败归属

每个GPU进程只控制一个明确的device编号、一个完整模型副本和自己的输出文件。按`int(hashlib.sha256(item_id.encode("utf-8")).hexdigest(), 16) % world_size`分配完整材料；同一长录音的所有窗口留在同一进程，保持seek与历史关系。材料很少，哈希分片可能不均衡；保留每rank清单与实际完成时间，不许事后只选较快worker。

合并时先检查所有期望ID的分片并集、交集、条件和重复尝试，再评分。没有结果的rank或材料不自动视为成功。单个材料最多2次尝试，单次设计超时300秒；这是防止无限等待的停线，不是预计耗时。OOM/超时记录原条件、阶段与尝试编号；改变精度、batch或设备属于新条件，不能静默回退后当原条件成功。

主调度器记录发出任务到全部worker同步结束并收齐结果的墙钟时间。每rank加载时间另报；不能把四个worker的速度相加，当作端到端加速比。此处是推理副本并行，不是DDP训练、FSDP或模型张量切分。

## 6. 计时、预热与内存

每个worker加载后用1次明确的预热请求准备运行，预热输出单独保存，不进入主质量计分；随后对声明集合做3轮测量。每轮单独保留完整结果和覆盖，C层condition标识包含重复轮号，避免把3轮当成3倍独立材料。

- 启动：权重SHA检查、读盘、模型构造与设备搬运分项或整体单列，不混入已加载模型的单请求时间。
- 主请求：从打开标准WAV到得到可JSON序列化的完整转写对象；包括本轮文件读取、数组处理、前端、模型与控制流程。结果写盘另计，明确是否含flush/fsync。
- GPU请求在开始计时前、模型调用完成后对**实际设备**同步；[synchronize](https://docs.pytorch.org/docs/2.9/generated/torch.cuda.synchronize.html)等待该设备所有流中的内核。否则测到的可能只是提交工作耗时。
- 阶段剖析另做诊断轮，对前端/encoder/decoder加计时；注明同步和探针开销。嵌套时间不可直接相加，诊断轮不能与无探针主计时混作同一结果。
- GPU预热后重置峰值统计，记录当时已分配内存，再记录峰值[allocated](https://docs.pytorch.org/docs/2.9/generated/torch.cuda.memory.max_memory_allocated.html)与[reserved](https://docs.pytorch.org/docs/2.9/generated/torch.cuda.memory.max_memory_reserved.html)。二者不同，后者包含缓存分配器管理的空间；都不是整个系统的全部显存占用。
- CPU记录可取得的进程峰值RSS/working set、采集器和采样间隔；无法可靠采集就留空，不能从权重文件大小推算实测峰值。

每轮的有效音频秒数按成功材料的实际点数求和，重试、重叠窗口不重复加入。RTF为处理墙钟秒数/有效音频秒数，吞吐为反比；多worker使用主调度墙钟。必须同时显示完整/子集覆盖、失败和排除项，且只在相同集合与计时边界比较。三轮可报告每材料中位数与范围，不能凭这点数据宣称稳定的p95服务延迟。

上游tiny的约39M/约1GB显存是参考说明。按39M粗算，纯参数FP32为156000000字节、FP16为78000000字节；这不是读过checkpoint得到的精确参数数，也不含缓存、激活、临时张量或分配器。这里不填写任何实测内存、RTF、费用或速度曲线。

## 7. 质量汇总与运行记录

中文分别报告原码点和固定Basic后的紧凑码点；英语分别报告原空白词和固定English标准化词。不要把汉字与英语词混成一个没有解释的公共分母。完整结果保留原文、tokens、segments、语言、选项、参考身份、错误码和条件/轮次/attempt/rank。

每轮每条件按first_success选择，不按参考误差挑最好一次；保存所有尝试。C层已覆盖空参考插入、缺失/失败/空串区分、宏与总分母。完整分数要求所声明集合完整覆盖；CPU smoke的4/4不能叫全12/12。比较CPU与GPU时另取同一集合，不能一边4条一边12条直接比较总分或速度。

WORDTIME先固定人工词边界和匹配政策；若未匹配全部参考，报告覆盖。CPU已知DTW反例不等于真实音频受影响比例，也不能把文字正确当边界正确。说话人任务另需标签与协议，本方案不把CER当说话人指标。

空模板`run-record-template-v1.json`全部测量字段为null，状态template_not_measurement。实际执行后另建run目录，禁止覆盖A/B/C冻结产物；每个产物绑定代码、权重、音频、参考、环境与条件SHA。

## 8. 成果验收与训练扩展

设计验收要求源身份、材料计划、录制/参考协议、全部条件、分片、失败/重试、计时/内存、评分、停止条件和空记录结构都有定义。本文件达到的是设计层，不是模型运行层。模型验收还需要实际权重校验、音频/参考冻结、环境smoke、全部目标记录、真实指标及复查，当前都不能填成已完成。

若以后研究微调，另建协议：先按说话人和派生材料父ID划分train/dev/test；仅在训练集更新参数，在dev选择超参数与早停，test保持未见。保存优化器、学习率、有效batch、累积步数、精度、随机种子、checkpoint与完整评测。训练的激活、梯度和优化器状态另占内存；推理tiny能放下不说明训练同样资源足够。多卡训练与这里的独立推理分片属于不同实验，不据本方案给出训练收益。
