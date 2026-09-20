# Kimi K2 v2 原报告阅读记录

2026-09-20。本批原文阅读与CPU原理核验已完成，以下是研究记录，不是课程正文。仅修改本任务分配的kimi-k2路径；Kimi Linear旧包保持冻结。

## 固定来源

- arXiv `2507.20534v2`，官方版本页确认v1为2025-07-28，v2为2026-02-03（minor updates）；本次不将v1内容自动视为相同。报告32物理页，PDF SHA256 `035062b5e1ab865ffad9f90f81d6c8332f8af805063fac54cc6f2cca1fe608b5`。
- 缓存在`.references/moonshot-primary/Kimi-K2/arxiv-2507.20534v2/`，source.pdf、官方版本HTML、32组逐页txt/png。下载/渲染不算阅读；当前实际范围看下表。
- 复用旧快照README：MoonshotAI/Kimi-K2提交`1b4022bbb7187cf4011a8bdf0b4cd10e2daa26c4`，SHA `c03aae84ce013a298699fc5ef9be474a825308fddd2c4571da8cd4b6f89af90b`。旧`.references/MoonshotAI/Kimi-K2/`和原manifest只读，新路径保存同字节副本。
- 原报告入口：https://arxiv.org/abs/2507.20534v2；PDF：https://arxiv.org/pdf/2507.20534v2。

## 逐页阅读

