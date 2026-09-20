# 1309–1311 部署与评测接续盘点

2026-09-21。状态：**本地资料盘点与下一轮范围建议完成；尚未形成三章正文或可执行部署配方。** 本次只读既有课程、阅读笔记、清单与 README，没有下载权重、联网补读、启动服务、运行模型/Lab/verify、性能测试或改动预览进程。

建议采用一条 **llama.cpp / GGUF 主本地路径**，一条 **vLLM 主服务路径**；Apple Silicon 保留 Metal 与 MLX 的明确分层设计，SGLang 保留必要的请求与测量对照。这里是为减少重复安装和接口维护作出的教学选择，不是最新兼容性或性能排名结论。两条主路径的官方采用版本尚待下一轮固定，不能照抄教程中的浮动安装命令。

## 1. 三章分别接住什么问题

| 单元 | 本轮读取到的课程目标 | 已有接口 | 下一步要补的实质内容 |
|---|---|---|---|
| 1309 | 将同一任务放到 CPU、Apple Silicon、单张 GPU；先看已有小模型，再走一条开放模型本地路径 | 权重/词表/模板/生成设置是不同对象；设备、精度、上下文和并发决定资源条件 | 固定一种引擎和一种模型身份，解释文件怎么来、何时转换、如何确认实际设备、怎样保留输入输出；每个平台给完整但不混用的操作设计 |
| 1310 | 从命令行到多人请求服务 | 1301 的序列化与停止、1305 的请求调度/缓存预算 | 单一固定服务引擎：启动就绪、模型别名、请求与返回字段、流式读取、超时/取消、背压、退出与记录；第二引擎只补必要差异 |
| 1311 | 对同一请求负载比较质量、速度和资源 | 1302/1305 的计时口径、第十二编的带宽/测量条件 | 事前固定负载、到达方式和结束边界，保留失败与原始时间；区分服务统计、单次生成、模型算子与质量；不复用旧截图拼速度倍数 |

本次完整读 `research/curriculum-inference.md`；其中“待精读”队列是最初制作状态。PagedAttention、Orca、量化与投机的后来完成状态须看对应研究交接，不因旧制作稿仍写待读而重开相同研究。

实际查看现行 1301/1305 前 55 行，含完整 frontmatter 与正文开头，确认可用的正式连接：

- `course-inference-request-lifecycle`，`/zh-cn/course/13-inference-deployment/request-lifecycle`，题名《发出一个问题以后，模型程序依次做什么》。先修生成与对话模板；采用 Transformers v4.57.6 和 PyTorch 2.8 固定资料。
- `course-inference-serving-schedule`，`/zh-cn/course/13-inference-deployment/serving-schedule`，题名《一个人还没答完，下一位能进来吗》。先修缓存分配、GQA 与 profiling；来源是历史 Orca/PagedAttention 原文，不是当前 vLLM/SGLang 的服务版本。

没有为 1309–1311 新造正式路径、元数据或占位页面，也没有把本次只看前 55 行记成两章全文重读。

## 2. 已有 Datawhale 阅读记录：复用观察，不复用未核命令

下面的“已读”指**原台账记录的既往实际阅读**。本次读的是这些台账条目，不是再次读取全部上游教程、Notebook 和截图。下载清单只能证明固定文件集合，不单独证明阅读。

四个相关仓库的固定提交已从原 manifest 元数据定位：

| 仓库 | 固定提交 | 清单 |
|---|---|---|
| self-llm | `e0fe14a35123f5cab6d32cb9e716b571bf0994cf` | `research/manifests/datawhalechina--self-llm.json` |
| handy-ollama | `8993b28f69a48541bf22d09dda4169fb409294aa` | `research/manifests/datawhalechina--handy-ollama.json` |
| llm-deploy | `55b79afdbc72508f2d19086809a4289ffee59a3c` | `research/manifests/datawhalechina--llm-deploy.json` |
| zero-to-sglang | `d8f92c94c82e143606df316b85484370abe7502e` | `research/manifests/datawhalechina--zero-to-sglang.json` |

