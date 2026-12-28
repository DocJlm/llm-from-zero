# Lab106：从声学目标到持续播放

## 读者入口：Kokoro 合成、播放与自动听写

1610 正文第 9.6 节可切换台词和速度，按真实分块无声演示打断。同节实验包的 `START.txt` 提供三种操作。用 Python 3.12 标准库即可核对请求与听写记录。要在本机合成并导出 WAV 或用 Whisper 重新听写，请另按说明准备依赖和固定模型。

实验按 D02/D03 清单使用固定 Kokoro v1.1-zh 检查点。D02 区分全新进程与预热后的请求，D03 在相同声线下改变速度，保存完整音素串、模型块、整数时长和有效采样数。首块就绪指它出现在进程内存的时刻。网页不附声音文件，选入与原 WAV 摘要匹配的本地文件后才按原始分块排入 Web Audio。两者各自计时。

`research/first-edition-review/part16-voice-record` 保存逐次记录和自动听写。E05 为单线程预热后的英语台词，三档速度各生成 119400、94800、84600 个采样点。T10 的试管表情没有约定读法，三个面向读者的速度选择都显示原因。其余音频可结合 Whisper 的原始听写定位值得回听的片段。模型适配中重建的 140 个 InstanceNorm 仿射参数逐个核为权重 1 或偏置 0。历史训练和全双工实验另列在下文。

2026-10-17。A1/A2、B、C的作者算术/CPU算子/事件与统计检查已保存；D完整实验设计及材料/资源/计时合同已写。章节现有九节88小节和六份完整解答，新增19项独立练习算术核对通过。作者分段语义审校已覆盖九节；前三节五处澄清、后六节十三处修订，静态v12通过。正式1610与八交互已接入并完成本地作者验收；55项站点测试、桌面/手机、搜索/导航/字号/收藏/进度检查通过，见research/reading/multimodal-speech-generation-site-review-v1.md。真实模型适配/运行状态另记；各项证据范围如下。

## A1实际做了什么

执行前规格CONDITION_DURATION_SPEC_V1.md与authored-inputs-v1.json在c72e8886冻结。condition_duration.py是原创有限维算术，condition_duration_probe.py提供独立循环、闭式、中心差分和CPU Torch对照。没有调用上游TTS、MFA、WORLD、CWT或声码器。

| 检查 | 本次结果 |
|---|---|
| 条件均值与混合密度 | 两目标固定均值/固定第一种/已知条件的MSE为1/2/0；双高斯p(0)≈0.107982、p(±1)≈0.399076。x=1000直接密度下溢0，log域仍有限 |
| 时长展开和错位 | [2,0,3,1]展开6帧、归属[0,0,2,2,2,3]；改[1,1,3,1]总长不变却有一帧错位，平方和145 |
| 展开反向 | loss16/12；解析/独立scatter/CPU Torch梯度一致，中心差分最大差1.397779669787269e-10；零时长行在直接展开路径梯度0 |
| 批次分母 | 2×8×2存储、有效长度6/3；全有效均值23/18，逐非空样本均值1.25；误除存储分母0.71875，不mask为4288.65625，padding梯度0 |
| 时长整数化 | 作者半上取整与遇半取偶不同；原时长×0.5逐项取整总长4，不等整句长度×0.5的3 |
| F0/能量 | 未观测F0/null和voiced分开，插值不改变标记；已观测基频倍频为+12半音；幅度[3,4]的L2/平方和/均方为5/25/12.5 |
| 历史与停止 | 作者递推teacher forcing MSE0.04，自由递推14/75；停止严格>0.5，达到上限单列truncated |
| 空目标及入口 | 全空有效平均为null；空样本不增加全有效/宏平均分母，保留排除数；35个非法/越界输入逐项拒绝 |

