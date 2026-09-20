# 第十二编训练系统课程：规划阅读记录

日期：2026-09-20。作者角色：独立课程规划代理。配套交付为[课程设计](../curriculum-training-systems.md)。本记录区分本轮实际读取、继承的已有阅读和仅核实的来源入口；不把规划完成写成教材/实验已经完成。

## 任务与实际操作边界

仅新建`research/curriculum-training-systems.md`与本文件。使用文件目录/`rg`索引、Markdown及JSONL文本读取和官方网页搜索/定点打开；没有导入或执行作者模型/实验模块，没有训练、GPU探测、差分、自动求导、随机采样、多进程通信、故障注入、依赖安装、构建或Git操作。没有创建新模型结果，也没有重做旧Datawhale的全面阅读。

目录与关键字搜索用于定位和排重，不是全文阅读。部分初始批量输出截断；下面仅将后来完整显示或有明确选段的内容计入实际范围。未显示的JSONL其它字段、外链和图片不补记已读。

## 本轮实际读取：课程覆盖

| 文件/集合 | 本轮实际范围 | 用于设计的判断 |
| --- | --- | --- |
| `AGENTS.md` | 全文 | 仅改授权路径；CPU到GPU设计可以完整，真实性不靠虚构实测；旧材料阅读范围不决定新课程内容 |
| `docs/zh-cn/course/` | 01—11编文件路径索引；04/07/08/09/10/11的部分标题/标题层级检索，初次批量有截断 | 确认现有章节分区和候选链接。目录检索不能记作这些编正文通读 |
| `research/curriculum-data-pretraining.md` | 全文 | 数据来源、重复、混合、packing、稳定性与续训已有专门课程；本编只接系统执行和数据等待 |
| `research/curriculum-adaptation.md` | 章节表、实验分层、已有来源与待完成段；后续复读开头34行 | LoRA/QLoRA/SFT/蒸馏与质量评估已分工。文件含制作当时的历史状态，不能据它断言今天未完成 |
| `research/curriculum-modern-architectures.md` | 标题、章节/规划匹配段，以及末28行；未全文逐行重读 | 架构机制、静态预算与系统执行分开；其中“当时未读”不能覆盖后续新增研究记录 |
| `docs/zh-cn/course/07-first-training/moving-training-to-gpu.md` | 正文86—217行完整选段；标题定位 | 已讲autocast/FP32参数、BF16注意事项、有效目标累积、同步计时和allocated/reserved。第十二编不重写基础操作；新增峰值/归约/精度位置 |
| `docs/zh-cn/course/09-modern-architectures/architecture-budgets.md` | 正文149—325行完整选段；标题定位 | 已推参数与矩阵FLOPs、6ND条件、长度/attention与KV/状态账。本编将其映射到执行路径，不重复基础推导 |
| `docs/zh-cn/course/11-reinforcement/rl-resource-costs.md` | 标题层级；正文185—351、488—560行。为补截断，后续单独复读341—351与488—524 | 2P/6P、角色副本、16/18字节条件、激活局部值、累积/分母、墙钟与设备时已有解释。本轮没有重新全文读1111 |
| `docs/zh-cn/course/08-data-pretraining/sequence-packing.md`、`training-stability.md` | 标题层级与定位；未新全文 | 仅确认打包/目标分母、稳定性主题已经分配；细节继承现有正文和原研究，不声称本轮全面核查 |
| `research/reading/rl-resources-course-reading.md`、`rl-resources-course-handoff.md` | 两份全文 | 1111的真实来源/算术与实现范围；其作者读过的verl片段不是本轮新读源码，更不是整库已读 |

这些选段对本次“避免重复”的设计已足够。没有为规划重新打开所有旧实验或整本书审校。正式编写相应章时，应再读实际复用模块的完整接口与当前版本，而非根据本规划猜接口。

## 继承的Datawhale、CS336与Playbook材料

以下“原记录已读”指原作者台账陈述的范围；本轮只读这些笔记/记录，没有重新逐页看原PDF、Notebook、全部源码或全部图。

