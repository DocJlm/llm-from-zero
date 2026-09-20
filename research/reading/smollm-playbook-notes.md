# Smol Training Playbook 阅读笔记

来源固定于 HuggingFaceTB/smol-training-playbook@179c71bb4a1c10c8be98768dea04fbc2cfc8e9f9；页面标注最初发表于 2025-10-30，API 最后修改 2026-07-28。MDX 5807 行。MDX 1–5807 行全部文字、公式、表格与代码已经逐段读完；仍有图表的视觉核查和外链边界，不能把链接的所有论文也算通读。

## 已读前半部的教学线索

1–305 行把训练目的分为研究、特殊生产约束、补充开放生态缺口，再将目标转成模型/数据/部署条件。本书的零基础教学训练属于学习和验证，不应让读者误以为训练中文助手必须从零预训练商业规模模型。现成模型、继续训练与自写小模型可并行服务不同目的。

306–694 行论述基线、消融、框架与早期评测。强调同一训练框架做消融与正式实验；不同 tokenizer 的 token-level loss 不直接比较；不同训练数据的训练损失也不同。MCF 是题干加 ABCD 选项、CF 是候选续写似然、FG 是自由生成，各自考察的能力和有效信号阶段不同。使用按字符数归一化候选 logprob，降低短答案偏好，但这是协议选择而非唯一正确概率比较。小消融用每项最多 1000 题，3B 实验另保留完整 GSM8K/HumanEval/RULER，1B 教学实验没有这三项；不能把所有曲线当同一模型设置。

成本表：主 run 384 GPU×30天=276480 GPUh（包含停机）；预训练消融192×15天=69120；中期消融192×10天=46080；重启调试384×3天+192×4天=46080；合计437760。另估评测<10000 GPUh。与发布博客384×24天≈221184有效训练GPUh是不同口径。正文随后写预训练消融20天而表15天，若讲具体分项采用带算术的表并标作者统计口径，不随意补差。它没有给整项目总货币成本。

694–1402 行围绕推理cache、参数预算、长上下文与稳定性设计架构。GQA消融调整层数以大致匹配参数，意味着它测试的是“相近预算下整体设计”，不是完全固定深度的纯头数因果。共享embedding同样比较16层tied与12层untied等条件。文档mask把不同文档隔开，短上下文评测近似持平，其长期价值在训练效率/长上下文。SmolLM3实际上是RoPE和NoPE交错，不是每一层都取消位置编码。Z-loss因实现额外开销未使用，QK-norm因相关工作长上下文取舍未用；未用≠技术无效。无embedding weight decay与NoPE/doc mask联合消融近似持平，不代表所有模型都绝对稳定。

1402–1788 行是MoE/线性注意力扩展。总参数/激活参数/专家数比例区分，稀疏度收益、专家粒度、共享专家、负载均衡与系统代价共同考量。引用其他家族材料须回原论文，不把本Playbook表格作为他家参数唯一证据。线性注意力可以用小矩阵验证递推与因果求和等价，但去掉softmax本身改变函数，不能声称仅换乘法顺序得到原softmax注意力。

1788–2055 行讨论tokenizer：词表增大提高压缩同时占embedding和输出层预算；多语言测fertility时必须说明“词”的切分工具。示例把每个word独立编码，会丢掉前导空格与跨词合并的上下文，适合作为该定义指标，不能当整句真实token数。SmolLM3借用Llama3.2词表，在目标六语言与词表规模间折中；中文字节量不是语义难度或能力指标。

2055–2485 行讨论优化器/LR/batch。强调每种优化器独立调参，不能用偏弱AdamW基线夸大提升。SmolLM3在1B/100B上比较Muon/AdEMAMix/AdamW，升至3B后不稳定；作者怀疑与后来TP bug有关但未确认，不能写成“Muon注定不稳定”。选择AdamW(.9,.95)，LR2e-4，WSD末段衰减；2M–4M batch性能接近而2.36M吞吐较好。WSD稳定期loss高于cosine不代表最终更差，需对同等预算下退火后的checkpoint比较。所谓过度训练是超过训练算力最优token/parameter配比，服务更低部署成本，不等同过拟合。

2485–2608 行说明数据配比：模型规模影响最优语言/领域权衡，所以3B数据消融在3B上做50B/100B训练；中期从约7T checkpoint做50B退火，40%基础混合+60%候选新数据。提高一域会挤占其他域，质量筛选与重复遍历需要共同看。非英语目标数据约628B，12%是**总训练混合**比例，约占web的14%，解决发布博客分母不明。额外语言为方便后续继续训练，不宣称同等能力。正文说five target+10others，但当前主训练YAML列14种非英语，保留版本细节。

2608–3026 行是失败复盘：24TB数据挤出Weka热缓存→本地NVMe+预加载备用节点；nanosets为长计划构建巨大索引→改TokenizedBytes；只洗牌文档不洗牌序列使整batch来自长文件→逐epoch离线洗牌；TP rank重复seed导致分片初始化相关→用不同TP rank seed并与非TP对照，约1T后重启。TP修复是作者框架具体情境，不能写成所有分布式模块一律改随机seed，复制参数/随机dropout等仍需一致性约定。训练loss顺滑不保证学习效率正确，历史checkpoint的下游成绩是关键证据。