这些值来自作者向量、分布、时长和条件，不是真实音频的识别率、自然度、合成速度或听者评分。冻结v1规格中“无声”指未采用基频的voiced=false状态，措辞过宽；它也可对应听得见的清音，不证明静音。当前正文已明确区分，输入/算法/原结果未改，详见research/reading/multimodal-speech-generation-condition-duration-check-v1.md。高斯混合不是Tacotron2的logistic混合；半上取整不是对原FastSpeech2实现的承诺。

## 输出与原件

本次report.json为36291B，SHA-256为020c1da5cbe1bde63eb9390c7255271ba93f7b89a1eb89dc5bdf22fc463002c6。它绑定规格/输入、两个实现文件和两个产物的身份。authored-inputs.json保留冻结输入原字节；arrays.npz保留R、帧归属、展开值、三种梯度、批次预测/目标/mask/梯度。

首次运行环境：Python3.13.7、NumPy2.3.5、Torch2.9.1+cpu，float64，Torch1线程，无CUDA build。中断恢复后f87741重新核原文件身份，没有重跑实验。

每项完整观察在report.json的checks中。G13逐例保留参数和错误；NaN/Infinity只作为有名称的异常材料或显式字符串写入报告，不输出非法JSON数字。

## 自己运行

下面是可选择的独立环境示例，不会自动下载模型。CPU wheel是否适用于自己的解释器和操作系统，应以实际安装结果为准。

```powershell
python -m venv .venv-speech-generation
.\.venv-speech-generation\Scripts\Activate.ps1
python -m pip install numpy==2.3.5
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python labs/106-speech-generation/condition_duration_probe.py --output labs/106-speech-generation/results/my-condition-duration-run
```

输出目录必须位于当前仓库内且尚不存在；已有目录会拒绝。程序会先核输入/规格与提交收据的一致性，因此修改输入后应明确建立新实验版本，不能悄悄沿用v1标签。脚本不运行训练或发出外部模型请求。

只想看一个函数时，可以阅读condition_duration.py。注意这是最多64展开帧的教学入口；其限制和拒绝政策不是NumPy、PyTorch或任何上游TTS的完整能力声明。

## A2实际做了什么

CODEC_SCHEDULE_SPEC_V1.md与codec-schedule-inputs-v1.json规定13组检查：有限声码表的三种排列、逆排、尾部缺失、可见条件与mask、过去行嵌入汇总、有效CE及梯度、文字/音频组权重、实时流归属、空输入，以及20种拒绝边界的21次调用。普通编号0有效，null仅表示作者占位。H01的实际词表规模只用于码率单位核算；教学小表另有限定。

research/speech-generation-codec-schedule-spec-acceptance-v1.json保存执行前SHA，规格与输入在5f8bf1bf提交冻结。9a8d74曾只检查35条规格材料一致性；本次另行实现codec_schedule.py及独立对照codec_schedule_probe.py，首次完整运行df7abe/session5247，经6168ec确认13/13通过。没有改写冻结预期，输入actual_results继续为null，真实结果另存report.json。

| 检查 | 本次实际结果 |
|---|---|
| 三种排列与逆排 | 4×3原表分别排为4×3、5×3、6×3，有效编号均12，逆排逐格恢复原表 |
| 有限尾部 | 停在前4行，one缺(3,1)/(3,2)，ramp缺(2,2)/(3,1)/(3,2)；完整T+D行后无缺失 |
| 条件依赖 | 三种mask为12×12、15×15、18×18；36个有效目标均匹配独立坐标遍历，没有自读、后序或占位依赖 |
| 嵌入与普通0 | one的行0/2/4汇总为[12,1]/[66,6]/[53,5]；第2码本普通0的嵌入为[30,3]，不是占位 |
| CE分母 | 两样本18有效/30存储，ID频数[4,5,5,4]；微平均1.4968087157373882、非空宏平均1.4911772559025525；误除30降为0.898085229442433 |
| 梯度 | NumPy与闭式最大差3.47e−18，与CPU Torch最大差6.94e−18；四个中心差分最大差约9.54e−11，均小于冻结阈值 |
| padding扰动 | 无效格logits改为[100,−100,50,−50]后，loss与梯度差均0，padding梯度仍0 |
| 多流与空输入 | 普通/文本PAD单行组损失分别121/34、87/34；实时采用文字与自身音频共4路提案。空输入无平均loss/gradient；混合批次只排除空样本的宏平均分母 |
| 拒绝入口 | H13的20种情形21调用均拒绝；另在H03验证3个逆排形状/额外占位错误。两个CLI路径保护检查另外记录，不混入21 |