### 2.1 llama.cpp、GGUF 与 Ollama

已经定位并完整读到的相关记录：

- `systems-batch40-self01.jsonl:3`：self-llm 的 `models/Llama3_1/动手转换GGUF模型并使用Ollama本地部署.md`。原记录为正文/全部转换及 Modelfile 命令全文；该记录当时明确未读 3 张结果图、b3878 二进制或 llama.cpp 转换源码。
- `systems-batch05-ollama02.jsonl:1`：handy-ollama `docs/C3/1. 自定义导入模型.md`，原 347 行正文/命令已读。区分已有 GGUF、浮点格式转换、Q4_K_M 量化、Safetensors 导入与自定义提示。
- `systems-batch05-code01.jsonl:1–3`：上述 GGUF / Safetensors / 转换配套 Notebook，原 3/4/9 个 cell 全读且无保存模型输出；原记录没有执行转换、上传或推理。
- `systems-batch05-ollama03.jsonl:1–2`：Ollama HTTP 与 Python API 教程，原 877/379 行已读；可借鉴“请求—字段—响应—错误”的组织，不采用全部端点作为本书范围。

这些材料可以支持以下教学安排：先说明每一步输入和产物，再讲注册模型与实际生成的区别；基座模型改名为 instruct 不会多出指令能力；格式转换不等于已经完成 4 位量化；模型文件存在或列表显示成功不证明模板、adapter 或生成语义正确。

**尚缺直接一手依据**：所采用 llama.cpp 的 release/tag/commit、官方构建与平台范围、GGUF 规范及所需元数据、该固定模型转换/加载路径、量化类型、CLI 输入与输出、停止及设备分配参数。教程里的 b3878 是历史二进制线索，main 是浮动源码，不能拼成一个已核环境。GGUF 英文展开词、任何格式“只能/必须”的绝对说法也不能沿用二手正文。

Ollama 可留作另一个产品入口说明，但本轮不建议再完整制作第二条安装、模型管理、Python/Java/JS/C++/Go 客户端矩阵。上游 RAG、Agent、WebUI、上传示例不因已读而进入这三章。

### 2.2 Apple Silicon / MLX

实际读 `systems-batch50-self02.jsonl` 的记录 1–6、8–13，涉及 MLX-LM 介绍、框架分支、两个 Notebook、README、下载器、模型列表、requirements 与两张结果图的既往阅读观察。

已有记录很具体，但**不是当前官方 MLX 接口或公平硬件对照的证明**：

- Notebook 保存的版本是 mlx-lm 0.30.2、mlx 0.30.1、Transformers 5.0.0rc1；同快照 requirements 又写 mlx-lm 0.31.1。这两份是不同证据，不能挑一组说已全套兼容。主书已有 Transformers 4.57.6 也不能被这里的浮动依赖静默替换。
- 记录指出 MLX 路径为量化模型，Transformers 路径为 CPU FP32；采样、thinking、输出长度、流式与否也不同。不能据此把差异全归为框架或芯片。
- MLX 记录有解码文本重新分词、未重置 allocator 峰值；另一条记录使用进程 RSS。Notebook 和截图还是不同输出与运行，不能交叉取数相除。
- 框架选择枚举不等于硬件探测；图里画了 NPU 不证明模型使用 NPU。配置列出某个模型名也不证明实际加载、设备容量或多模态处理器存在。

下一轮只需核所采用官方 MLX / mlx-lm 的一组固定版本、加载/模板/流式入口、求值/同步与内存统计边界。不要把这次盘点变成全部模型列表、GUI 或 Apple 加速生态审计。Metal 下的 llama.cpp 与 MLX 路径应分别记录，不把 MLX、PyTorch MPS 和“运行在 Mac 上”写成同一个后端。

