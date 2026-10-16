# Lab106：从声学目标到持续播放

2026-10-16。A1与A2各完成首次13组作者算术/CPU算子核对，结果分别在results/condition-duration-v1与results/codec-schedule-v1。B持续播放/中断已冻结执行前规格与作者事件，尚无实现/运行；C质量覆盖和D真实模型完整资源设计仍待。两部分的通过范围是各自声明的数值与程序合同，不代表整个语音章节或模型验收。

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

## B执行前设计

PLAYBACK_EVENTS_SPEC_V1.md与playback-events-inputs-v1.json声明同一作者时轴上的请求、PCM就绪、结束和取消事件。计算模块将只收到config/events，参考范围与手算expected由独立对照程序保留，不用于补造缺块。

计划15组核对，含12个主场景、2个同组变体、24个结构拒绝例及重叠位置算术。主要对照是在相同320ms内容上改变首播缓冲，另检查乱序/重复、容量拒收后重试、量子中途或边界打断、首播前取消、缺块、10ms尾部与短句、空结束、迟到close和同键冲突。20ms设备量子是作者模型，不是声卡或浏览器固定行为。

708e9b完成191条规格材料一致性核对，核样本数、已给区间之和、首播时差、取消前后切片和单位关系；**未执行队列状态机或24次运行拒绝**。research/speech-generation-playback-spec-acceptance-v1.json冻结两个原件SHA；输入actual_results为null，playback_events.py/probe及结果目录当前不存在。后续应独立实现并在新目录首次运行，保留原始等待与分类结果，不能把结尾确认等待都算成中途卡顿。

## 来源与后续

Tacotron2 arXiv v2五页、FastSpeech2 arXiv v8十五页全文/原图的身份与实际观察在research/manifests/multimodal-speech-generation-classical-v1.json及reading同名记录。FS2正式会议版对照仍待；原文小波逆式的疑点不由本A1实验解决。

VALL-E arXiv v1十六页文字与原页图已读，记录见research/reading/multimodal-speech-generation-valle-v1.md及同名JSONL。Moshi v2的67页全文与原页图也已读，观察见research/reading/multimodal-speech-generation-moshi-v2.md/.jsonl，当前身份/状态在research/manifests/multimodal-speech-generation-moshi-v2.json；原codec-lm-v1 manifest保留下载时Moshi未读的历史状态。

Moshi官方PyTorch固定提交1fbbf36的16个下载文件已建立manifest与逐文件阅读台账：13个选定文件全文、2个局部、1个未读；其中两个MIT文件字节相同，已记重复映射。范围见research/reading/multimodal-speech-generation-moshi-code-v1.md/.jsonl，未导入或运行上游程序。它不是全部仓库通读，也没有证明对应论文全部训练/评测实现。

W3C Web Audio 2021-06-17推荐标准仅选读currentTime、baseLatency、outputLatency、getOutputTimestamp和start/stop六个条目；范围与文件身份在research/reading/multimodal-speech-generation-playback-primary-v1.md/.jsonl及同名manifest。未通读整规范、未做浏览器兼容性或声卡测试，历史支持表不作当前结论。

后续各层先补具体采用源，再冻结其完整输入、预期和运行条件。完整章节拟为1610《模型怎样发出声音并参与对话》，当前第1—6节52小节仍是候选；第4—6节的表与时刻为作者算例，A2运行提供有限表程序核对，B事件结果尚不存在。并非已公开的成品站点。