report.json为104532B，SHA-256为f51fd97c9fd7c22688315e51115af6ce80c25c343c7ef8c18af9b28111298487。authored-inputs.json保留原始字节，arrays.npz保存31个数字/布尔数组，无需pickle。JSON中的null在NPZ的grid/source坐标与batch标签里用−1编码，必须结合valid读取；−1不能送进codec当普通编号。环境与A1相同：Python3.13.7、NumPy2.3.5、Torch2.9.1+cpu、float64/单线程。

使用前述独立环境时，可以运行：

```powershell
python labs/106-speech-generation/codec_schedule_probe.py --output labs/106-speech-generation/results/my-codec-schedule-run
```

已有目录和仓库外路径均拒绝，60603c检查后原三个产物SHA未变。此前45d888的核验包装器遇到Windows错误输出编码问题；改为显式UTF-8后只复查拒绝入口，没有重跑13组实验。记录在research/speech-generation-codec-schedule-cli-check-v1.json。

完整排列保留T+D行是本实验选择的有限表合同，不等于上游LMGen的启动/终止实现。固定Moshi代码的最初占位覆盖、延迟环缓存和PCM尾块边界在源码笔记中分别说明，不以矩阵通过代替真实流式音频检查。

## B实际做了什么

PLAYBACK_EVENTS_SPEC_V1.md与playback-events-inputs-v1.json声明同一作者时轴上的请求、PCM就绪、结束和取消事件。计算模块将只收到config/events，参考范围与手算expected由独立对照程序保留，不用于补造缺块。

15组核对包含12个主场景、2个同组变体、24个结构拒绝例及重叠位置算术。playback_events.py只使用标准库，每次推进1个作者毫秒；没有sleep、模型、网络、声卡或真实音频。20ms设备量子是作者模型，不是声卡或浏览器固定行为。

cf27040d提交了执行前规格与输入。708e9b的191条材料一致性是旧阶段检查，本次a4339f首次完整运行才实际执行状态机，15/15通过。输入actual_results继续为null，原字节另存，真实模拟结果在results/playback-events-v1。

| 核对 | 实际观察 |
|---|---|
| 生产比与播放 | 作者生产比0.25、全部PCM就绪比0.875，仍出现120ms中途空档；首播40、最后内容480 |
| 增加预缓冲 | 相同事件仅改首播门槛，首播变240、结束560，中途空档0 |
| 乱序、重复、容量 | 第1块先到不会抢先播放；副本只计1次重复；溢出拒收1次，明确重试后才完整 |
| 量子中途取消 | 110ms取消前已播1680个旧样本，之后残留240；清除应用1920，旧代迟到事件3个丢弃 |
| 边界同刻取消 | 100ms边界控制先于提交；取消后旧样本0，应用丢弃2400，新代从自身样本0开始 |
| 缺块与结束 | 缺seq1只播1920/计划5760，观察截止仍不完整；末次内容120而close200时，80ms归结尾等待，不算中间卡顿 |
| 短尾、短句与空输入 | 10ms尾部有效结束130、设备占用至140；完整短句不必等满prefill；空输出TTFA保持null |
| 协议与入口 | 同键异内容标为failed_protocol；B14的24个结构错误均实际抛ValueError，未修补成成功 |