### 2.3 vLLM、SGLang 与请求体

已完整读对应记录：

- `systems-batch23-self02.jsonl:2`：Qwen3-8B vLLM 教程 404 行，含离线/在线与长响应；原记录指出版本未锁、模板开关与 parser 职责不同、每次重建引擎不适合作为服务请求函数。
- `systems-batch22-self04.jsonl:1`：MiniCPM5-1B vLLM 227 行；原记录覆盖命令、HTTP/SDK 与上游日志，未执行服务。
- `systems-batch01.jsonl:6`：zero-to-sglang 首个服务 188 行；原记录使用 Qwen3-0.6B，分开服务与客户端终端、health 与 chat、thinking 与解析器。安装版本和“4GB 可跑”等均有待核条件。
- `systems-batch03.jsonl:1–2`：SGLang 请求旅程与代码节选 121/285 行；原记录读到请求 ID、tokenize/调度/engine/detokenize/SSE、取消清理，但外部 mini-sglang main 源码并未因此被固定或通读。
- `systems-batch07-deploy03.jsonl:10`、`systems-batch08-deploy01.jsonl:9`：历史异步输出、vLLM 0.6/PR6883 与组批章节。用于解释为什么要区分计时层和版本；不作为现行 vLLM 进程布局证据。

另完整读 `systems-vllm-request-crosscheck.md`。它真实记录的是 2026-09-19 对官方 latest 页面 **Extra Parameters 与 chat_template_kwargs 两处**的定点核读；页面当时标注 2026-09-16 更新。它不是固定 vLLM 源码/完整 API manifest，也没有实际请求验证教程所涉 vLLM 0.23.0 的未知字段行为。

可直接继承的问题是：SDK 的 `extra_body` 和原始 HTTP JSON 层级不同。教程 curl 多套一层 `extra_body` 后仍看到 think，不能先断言模型不服从或后训练习惯。下一轮应在所选版本读取真实请求 schema、字段合并与模板渲染入口，再给正确示例。对未知字段到底拒绝、忽略还是接受，目前仍待固定原文/代码核；不在本轮编错误码。

### 2.4 Benchmark：已有反例比工具品牌更多

已完整读这些记录：

- `systems-batch02.jsonl:20`：zero-to-sglang Benchmark 233 行；区分能力与服务负载、首 token 与后续、并发与到达、goodput 和失败。但原教程没有完成可用工具命令，外部源码没有随正文读完。
- `systems-batch44-self02.jsonl:11`：Qwen1.5 的吞吐脚本全文既往阅读；vLLM 和 HF 计时区间、EOS、声明长度分子不同，私有接口和依赖没完整固定。
- `systems-batch45-self02.jsonl:9`：Qwen2.5 同名脚本已经换同步/异步入口，仍有声明长度、实际输出、n、EOS 与 dtype 口径问题。同名 benchmark 不是同一测量程序。
- `systems-batch07-deploy03.jsonl:9`：TTFT/TPOT/TPS 165 行；原记录指出总时长和单请求/全服务吞吐混用。
- `systems-batch195-sglang-benchmark-images.jsonl:1,3,10,12`：既往实际看过的历史图和工具分层图。本次只读其图像观察，不重新看图或计算历史榜单。图中 cost per task 不能改成每 token 价格，one batch 图也不能被当成只测单 kernel。

这些记录足以确定 1311 需要固定哪些条件，却不足以确认最新命令、请求协议和统计实现。下一轮应只读主服务引擎的一条在线 benchmark 请求/聚合路径；不重跑旧脚本，不复用不一致的历史日志拼“某框架更快”。

## 3. 已固定的一手资料能复用到哪一层

### 3.1 请求、模板与缓存

`inference-request-lifecycle-sources.json` 已固定 Transformers **v4.57.6 / `753d61104116eefc8ffc977327b441ee0c8d599f`**，并记录 12 份采用来源与逐函数范围。配套 handoff 本次完整阅读。它可复用 messages→模板→IDs、单路 generate、EOS/长度/字符串停止、TextStreamer/TextIteratorStreamer 的解释；没有覆盖 HTTP/SSE、服务取消/异常或全部 generation 分支。