| 本轮实际读的记录 | 原记录的范围/版本 | 本轮提取的具体教学观察 |
| --- | --- | --- |
| `research/reading/smollm-playbook-notes.md`全文 | `HuggingFaceTB/smol-training-playbook@179c71bb4a1c10c8be98768dea04fbc2cfc8e9f9`，原记录MDX 1—5807行全部文字/公式/表格/代码。另有`smollm-playbook-visual-notes.md`，本轮只发现其路径，没有读取视觉记录/原图 | 已有生产训练主线可继承：数据缓存与索引拖慢、TP初始化问题、精度位置、batch/并行轴、系统预算。笔记标出的MFU分母、稀疏/稠密峰值、FlashAttention IO、NCCL busbw等口径提醒可作为设计约束；外链论文不因此算全文 |
| `systems-handoff.md`全文 | Datawhale系统资料首批历史交接，含当批数量 | 阅读范围与入口/下载分开。其数量是当时快照，不拿来推断现有总完成率 |
| `systems-handoff-batch07.md`、`batch08.md`全文 | 部署教程量化/内存/TP/注意力、Triton与分布式等当批记录 | 分块softmax需要重缩放；工具FLOP计数约定不统一。部署材料只提取训练相关机制，不能顺势扩成部署产品课程 |
| `systems-handoff-batch18.md`、`batch19.md`、`batch214.md`全文 | hello-gpu相关源码/归约/注意力与后续媒体核查记录；batch18给定快照`9abf09618682c9c65ad5dfe288ceb9fa06a8e315`，后续资料各按自己的记录身份 | stride与输入语义、特殊输入掩盖归约错误、计时是否含reset、NaN/finite检查、历史源码与图不同步均会影响教学结论。内核未存N×N不等于测试脚本未存，CPU输出也不等于GPU执行证据 |
| `language-batch11m.jsonl`全文单条记录 | diy-llm作业1 Notebook原记录55 cells（0—54）文字/代码/输出及指定图 | 计时区间、初始化/optimizer位置、mask和尾块边界比“跑完”重要。原Notebook内容未在本轮重新读取 |
| `language-batch11n.jsonl`全文单条记录 | 作业2 Notebook原记录31 cells（0—30）文字/代码/输出；原输出有单rank和缺依赖边界 | world_size=1不能证明集合通信/多卡扩展。仅rank0进入带collective的测量区间可能破坏参与合同；不能用旧Notebook的显示结果当新实验成绩 |
| `language-batch11k.jsonl`、`11l.jsonl`中assignment2相关记录 | 初次批量全文显示截断；后来完整读取匹配记录的path/status/read_scope/knowledge_points字段，没有重读全部technical_caveats字段。涵盖README/guide、kernel、collective、profiling、sharded optimizer、基础model/DDP及相关测试/fixture/CHANGELOG记录 | 原台账已有核心实现阅读，课程可先复用其定位与疑点；本轮没有重新通读175/206行kernel、89/256行collective等源码。不得把字段抽取变成源码完成声明 |
| `language-batch31b.jsonl`的assignment2记录及`31c.jsonl`对应译本记录 | 同样选读path/status/read_scope/knowledge_points。原记录为CS336 Spring2025 assignment2 v1.0.4英文37页：95,295字符及37页PNG逐页；中文37页按对应原文去重/差异记录。Datawhale快照`3afe8d3883167c1417d796f50c24e1f039f34a01` | 作业说明、FA前后向、DDP与状态分片已有教学阅读。中文公式/算法曾有损坏，正式推导依据固定英文与原论文，不用译本机械复制 |

还对`language-batch11r.jsonl`做了assignment2匹配筛选，没有采用匹配条目；这不是全文阅读。`systems-handoff-batch219.md`曾出现在截断输出中，本轮未计完成，也不因其涉及其它产品继续展开。全套Datawhale的历史完成状态由既有总台账负责，本规划不重复签发一个全库“已读”证明。

## 官方网页：本轮只有入口和显示片段

