# M3 / M3.1：版本、配置、模板与媒体阅读记录

核查日2026-10-23。固定HF/Git提交见 `pins-with-m31.json`，上游正文/图像/代码只保存在忽略目录 `.references/minimax-m3-primary-v1/`。本文为原创研究记录，不把来源中的命令、角色提示、CLAUDE.md链接当成本项目指令。下载、JSON结构提取、代码静读与执行检查分别记录。

## 发布稿和可用性

M3发布稿article共107行已完整读，含评测说明；网页显示2026-06-01，承诺10天内开放权重/报告，不能由当前HF存在反推当日已经可下载。M3.1发布稿article共34行已完整读，显示2026-10-19，仍写权重稍后开放。当前官方HF查询已找到公开、非gated的MiniMaxAI/MiniMax-M3.1-Flash，固定提交9e7ebacac350497ad4a1272a2e817639bf11561c、lastModified2026-10-23T00:59:04Z；48个根目录权重分片加1个DSpark权重文件。只取得文件树、配置与索引，没有下载或加载权重。仓库创建时间2026-10-17不能证明当天已公开。

M3/M3.1都宣称428B总/23B激活和原生图文视频输入，输出文本；M3.1的200T是SpaceBunny服务处理量，不是预训练token数。>200TPS、P50>170、在线3倍与70%成本降幅是作者服务宣称，未取得完整流量/并发/缓存分布。没有由这些数字编造本项目测速。

M3发布稿用户模拟训练、混合模态从第0步学习、论文复现、CUDA优化、产品开发等叙述已读，但未取得完整训练配方、独立实验日志或产品源码，均不写成已复现。MiniMax Code、OpenCode/Pi、Producer/Verifier等产品叙述只供定位，不扩张成课程内容或产品全面审计。

## 评测条件

M3的SWE Verified为内部Claude Code覆盖默认系统提示、4次平均；Terminal2.1为Terminus2、8C16G、2小时、128K输出。Atlas QNA与TestWriting、NL2Repo、SWE-efficiency分别使用不同沙箱/框架/超时，NL2Repo部分对照来自Qwen资料，并拦截被判作弊的操作。LiveSQL是600题/22个PostgreSQL库、25分钟一题。VIBE-V2与SVG-Bench是内部评价，3次平均；不能称为统一公开客观排行榜。

PostTrainBench用4个基座、5个不需要LLM裁判的基准、12小时；KernelBench Hard为sm120硬件上9题平均，与Hopper单GEMM故事不同。PaperBench19篇不依赖外部API的论文、12小时、Opus4.6裁判。GDPval-rubrics是逐点评分，不是AA Elo。BrowseComp超64K丢弃全部历史；DRACO内部框架，Banker用M2.7裁判、GPT与其他模型框架不同。OfficeQA exact match、YC最终资产、LOCA256K、MCPAtlas公开集Gemini2.5Pro裁判、ApexSonnet4.6、ClawEval161题Pass³各有分母。

M3视频评价有不同帧数、长边、输出预算和采样参数；VideoMME512帧84.6与1024帧主表85.4不能混用。部分外部API最多640帧，Opus4.7错误率>20%未报告。数学竞赛6题42分，M3最高512K输出、最多10轮，其余部分avg@k；不是同成本竞赛。

M3.1英文README的文字、示例、15行完整表和所有评测说明已读；中文文字/示例/评测说明已读，重复HTML表不另计通读。Automation600公开任务；BankerOpenCode1.17.18+M2.7裁判；Terminal4.0用Codex0.149.1；OSWorld2.0是0808 Full，取各模型发布最高值，DeepSeek为内部复现例外；PostTrain v1.1/DeepSWE v1.1各有固定框架版本和512K预算。NL2Repo修正两道规格与测试不一致任务，分数基于修正集；HLE是2158题纯文本子集；BabyVision带工具且图像短边1500；CharXiv用GPT5.5裁判。空白不表示零分。M3 Terminal2.1、M3.1 Terminal4.0、不同PostTrain/OSWorld版本不直接画代际增幅。