`inference-kv-cache-source-manifest.json` 本次完整读：同一 Transformers 提交，cache_explanation 186 行与 kv_cache 文档 277 行既往全文；cache_utils 采用 1–481、666–1109 行，8 个完整类，其余范围未读。它说明动态/静态与位置边界，不是 vLLM、llama.cpp 或 MLX 的缓存实现证据。

PyTorch 沿 **2.8 / `ba56102387ef21a3b04b357e5b183d48f0afefc7`** 的已有 eval/grad-mode 依据。这里可以复用角色区分，不能由已有 CPU 实验推导 Metal/CUDA/ROCm 安装或速度兼容。

PagedAttention/Orca 本次完整读其 handoff：历史两论文确有全文/图表研究，PDF 身份分别为 `55b3b324…67469e`、`b8038438…658ca`，来源与全部原件身份在 `inference-cache-scheduling-sources.json`/freeze 中。可以继承调度与实验分母，不能把历史论文当作当前引擎 API。

### 3.2 一个优先小模型：Qwen3-0.6B

优先延续 **`Qwen/Qwen3-0.6B` / `c1899de289a04d12100db370d81485cdf75e47ca`**。这是已有固定的首发命名系列资料，不是声明最新的小模型，也不是发布当天的模板复原。选择它是因为本书已有配置、模板与小模型专题衔接，可以减少为部署另开模型研究。

已定位的证据链：

- `research/manifests/qwen3-initial-files.json`：本次读 0.6B 项的固定提交、所获文件及 SHA；manifest 的 `acquired_not_read` 是获取时历史状态。
- `qwen3-config-reading.jsonl:1–5` 与完整 `qwen3-config-notes.md`：其后实际读完 README、config、generation_config、tokenizer_config/完整模板；tokenizer.json 仅结构/added token 部分人工阅读加当时程序检查，没有手读全部词典。
- 0.6B 卡 SHA `1ab64a26…f20e9`，config `660db3b7…f27dd`，generation_config `2325da0f…993d2`，tokenizer_config `d5d09f07…d8101`，tokenizer.json `aeb13307…2dae4`。完整 SHA/URL 在原 manifest，不复制浮动 main 地址作为新固定来源。
- Lab24/`qwen3-lab-notes.md` 许可段记录同 revision LICENSE 的实际获取/阅读；完整许可在 `labs/24-qwen3/LICENSE-Qwen3-configs.txt`，SHA `832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e`，精确 URL 在 `license-sources.json`。本次沿用原配置许可记录，不把它自动扩展成任意第三方 GGUF/MLX 转换包的完整发布许可结论。
- 原结构研究得到 596,049,920 独立参数；那是配置/meta 结构结果，不是读取模型权重文件或真实生成。Lab24 的模板报告有真实 tokenizer 操作，但没有模型 forward。

**仍缺**：实际权重文件身份/体积、chosen GGUF 或 MLX 转换产物的源模型谱系/转换版本/量化元数据及许可、所选引擎版本的该架构支持与模板行为。原包明确无权重下载。不能把看到 `model.safetensors` 文件名列表写成已经拥有或验证了权重。

若未来同一模型无法在所选固定引擎版本采用，应先报告具体不匹配，再决定换引擎版本或模型；不悄悄换成别的 8B/1B 权重仍沿用 0.6B 条件。

## 4. 先复用本书已有小模型，不让部署入口触发再训练

本次完整读 Lab30 README、Lab23 README；读 Lab54 前 110 行、Lab43 前 80 行，Lab24 前 95 行。只继承原结果，没有加载 PT、调用 tokenizer 或运行验证器。