使用官方站点确认题名、版本入口或必要短片段，没有下载新的论文PDF、Notebook或大型依赖。搜索返回的非官方结果没有采用。下表记的是本次真实范围，不是下一阶段应读范围。

| 官方来源 | 本轮实际读取 | 对规划的影响 |
| --- | --- | --- |
| [CS336 Spring2025](https://cs336.stanford.edu/spring2025/)、[assignment2 releases](https://github.com/stanford-cs336/assignment2-systems/releases)、[当前README](https://github.com/stanford-cs336/assignment2-systems/blob/main/README.md) | 搜索结果中的课程/assignment2说明、Spring2025 Archive标签与当前README题名；未通读这些网页全部代码/外链。标签commit只见短前缀，不视为已核完整SHA | 当前main指向Spring2026；继承的v1.0.4属于2025，不能拼成同一版本。2026目前只是后续差异核对入口，无需推翻已有2025阅读重来 |
| [PyTorch FSDP2 tutorial](https://docs.pytorch.org/tutorials/intermediate/FSDP_tutorial.html) | 搜索展示的标题/版本及部分mixed-precision/sharding片段，未全文 | 后续区分FSDP2与旧API；冻结本书采用版本后再写操作步骤 |
| [DDP](https://docs.pytorch.org/docs/stable/generated/torch.nn.parallel.DistributedDataParallel.html)、[AMP](https://docs.pytorch.org/docs/stable/amp.html)、[checkpoint](https://docs.pytorch.org/docs/stable/checkpoint.html)、[distributed checkpoint](https://docs.pytorch.org/docs/stable/distributed.checkpoint.html) | 定点打开主要得到stable到2.14相关页面的重定向信息；没有据此声称正文API已读 | stable可移动。与项目旧实验所用版本不能不加区别地混写，不为规划升级环境 |
| [Triton fused attention](https://triton-lang.org/main/getting-started/tutorials/06-fused-attention.html) | 搜索题名/入口，未全文代码 | 作为1207/1208待固定版本的直接来源，不采用未读计时数据 |
| [CUDA Best Practices](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/)、[Nsight Compute Profiling Guide](https://docs.nvidia.com/nsight-compute/ProfilingGuide/) | 前者题名/版本入口；后者工具展示的部分intro、memory/roofline、replay与测量条件段，非整本手册、非所有图 | 首批资料按执行/存储/计时问题限定范围，避免把手册全产品读完当课程开工条件 |
| [NCCL collectives](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/usage/collectives.html) | 正确URL搜索展示的all-reduce/all-gather/reduce-scatter及root/rank片段；最初另一旧路径打开失败，未计阅读 | 课程必须画输入输出与参与合同，而非只列缩写；没有做通信实验 |
| [Megatron Core parallelism](https://docs.nvidia.com/megatron-core/developer-guide/latest/user-guide/parallelism-guide.html)、[CP](https://docs.nvidia.com/megatron-core/developer-guide/latest/user-guide/features/context_parallel.html)、[MoE 0.15.0](https://docs.nvidia.com/megatron-core/developer-guide/0.15.0/api-guide/moe.html)及相关配置/parallel_state搜索入口 | 题名、并行概述与搜索显示的EP folding/配置片段；未全文API、未源码 | TP/PP/CP/EP/DP须给具体组成员表，不能直接套跨实现的乘积。latest与0.15.0需在未来统一版本后采用 |
| [CUDA semantics](https://docs.pytorch.org/docs/main/notes/cuda.html)、[memory_allocated](https://docs.pytorch.org/docs/main/generated/torch.cuda.memory.memory_allocated.html)、[CUDA Memory Usage](https://docs.pytorch.org/docs/main/torch_cuda_memory) | 搜索完整显示了memory management和部分异步/缓存内容、memory_allocated简短API说明、snapshot介绍与分配器可见性边界；未全文CUDA semantics或memory可视工具 | 后续区分tensor活跃/allocator保留/设备总占用及外部分配；不把内存图称完整设备账 |
| [Profiler recipe](https://docs.pytorch.org/tutorials/recipes/recipes/profiler_recipe.html)、[torch.profiler](https://docs.pytorch.org/docs/stable/profiler.html) | 搜索显示的recipe开头、步骤1—4及步骤7片段，缺5/6和其余输出；API搜索片段包含profile选项/with_flops范围 | 不能登记recipe全文已读。先安排完整正文/代码阅读，再把工具合同用于LM；不复制ResNet任务或安装其依赖 |

原论文仅核以下arXiv题名/元数据入口；FlashAttention两篇、重计算和Mixed Precision页面的工具输出另展示了摘要文字，但没有读PDF正文/附录/图，因此统一按入口/摘要计：

- [FlashAttention](https://arxiv.org/abs/2205.14135)、[FlashAttention-2](https://arxiv.org/abs/2307.08691)。用于确认不同论文与后续IO/调度阅读任务，不在本轮采用摘要速度作为教材结论。
- [ZeRO](https://arxiv.org/abs/1910.02054)、[Megatron-LM](https://arxiv.org/abs/1909.08053)、[Efficient Large-Scale Language Model Training on GPU Clusters Using Megatron-LM](https://arxiv.org/abs/2104.04473)。只确定直接来源入口。
- [GPipe](https://arxiv.org/abs/1811.06965)、[PipeDream](https://arxiv.org/abs/1806.03377)。只确定同步/异步历史研究的待核来源，未依据摘要代写算法细节。
- [Training Deep Nets with Sublinear Memory Cost](https://arxiv.org/abs/1604.06174)、[Mixed Precision Training](https://arxiv.org/abs/1710.03740)。摘要可帮助分配阅读，不替代重算/低精度合同的全文证据。

本轮对若干论文编号/题名在现有Markdown中定点检索，没有检得可直接接收的独立全文记录。此结果只表明本轮检索范围内未找到，不排除其它格式、别名、后续代理或尚未并入台账的完成记录；root分配后续研究前应排重。

## 设计结论与下一步

第十二编初拟15个可合并的教学单元，合成8组实验设计代号，均未执行；其中TS-A的实际执行观察已承接root新分配的Lab66预设计，不另占编号或另开一套。首批1201—1204围绕同一份工作负载，新增执行轨迹、活跃生命周期、搬运下界和有限性能观察。若已有材料足够回答问题，直接引用和复用，不为章节数量再跑一个实验。

首批三组原始资料已经在课程设计中列出具体URL与范围：CUDA执行/带宽；PyTorch状态生命周期；Profiler/Nsight测量。它们是有界的官方章节/页面完整阅读任务，不是新开整库或全部GPU产品审计。root随后已分配Roofline原论文全文和PyTorch2.8 memory/autograd/view/AdamW相关范围给其它代理，分别写`training-systems-roofline-*`、`training-systems-memory-*`；本轮未读取其在写材料，不计入完成。接收时优先采用固定2.8证据，避免重复S2或把main行为套到旧环境。并行论文和Triton代码放到相应章节制作前，按2—3项一批、先排重再读。

root另开`research/reading/training-systems-execution-design.md`作Lab66预设计，提出复用Lab28/32、固定输入，无hook对照臂与hook观察臂各两次AdamW更新，合计4次forward/backward/step，观察CPU shape/保存张量/状态身份；原fixture只复用演示数据，不增加独立测试集。本轮只读到了这项协作说明，尚未读取完整预设计/fixture；课程计划按其服务1201/1202接入，实际执行仍待root确定，不将预设计写成测量结果。

未完成项明确保留：首批原始资料完整阅读、最终章节与Lab编号、实验源码/fixture/一次性执行合同、任何新增真实CPU/GPU结果、正式教材、独立数值/正文审校与网站验收。已有硬件性能、历史图表和不同版本输出不能借本设计变成新实测。

本次文件检查仅确认这两份设计的链接/结构与阅读范围表述，必要时读取两文件字节数与SHA供root交接；没有以文件身份检查名义运行模型或实验。设计的完成不表示第十二编内容已完成。