report.json为75146B/SHA68cdb7e778e57050a6464f4338e30a0b2236afd0880310987b2f8185f6533c32；traces.json为633960B/SHAb95f4c2472834a8f4473f90e4cce89d6d010df612917263f1da16563e662f64f。14份轨迹保留71个输入事件、198次量子决策和85个有效设备提交段，以及每次前后状态/原因和原始等待区间。独立对照还检查样本守恒、区间顺序、代际归属和容量，不能只凭最终passed判断正确。

审读另外发现原15组未触发部分已规定边界，因此先将14项补充预期保存到playback-boundaries-inputs-v1.json，再单独运行playback_boundaries_probe.py。0df63b首次14/14通过；包括新请求不能覆盖仍活跃旧代、区间缺口/重叠、重复与矛盾close、已播块去重、跨两块组成一个量子、无close不完整、观察终点到达不能当已播，以及新代等待旧量子补齐。simulate入口也实际拒绝把expected塞入运行输入。原15组与核心实现未改未重跑。

补充结果在results/playback-boundaries-v1，报告33647B/SHAeac870e2ad8b8e6aec62de565c64a91ca854500cad5a8370d0ae2bae9d25b40e，另有13轨迹。以上两次运行均为Python3.13.7标准库；没有把作者毫秒当硬件耗时。

```powershell
python labs/106-speech-generation/playback_events_probe.py --output labs/106-speech-generation/results/my-playback-run
python labs/106-speech-generation/playback_boundaries_probe.py --output labs/106-speech-generation/results/my-playback-boundaries-run
```

3d16a2另核主CLI拒绝已有目录、仓库外路径和关闭assert的Python优化模式，原产物SHA不变；这三次拒绝不算模拟器重新运行。规格收据、代码和结果身份见research/speech-generation-playback-acceptance-v1.json。

## C实际做了什么

C的QUALITY_COVERAGE_SPEC_V1.md与quality-coverage-inputs-v1.json在86bc8606执行前冻结。12条作者材料、A/B符号系统、24首轮槽位、25份作者状态记录（含两次重试）、16评分槽/9条作者分值，以及偏好/计数WER/时间/错误区间均不是实测。actual_results仍null，实际程序结果另存results/quality-coverage-v1。

quality_coverage.py的analyze(payload)只接数据表，先验证类型、主键与连接再统计；quality_coverage_probe.py另读冻结预期，并用原始记录、独立编辑距离与逐毫秒集合核对。Python3.13.7标准库，无第三方库、模型或音频。比例保存为精确分数字符串，零分母保存null；这与小数显示及字符串本身的数值意义要分清。

a5b045首次12/12通过，包含C11空数据及C12的26个ValueError拒绝。此前aa9294的41条只是执行前材料核对，旧记录不回写成运行。

| 核对 | 实际程序观察 |
|---|---|
| 清单与重试 | 24首轮槽位保留23份记录/22已开始；TTS首轮16/22，最多两次18/22，原出错记录仍在 |
| 评分权重 | A按行21/5、按材料3；B两者7/2；每系统2份被评分产出与9份全部完整产出分开 |
| 配对 | 三差−1/−1/2来自两材料、两听者；按对均值0、按材料1/2；另3行没有配对 |
| 缺失评分 | 16可评槽位9已填/7缺失，A[3,9/2]、B[9/4,17/4]，差[−9/4,5/4]为未知值边界 |
| 偏好 | 8计划、7可判断、6非平局；B占全部有效4/7、占非平局2/3，半平局规则9/14 |
| 计数WER | 含空参考插入后4/10；非空参考子集2/10、逐句等权5/16，空参考逐句值null |
| 时间与错误 | 首音4/6，最近秩P50/95为60/200ms；完整子集40/60ms。3标注对应2/5词、并集300/1000ms |
| 拒绝与空集 | 重复/未知ID、bool分值、NaN、非法状态/范围、expected旁路等26项拒绝；空集不编均值或分位数 |

