# 1618：真实图像处理、模型运行来源与第7节

2026-10-19，父f31298de4efd593ea5a52afbf97d65cd5d9b0ff4。上轮同库持久后端是progress；本轮继续实现Qwen输入/运行适配并写评估与资源章节，没有把Goal缩成一个检查器。

## 实际采用与阅读范围

666a4c读取最新交接、assistant-intake-design-v1与README。a22643输出发生截断，不据此记整文件读完；随后b2701f、cd684b分段读packet_v3全体及Workspace前114行，旧流程其余接口沿用已提交版本。MEMORY.md定向无相关命中。早期PowerShell给rg传带通配符路径和猜错101目录均失败，不计阅读；以文件清单定位实际101-image-resolution。

1e5da1完整读Lab101 upstream.py，model_io.py只读前125行及spec.json；实际固定对象是Qwen2-VL-2B-Instruct、revision895c3a49bc3fa70a340399125c650a463535e71c、Transformers4.57.3。先查到的Qwen2.5-VL文档只用于辨别不同型号，未采用该型号替换旧模型。013ad8读取Lab105 MODEL_PROTOCOL前90行，model-plan此前输出截断，不计整份重新通读。

Context7查询固定4.57.3处理器/模板API，turn893view0实际给出processing_qwen2_vl.py的233行文本：采用PIL输入、按image_grid_thw展开占位、返回input_ids与pixel_values的路径。明确一个slot重复出现就重复展开，不能按媒体SHA去重后丢掉位置。固定源码身份复用旧manifest；不是本轮完整通读整个Transformers库。turn893view1模型卡网页读取失败；后续使用已核固定本地metadata身份，不声称这次在线读成功。

turn894view0采用Accelerate1.12.0文档device_map、hooks及推理限制的指定段落，turn894view1与Context7为Qwen2-VL接口核对。375be5保存两份文档快照，获取状态为downloaded_not_read，不因下载变成整页已读。实验设计里的S2是显式映射计划，当前单卡入口没有dispatch分支。新主要观察：装得下、单题延迟和多题吞吐应分开；device_map自动卸载会改变实际实验条件。

03a698复核Lab96 Store第66—160行，确认写者锁随Store生命周期持有。因此模型入口提交start后关闭Workspace，结束再开启短事务；不能只退出一个SQL事务就自称释放旧写者锁。

## 实现与有限验证

08d490先检查新文件不存在并提取固定元数据及权重期待身份；6b432b落盘锁文件。先MODEL_ADAPTER_CONTRACT后qwen_adapter_v1、workspace_model_v1和model_cli_v1。旧Lab96、A、packet与持久v1/v2均未改。使用已存在.venv-resolution，不安装依赖、不下载权重。

6a8beb启动首次检查，进程句柄88529。等待时0f143b/27d86a确认仍运行，64eb53核实际Python父/子PID12120/20572；没有因观察未结束重跑。dd7c9b额外独立诊断只初始化同一固定处理器成功，没有重启原矩阵。55c0f6原句柄终止exit0，首轮32项全部通过。911169完整读保存报告与真实张量摘要。

实际processor把两次同页800×1300、max_pixels50176转换为各[1,20,12] grid，各240patch/60视觉token；总输入541token，两个区间[278,338)、[372,432)，pixel_values480×1176。保存的NPZ各数组逐项读回一致；重复图的两个patch块相同。纯文字路线无像素张量；保留标记、超上下文拒绝。没有模型权重、forward、generate、训练或GPU。

同库状态检查使用明确authored_control原答：started结果缺失、开始/结束幂等、第二次启动拒绝、推理间旧写者可用、严格封装且不自动审核、显式保存仍unreviewed、围栏/坏UTF8/截断/异常、撤权隐藏和放弃后的迟到结果拒绝。原始UTF8/字节及各CLI stdout/stderr保留。实际CLI缺权重运行返回3并持久generation_failed；相同操作重试只查启动回执，不调用模型。execution_kind=local_model表示请求走真实入口，不证明成功生成，必须看model_execution与失败阶段。

作者读回发现v1在生成返回后解码异常会丢返回ID，因此3b1b29保留v1与首次副本，新增v2和勘正。v2先保留完整返回序列/预期前缀；特殊token不静默过滤，EOS只移除末尾一个；前缀或二次解码失败保留已经得到的产物。CLI异常附model_loaded/model_execution阶段。2aa6f1启动限定补查56119，5ac238终止exit0十项通过，8b7638完整读报告及v2生成/CLI。真实tokenizer对作者字符串生成22个含EOS token；这不是模型输出。补查只新增分支，首轮DB SHA保持e45ebaea1fed4a6d44f049c8985977405cabeedf070c8b456f9a2e8e2a44d9b5。

00d6ef记录实际新检查环境：Python3.13.7、SQLite3.50.4、Torch2.9.1+cpu、Torchvision0.24.1+cpu、Transformers4.57.3、Pillow12.3.0、Numpy2.3.5、tokenizers0.22.1、Jinja2 3.1.6、jsonschema4.26.0。它与上一批全局源码环境Pillow12.0.0/jsonschema4.25.1不同；没有改旧pin或宣称独立发行版安装已完成。

## 正文与D设计

新增第7节12小节，解释分母、问题冻结、机械与语义/覆盖、实际541token输入、EOS/截断、条件消融、内存、完整副本/层切分、计时、缺失恢复、独立评审与迁移。a78bbb完整作者读回。4dc426严格静态v5通过：67072B、SHA0d788cfbf51cd30fa07e58c40df38a6488e8ebfbfe29d16c5fd8bba39887975a；7节74小节、81公式/30显示、10来源、4图，正式网站仍244+7。旧前六节正文保持，仅前置状态/来源说明更新。

MODEL_EXPERIMENT_DESIGN_V1完整规定A六题、新原创分母小课B八题及录制/核听要求；模态/证据/计算三轴；CPU、单GPU、精度、2/4副本、双卡分层、分辨率和输出长度；模型/ASR固定身份、全分母评分、启动/预热/计时/内存、多worker汇总、超时与恢复和训练独立条件。新B仍是素材计划，没有伪造录音、转写、人工核听或实际身份。D完整设计已落盘，后续不重复写同一计划。

## 直接续作

优先完成B原创图页/实际语音来源与核对、原生Whisper到派生记录的适配、自由新素材入口、新Vue界面与独立可安装包；再写第8节/六题完整题解和机制交互、全章审校、正式1618及网站验收。Qwen生成代码已实现但完整权重路径未执行；用户默认只要求完整模型实验设计，不用为“凑成功”下载跑大模型。多副本/模型切分及300秒控制器是可选执行分支设计，不能当当前CLI已有功能，也不要扩张成与课程无关的产品工程。

前文多模态收束、第17编、家族专题、原文精读、Datawhale真实逐篇阅读和全书公开前验收保持。无新子代理、依赖安装、ASR/OCR/TTS、权重下载、GPU/DDP、论文/Datawhale新增阅读信用、build或browser。88529/56119/80331均已终止，无活运行/待poll；本轮progress，Goal继续active。
