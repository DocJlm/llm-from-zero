# Kimi K3固定报告阅读笔记

2026-09-20，root。**报告文字47页全部读完，图表按下述页码核对；配套资料仍在阅读**。固定仓库MoonshotAI/Kimi-K3提交3cb39dfd32e51c3328e2e4b4af21341247d06c43，PDF SHA256 86fb82a63ced501f0c3f4f404c0c6fa88a7a6cfac17aae81fd1a8f455998067c，共47页。manifest为kimi-primary-kimi-k3.json，缓存.references/moonshot-primary/Kimi-K3/该提交/k3_tech_report-pages。

当前实际文字范围：1–47页逐页完整阅读，包括35–40参考文献列表、41–42贡献名单和43–47附录。实际PNG：1、3–9、11、13–15、17–19、23、27、29、32–34、43–46。图1细字由原文提取文字补足，没有反向恢复原始绘图数据。后续已读HF README/许可/配置及文本实现、编码器，GitHub重复文件用diff核对，见kimi-k3-hf-primary.md及source-records.jsonl；视觉modeling_kimi_k3.py仍未通读，不能冒记配套全部/全家族完成。参考文献条目阅读也不代表所引原文已读。另锁定Kimi Linear 28页、Attention Residuals 21页；各份后续实际进度以独立台账为准。

## 1–3页：模型与研究问题

- 2.8T总量/104B active、原生视觉、1M context。正文自己承认整体仍落后其所比Claude Fable5/GPT5.6Sol，不将宣传口径改成全部任务领先。
- 图1混合准确率/Elo/pass@5且脚手架/回退条件不同；后文协议未读前不做排名结论。三种维度分开：KDA沿序列，AttnRes沿深度，LatentMoE沿特征/专家容量。不是把三者都叫新的token Attention。
- 图2中共享专家走完整宽度，路由专家经降维/归一化/升维；视觉encoder+MLP在输入侧。每个hybrid组3KDA+1MLA，全局末尾另加MLA，后面可对69+24=93核算。

## 4–9页：结构公式

- KDA状态S为d_k×d_v，先沿key通道衰减，再delta写入：S_t=(I−βkkᵀ)diag(α)S_prev+βkvᵀ，o=S_tᵀq。写入读当前，因此chunk下三角保留对角线。Q/K/V先shortconv与Swish，Q/K另L2norm。β标量写强度、α向量保持率不是softmax权重。
- chunk输出包含传入状态项与本chunk伪值项。UT变换推导指向Kimi Linear，尚未据本报告的简写冒称独立推导完毕。
- K3改g=−5·sigmoid(exp(A)z)，α=exp(g)；数学范围α>e^-5。16token tile累计log保持率>−80，逆缩放<e^80处于BF16动态范围。该界只保证特定逆缩放的范围，不证明任意输入/全部中间量不会溢出；浮点sigmoid也可能饱和到边界。区别旧−exp(A)softplus(z)无下界，图3只有给定A=0曲线。
- KDA输出在逐头RMSNorm后full-rank sigmoid gate，再W_O；MLA也有full-rank输出gate，未在式7加入KDA那层norm。K3 MLA使用NoPE，KDA仍有时序与衰减，不能写成全模型完全不知顺序。训练attention output留FP32是针对所引舍入问题的系统选择。
- AttnRes伪query每层可学，keys经RMSNorm，values保持原值，softmax沿深度来源。Full需存全部层输出；block内求和、block间attention，首次子层不包含空partial块，后续包含当前partial。K3称8个12层块、末块不满，加embedding总9来源块；完整实现/层编号尚待配置核验，不把旧README伪码的ATTN+MLP子层计数直接套过来。
- LatentMoE路由专家输入由7168降到3584，共享2专家仍全宽；聚合u先RMSNorm再升维。SiTU-GLU分别softcap门分支与up分支，β1=4、β2=25，sigmoid接原门logit；中间逐坐标乘积绝对值≤100，**不是整个FFN经输出矩阵后也≤100**。图4是两分支都设相同标量x的切片，不代表全部多维输入分布。
- QB用sigmoid router；bias只参与Top-k选择，混合权重用未加bias的score归一化。取旧bias下第k+1分数为token cutoff，再取每expert跨token margin分位数更新bias，最后去均值。旧bias通过cutoff进入，更新只下步使用、推理冻结。图5是8token/4expert/k1的平衡例；固定cutoff推导、下一批实际Top-k和同一批精确全局平衡不能先混为定理，附录C/D待读。
- 真实分位数估计用全局batch histogram all-reduce，有限bin误差；不是把各rank的局部分位数直接平均。
- MoonViT-V2从头用NTP联合训，图6消融比SigLIP初始化的MoonViT-3D梯度尖峰少；新encoder也有RMSNorm/无bias改动，不能单凭此图把所有收益唯一归因于随机初始化，也不推出所有预算下对比学习预训练都无用。