report.json为25517B/SHA0fc7678b3ceec5ae223c2b783c324bbbf37e29ce139fd810cb517c01a781fc6d；normalized-records.json为99598B/SHA2e8cf9144f46245a6791cdb8ff585c2070f3cd6e03f0acd0180249a27bbe8b57，保存主表、反转呈现顺序和空数据三个实际分析结果，包括原表、首轮清单、所选尝试、评分槽和配对键。authored-inputs.json保持冻结原字节。

原12组之外，2ab797先冻结quality-boundaries-inputs-v1.json的七项新边界；b4a132读补充程序，d17ff1首次7/7。覆盖不可评刺激与缺评分分开、全缺评分、只有空参考插入、全平局、首音0ms、相邻区间合并、另一尝试不能替换已有配对。结果在results/quality-boundaries-v1，report64854B/SHAd7e835160a8e5b45fe865623e2ad085b03b333d1f1259163a1196bfa2c4b0d99。主代码与原12组结果未改未重跑。

如需自行运行，选择不存在的仓库内目录：

```powershell
python labs/106-speech-generation/quality_coverage_probe.py --output labs/106-speech-generation/results/my-quality-run
python labs/106-speech-generation/quality_boundaries_probe.py --output labs/106-speech-generation/results/my-quality-boundaries-run
```

3d6c25核两个CLI分别拒绝已有目录、仓库外路径和Python -O；六次均在统计前拒绝，原六产物SHA未变。冻结与实际接收分别见research/speech-generation-quality-spec-acceptance-v1.json及speech-generation-quality-acceptance-v1.json。本C是有限作者合同，未做真人MOS、统计显著性、识别器/说话人模型或设备测试，不称覆盖所有可能数据。

## D前置：完整音素分块与前端资产

[前端资产与桥接边界](FRONTEND_ASSETS_V1.md)及frontend-assets-v1.json固定候选直接资源，尚未安装或验证完整环境。FRONTEND_PLAN_SPEC_V1.md与frontend-plan-inputs-v1.json先在75e95e冻结，fefde0首次18/18、19个结构ValueError拒绝通过；都是作者构造音素，不是Misaki实际输出。

frontend_plan.py保留原串，按完整分隔符边界贪心拆块，检查逐码点词表、510上限和声音首轴索引。未知字符、不可拆超长单元、前端已报告问题均保留失败，chunks为空；每个可用块有原串区间、两端ID0和voice_row。ready_for_model仅表示计划可用，text_coverage_verified始终false、audio_complete始终null。

结果在results/frontend-plan-v1：report.json5076B/SHA64052726b5ff53cf722fdba1556bb5e8b153889e46648a0a0440a6919af7465c，plans.json37700B/SHA1d47907a205d7ea7c90b5dd71db9c061bdd432b7a57c4145f34a38163dd97a16，原输入副本SHA保持c7fa8d7030b7e67612bef11be563b16f04004695c4dd1fef9b2fd4c153116898。574bbc核三个CLI保护拒绝，原结果未变。自行运行须给新目录：

```powershell
python -X utf8 labs/106-speech-generation/frontend_plan_probe.py --out labs/106-speech-generation/results/my-frontend-plan
```

真实G2P/模型桥接、字典规范化覆盖、依赖闭包和阻网测试仍待；完整D设计已在后文落盘。分块正确只支持给定音素的结构合同，发音、原文完整性、CPU速度和GPU结果须分别取得证据。

## D训练适配：一次移位、因果条件与全局分母

[训练适配合同](TRAINING_ADAPTATION_V1.md)与training-inputs-v1.json先在71364f冻结。固定Qwen脚本主标签已移位，默认transformers损失还会再移；depth的15组目标同样被错移。当前完整帧状态还含同帧全部声码，应改用预测该帧的前一行状态。学习投影必须重用，投影后再mask。