长上下文更新了发布博客信息：32k theta **2M**（与公开YAML一致，早期博客1.5M）；64k theta5M。每阶段约50B，重新启schedule优于直接把上下文延长塞进主run最后100B；其他更长文章/合成检索数据未优于原stage3混合，作者推测因10% token来自自然长文/NoPE，尚非定因。32k/64k阶段增采math/code/reasoning并加入ChatML样本。YaRN64k→128k好于32k→128k，256k表现下降，只推荐128k。这解释早期蓝图256k为何不能当能力承诺。

## 实际查看的原始静态图

前半部所用10张静态图已逐张查看：SkyLadder四面板（context与PPL/packing/NoPE/长度分布）；Ling Dense/MoE loss-FLOPs曲线；Raschka Dense/MoE结构；Kimi稀疏度图；Ant activation ratio图；Ant granularity图；Ant shared expert ratio图；Qwen local/global balancing图；DeepSeek LR/batch scaling图；“one more run”插图。它们都是原文引入的他家实验，未凭看图就声称这些外部论文也通读。

视觉观察：Qwen图展示global balance在特定实验的PPL与benchmark更好，并有更鲜明的domain→expert分配；需要区分跨batch总均衡和每域专家全部平均。DeepSeek图x轴明确non-embedding FLOPs，7B图例明确MHA而前面总览表却标GQA；统一总览表不能无核对照抄。Ant图虚线外推范围大于实测点，不能当全范围实测。Raschka图是示意，DeepSeek早期dense层/共享专家等细节不能只凭简图复原。

CSV/HTML交互曲线已下载部分但还未画出/浏览，暂只读周围文字，不记视觉审查完成。外嵌模型发布时间热图/benchmark viewer/Trackio仪表盘也尚未查看。

## 发现的原文技术疑点（本书独立推导，不照搬）

- Qwen3 MoE总览写235B-A122B，后文同页又写A22B；基线文字32Q/8KV，而表把32Q/4KV标baseline。须按固定配置确认具体实验。
- 1B教学消融正文45B，内嵌YAML20000steps×1572864≈31.46B，注释又30B；不要当作同一精确训练日程。
- RoPE函数名`apply_rope_simplified`，调用却是`apply_rope`；默认dim64而输入head_dim8；缺math导入。注释写k大频率高与公式相反。一般旋转点积包含sin交叉项，文中只列cos乘积不完整；ABF改变base不是所有维度同倍率，k=0频率甚至不变。
- 线性注意力S先定义Σkvᵀ，后写Sq并在文字改成Σvkᵀ，转置约定混用。全矩阵Q(KᵀV)未自动包含因果mask，不能直接替代因果训练。
- Muon被称“二阶，因为Newton-Schulz步骤”，这不成立：该迭代近似矩阵正交化，不是目标函数Hessian。若本书讲Muon，应回原作者材料。
- 源文2015行说去掉embedding decay会降低norm，与1342行的理由相反。只采用可解释/可证实机制，不复写这一句。
- 按字数/参数数算资源必须注明GB/GiB：注意力例4与20实际对应GiB且为MHA假设，不是Llama3真实GQA配置。
- tokenizer被叫translator易让初学者误以为语义翻译；词表是映射，不是含义解释。SentencePiece是实现框架，支持BPE/Unigram，不与BPE作为完全互斥算法。
- 数据loading diff短run/长run注释颠倒；旧共享路径与命令需独立核验。SmolLM3所有固定YAML都包含研究环境路径，不能作为读者开箱即用脚本。

## 固定配置的算术检查

实际运行PyYAML读取五份SmolLM3配方。主run token batch=3×1×192×4096=2359296；4720000步约11.13587712T。stage2起点3450001、stage3起点4198001，对应约8.1395712T与9.904328736T；报告8T/10T为概括。stage1权重和1、非英语.12，FineWebEdu/DCLM .333/.37（并非精确50:50）。stage2权重和1.00005，stage3和1.00565，需查看loader是否归一化再给严格比例，不直接当百分比相加。

32k阶段batch=1×6×12×32768=2359296，20k步47.18592B；64k阶段1×3×12×65536同batch，22k步51.904512B。两者合计约99.09B，支持报告约100B。CP4与TP2分担同一序列/模型，不额外乘进独立样本batch。

MDX 正文已读完。后训练/基础设施静态图与所有交互图仍待实际查看。

## 后训练全文：3027–4270 行

评测要区分 avg@k（多次采样平均正确率）和 pass@k（至少一次成功），AIME25只有30题而avg@64；开发集LCBv4小集与最终v5不同；最终答案提取/think block处理属于协议。主观对话不是替代benchmark，而是检查未覆盖的系统指令和多轮行为。

