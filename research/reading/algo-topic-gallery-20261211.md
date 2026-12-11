# 从一张专题图追到能检查的条件

2026-12-11。Datawhale llm-algo-leetcode 固定 `518cc451`。以下每项对应[专题图目录](https://github.com/datawhalechina/llm-algo-leetcode/tree/518cc451c51a1e86d6e17f304147135d2a8cb379/docs/public/topic_discussion)的一幅原图，文件名省略扩展名。按 Git 对象核对后逐张查看等比例浏览器预览。部分图的字越过小框或被邻框覆盖，超出最外层画布的文字另查原 SVG。实际查看限于列明的图和段落。原图不进入读者站点，不增加 Notebook 全文阅读份数。[渲染与边界检查](algo-topic-gallery-20261211.py) · [逐文件来源和范围](algo-topic-index-20261211.json)

## 从课程总图分到模型与多模态

- `topic_discussion_overview` 把纵向 Notebook 主线和横向的推理、显存、算子、后训练四条路线分开。虚线横接量化、性能分析等支持模块。课程索引的箭头表达学习关系，不能据此认定四条路线互不相交。
- `multimodal_overview` 从图文音频进编码器，再经投影与融合进入推理。下方回线把质量和成本带回输入分辨率等选择。图里 OCR、图表、问答并列，评估时仍要分别保留读数位置和答案证据。

## model_architecture 的九张图

| 图 | 阅读时应补上的限定 |
| --- | --- |
| block_overview | 归一化、注意力、残差和前馈按框串联，下面有可选专家路径。要写实现，仍需补出各残差的两个确切操作数。 |
| cross_module_map | 上面五项谈输入与注意力，下面四项谈块、前馈、家族和专家。右下另列模块之间的交叉引用，适合查先修关系。 |
| deepseek_attention | MLA 一格强调每位置缓存大小，索引器一格强调选哪些历史位置，右侧把 DSA 与 NSA 并排。应分别查是否有压缩、选择、局部窗口，不能把三分支画法套给每个版本。 |
| deepseek_version_split | 虚线从 V3.2 附近连到 R1。图意是区分结构与后训练分支。若读成训练起点就会出错，[原版 R1 模型卡](https://huggingface.co/deepseek-ai/DeepSeek-R1)明确把 R1-Zero 和 R1 都接到 DeepSeek-V3-Base。 |
| moe_sparsity | 路由、少数专家与合并三步可区分总参数量和每次活跃量。左侧稠密前馈作为参照，不能理解成每次路由前还必跑完整稠密层。 |
| overview_map | 框内的版本名和归一化缩写按主题集中。下方推荐阅读顺序和上方知识连线回答不同问题。 |
| qwen_version_split | 图上把稠密、稀疏两支和 32K、128K 都放在 Qwen3 旁边。[30B-A3B 卡片长上下文段](https://huggingface.co/Qwen/Qwen3-30B-A3B)还给出配置默认 40,960、原始上下文参数 32,768 和 YaRN 的四倍设置。不能把默认配置直接写成四倍外推值。 |
| representative_models_matrix | 横向按分词、归一化、注意力、位置与前馈查表。LLaMA 一行的 SentencePiece 提示需补代际。[Llama 3 报告的词表段](https://arxiv.org/html/2407.21783v3)说明使用 tiktoken 的十万项加约两万八千项。 |
| timeline | 六个节点分别讲分词、稳定性、上下文、顺序、前馈与稀疏性。没有年份，适合按问题组织解释，不能用这条线决定论文先后。 |

## profiling 的八张图

| 图 | 读图观察 |
| --- | --- |
| action_decision_board | 分清瓶颈与判断把握，弱证据下继续观察，缩小问题后再优化，整体受损时回退。 |
| benchmark_validation_board | 对照前后固定模型、批量和请求组成，再看预热与重复测量。图中间的一档特意保留“看起来更好但仍不确定”。 |
| communication_overlap_map | 左栏标为理想重叠，三个小块却在同一行分开放。没有时刻、流编号或区间交集，不能据框宽推算隐藏了多少通信。 |
| memory_timeline_diagnosis | 同一条曲线标出短时升高、驻留突增和释放慢。要用阶段边界及时间变化核实，单个峰值分不出三类。 |
| profiling_evidence_chain | 从症状到采集、解释、重复验证，再到处理。局部热区只有在负载可比时才支持后续决策。 |
| profiling_evidence_overview | 时间、内存、通信三列分别列等待、保留量、空闲等。三列要互相印证，不能从独立截图推算同时发生。 |
| profiling_task_route | 从上排左侧到右侧再沿下排往回读。先提出可量假设、建立基线，后面才有时间、显存、通信与验证。 |
| time_breakdown_trace | 色带分出嵌入、启动、注意力、等待和归约。长条可能含等待，排查还应看输入形状和负载变化。 |

## memory_performance_tuning 的十八张图

| 图 | 阅读观察 |
| --- | --- |
| benchmark_tradeoff_decision | 从固定模型、版本和种子进入两组运行，解释节省的显存是否转成重算、传输或质量代价。用一个变化量才容易归因。 |
| checkpoint_offload_lifecycle | 前向产生的中间状态在反向还会用到。上支少存后重算，下支移出后搬回，汇合处另列混合策略。 |
| checkpoint_offload_tradeoff | 中间列的少存、右列的换驻留位置之外，左列还允许减微批增累积。应同时记录有效批量和更新节奏。 |
| checkpointing_offload | 英文两栏分别用额外运算与传输等待换取空间。看图时要问激活在峰值中究竟占多少。 |
| distributed_memory_system_map | 左至右分别拆状态、层内张量、层间阶段和专家。各自产生的集合通信、流水空泡、路由不均衡不能用一个“分了几卡”描述。 |
| kv_cache_budget | 先从请求进入读到预填、解码和回收，再分开看状态增长、物理分页及重复前缀。峰值与命中率各回答一个问题。 |
| kv_cache_roles | 请求级数据、块的分配、前缀命中和容量治理逐级展开。命中已有页不能直接当成该请求不占空间。 |
| ledger_evidence_bridge | 左框把数量、类型和驻留时段交给估算，中框固定负载，最后才查看设备上的峰值和时间。 |
| memory_benchmark_decision | 观察峰值下降能否真的换来更大批量或上下文。图中的 KEEP 指保留原方案，和其他图里采纳候选的用法需要辨明。 |
| memory_evidence_decision_loop | 假设之后有基线和候选两格，再比较显存、吞吐、时间与质量，最后看约束和证据是否够用。 |
| memory_ledger | 对象、生命周期、理论字节和运行记录四条支线。理论下限不能直接替代分配器保留量。 |
| memory_optimization_knowledge_map | 训练侧集中在激活、梯度和优化器，推理侧关注权重、缓存和通信。两支都要注明证据级别。 |
| memory_optimization_roadmap | 上部有共同基础，中间明确写任务 3 至 6 可以选支。虚线将训练、缓存、量化、系统扩展接回统一的验证要求。 |
| quantization_memory_tool | 离线转换权重、运算时改变激活、请求时压缓存。部署处另查加载器和目标内核。 |
| quantization_object_timing | 三行分别把对象接到处理时机和证据。核对后端路径时还要查看装载状态与结果质量。 |
| training_memory_pressure | 参数规模与可训练量分列，输入变化先改变具体对象，再把代价转移给微步数、重算或通信。 |
| training_pressure_diagnosis | 先找到高点是在前反向、优化器更新还是分配器附近，再决定是否减少单步规模或迁移状态。 |
| vram_ledger | 末栏把 KV、其他缓冲和碎片放在一起，标题越出右边界。原 SVG 可核到三者。核算时要防止把已包含的分配量重复相加。 |

## inference_optimization 的十九张图

| 图 | 阅读观察 |
| --- | --- |
| architecture_and_prerequisites | 从当前推理问题回查结构、专家负载、数值类型或运算量。四格分别给出要解决的问题，读者不必先掌握所有支线。 |
| benchmark_decision | 先按首词、逐词、吞吐和内存拆分瓶颈。例子里，候选提高了部分指标，却拖慢了交互请求的首词。图中建议保留原方案。 |
| benchmark_decision_zh | 补入请求分布、并发、P50、P99 与质量门槛。最下三个决策框要看它说的是选择候选还是放弃候选。 |
| decode_strategies | 以逐词为基线，分别画出草稿验证、多词候选与请求顺序。调度可影响等待和吞吐，单步算术未必改变。 |
| decode_strategies_zh | 上面是读缓存到停止判断的循环，下面分选择方式、循环粒度和多请求组织。三处观察量依次包括质量、接受率和队列等待。 |
| inference_optimization_knowledge_map | 从请求规模与混合、模型、运行条件进入计算、状态、组织和部署，再读首词、生成效率、稳定性及资源质量。纵线代表联系，不能据此只挑一个原因。 |
| inference_optimization_roadmap | 绿色虚线单独连出预填写缓存和后续解码读取。学习任务的蓝色箭头与请求实际经历的顺序不同。 |
| inference_optimization_story | 先用首词慢、逐词慢、吞吐低或资源不足提出问题，再经阶段与瓶颈找机制。最后用同一基线只改一项。 |
| kv_cache_backend_mechanisms_zh | 左侧逻辑到物理块映射，右侧最长前缀匹配，图中间明确能组合。不能把两个框当成两个框架互斥的功能边界。 |
| kv_cache_lifecycle_zh | 四列分别问保留、分配、复用和治理。块利用率对应空间，前缀命中对应可省的预填，末列还要核质量回归。 |
| kv_cache_scheduling | 共享前缀下列三个块，右边还有预填队列、解码批次与驱逐。图中的增长乘积只给变量关系，换成字节还要有键值两份、维度和数据类型。 |
| model_artifact_engine_serving | 顶层区分训练权重与部署件，中层区分加载、调度和内核，末层列接口、执行和验证。图上的项目名覆盖多个层次。 |
| prefill_attention | 左侧大矩阵读写，右栏把分块注意力和分段预填放在一起。前者关心内核内部访存，后者给调度器切分工作，效果要分开验证。 |
| prefill_attention_zh | 按访存、单次处理量和重复前缀分三条路线。中间一路让其他请求拿到调度机会，还应看解码抖动及长尾。 |
| quantized_deployment | 对比模型能否装入、计算栈能否利用更低精度，以及长上下文并发容量。三者分别对应权重、激活与 KV。 |
| quantized_deployment_zh | 三条路径最后统一回到加载、后端确认、结果指标和决策。从能识别格式到实际低位运算之间还有一项检查。 |
| request_lifecycle | 文件名没有中文后缀，图中已经使用中文。首词慢提示先查预填，吞吐低还要查批处理、接受率和缓存组织。 |
| request_lifecycle_zh | 首个词元单独画在预填和解码之间，下面的缓存状态横接两阶段。服务端到端延迟还包括传输。 |
| vllm_sglang_serving_zh | 从单后端基线分出缓存、批处理、预填与解码争用。底部的框架名用于举例，应按实际部署版本查看功能和资源配置。 |

## 核验范围

本页新查 56 幅。图号用文件名与原路径对回，合并之前的[通信、反传与算子](algo-systems-figures-20261211.md) 23 幅、[后训练](algo-alignment-20261211.md)中位于本目录的 6 幅、[微调](algo-sft-20261211.md) 4 幅、[量化](algo-quant-20261211.md) 6 幅和[编译](algo-compiler-20261211.md) 6 幅，得到固定提交 `docs/public/topic_discussion/` 下的 101 个独立 SVG。这个分母不含其他资源目录、外站图片或后续提交。所有内容只在本地核对，仓库保留观察和散列。

[逐件检查](algo-topic-index-20261211.py)核对原 Git 对象、原件和渲染件的 SHA-256，再将新图的名称逐一接回本页笔记。预览宽度至多 864 像素，检查文本外框时使用原始 viewBox 的宽高。当前浏览器有三个文本元素越出画布，分别是显存时间线副标题、性能证据链的一条解释以及显存分类图的末栏标题。三处都另读了原 SVG 的文字。这个测量仅判断最外层边界，框内重叠、内框溢出和实际字号另看预览。