82ab85首次检查部分完成后退出1，详见[实际运行范围](TRAINING_RUN_V1.md)。alignment.json保存独立源码函数与作者小张量检查：主CE直接0.07403191924095154、二次移位5.204599857330322；残差CE直接0.017202340066432953、错移6.017203330993652，目标60变56。这是作者logit/声码材料，非Qwen质量评测。

单进程两头网络完成[7,6]、[1,0]和全空[0,0]三个窗口，实际两次更新。Gloo初始化和随后默认/TCP/UV的设备创建均失败，未进入DDP同步/检查点/恢复；不能报告多卡等价或恢复成功。所有原件、失败和首跑源码保存在results/training-v1，三CLI保护检查另通过，未改写失败。

继续完整D设计时采用该明确训练合同和执行门槛，分布式实跑保留待验证；不需要反复重试已知不可用的后端。固定来源范围见training-primary-v1阅读台账，Qwen论文仍未通读。

## D完整实验设计与第9节

[D_SPEC_V1.md](D_SPEC_V1.md)给出CPU、单GPU、多副本、参考/风格、微调/DDP与真实双工的完整材料和计时合同；d-materials-v1.json有61条原创文字及六个对话脚本，d-plan-v1.json有583个主计划项与120个D08评价项，实际字段均为空。1260个TTS输出槽属于计划，不是实跑。数据/条件冻结在cc4159，设计336项关联/算术/保护检查由2b613e确认通过。

[DUPLEX_RUNTIME_V1.md](DUPLEX_RUNTIME_V1.md)说明当前固定Moshi e6a55d27/0.2.13与英语模型2bfc9ae6的本地资产和启动/尾部/重连边界，duplex-assets-v1.json报告三资产15760697814B，未下载权重。0db4c7提取两个缓存类首次3/3、14追加步通过；results/duplex-cache-v1是CPU小边界结果，非模型或设备结果。

候选第9节十二小节已写，九节共88小节；该批静态v9核334公式/84显示、46表及链接。D_SPEC末页保留冻结时“第9节待写”的制作定位，随后已写候选。六份完整解答已在下一批补齐，最终静态v10为468公式/106显示、52表和六个折叠答案。正式1610尚未接入，全章语义审校、交互继续；真实适配和模型运行仍须另按设计验收，旧Gloo失败保持。

## 来源与后续

前期D选型起点见REAL_MODEL_INTAKE_V1.md与resource-candidates-v1.json：Kokoro/Misaki 0.9.4与Qwen0.1.1采用固定代码SHA及五个固定模型仓库SHA，只获取文字/配置/元数据，没有下载权重。33文件文字全读、4局部、8字节重复映射、1未读，范围在research/reading/multimodal-speech-generation-resources-primary-v1.md/.jsonl及同名manifest；其后的完整D设计见上节。

采用前已确认：Qwen0.6B包装器忽略instruct，三个generate方法不是增量PCM接口；原SFT文字嵌入缺少推理使用的投影，0.6B的2048/1024维度不合。Kokoro分块与Misaki回退需显式控制。d0c51d只核静态配置/AST/资产字节，后续训练目标与前端、双工小检查各有独立记录；完整D方案现已落盘，真实适配与模型执行仍未验收，不将选型说明或作者检查当模型成功。

Tacotron2 arXiv v2五页、FastSpeech2 arXiv v8十五页全文/原图的身份与实际观察在research/manifests/multimodal-speech-generation-classical-v1.json及reading同名记录。FS2正式会议版对照仍待；原文小波逆式的疑点不由本A1实验解决。

VALL-E arXiv v1十六页文字与原页图已读，记录见research/reading/multimodal-speech-generation-valle-v1.md及同名JSONL。Moshi v2的67页全文与原页图也已读，观察见research/reading/multimodal-speech-generation-moshi-v2.md/.jsonl，当前身份/状态在research/manifests/multimodal-speech-generation-moshi-v2.json；原codec-lm-v1 manifest保留下载时Moshi未读的历史状态。