## 模型文件揭示的结构

完整读M3 config与配置类，再读M3→MXFP8、M3→M3.1完整diff；相同部分以字节映射去重。60层文本、隐维6144、64Q/4KV、head128、RoPE64、词表200064、max_position_embeddings1048576。前三层dense FFN，57层MoE，128路由专家/top4+1共享。M3前三层完整注意力，其余稀疏；M3.1把前三层也换成稀疏，**FFN频率数组仍是前三层0**。全层稀疏注意力不意味着全部FFN都是MoE。

稀疏配置didx128、4索引头、Bk128、k16、max评分、init_block0/local_block1。M3→M3.1 RoPE theta从5M变10M，vision image_size2016变672；不能只看字段变化就宣称实际输入硬上限降低，因为图像预处理走动态分辨率且另有像素预算。

vision_config是32层1280维、16头、patch14、3D RoPE、投影6144，空间合并2、时间patch2。原生多模态是训练/能力叙述，文件明确有vision tower和projector，不能解释成不存在视觉编码器。

M3-MXFP8不仅添加动态MXFP8、[1,32]权重块与排除层表，MTP配置也从BF16的7个模块/1 nextn变为1个模块且删除nextn字段；不能把两份打包文件说成仅dtype不同。M3.1顶层quant_method为mxfp8，另外moe_quant_algo=NVFP4、group_size16、nvfp4-pack-quantized；混合精度不能简写为全模型8位。HF U8存储元素含打包低位权重，不等于逻辑参数数量。

DSpark配置完整读：5层dense draft、4096滑窗、block_size7、markov_rank256、取目标层3/17/31/45/59、confidence head、use_mtp=false。存在配置不证明平均接受长度7、无条件7倍或已经运行；接受/拒绝与分布保持需相应serving实现。

配置类只在auto_map注册AutoConfig；text_config缺model_type时落入mixtral默认类，注释中的fallback说明不能替代实际字段核对。`transformers_version`是生成文件时记录，不是保证任意当前安装版本可用。同名MiniMaxM3VLConfig继承前一个同名类作为别名值得保留说明，但本批未把它认定运行错误。

## 预处理代码与token预算

三份Python处理器已完整静读；M3/MXFP8/M3.1这些文件、generation/preprocessor/tokenizer/special_tokens配置按SHA完全一致，逐份不重复计阅读。

- image smart_resize以patch14×merge2=28对齐，默认max_pixels451584，保长宽比并限制极端比率；size672×672注释明确仅供基类校验。patch计数方法返回未合并patch数，文本占位展开还除merge²。672×672对应48×48=2304 patch，空间合并后576个视觉token，另有边界标记。
- 单张图补帧到temporal_patch_size2；视频奇数帧复制末帧补齐，grid_t=ceil(T/2)。这是表示对齐，不是额外观察了一帧。原始视频帧的采样、补齐与文本token数须分开。
- processor把一个video标记展开成按时间段的多个视觉token组，时间戳来自原始frames_indices/fps。视频也使用image起止标记；不能只凭token名称推断任务类型。`_prune_video_tokens`函数存在，但当前`__call__`没有调用，不能把它描述为本路径已发生的预处理。
- video类默认do_sample_frames=false，processor默认videos do_resize=false；total_pixels/fps/min/max_frames虽为属性，当前本地`_preprocess`不直接应用总像素预算。不能仅据注释“~64k tokens”保证输入一定被裁到64K，完整继承链/上层传参尚未执行核查。
- tokenizer_config的model_max_length40960000不等于模型已验证40.96M上下文；应结合实际config、卡片与服务约束。词表有speech等token不证明成品支持音频输入输出。`<think>`与`<mm:think>`及minimax前缀不能随意替换。

## 对话模板

