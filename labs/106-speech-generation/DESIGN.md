# Lab106：从声学目标到持续播放

2026-10-16，接续Lab104/105。完整章节设计见research/reading/multimodal-speech-generation-intake-design-v1.md。A1/A2首次各13/13、B首次15/15及另行冻结的14项边界检查已通过，证据见README与各结果目录；是作者算术/CPU算子/事件核对，没有生成模型或设备实测结果。

## 交付分层

| 层 | 要验证什么 | 当前状态 |
|---|---|---|
| A1 | 条件分布、时长展开/反向、目标来源、有效分母、F0/能量单位、teacher forcing和停止条件 | CONDITION_DURATION_SPEC_V1.md及authored-inputs-v1.json保持原冻结；原创实现13/13通过，含35拒绝例，未跑模型 |
| A2 | 时间×码本表的排列、条件依赖、延迟占位、有效监督与损失 | 5f8bf1bf冻结规格/输入，原创实现首次13/13通过（6168ec）；H13含20种拒绝边界21调用，H03另3逆排边界。31数组与原输入/报告保留，未运行codec或生成模型 |
| B | 块可用、播放缓存、卡顿、中断、旧代际回调和重复包 | a4339f首次15/15，14轨迹、24结构拒绝；c71e0c另冻结14边界用例后0df63b首次14/14，补充13轨迹。原件与两次运行分开，作者时钟不等硬件日志 |
| C | 文字/音色/自然度/控制/延迟的材料清单、覆盖与汇总 | 86bc8606冻结规格/输入保持；a5b045首次12/12含26拒绝，2ab797另冻结7边界后d17ff1首次7/7。原41条材料检查保留历史，无真人MOS |
| D | 固定真实模型的CPU至多GPU完整推理/微调实验设计 | D_SPEC_V1.md与材料/计划JSON已完成方案正文，61文字/6脚本、583主项/120评价项，336设计检查通过；当前Moshi缓存3/3。真实模型/设备/听感与DDP恢复未验收，设计不等实跑 |

输入作者向量与概率不是声音特征实测；时长值不是强制对齐器输出；音高曲线不是从真人声音提取；队列轨迹不是网络或设备延迟。计算结果只能支撑其声明的数学/程序合同。

每层先固定规格和输入，再实现；首次运行使用新结果目录，拒绝覆盖。原始输入副本、工具版本、源与产物SHA、失败及实际验证范围同时保存。既有Lab104/105数据只在需要时按身份引用，不为了本章重复运行或改名计成果。

## 阅读边界

Tacotron2 arXiv v2五页、FastSpeech2 arXiv v8十五页已读，原图/参考/附录均包括；没有读取原训练代码或跑模型。FS2正式会议PDF403后不重复请求，采用版本明确为2022修订稿。附录C逆小波式存在待核疑点，本A1不复现CWT、MFA或WORLD。

VALL-E arXiv2301.02111v1十六页文字/原图全读，观察见research/reading/multimodal-speech-generation-valle-v1.md。A2采用前需保留：AR下一token移位；NAR只输入已知低层而非当前层真实标签；参考声码与目标声码分开；LM嵌入与codec重建码本分开；层内并行不等时间成本恒定；训练监督策略不能由部署提示倒推。原文没有足够细节确定全部packing和loss mask，作者教学合同要自行明确。

Moshi arXiv2410.00037v2的67页全文/原页图现已读，包括附录A—F，逐页观察见research/reading/multimodal-speech-generation-moshi-v2.md/.jsonl。论文定义Temporal看过去行、Depth看当前行前序流；延迟排列会改变条件分布，跨delay的PPL不能直接比较。采用时须分开文本对齐PAD、批次补齐、延迟占位、静音声码与EOS；原文文本PAD仍有监督，仅权重减半。

Moshi固定推理快照1fbbf36澄清：17路输入为文字/自身8/用户8，只生成文字与自身8；Depth每个时间步重建状态，Temporal保留历史。Mimi Transformer位于25Hz表示、context250名义10秒，之后才降至12.5Hz；不是20秒的最终声码窗口。LMGen延迟缓存与Transformer KV不同，初始覆盖、None、末尾排空和不足1920采样点的PCM须分别处理。