Moshi官方PyTorch固定提交1fbbf36的16个下载文件已建立manifest与逐文件阅读台账：13个选定文件全文、2个局部、1个未读；其中两个MIT文件字节相同，已记重复映射。范围见research/reading/multimodal-speech-generation-moshi-code-v1.md/.jsonl，未导入或运行上游程序。它不是全部仓库通读，也没有证明对应论文全部训练/评测实现。

W3C Web Audio 2021-06-17推荐标准仅选读currentTime、baseLatency、outputLatency、getOutputTimestamp和start/stop六个条目；范围与文件身份在research/reading/multimodal-speech-generation-playback-primary-v1.md/.jsonl及同名manifest。未通读整规范、未做浏览器兼容性或声卡测试，历史支持表不作当前结论。

第7节另读VAP正式会议文件2022五页/2023两页全文及全部原图、同一Moshi固定提交的七个客户端文件、W3C媒体采集2025-10-09候选推荐草案七条选读，范围见research/reading/multimodal-speech-generation-duplex-primary-v1.md/.jsonl及同名manifest。客户端只做静态阅读，草案不是正式推荐标准；没有VAP、回声消除、真实打断或浏览器设备运行。

第8节另读Rosenberg等Interspeech2017正式五页与Pine等SSW2025正式七页文字/原图/参考，见quality-primary-v1台账。采用听者/句子因素和用途/位置诊断；不直接复现秩校正、按一致性删听者、合议或模型评分工具。五页既有评测仅定点复核，不再计全文。

完整章节拟为1610《模型怎样发出声音并参与对话》，当前九节88小节及六份完整解答已写；A1/A2提供有限数学/算子核对，B提供作者事件轨迹，C提供评价汇总，D给完整模型实验设计和资源/材料/计时合同。接着完成全章语义/来源审校、交互与正式集成。模型/设备/听者执行范围另记，网站仍未公开。

## 六份练习解答的核对

练习覆盖条件均值、时长展开梯度、参考历史/韵律、声码排列、播放/取消和质量报告审计。输入固定在research/speech-generation-exercises-inputs-v1.json，绑定A1/A2/B/C四份原输入与四份旧报告，不改旧结果。

6e6493首次运行research/check-speech-generation-exercises-v1.py通过19项。它只用标准库Fraction/有限循环/高斯密度复算，再只读对照已保存报告；没有导入实验实现、重新运行模拟器或生成音频。收据为research/speech-generation-exercises-check-v1.json。具体解答审校见research/reading/multimodal-speech-generation-exercises-check-v1.md。

737241的严格静态v10确认六个details/summary、公式和内链有效，原九节读者正文与来源元数据未改。这次核对不是全章语义审校、独立子代理审阅或浏览器交互验收。

## 全章审校进度

第1—3节的23小节已逐段复核固定原文与A1旧报告，五处概念/变量/评价措辞澄清见research/reading/multimodal-speech-generation-semantic-review-1-3-v1.md。静态v11核475公式/106显示，六解答及第4—9节内容未改。下一段从第4节开始；本记录不表示已经完成全章、独立子代理或浏览器验收。

第4—9节65小节已接续审完，十三处修订记录在research/reading/multimodal-speech-generation-semantic-review-4-9-v1.md。关键纠正：残差标签左移漏首目标而末输出ignore；同词多错误不能重复增加有错词分子。原A/B/C与训练结果均正确保留。新增八项有限算术/只读对照通过，静态v12为476公式/106显示、64正文外链；下一步是交互、正式1610和站点检查。


## Seed声音原创伴随包

[seed-audio-v1](seed-audio-v1/README.md)增加14组可运行有限核查和独立保存记录复核，覆盖上下文概率、语义提交、奖励平顶与历史表格。DESIGN.md冻结B1/B2材料、划分/对照、C真实媒体/盲听/计时和D CPU至多GPU资源与恢复；新增B/C/D入口尚未实现或执行。原代码、材料和结果不重写，不把算术通过当新的语音模型成绩。