初始SFT96,555例/76.1M token的小混合中，s1k约1%样本却11%token；表格Total平均长度2131.5显然不是按例加权的76.1M/96555≈788，不照抄为真实全体均值。作者将系统指令字段全部写None，标准评测几乎不变但角色行为损坏；修复后才继续调参。IFThink用多轮指令生成补足单轮reasoning数据不能确保多轮切换的问题。

SFT实验1e-5、batch128、1epoch，8H100约30–90分钟是作者特定baseline，不是家用卡耗时估计。assistant-only loss不等于attention mask：用户文字仍作为条件参与注意力，只是对应label不算loss。Packing加快3–5倍，但同“batch128/一epoch”会让非padding token/update增加至33倍、更新步数减少，性能差异不是packing必然损害。应同时记录token batch、updates、seen tokens与墙钟时间。

中期训练选择Nemotron中DeepSeek-R1生成18.7B token与OpenThoughts3的16.5B，ChatML，全token loss，5epochs，LR2e-5，64GPU/batch128；与早期发布博客4epochs不同，当前alignment YAML5epochs一致。作者经历过热/掉卡以及BF16主权重和梯度累积精度问题，属于其当时Accelerate路径，不能写成所有BF16或DP一定不稳定。

APO比较先用同一SFT种子、相同指令偏好集，APO-zero的IFEval增益15–20点来自那组实验，不能当任意模型保证。Playbook最终偏好集169k例，序列max24576约24k；前面临时笔记把“24k”当样本数需纠正。强模型chosen/弱模型rejected是自动标签假设，必须校验，不等于强模型每题都更好。LR1e-6、beta扫描.01–.99（讨论最优.1而发布配方.05），配置与消融点分清。文中beta说小值更靠近参考、大值更贴偏好，与DPO的KL系数常规解释相反；APO另有目标，正文按公式解释而不照抄这一泛化。

发布SmolLM3跳过RL；后续作者从APO checkpoint做RLVR，no_think模式为提高数学奖励生成越来越长答案。长度惩罚在Lmax-Lcache至Lmax线性下降到-1，与正确性奖励共同优化，出现长度/得分权衡。不能把这一“长答违背部署偏好”与验证器判错完全混称作弊，也不能把后续GRPO成绩算到发布模型上。双模式联合RL仍有不稳定，作者未给成熟全配方。表中RL适合20B+、蒸馏<30B是经验意见不是算法下限，SmolLM3自己的3B RL实验就是反例。其他家族表格/ThinkingMachines/GOLD/FAIR论文仅读了Playbook转述，尚未通读外链原文。

## 基础设施与参考目录：4271–5807 行

读完GPU内部、存储层级、roofline、CPU/GPU与跨节点通信、存储、诊断、续训、评测自动化、并行布局全部文字/代码/表。可教重点是“运算、搬数据、启动、同步、保存”各自计时；峰值显存不仅权重；GBS按DP×每微批序列数×累积×序列长度，TP/CP不重复计数；换并行方式先保数值正确再量吞吐。SmolLM3主训练DP192×TP2、micro3、acc1、seq4096，与固定YAML一致。续训必须验证远端副本、优化器/随机数/数据游标，不等于仅保存最终权重。

原文需独立修正的技术点：FLOPs总运算数与FLOP/s吞吐混用；H100 FP8表3960是稀疏口径而BF16 990为dense，所谓FP8四倍/31–37%利用率分母不一致；TF32是否默认与PyTorch版本/开关相关。FlashAttention空间节约不能直接写“HBM IO由O(N²)变O(N)”：总I/O还依赖SRAM容量与head_dim。L1/寄存器带宽标“per SM”可能错误，需厂商文档核对。Roofline在某侧说明带宽/算力上限，不能仅凭点低于屋顶断言实际瓶颈。

源文CPU latency图y单位微秒但referenceLine1440对应更像ns；NUMA distance32/10不等于真实程序实测3.2倍。NVLink单/双向与EFA比较混用，“9倍单向或18倍双向”不是同口径；786/900=87.3%，非85%。P2P/CUMEM是CUDA memory路径而不能单凭该字样证明NVLink；NCCL busbw与物理单链路带宽不是同一指标。源文RoCE100Gb/s、InfiniBand400Gb/s应读为其例而非协议上限。3–16node观测不能保证100kGPU扩展。

资源估算段写MFU30%却再乘已测GEMM720TF/s，而前文定义MFU相对硬件峰值990TF/s；计算379GPU算术无误但分母定义前后不同，本书应固定一个定义。6ND是dense近似，长序列注意力和重算不能忽略。Amdahl标准固定串行比例公式只饱和不倒退，更多GPU变慢来自额外随规模增大的通信开销，不能归因公式本身。MBS文字误写token数但GBS式又乘seq，应是序列数。所列ZeRO3候选后来承认当时Nanotron不支持，不能写成完成了全部实现的实测搜索。

这些疑点不影响对团队实验记录的阅读，但本书不会照抄错误单位和泛化；若需给具体硬件规格会直接核官方文档。结尾参考目录全部读过，仅是文献入口，不视作外链论文阅读全文。