## 10–12页：数据和训练

- Vision27层约401M、patch14、12heads；intra-frame/inter-frame factorized attention共享图像视频参数；2×2pixel shuffle将视觉token除4，最大输入3584²。尚无逐参数配置核算。
- Per-head Muon对QKV动量按头分别Newton–Schulz，区别整张矩阵耦合；其他矩阵用Muon，不能凭该段补一维参数的完整优化器配方。
- 文本Web/Code/Math/Knowledge，过滤/去重/小模型配比消融；知识数学重述来自K2路线；视觉坐标同时绝对与[0,1]，程序渲染的SVG/3D/web/game/CAD数据。未公开本段数据总量、逐库百分比或完整授权。
- Fig7是OOD验证loss的拟合compute曲线，没有纵轴数值；2.5×是architecture+data+recipe合并后同loss拟合算量比，不是单模块加速、整次训练GPU小时或价格比。Cosine/WSD分别搜各自peakLR/batch后比较，不能在共享一套超参下归结调度本身优劣。
- Table1: K2 1.04T/32.6B→K3 2.78T/104.2B；61→93层，d均7168，专家384→896，选8→16，共享1→2，I2048→3072，H64→96，词表160K，1M、1MTP层。只列rounded统计，不宣称精确张量计数。
- 原生视觉语言从开始共同优化，cosine1%warmup/weightdecay.1；8K→64K预训练，256K→1M cooldown。NoPE免去RoPE改频**仍有长文数据与渐进训练**，不能写成无需训练直接获得1M能力。长序列清洗含结构有效性/视频perceptualhash，合成长任务强制利用全程分散信息。

## 13–16页：后训练和环境

- 三域general/general agents/coding×low/high/max=9教师。K条同问题trajectory全部结束才进入该组更新；全局λNK已结束就暂停rollout、下一轮优先恢复未完。论文说每token正则容忍陈旧，完整优化公式指K2.5，不能补成未经核实的PPO或GRPO。
- effort预算从coldstart按题估b0、超过τb0则奖励−1；general数thinking，agent数全部输出含工具参数。先max后调小τ得到high/low；不是只在推理时截token。
- nonverifiable agentic GRM先读产品→生成rubric→逐候选评分→scorepad，二者锦标赛；超verbosity倍数自动输。长度限制是设计取舍，不构成评估正确性的证明。
- MOPD式15是student采样token的teacher/student log比、stopgradient再clip，用于其RL框架。9教师按域与effort选，不是每token把9概率平均。clip破坏直接把目标整体等同无裁剪KL的简单等价。作者top-k更细蒸馏未见优势仅限其设置。
- SFT起持续QAT到RL，路由MoE权重MXFP4/输入激活MXFP8；attention/latent投影/**shared experts**/router保持高精度。不可把全部2.8T直接除2后宣布实际可部署显存。
- MTP层微调成EAGLE3draft，冻结target，七步unroll，第一步后用自身输出；融合1st/4th/final AttnRes块特征，W初[0 0 I]。LK=−logΣmin(p,q)，T1、无额外CE；接受率本身不是完整加速倍率，还依赖draft/验证/缓存成本。
- white-box harness组合工具/schema/system/context/skills/memory/subagents，训练多种配置。知识图DAG从粗到细引导材料检索与任务合成；不把该训练知识图误讲成推理必须在线用图RAG。
- kernel reward先correctness门槛，再比专家实现/roofline；这些是报告方法，没运行安全或硬件验证。PersonalAssistant是持久mock应用多天任务，非真实用户账号数据；AET以最终环境验证而非自报完成，公开反馈与隐藏heldout配套。网页任务build/runtime/假实现失败奖励0、另模型评审，有故障处理意义，不照搬上游产品案例作本书任务。

## 17–21页：训练系统