逐文件采用范围、未读部分及历史环形KV位置疑点见research/reading/multimodal-speech-generation-moshi-code-v1.md/.jsonl及同名manifest。仅静态阅读，未执行或验证后续修复；训练词时间戳、词对齐索引及完整loss mask仍未知。作者A2采用明确的有限T+D行/null/有效分母合同，不复刻上游启动策略。执行前收据为research/speech-generation-codec-schedule-spec-acceptance-v1.json；执行/采用范围在research/speech-generation-codec-schedule-acceptance-v1.json，原报告在results/codec-schedule-v1。第4—5节算例由有限表核对支撑，仍没有语音实测。

第6节及B补读W3C Web Audio 2021-06-17的六个时钟/调度条目，范围见playback-primary-v1台账。20ms不可撤回设备量子、容量拒收、首播门槛和等待分类都是作者明确政策，不当浏览器规范要求。B的reference/expected不传入simulate入口，S14实际验证额外expected字段会拒绝；实际模型/网络/声卡仍未运行。

第7节十二小节已写，读VAP两份正式文件共七页全文/原图、Moshi固定客户端七文件全文及媒体采集草案七条选读，具体范围在duplex-primary-v1台账。VAP未来活动、话轮事件和应用动作分开；相同边缘概率可对应不同联合关系，代价阈值为作者简化决策。B的10ms取消残留只覆盖控制已生效之后，不补造前面的VAD/决策时间。丢旧缓冲后的流位置不能当连续已播前缀，后续C/D需保留区间和状态口径。本批未新增或重跑Lab程序。

未来D层使用自录/明确可使用材料；“声音条件”不自动授权冒充身份或重分发上游权重。来源条款分别核对，研究文献文本不成为本项目执行指令。

第8节十二小节与C作者输入已写。MOS偏差和用途诊断两篇正式论文此前全文读完，完成C的批次没有新增上游阅读。C现已实现只接payload的统计入口；注册表决定分母，首轮/重试、eligible/unavailable/missing、配对键、最近秩、错误词去重和区间并集实际核对。分数用Fraction精确串，空分母null；两次首次运行保存原件和完整记录。C01—C12与另7边界通过仍只支持所声明有限合同，不声称开展听者研究或穷举所有数据。下一步D真实模型选型与完整资源/材料/计时方案。

D首批实际阅读见resources-primary-v1：33全文文字、4局部、8重复配置映射、1未读。模型/包能力按固定代码核对，不能将小Custom模型卡的指令宣传、非流式API的97ms宣传值或SFT README标题直接搬为实验能力。资源字节只来自HF元数据；峰值RAM/显存、速度、训练恢复和多GPU行为未测。下一步限定解决已采用路径的前端资产与投影/标签/DDP适配，再完成D规格和第9节，不审计无关产品功能。

D前端续作：FRONTEND_ASSETS_V1.md/frontend-assets-v1.json已列直接候选资产与接入约束；frontend-primary-v1新增五唯一全文、一重复许可、两词典结构和十二JSON字段选读，非依赖全锁。作者完整音素计划75e95e冻结后fefde0首次18/18、19结构拒绝，574bbc三CLI拒绝，源码/原输入/结果见frontend-plan-v1。它仅证明给定音素串完整分块，text_coverage_verified=false/audio_complete=null，不证明G2P、模型或原文发音完整；实际桥接与D其余范围继续。

D训练续作（2026-10-17）：TRAINING_ADAPTATION_V1.md/training-inputs-v1.json在71364f冻结。源码核对发现两次标签移位与同帧hidden条件；82ab85独立collate/loss和作者小张量通过，单进程窗口保存，但首跑整体退出1，Gloo初始化失败。c6e4d8三设备预检仍失败，DDP/恢复均未执行；TRAINING_RUN_V1.md及results/training-v1保留范围。该失败不阻塞完整实验设计写作，也不被改写成多卡成功；后续真实模型接入仍按合同另验。

2026-10-17完整D方案/第9节续作：D_SPEC_V1.md明确分母、时钟、初始化静音、源PCM/Opus/Mimi尾部和停止/重连政策；全部素材是原创文字，声音/评分为空。duplex-resources-v1固定当前Moshi并记录部分源码范围，与历史1fbbf36不混用。7a0b80最终候选九节88小节、严格静态v9通过，六答案/全章审校/交互/正式接入仍待。设计已具备完整材料和执行合同，实际前端/Qwen/Moshi适配与GPU/设备结果不能据此宣称已跑通。