| 入口 | 可复用内容 | 必须留下的边界 |
|---|---|---|
| Lab23 | 输入 prefix、生成参数、原始 ID 轨迹、EOS/限长、展示文本字段 | 手写七词符条件表，不是训练模型，也不处理任意字节 tokenizer |
| Lab30 | 已有 44,608 参数字符 decoder、283 字表、context32；正式 `best-for-generation.pt` 为验证选中 step60，已有六条完整生成 | CPU/float64 固定；没有 KV；超过32取尾窗并重置位置；生成不通顺。默认 train.py 是训练入口，1309不能让读者为“看一次输出”重训200步或跑verify |
| Lab54 | 同底座扩到325字表/47,296参数，USER/ASSISTANT/EOT协议，已保存全部坏输出 | 两支新测试原文EM均0/12；历史公开结果只能作教学诊断。旧EOS/新EOT、32输入限制、参考前文的第二轮需保留，不是通用聊天服务 |
| Lab24 | Qwen固定配置、资源分项和模板的已有证据 | 参数/KV算术与tokenizer检查不是Qwen权重推理；本次不再运行 |
| Lab43 | 紧凑KV、因果位置与分块关系的原结果 | 仅注意力机制，不能将其当Qwen端到端推理、服务缓存或性能基准 |

1309 的第一步可以直接带读已有输出和权重/词表身份。若后续确实需要一次真正的已有字符模型推理，应另拟**只读检查点的独立生成入口**，明确固定权重、唯一输入、停止规则与调用预算；不要把训练/完整恢复/验证命令包装成部署命令。

这些自建 decoder 检查点并非已知的标准 HF/GGUF/MLX 架构包。现阶段不假设能直接转换给主引擎，部署章节应清楚交代为什么第二条路线换成有公开格式与实现的小模型。

## 5. 三个平台共用的完整设计接口

本节是下轮设计应填写的接口，不是已核命令，也不产生新的执行预算。各平台完成同一条学习助手请求，例如 1301 现有的“只用一句话解释梯度”；这句话只用于链路展示，不据一次回答评价普遍能力。

### 5.1 每次运行都要固定的共同记录

1. **身份**：原始模型仓库和 revision、权重文件 SHA/实际字节、config/tokenizer/模板 SHA、派生格式/量化类型、转换工具和版本、许可证与必要来源说明。不要以文件名中的 instruct/4bit 代替这些字段。
2. **输入**：原 messages、模板参数、实际渲染后的文本/ID、是否加生成前缀；区分基础续写与 chat；记录引擎是否能返回或导出实际 tokenization。若不能，标该项不可观测，不自填 ID。
3. **生成**：采样策略/种子、thinking 与 parser 分开、输出上限、EOS/stop string、是否流式、真实输入和输出 token 数；缓存/热身设置明确。
4. **设备和配置**：OS/架构、引擎固定版本与后端、有效线程/层分配/上下文/并发；完整启动参数和实际日志。参数名与默认值待固定官方文档核，不在这里猜 flag。
5. **输出**：原始流块或完整响应、结束原因、未完成/超时/取消/错误、最终文本；允许空结果和坏回答，不只保留漂亮例子。
6. **资源**：模型文件体积、进程内存、引擎 allocator、设备内存与时间区间分开。暂无测量就只给带前提的容量账，不从小模型规模推最低可运行内存。

### 5.2 平台分层