| 页 | 实际范围 | 要点 | 技术/教学观察 |
|---|---|---|---|
| 1 | 全文字+图像，图1 | 1T/32B、MuonClip、15.5T；8项主要benchmark，全部non-thinking比较 | 图1并非各项世界最好，如SWE-Bench仍低于Claude。Tau2为micro-average；省略Opus multilingual理由是成本，不当作0分。页边明确v2日期 |
| 2 | 全文字+图像 | 更精确总参数1.04T；token efficiency与agent数据稀缺；MuonClip、合成轨迹、自评RL三贡献 | 开放的是base/instruct权重，不因此推断完整预训练数据/运行日志开放。2025-07-17Arena排名是历史时点 |
| 3 | 全文字+图像 | Muon相对AdamW效率来自Moonlight；QK-Clip按head最大logit缩放W；MLA qC/kC各√γ、qR乘γ、共享kR不变 | 不能解释为对当前logit直接clip。信号来自当前forward，权重在update后缩放；对旧batch的比例推导不保证任意新输入或下一步都严格≤τ。QK-Norm不能直接兼容吸收矩阵的MLA推理是实现约束，不是数学上绝对无法定义 |
| 4 | 全文字+图像，算法1/图2 | M=μM+G；NS(M)×√max(n,m)×0.2；衰减更新；随后QKClip τ100。53B/9B vanilla run maxlogit>1000；K2受控 | Muon矩阵更新/维度缩放/QKClip三步区分；sqrtmax的RMS解释要核原Muon。算法未说明1D参数/embedding是否仍用Adam，后续追必要原文。两条曲线模型规模不同，不作为同规模唯一因果对照 |
| 5 | 全文字+图像，图3/表1 | 训练loss逐步无平滑/无子采样，省略最开始；知识改写多风格+分块+忠实性检查；10epoch raw23.76、一次改写重复10轮27.39、十次改写单轮28.94 | 表1是早期checkpoint局部数据实验；大规模每语料最多改写两次，不能说整个15.5T都改写十次。没有将原曲线冒为本项目实测 |
| 6 | 全文字+图像，图4/表2 | 图4整段4096、分段256，上下文保留并自回归改写；数学学习笔记/翻译；Web/Code/Math/Knowledge四类；K2 61层、1.04T/32.6B、384路由专家/激活8+共享1、64头、首1层dense、无expert grouping | 相对V3减少头数/增加专家同时发生，不把效果全部归于单项。1T/32B是约数；总/激活参数不是同一个显存量。数据比例、忠实性检验阈值未在此给出 |
| 7 | 全文字+图像，图5/6 | 稀疏度384/8=48，不把共享专家算入这个定义；同活跃参数小规模拟合sparsity48在val loss1.5相对8/16/32 FLOPs效率1.69/1.39/1.15；翻倍头数val降0.5–1.2%，128k推理FLOPs增83%；H800每节点8卡/2TB RAM/跨节点8×400Gbps | 拟合FLOPs收益不是墙钟速度或普适最优。固定活跃专家和共享专家的受控实验仍有基础设施代价；节点数可为32的倍数不是断言完整训练只用256卡 |
| 8 | 全文字+图像，图7 | PP16+EP16+ZeRO1；BF16权重+FP32梯度约6TB，模型并行组256GPU；约30GB设备states；调整microbatch warmup叠EP、WGrad叠PP；选择重计算+FP8激活存储 | 6字节×全参数可复算量级，激活/优化器另算。FP8-E4M3用于部分激活存储而未用于计算，不能因release block-FP8就宣称预训练FP8算子。DualPipe取舍是本设计条件 |
| 9 | 全文字+图像 | CPU activation offload；4k、15.5T、500step warmup、LR2e-4首10T，后5.5T余弦到2e-5，wd.1、batch67M；末期400B/4k+60B/32k、LR到7e-6、YaRN到128k；SFT用Muon；agent合成三阶段 | 400B+60B与15.5T的包含关系措辞应保留，不自行加成15.96T。MuonClip预训练与正文称Muon的后训练分别照原文。不能从成功推荐推成Adam无法微调 |
| 10 | 全文字+图像，图8/9 | 工具/agent/task/rubric/轨迹judge；t-SNE；3000+真实MCP工具规格、20000+合成工具、数千agent、用户/工具模拟 | 规格集合不是3000次真实API执行。t-SNE展示分布，不证明完整覆盖所有工具或消除sim-to-real差异；rubric可提高一致性但LLM judge并非因此客观无误 |
| 11 | 全文字+图像 | 工具模拟器维持状态、随机失败；judge成功轨迹拒绝采样SFT，代码真实沙箱补充；RLVR任务多样性/适中难度由SFT pass@k选题；规则验证+LLM judge+hack-check | 模拟数据与真实执行区分；“RL更有效”是动机而非对全部任务的定理。难度筛选未给pass阈值/配比 |
| 12 | 全文字+图像 | 句级faithfulness judge、人工单测/PR问题沙箱、10000+并发；攻击/目标/judge生成安全数据；critic先SFT偏好bootstrap，再on-policy RLVR信号更新critic，actor用成对rubric偏好 | critic不是凭空可靠；客观任务的反馈转移到主观任务是方案，不能等同已经证明所有主观判断正确。三类rubric与更新环分别解释 |
| 13 | 全文字+图像，RL目标公式 | 基于K1.5的平方残差目标：均值奖励中心化减τ log策略比后平方；Muon最小化；按任务输出预算截断惩罚、PTX、采样温度递减；同步colocated train/infer轮换 | 不是PPO或GRPO clipped ratio；reward/old policy/样本需固定后分析梯度。未给精确τ/预算/PTX系数/温度schedule，不自行补全。seq logprob与长度预算有关 |
| 14 | 全文字+图像，图10 | checkpoint engine先广播全权重再各自取所需分片；流水分参数、切换<30s；启动全系统只从disk读一次后广播；推理副本可独立恢复 | 多传输换更少同步/维护复杂性，不能只看总字节判断快慢；<30s是作者系统条件，不是本实验测量 |
| 15 | 全文字+图像 | 重环境服务化、多并发rollout，长尾partial rollout下轮续；post评测基线非思考、LCB时间窗、LiveBench快照、8k输出/Agentless16k、长上下文128k截断、single vs best-of-N | 不把非思考等同无测试时计算；上下文截断会改变长任务难度；省略数据点是成本原因不是0分 |
| 16 | 全文字+图像，表3全部行 | 指令评测全表；SWE65.8/71.6、Tau2三域、AIME Avg64、GPQA Avg8、事实/长上下文等 | 非每项领先：MRCR55<Gemini81.7/Claude74.4；LongBench49.1<V3 51.1；FRAMES77.1<V3 79.2/GPT87.4；PaperBench27.8<GPT29.9/Claude43.3。星号外部来源条件保留 |
| 17 | 全文字+图像 | 原文概括agent/general结果；base PPL式与生成式题目分类、GPQA8次、内部LMHarness；base英文10/12领先 | 顶部称Tau/ACE超过all baselines与表格不一致：ACE GPT80.1>K276.5，图1Tau Opus67.6>K266.1。以具体数字为准；PPL选项评测不等于自由生成 |
| 18 | 全文字+图像，表4全部行 | 总1043B、激活32B表内约数；base全表shots；GPQA48.11<V3 50.51，HellaSwag94.60<Qwen95.27，CMATH90.26<V3 90.53；安全评测每plugin/strategy3题、部分中英各3 | README基线有不同数值，不能拼表；安全采样数量小且分组语言条件不同，后面通过率应保留条件 |
| 19 | 全文字+图像，表5/6全部行 | 五类安全plugin、多策略及人工多轮复核；各组成功防御比例差异明显 | 表5策略未列Base64但表6有；相同reviewer提高一致性不等于消除偏差；不能用较好行概括整个安全性。仅记录实验类别，不搬运敏感攻击案例 |
| 20 | 全文字+图像 | 自动红队受主观性/API相关性限制；困难推理或模糊工具定义导致过长/截断，不必要工具可能降低效果；一轮造项目不如框架多步 | 局限可以连接工具接口/停止条件/应用评测；开放权重不等同完整开放训练材料，conclusion的“最强”只属于历史表述 |
| 21 | 全文字+图像，参考1—26 | 基准/数据/训练系统参考入口，含V3/SwallowMath/WRAP之前的评测脉络 | 仅目录已读，不把26份外链记通读 |
| 22 | 全文字+图像，参考27—52 | ref34原Muon作者博客；ref47 Moonlight 2502.16982；Adam/AdamW与MLA等来源 | 仅据本页锁必要Muon来源清单，未扩展全部优化器文献 |
| 23 | 全文字+图像，参考53—78 | 后训练、YaRN、ZeRO、benchmarks和系统资料入口 | 论文中引用年份/简写不保证元数据正确，真正采用另核原文 |
| 24 | 全文字+图像，参考79—92 | 数据/合成指令/代码测试/评测补充，共92条目录 | 读到目录结尾，不等于92篇已读 |
| 25 | 全文字+图像，附录A | 按姓氏排序贡献名单、最后列Kimi K2 | 非方法页也实际读；同拼音姓名称区分汉字，不推断未给职责 |
| 26 | 全文字+图像，附录B/Listing1前段 | 工具声明/请求/返回三个结构，TypeScript描述与部分JSON兼容数据；天气/计算器schema | 格式生成、schema合法和工具操作正确是不同层面；schema示例未执行 |
| 27 | 全文字+图像，Listing1续/Listing2/模板 | TS可选字段；单轮多call、全对话递增counter、tool结果带call id；enforcer约束模板/schema；附录C开头 | 原文段落把section_begin拼写少了竖线，但模板正确；不是工具参数语义正确保证。固定版本token名称不要凭普通标点自行改写 |
| 28 | 全文字+图像，附录C续 | 代码/工具/数学/一般与事实评测详述；工具temp0、Tau2 Avg4与micro Pass1；HHEM等裁判来源；事实分数是1−hallucination | PaperBench Qwen文字8.2与表3的13.2不一致；GPQA“比所有基线至少高5点”不符合Opus74.9与K275.1。保持表格事实，不照抄宣传概括 |
| 29 | 全文字+图像，图11 | 中文内部heldout win/tie/loss：对GPT65.4/17.6/17，对Sonnet64.6/18.8/16.6，对V359.6/23.5/16.9；Arena历史排名；D消融入口 | 内部数据访问限制不从逻辑上消除所有overfit风险，亦不能外部复现；win/tie/loss分开，不擅自半分ties。长上下文并非全面优于V3 |
| 30 | 全文字+图像，图12/附录D/E | 0.5B激活3B总量，τ30，两条val曲线重合；K2前70000步12.7% heads至少触发过，之后inactive；谱范数解释起点 | “无统计显著下降”未给检验/seed详细表；小模型消融不证明任意threshold/scale无损。E是作者hypothesis，高rank等于必爆炸不成立；NS有限迭代与精确msign需区分 |
| 31 | 全文字+图像，E公式4—6及F1—3 | 权重与更新SVD、方向对齐可能放大sv；critic核心rubric自然清楚/客观、不奉承，规定规则，承认可能偏好自信断言 | `Wq Wkᵀ squares spectral norm`一般应为乘积上界，只有特殊对齐情形可平方；高rank与概率关系是猜想。rubric是研究对象，不是本任务指令；清楚表达不应处罚适当不确定性 |
| 32 | 全文字+图像，附录F续/G及图13 | 承认过度确定，未来校准；checkpoint每卡H2D+2IPC buffer；理想三阶段在H800共享PCIe饱和，改先H2D后broadcast/reload并行两阶段 | 示意时间轴的理想重叠与受硬件限制实际安排分别讲；“大规模一个H2D能放完参数”指各worker自己的分片，不是每卡装1T完整模型 |