- Fig10单个黑盒复刻任务，横轴标准化工具调用进度，不是统一墙钟时；0.56→1仅该例最终验证分，不能推广所有任务。
- KDA递归状态固定大小，但时间递归仍需系统优化；FlashKDA把token并行与head递归重叠。单卡SM级CP与跨卡KCP分别说明，TP拆head不缩短每头递归链。
- KCP每段保存(M_total, S_from_zero)两个量，串联为S_out=M_total S_in+S0；只有S0不能恢复delta更新的前序依赖。复合关联却一般不交换；all-gather的是固定shape状态/转移，按同document前段顺序恢复，不能写成直接求和。它相对序列长固定，仍随rank/head/dk/dv增长。
- PP/VP、EP、ZeRO1DP、PipelineZeRO2梯度、CP。MoonEP冗余专家在线迁移、反向回归home；每rank确切S×K派发量，在E/R冗余槽条件下保证可行，具体假设附录E待读。保证rank总负载不等于每expert负载相同，p20明确仍有expert间偏斜。
- 零拷贝通信、静态rank总shape避免逐层hostsync；expertGEMM按负载成本模型调度，shared另stream重叠。这些是作者实现声称，未在本机测速。
- 激活可组合重计算/FP8/offload，单compute stream内存池；MoE通过改写prob梯度不留整个output，backward重dispatch；AttnRes边界block共享驻GPU，内层checkpoint。PP早stage激活多，远程搬到后stage；gradientCPUshards与GPUdoublebuffer。MuonP2P只聚所需完整矩阵，避免每rank全buffer。
- ViT动态CP按patch拆大图并gatherKV，subCP负载均衡；大部分encoder前/反向放PP空泡，首forward/末backward仍在边缘同步，不能说全部视觉计算免费。
- 1M RL co-located每实验数百GPU是作者规模描述，无明确型号/数量/时长故不算费用。GPU热KV→逐出时writebackCPU，KDAstate与MLAblock一同生命周期；trainingstate在rollout阶段可NVMeoffload腾DRAM，rollout结束清pool。动态并发随cache压力调节，不是固定batch越大越快。

## 22–25页：环境与混合状态缓存

- 非policy权重从CPU流入暂未使用的policy FP32梯度buffer，之后才计算真实梯度；两VPP槽交替预取。不是同时覆盖活梯度。
- AgentENV用Firecracker microVM、脏页增量checkpoint。133ms/49ms为作者给出的最低挂起/恢复时间，51,219,741沙箱和1,505,678镜像是训练与评估期间累计创建数，不是并发峰值。6.5倍内存overcommit、等待最多98%生命周期均是该环境观察，不泛化为所有agent成本。
- KDA每请求固定递归状态与MLA逐token KV使用统一等字节页。物理block1024–6144，而hash边界512；只在部分hash边界（含轮次末尾）保留KDA快照。共享前缀2800，若2560处有全部KDA组快照，可以从2560恢复后计算240。不是任意512边界天然都有可复用快照，也不是必须把整6144页重算。
- 发布的KDA快照不可原地修改，复制工作态；跨组选择共同checkpoint；先pin所有命中块再allocate；尚未完成复制的块不能立即参与匹配；某组逐出要同步失效对应组。这些使缓存语义比“字典命中”复杂。
- 推测解码缓存投影输入，接受后重放递归到accepted+bonus状态，避免为每个候选存完整大状态。shortconv、norm、gate、recurrence合并kernel；没有据此自造延迟结果。
- AttnRes跨块读一次，再用online-softmax合并当前partial；prefill与decode有不同并行和通信重叠。LatentMoE降维+router融合，小batch专家带宽瓶颈，token-centric warp与权重布局有针对性。
- Fleet的400K缓存+4K新token仅示例；一致性hash主/备实例中，备实例通常没有缓存，故故障后仍需reprefill。短于2K和长至1M使用不同admission预算，不能用每秒请求数单独衡量负载。

## 26–32页：评估条件与成本边界

- Table2默认max effort、T1；single-turn top-p .95，agent1。SWE-Marathon在7月9日H20校准早于最终v1.1，后续performance gate变化；部分Claude Fable有35%回退。PostTrainBench三次均值、H20而基准H100；FrontierSWE7月16日raw结果重算。不同列未必同一脚手架。
- OfficeQA仅渲染图像，不附机器可读PDF文本。MCPAtlas公开500例100turn、Gemini3.1 judge；Automation600。BrowseComp300K+compaction91.2与1M无context management90.4是两个设置。视觉通常三次均值，ZeroBench五次并用pass@5；WorldVQA额外强制作答提示，不能等同默认拒答行为。
- “一致领先”不可改写成每行领先：HLE43.5/56.0低于Opus4.8的49.8/57.9；OfficeQA63.3低于63.9；CritPt23.4低于GPT5.5的27.1；Legal44.2低于Sol48.1。MathVision94.3与带工具97.8也须分开。
- 内部评测按训练失败持续刷新，不能因此断言完全独立未见。Table3 Harness列除明确分列外只描述K3；其他模型常走Claude Code或Codex。KCB同模型Claude Code73.7/Kimi Code72.9，Coding Experience59.9/56.6，是脚手架影响的直接例子。
- Faithfulness的85.5是1−hallucination rate，不能倒写成幻觉率85.5%。Table4 K3与Opus双方Claude Code的Win58.6/Tie13.8/Lose27.6，净胜31.0为百分点，不是相对提升31%。
- 安全能力只作为评估证据边界：36内部任务14完成vs8基线，无其余拒测模型可比结果；约70%专家确认的候选/16新漏洞/6项目不可混成所有候选都成立。独立机构报告只读到这里的引用，未读原文；不将攻击过程转换成本书实验。
- Table5为7月23日第三方榜单历史快照，Toolathlon/JobBench另有7月24日；并未在本次读报告时独立复核榜单。AA区分4/580变体计数与折叠Sol后的名次，WebDev1678也不能和别日README1679强行统一。
- Fig13成本来自指定任务、脚手架、effort与当时API价。BrowseCompK3$2.03/task对应91.2，该图Claude Mythos5名称与其他表Fable5不能擅自合并。KCB K3用KimiCode而其他用ClaudeCode；38%、三分之一、GDP13%等比值均不推广为训练成本或任意应用价格。