| 设计层 | 采用方向 | 需补一手核查的安装/执行接口 | 预期观察与排错记录 |
|---|---|---|---|
| CPU，本地主线 | llama.cpp加载一个固定GGUF；Windows与Linux分开列 | 固定release/commit、该平台构建工具或官方二进制身份、CPU后端、模型/模板加载、线程和上下文参数 | 日志实际选择CPU；文件路径/架构不匹配、模板缺失与OOM分开；观察完整输出/停止原因。没有tokens/s预填值 |
| Apple Silicon，本地另一平台 | 主线先核同一llama.cpp版本的Metal；MLX作为采用目的明确的替代路径 | macOS/Apple架构要求、Metal实际启用条件；另固定一组MLX+mlx-lm版本、所用模型格式、加载/模板/生成/流式及同步接口 | 统一内存是容量条件，不能把进程RSS和框架峰值互当；确认究竟CPU/Metal/MLX路径。不同格式/精度结果保留，不能标纯框架速度对照 |
| 单张GPU，本地路径 | 同一模型谱系下选一种受该固定llama.cpp版本支持的GPU后端；首版主配方可限定一类设备栈 | 驱动/runtime/设备架构、构建标志、实际层或张量放置、主机卸载/工作区与KV配置 | 文件能加载与上下文/并发可完成分开；日志确认放置。其它GPU厂商支持未核时标待核，不能写成一概不支持或保证可跑 |
| 已有小模型的CPU底座 | 只读Lab30/54已有结果；有需要再设计受限推理入口 | 固定本书源/检查点/词表，沿旧CPU/dtype与长度限制 | 保留坏输出；不宣称能直接迁移GGUF/MLX，且不再训练 |

选择转换时，先在一个明确模型、一个明确输出格式上把元数据和参数方向核全，再扩硬件。主本地与服务权重若精度或布局不同，1311应标成整个配置方案对照，而非声称只换了引擎。

## 6. 主服务路径的设计接口

建议 vLLM 为主：一方面已有请求体错误与模板依据可接，另一方面 1304/1305 已讲历史缓存与调度，容易说明“同一思想在一个固定版本中怎样落到请求”。这不是已证实优于 SGLang 的选择。

下一轮主引擎只需要跟完这一条路径：

**固定启动配置 → 就绪/模型识别 → 一条非流式chat请求 → 同语义流式请求 → 有界并发/排队 → 取消或超时后的终态 → 正常停止服务。**

应给出的完整设计包括：

- 独立环境与采用系统/设备条件；一次加载引擎，客户端请求不重复初始化模型。
- 本地监听地址与端口、模型名/别名、服务就绪判据、响应模式。用本地地址完成教材路径，不因示例默认值开放现有计算机的公共服务。
- 原始 HTTP JSON 与 SDK 调用分别展示；先核 SDK 附加字段合并到哪里，再读实际请求 schema。对话模板参数、内容、reasoning/parser、stop、usage/finish字段必须解释层次。
- 流式协议按该引擎固定版本读取：块的格式、结束标记、错误是HTTP阶段还是流中阶段、客户端何时形成可见文本。未核前不把 Ollama 的逐行JSON、Transformers TextStreamer 与兼容API流混成同一协议。
- 同一个请求ID贯穿发送/接纳/完成/取消；服务端终态与客户端断开区分。取消是否真正到达调度/清理、排队上限/背压响应、超时语义和退出行为均待所选官方实现核，不先编默认策略。
- 保存启动日志、请求/响应原件与所有失败；具体一次操作数、等待上限、进程清理范围在实际执行前单独批准。当前盘点不启动任何端口、worker或模型。

SGLang只读一个同类请求的字段/终态与测量入口作必要对照；不同时维护两套完整压力测试、全部模型后端、集群路由、PD分离或多模态服务。其它内容与第三方GUI留后续有实际课程问题时再取用。

## 7. 1311 最小评测接口：先决定什么算一条完整记录

本次不指定采样次数或运行频率，不生成请求数据/到达时间线，也不复算已有吞吐。下轮设计至少填全以下字段，否则不进入性能运行：