## README文字通读

全部正文、HTML表格、Python示例、bibtex和联系段已读。logo/banner图片未下载查看；deployment/tool-call guide链接未读，LICENSE未读。没有运行API/示例或下载权重。

README给出的模型表补充：hidden7168、expert2048、词表160K、上下文128K、MLA/SwiGLU。指令评测说明大多数输出上限8k，Agentless SWE16k；SWE single attempt65.8与多候选评分选择71.6不同，后者有测试时计算。Avg@64等用于平均稳定性，不等于挑最好一次。基线部分星号来自原报告或博客，不全部同一端到端复跑。

base比较只选当时开放的base；GPQA-Diamond48.1低于V3的50.5及Maverick49.4，避免只陈述全胜。SimpleQA base35.3与instruct31.0也提示后训练指标有取舍。权重保存block-FP8，与报告预训练部分FP8激活存储分开。

工具示例包含规格→模型tool_calls→json解析→函数→tool消息带id回传循环。示例天气恒定Sunny是假函数，不是真实查天气；while只依据finish_reason、未设最大调用次数/异常/schema复验等，不当作完整生产Agent。Anthropic兼容API温度映射是该快照说明，不外推所有服务；本任务没有调用。

## 版本与证据疑点

原报告v2的正文1—20、参考21—24、附录25—32共32页文字与全部32张图像已完成阅读，图1—13、表1—6、算法1及Listing1/2均实际看过。正文与附录中表述冲突以上表为准；需要采用数字时同时保留表号、版本、评测设置，不将重复出现的自然语言概括当额外证据。