## 33–34页：案例图的量纲

- Fig14纵轴写“Speedup vs. FLA Triton Baseline (%)”，正文AttnRes283.6ms→114.4ms实际上是耗时下降约59.66%，倍率约2.479；不能把59.7%当成吞吐提高59.7%。图最上方64.1只是纵轴刻度，红终点59.7；横轴active hours。
- 四kernel案例最多24小时、Hopper及另一供应商GPGPU，不是完整模型端到端速度。DSA55.1%/KDA73.6%也是作者runtime下降；本项目没运行。
- MiniTriton Fig15分CUDA core fp32与tensor core tf32/bf16 roofline；训练图是字符GPT，DDP图控制同初始化/global batch/LR120steps，差异上限.0033。没有把作者图当本项目曲线，也未读/运行其仓库。
- nano-kpu为Nangate45标准单元和4mm²面积预算的EDA/RTL原型，100MHz、8700tok/s是nano架构模拟结果，不是制成芯片，更不是2.8T K3真实部署吞吐。
- 研究编码、财报、天文、视频是作者选择的案例。文中的“典型研究者一两周/编辑一两天”无本处控制实验，不把它们当通用生产率倍数，也不搬进本书原创案例。

## 43–47页：附录推导与格式

- SiTU在原点附近βtanh(z/β)=z+O(z³/β²)，β趋无穷逐点恢复SwiGLU。有限β的单元素乘积≤β1β2=100；仍不约束后续矩阵乘法输出。光滑不等于浮点饱和后梯度永不为零。
- QB从每token恰k、每expert恰mk/n（假设整数）的二分图b-matching出发。对偶L=Σmax(0,s−α−β)+kΣα+(mk/n)Σβ；α和β分别固定另一轴取排序阈值。Algorithm1明确用降序0-based索引k与mk/n，即第k+1与第mk/n+1；不能不说明quantile convention就直接调用默认线性插值库函数。
- 双变量阈值等于次序统计量时会人为产生相等项。原文“tie measure zero”不能替代有限精度/排序边界处理。理论最优平衡assignment、有限T次坐标迭代后argtopk、实际跨训练step更新三个对象分开；计划用小矩阵穷举检查，不先宣称任意有限迭代精确均衡。
- 附录D把margin取负，所需bias r=α−s的范围[bmin−1,bmax+1]。每expert每token均计数，n×B整数histogram跨DP和累积microbatch求和，目标rank q=mk/n，累计第一次到ceil(q)的bin内插值；B1000的误差上界是当前bin宽w，非固定小于.001。平均各卡quantile一般不等于全局quantile。
- 附录E假设E均分R卡、路由副本token可迁移、每卡目标SK。欠载卡一次从一个过载卡补满，捐出者可能转欠载继续参与；每次至少固定一卡，至多R−1次。被补满卡不再改，远程来自一初始expert-owning卡，所以至多E/R冗余专家。这里证明存储槽的存在性，不是网络/规划时间或每expert负载均衡。下界例需token整数可分等假设，近似E/R随R大成立。
- XTML用reserved [open]/[sep]/[close]加[end_of_msg]，标签和attribute为普通文本结构，不是每个tag独占special token。global工具与effort置历史之前；one-shot tool_choice/response_format置历史之后，有利旧前缀缓存；动态新工具以input option中途加入。
- think/response/tools三channel；thinking模式历史保留think即使空，instruct历史只有response/tools。工具call以tool/index匹配且结果按call顺序；字符串raw、其他JSON类型紧凑编码，pure-JSON fallback仅输入且mask loss。不是所有模型都采用这套规范，不能拿Harmony格式通用替换。
- effort schema预留low/medium/high/max，但K3只支持子集；接口选项变自然语言消息，并不保证所有客户端有四档或任意token预算。需下一步读固定tokenizer/template配置后写代码。