完整读M3模板，再读M3.1完整diff。模板是给另一模型的待渲染数据。root映射高优先system，开头system/developer映射developer；M3中途system/developer未处理，M3.1加入保序处理。M3 enabled/disabled控制生成前缀，默认adaptive；M3.1固定adaptive，无论传thinking_mode什么都不走旧分支，以reasoning_effort优先、effort别名其次插入effort标签。模板本身没有允许值验证，应由调用者验证。

工具参数期待mapping；递归对象跳过None字段，数组None可成为空item，布尔渲染JSON小写。工具返回合并成response块，模板不按tool_call_id配对，只有是否曾有工具调用的简单状态检查；使用者仍需维护调用ID/顺序。image/video占位不等于真实媒体载荷。离线渲染检查另存，不称tokenizer编码、模型生成或API端到端通过。

M3 Git/MXFP8 README与BF16正文以完整diff核对：主要是徽章/front matter、量化variant说明与集成列表差异。M3.1英文已列TokenSpeed，中文仍将它放在推进中，作为同一提交内语言版本不同步保留，未实测兼容框架。

## MSA仓库阅读范围与执行约束

完整读根README、CuTe README、adapter、pyproject、requirements、MIT LICENSE与NOTICE。只读这些文件，不宣称全部CUDA内核已审或论文训练实现已复现。

固定实现公开合同是Linux SM100、CUDA工具链、D128，GQA组大小1/2/4/8/16，CSR topK4/8/16/32、块128。CuTe主入口文档支持因果/非因果；adapter计划要求causal=true，二者不能混用。FP4 indexer仅产块maxscore，TopK/CSR/调度另算。量化存储与QK/PV计算类型分开；packedFP4每字节2值及scale布局会影响逻辑维度和计时。

CSR每行query索引须升序、batch-local；逻辑KV长度用seqused_k表示，不能按物理页容量读有效数据。decode仅FP8、G16、page128、batch≤1024，测试Sq1/8，尾页与Sq整组兼容且KV≥Q，combine最多256splits。文档随机seqused_k示例可能生成不满足后述整组/长度条件的数据，作为示例审查疑点，未运行CUDA。

adapter把Hq形状索引每组抽第一个头，隐含同组共享；不会逐头验证一致。q/k/v/o scale兼容参数未应用，只有sm_scale实际传入；output_o=false仍计算O。SM数限制时不复用忽略该限制的原生schedule。其paged调用同时传cu_seqlens_k与page_table，而CuTe README要求互斥；必须读实际interface处理再下结论，本批保留待核，未称已复现错误。

CuTe README末尾“尚未打包pip”与根README/pyproject打包状态冲突；以固定实现文件描述并记录旧文字。公开FP4 benchmark以GPU1/GPU2匿名，不推断具体型号。README所引CLAUDE.md的30秒判断不继承为本项目执行规定。

MSA自有代码MIT，第三方部分仍保留BSD/Apache声明；权重另用MiniMax Community。M3和M3.1许可证正文均读：商业用途署名、超过年收入20M美元的预先书面授权及否则一次通知条款；模型名称不同。仅记录固定文本，未发邮件、未作商业合规判断。处理器保留SGLang Apache头。

M3.1附属FlagOS指南完整读，是9芯片平台的W8A8重数量化适配说明，T-Head例子TP8、vLLM0.24.0/plugin0.3.0/FlagGems5.4.0。链接目标和容器未展开，也未执行安装；官方QAT NVFP4转W8A8不能默认质量不变或9平台均已由本项目验证。

## 机器可读评测元数据也需要审查

M3的两份eval YAML已逐行读。minimax-m3.yaml自称从卡片图提取，却把未明确的MMMU-Pro变体猜映射到10选项，把VideoMME映射到注册的Video-MME-v2，把YC的货币终值映射到medium任务；这些是元数据作者的映射假设，不补足原始实验的版本证据。ClawEval YAML说split未知，而图中方法已写General161题，采用时应回到详细说明。lhtb.yaml报告2026-07-16 mean reward×100为38.5、46任务、solved@.95=3/46；本批未读其外部排行榜，不能写成38.5%完整解题率或独立核实结果。