| 设计项 | 应固定/保留的内容 |
|---|---|
| 任务与质量 | 同一组messages/任务目标/参考或判定规则；已公开的Lab30/54测试只能作已知教学探针，不能换名成新盲测；部署质量若新测须先冻结新集合/划分 |
| 模型语义 | 权重及派生关系、tokenizer/模板、精度、上下文/停止、采样；跨tokenizer时不能只按token/s判断同等工作量 |
| 负载 | 提示/目标输出长度分布、固定并发或开放到达方式、请求顺序/种子、最大在途量；输入不靠字符串重复次数冒认token长度 |
| 时间 | 客户端发送/首有效结果/最后结果/终态；服务器可观测点另列；加载、编译、预热、tokenization、网络、排队是否计入写清 |
| token分母 | 输入、实际生成、最终显示分别记；完成/限长/EOS后不要仍用声明的最大输出量；一个流块不等于一个模型token |
| 失败 | 拒绝、HTTP错、流中错、超时、取消、异常结束全保留；失败不从总请求数或时段里静默删除 |
| 统计 | 原始逐请求记录与实际样本数，分位数定义、重复/预热分组、达标规则；小样本不给稳定尾延迟保证 |
| 缓存与内存 | 冷/热权重、前缀缓存条件、KV设置；采集进程/allocator/设备指标各自定义，不能混成一个峰值 |

只主张固定版本与固定条件下观察到的比较。对单CPU结果不外推GPU；对一个短请求成功不外推并发服务容量；对量化或采样的数学结论不外推成端到端速度。

## 8. 下一轮最小补读队列与停止点

本轮没有找到足以直接写“已经核定安装与服务兼容”的 llama.cpp/MLX/vLLM/SGLang 官方固定包；这个判断限于本次定位的部署记录和相关 manifest，不是对全仓所有论文/强化学习依赖片段作了全面审计。下面列的是必要补读问题，没有猜测当前最新版。

| 顺序 | 最小一手范围 | 版本状态 | 结束条件 |
|---|---|---|---|
| A，本地优先 | 官方llama.cpp项目的采用版本/平台安装或构建说明、GGUF规范中本例需要的结构/元数据、所选架构加载/转换及CLI模板/停止/设备参数范围 | **待官方核定**；b3878只作历史线索，不默认采用 | 固定一组commit/二进制及文件SHA，能写清同一模型的CPU主路径和Apple/GPU设计接口；不遍读全部后端 |
| B，模型产物 | 复用已读Qwen3-0.6B卡/config/模板/许可；只补缺失权重清单身份，以及一个拟采用GGUF派生产物或转换流程的谱系/量化/许可材料 | 原模型`c1899de…`已固定；派生版本与文件尚待核 | 只取小文本和元数据，不自动下载权重；不扩成Qwen全家族调查或读完11MB词典 |
| C，主服务 | vLLM所选官方版本的系统/依赖及该模型支持、兼容Chat API/额外参数/schema、所用模板入口、health/就绪/取消/超时路径；只读必要完整函数 | **待官方核定**；旧定点核查是latest局部，不是0.23.0固定证明 | 给一条完整服务流程与真实未覆盖项；不扩全调度器、量化kernel、全部平台/协议 |
| D，同版本测量 | C同一vLLM版本的一条在线benchmark入口、请求发送/流读取函数和聚合函数；必要指标文档 | 随C锁定，入口名称/参数先定位 | 能说明原始事件、失败和每个分母；不同时审所有离线/单batch工具，不执行压测 |
| E，Apple补足 | 只核MLX/MLX-LM采用版本、模型格式、load/模板/stream_generate、求值/同步/峰值统计的必要文档与函数 | 教程曾出现0.30.2/0.31.1冲突，**待官方选定匹配版本** | 输出Apple替代路径完整设计，仍0模型/0测量；不扩所有应用UI或模型列表 |
| F，SGLang必要对照 | 一个固定版本的同类请求字段/取消终态、benchmark层级说明；只对C/D实际需要的差异补读 | **待官方核定**；Datawhale提交不等于引擎提交 | 几个有一手依据的差异即可；不制作第二套完整安装/服务/压测矩阵 |

建议先完成 A+B，一次交接后再进入 C+D；E/F 可在对应正文设计需要时作更小独立任务，不要求第一批读完六项。每一批先固定明确来源，再写兼容命令；未查清的字段保持待核。既有两篇缓存/调度与两篇投机论文不列入重读队列。