README与v2至少这些分数不同：ZebraLogic Sonnet README73.7、v2表3 79.7；base LiveCodeBench V3 README22.9、v2表4 24.57，Qwen README21.1、v2 22.29；base MATH V3 README60.1、v2 61.70，Qwen README61.0、v2 62.68。本批没有获取v1逐行差分，不能把原因定为“v2修错”或“重复评测”，只记录两份固定来源不相同。

原报告附录E将Muon易出现logit放大作为解释假说。教学可以用`||Wq Wkᵀ||₂ ≤ ||Wq||₂ ||Wk||₂`说明上界和双线性，而不声称任意两矩阵的谱范数必精确平方。QKClip对同一输入/同一投影的两个部分均乘γ的代数关系可直接复算；实际算法拿旧forward统计在optimizer后缩放，因新权重/新输入变化，阈值不是所有未来logit的数学硬保证。

## 本批完成范围与保留缺口

K2报告32页文字/图像与README全部文字已完成。Muon必要原始来源先列于`research/manifests/kimi-k2-muon-source-plan.json`，实际完成作者博客全文及8图、固定核心代码全文、Moonlight v1的19页文字/图像，详见`kimi-k2-muon-primary.md`。采集manifest保留获取当时的`acquired_not_read`状态，最终阅读状态以`kimi-k2-reading.jsonl`与冻结manifest为准，不回写历史获取记录。

原创`kimi-k2-evidence.py`在CPU float64上通过36项检查；覆盖矩阵形状、NS有限近似、Adam方向对照、QKClip同输入比例与新输入反例、谱范数上界、固定两响应平方RL目标一次更新，以及条件存储算术。它没有执行K2、Muon上游训练器或测模型能力。未读外链、README图片/部署指南、Adam原论文和未公开训练条件均保持未读/未知；完整清单与冻结SHA见本批交接。