**执行门槛仍未跨过**：这份盘点没有批准新权重、转换、生成、benchmark、服务或验证器运行。若后续需要实际演示，先定一个模型/路径、文件体积与许可、固定请求集和最大调用数，另保存执行前范围；CPU/Apple/GPU其余路径可按完整设计交付，不为凑性能表租GPU。

## 9. 本轮实际范围与关键身份

实际新阅读是本地笔记/元数据，不是任何上游教程重读：

- 完整：curriculum-inference；systems-vllm-request-crosscheck；1301与cache-scheduling handoff；qwen3-config-notes；KV source manifest；Lab30/23 README。
- 指定片段：1301/1305前55行；Lab54前110行、Lab43前80行、Lab24前95行；Qwen许可/执行边界段；Qwen config-reading前5项；1301来源清单及采用函数范围；Qwen0.6B获取manifest项。
- Datawhale只读第2节逐项列出的记录；最初rg/元数据列表用于定位，长输出截短的未显示条目不算完整阅读。SGLang英文duplicate条目只作映射提示，不增加本轮原文篇数。
- 四个Datawhale manifest只盘提交元数据；未完整重审文件树。SmolLM manifest等仅发现入口，没有采用新技术结论，未扩其模型材料。
- systems-handoff-batch219只用于确认总体媒体缺口仍在，非本批上游阅读；不存在的batch195 handoff读取失败不计入已读，其所需图像记录直接从存在的jsonl选取。本次没有看这些旧截图。

以下是读取时关键本地输入身份，按文件整体SHA记录；哈希不表示整份内容都在本轮全文读过：

| 本地记录 | SHA256 |
|---|---|
| `curriculum-inference.md` | `7cc2d88f9d7cc9f2ceee7d6e89255c11b0b174cc889bfd67ffcf8a8ead3534e7` |
| 正式 `request-lifecycle.md` | `adaa4d06b3c8bec3d60dfc0fb4fb0d270792aea0a2517eb92765dc0176072ec3` |
| 正式 `serving-schedule.md` | `18f4b8a415aa0cfe67b87a172c6934364301978dfcec154dfc0511ca643b0827` |
| `systems-vllm-request-crosscheck.md` | `e47e2da6f40204c531b3f361ec44fa96fb74e8dafadc9c8bd0ac21a42dc66fdb` |
| `qwen3-config-notes.md` | `75d815471723a408f3983a0a9de9e7d3feb8799c709b5582eed9249697157223` |
| `qwen3-config-reading.jsonl` | `209d93a64b8ca3615d3e4521a3ee15961552d3721f772f530bf0c1e16b33bde5` |
| `qwen3-initial-files.json` | `02b52391c03f34fa2be74c7d0a1f27b4f1fbad9ac635fea34fa095f99fbf1e49` |
| `inference-request-lifecycle-sources.json` | `cfd23f33ae485d2f1e50416e58aaa28cefd49b39eb7a4698c3d99b9b43323e45` |
| `inference-kv-cache-source-manifest.json` | `27956740ac4d917c83d9114b1c5d36e9b20bf1e01421497b7c980d4b73facf7d` |
| Lab30 README | `531b27320f85d8a409015d4a42ecd66032049496af7fdd3ae0b216cfc115aefd` |
| Lab54 README | `baa0dd687fcd93bf4bc376e41d86e3522ef05cd31574483f5162094fcc0c931a` |

工具仅本地文本读取、JSON元数据筛选和SHA；没有导入Lab模块/Torch、运行模型/采样/计时/verify、调用API、网络下载/新文献阅读、安装依赖或改动已有服务。唯一新增文件为本 intake；docs、catalog、旧研究、实验和Git均未修改。后续未读资料就是第8节的固定官方部署/服务/测量范围；本轮到此停止。
