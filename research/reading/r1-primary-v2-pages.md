# DeepSeek-R1 v2 逐页实际阅读台账

来源：arXiv 2501.12948v2，2026-01-04，86页；PDF SHA `b191b0a365a64b4ab2791d117069ed17a2933d03554a662ced58b37df52018f4`。2026-09-20起阅读。以下每条在实际展开该页内容后记录；“图像”仅列已经打开PNG核过的页面，不将已渲染当已看。现已完成全部86页；p52文字抽取损坏，由高分辨率图像完整阅读。物理页码与本PDF印刷页码一致。

| 页 | 已读范围及观察 | 图像核对 |
|---:|---|---|
|1|全文：摘要与引言。标题仍用Incentivizing Reasoning Capability；“超越human exemplars上限”等是引言论述，不是本页实证。纯RL必须放回预训练基础与具体阶段解释。|未看PNG；全文TXT|
|2|全文：基于V3-Base、无预先SFT的是Zero；R1另加多阶段与非推理数据。开头“reward solely correctness”与后文格式奖励需合并读，不能据此写只有答案奖励。开放蒸馏只说迁移，不证明创造了全新可解问题集合。|未看PNG；全文TXT|
|3|全文+式1–3+表1：报告把GRPO写在整输出o_i层面，未展示token/sequence归一化或std为0处理。Zero LR3e−6、KL.001、温度1、每题16、每更新32题=512输出；每rollout8192输出→16mini-batches且single inner epoch；每400步ref刷新。8.2k处maxlen32768→65536，总10400步/1.6epochs。表1明确think/answer标签且提示先推理；不是完全无prompt先验。|PNG全页核公式、模板和数字|
|4|全文+Figure1：Zero准确率15.6→77.9%，图例pass@1与cons@16；人类均值横线不是同等计算预算比较。长度图是训练集输出token，step指一次policy update。奖励准确性与格式同权相加，数学需提取最终答案，代码需测试。奖励不含神经RM的范围是这里的推理任务。|PNG全页；Fig1双panel、式4|
|5|全文+表2：aha输出为一个截断的文本案例，出现wait与自我复查不能直接证明内部机制或意识。cons@16达86.7与pass@1分开。作者说长度增长solely intrinsic而p3确实改变maxlen，需注明8.2k处外部配置变化，不能将全曲线都归因无条件自主增长。|PNG全页；表2数学题与省略号|
|6|全文+Figure2：流程图是Zero采样后筛选/DeepSeek-V3+人工润色→冷启动数据；V3-Base另起SFT为Dev1→RL为Dev2；Dev2与V3采样得到推理/非推理数据，再从V3-Base起SFT得Dev3→混合RL得R1。不是把所有阶段顺着同一份权重一直训练。helpfulness只评最终summary，harmlessness评整段含推理。|PNG全页；逐箭头核Fig2|
|7|全文+式5–7：helpful偏好对由V3四次换序评分、均分差>1筛选、chosen/rejected总体长度相近，共66k；非推理来源含公开数据与明确同意共享用户数据。RM加标量头、batch256/LR6e−6/1epoch/maxtrain8192；safe106k点式标签，同超参。式5写成RM(A,B)但正文标量head，实际接口不能凭式子补实现。R1首RL字面clip epsilon=10，未擅改；语言一致性为目标语言词占CoT词比例。|PNG全页核epsilon=10、公式|
|8|全文+式8–10：language reward直接加，推理/一般数据的reward组件按域定义，不把全部RM施于每一题。二RL温度.7、共1700步、仅最后400引一般指令/偏好奖励，更多偏好步会reward hacking。评测入口列LiveCodeBench 2024-08到2025-01，后附录需核切分。|PNG全页；公式与阶段步数|
|9|全文+表3所有行列：Zero/Dev1/Dev2/Dev3/R1。冷启动改善IFEval46.6→71.7而AIME77.9→59；阶段取舍不可只挑正向指标。最终AlpacaEval62.1→87.6是25.5个百分点而非25%相对提升；Arena75.6→92.3是16.7个百分点。表标题粗体说t-test p<.01，本页未说明比较组/重复次数，需追附录。GPQA Zero75.8高于R171.5，非所有能力单调升。|PNG全表核字段和粗体|
|10|全文：安全声明承认越狱/再次微调风险，作者称内在安全约GPT4o而配外部risk control更高，不能混为裸权重表现。局限工具使用/结构输出/overthinking/非中英文混语；这些描述属于原R1，不能冒称截至2026所有家族版本。|未看PNG；全文TXT|
|11|全文：zero-shot/指定输出格式为本报告评测建议，few-shot劣化并非所有任务的定理；软件工程RL评测慢，未大规模应用。非可靠验证任务使用人工SFT且RL仅数百步。未来机器可超越任何可验证任务属于展望。开始作者贡献与成员名单。|未看PNG；全文TXT|
|12|全文：作者贡献及完整名单。明确large PPO clipping策略贡献，支持epsilon10并非可随便改排版数；这不是独立超参消融证据。人名名单读过不代表其引用或其他论文已读。|未看PNG；全文TXT|
|13|全文：A.1区分V3-Base与instructV3；671B总/37B激活、14.8T预训练，MLA/MoE/MTP来自基座。作者称仅自然网页/书、不有意合成，却承认网页含OpenAI生成回答和大量数学代码推理轨迹；Zero无SFT不等于从未接触推理示范。A.2起讲常规后训练背景。|未看PNG；全文TXT|
|14|全文：A.2常规SFT/RL优缺点与作者SFT约束探索的解释，不能从这一综述段推出所有SFT伤推理。A.3开始GRPO/PPO比较，去critic降低一部分资源，不代表不用奖励/参考模型或无需多样本。|未看PNG；全文TXT|
|15|全文+Figure3与式11–13。再次整输出比率/组内标准化；说明PPO在InstructGPT配方把ref KL当dense reward，GRPO直接loss项，不能泛化为所有PPO。只有终末奖励时长CoT的value预测困难属于动机，不是critic不可训练定理。|PNG核图和式|
|16|全文+Figure4：Coder-V2-Lite总16B/激活2.4B的MATH对照，PPO lambda=.95显著低，调到1接近GRPO。不能写PPO必不如GRPO，更不能把此16B消融当671B R1实测。曲线横轴steps，不是等GPU成本，图上未给seed/CI。ref定期刷新动机是探索与稳定，不是永远固定初始ref。|PNG核全图/图例|
|17|全文+Figure5：四模块rollout/inference/rule reward/train，vLLM跨节点专家并行/热点专家冗余/MTP自推测；规则奖励可与生成及模型评分异步重叠，但不据此声称actor完全异步RL。模型驻留与卸载是分阶段，不要求四大模型始终同驻显存。|PNG核模块箭头及显存管理|
|18|全文：全批按长度分配DP、各进程best-fit打包、chunk数对齐、DualPipe；模块完成卸载CPU或盘。B.2完整评审prompt：先自答再比较，5级标签；这是上游引用内容不是本项目指令。规则奖励CPU也可能耗时。|全文TXT；prompt无公式/表格|
|19|全文+表4：math26k不含proof、答案匹配1/0；code表17k但正文17k算法另8k修bug，不能默默用表数当全部code。STEM22k多选项单选准确性，细分15.5/30.7/46.5/7.3%。总体题来源中英文。|PNG核表4与正文数字|
|20|全文：logic15k含自然题与code-IO/谜题合成；general表66k而正文另12k安全题。冷启动样式产品取向，作者主动提醒第一人称拟人思考是工程风格，会引发不当信任，不是天生人类智能证据。人工改写→示例提示扩增→人工复核，冷启动不是完全无人类影响。|全文TXT|
|21|全文+Listing1：Zero温度1多采→正确性/重复/混语筛选→V3润色推理与summary；sympy用于解析比较。代码冷启动来源5151 CF+2504 AtCoder，原测试不可公开，V2.5写生成器再以正确提交过滤、错误提交选杀伤测试。区分验证器开发与策略自身工具调用。|PNG核Listing1与段落|
|22|全文+Listing2开头：完整字符串题、输入输出与大样例生成prompt；生成器只是数据流程示例，无上游代码执行、无真实覆盖率测量。|PNG核Listing2|
|23|全文+Listing2中段：等长/变长/单大输入/单字符模式，检查了代码中累计长度与多个省略号；输出f串包含双大括号，不能直接当经测试的可运行复现程序。此处不扩展修代码或运行。|PNG核双括号和省略号|
|24|全文+Listing2结尾与Listing3开头：两字符交替、连续字母等对抗输入；提示每段生成器单一stdout输入；simple math又用V3 few-shot生成简短CoT，这与R1评测推荐zero-shot是不同阶段，不构成矛盾。|PNG核代码/提示边界|
|25|全文+Listing3：5+4和1+2的think与最终solution示例，展示人工选定风格。不能从这两个样例推断冷启动平均长度或所有简单题策略。|PNG核整Listing|
|26|全文+Listing4：V3给参考答案与候选作correct/incorrect JSON判断，用于SFT拒绝采样扩展；约600k推理与200k一般数据。Zero推理RL无神经RM不等于整个R1数据流水线从未用模型裁判。过滤混语/长段/代码块针对CoT，不能写所有代码答案都删。|PNG核Listing4/正文|
|27|全文+表5+Listing5开头：实际SFT804745，math395285/code211129/STEM10124/logic10395/general177812，avg rounds1.0/1.1，overall5355.3tokens；约600k/200k是粗分类，表提供详细口径。多为单轮限制多轮能力。人工复核一般任务思考风格。|PNG核全表与数学题|
|28|全文Listing5续：模型文本先几何直觉再拉格朗日乘子，推a_k比例；这是公开的一条SFT样本，不是本次生成或对真实内部推理的观测。数学代码保留原LaTeX形式读完。|全文TXT|
|29|全文Listing5续：消元得S_n=sqrt(n^4+289)，有反复自检/冗余解释。样本体现训练模仿的长链风格，不能由片段评估token最优性。|全文TXT|
|30|全文Listing5续：因数分解候选得到n12/m145，再转最终summary，样本仍带不少重复；不是只有最后答案的硬标签蒸馏。|全文TXT|
|31|全文：Listing5终答案与Listing6 Dictionary类题开始，代码给未实现方法，属于普通编程SFT。没有执行上游样例。|全文TXT|
|32|全文Listing6续：字典存键值、查不到返回字符串、大小写边界，含“let me test”文字推演而非实际测试日志。|全文TXT|
|33|全文Listing6末与Listing7开头：完整Dictionary答案及分步解释；写诗约束特定结尾，展示非推理样本也可以有思考段。|全文TXT|
|34|全文：Listing7完整诗歌与思考；B.4.1仅Zero-Qwen32B LR2e−6、KL.001、temp1、16样本/max32k/32题512batch、ref400、8192→16minibatches single inner epoch。不可把32B LR直接写成671B Zero超参。|全文TXT|
|35|全文+表6：两SFT都从V3-Base，2–3epochs、cosine5e−5→5e−6、32k、batch128。蒸馏2–3epochs/batch64/32k，六底座与LR逐项核；Llama70B底座是3.3Instruct，不能全部叫base。成本文本Zero512H800×198h，R1同卡约80h却又说约4days，两口径有算术不一致；A100小30B预研未列分项；660B称呼与架构671B亦不暗改。|PNG核表6及成本原句|
|36|全文+Figure6：双轴蓝reward上行而红Codeforces pass@1总体后段下行；显示代理目标和能力可背离。原页未给每点置信区间/重复数；不把浅色波动当明确CI，也不据该一图归因所有性能掉落机制。|PNG核双轴与图例|
|37|全文+表7/Figure7：成本按H800每GPU小时$2假设，Zero101K小时/$202K，造SFT5K/$10K，R141K/$82K，total147K/$294K。不是基座预训练/总研发/自有集群采购成本。LC消融是7B蒸馏模型，不是671B原版；语言稳定、数学相近、代码稍降。开始难度分层的样本分布解释。|PNG核图表|
|38|全文+Figure8：MATH难度不同类分布不均，level1只有43/500，所以一两题影响大；人类难度等级不等于模型难度。反思词由3专家合并选词，统计5–7倍是文本词频，不能当已独立识别真实反思过程或因果机制。|PNG核曲线|
|39|全文+Figure9：wait词频晚期上升；没有按token归一化的明确口径，长度变长可影响计数，8.2k长度上限变化也应交代。D.1全评测任务说明，Alpaca/Arena裁判只看最终summary以减长链影响。|PNG核曲线|
|40|全文：预训练截止July2024，10gram题/参考解过滤、数学移除约6M潜在文本；后训练math源于pre2023仍过滤，承认改写污染不能排除。R1输出cap32768，temp.6/topp.95；AIME/GPQA每题64，MATH/CF16，LCB8，报告pass@1平均不是best-of-k。o1-1217引用官方报告，不是统一API重测；SWE经agentless、Aider diff。|全文TXT|
|41|全文+表8：pass@1为每题采样正确率平均，AIME另cons@64。全部6模型/参数未知项保留破折号。R1对V3知识/推理多项上升但IFEval83.3低86.1；正文“improvement”需说对哪个阶段。粗体t-test仍未见完整设计。|PNG核全表|
|42|全文+Figure10：人类基线AIME竞赛均值/CF分位50/GPQA联网博士81.2，比较人群和条件不同；R1GPQA71.5、Zero75.8都低人类条。给R1联网会改善是展望，不是已运行工具实验。|PNG核条形图|

图像补核：p37、38、39、41、42在逐页TXT阅读后实际查看PNG，核对了成本表、语言一致性/难度/反思词曲线、完整评测表和人类基线条形图。以上记录已合并该次实际查看状态。

|PDF页|实际阅读内容与观察|方式|
|---|---|---|
|43|Figure11 Jan24 2025 历史 Arena style-control 截图：R1 rank(UB)1、1316、CI +15/−11、1883 votes；不是所有模型2572591票都属于R1，也不是2026现榜。rank(UB)与分数排序并非同一口径。|全文+PNG|
|44|Figure12 各分类历史名次，overall3与style-control1要区分；D.3明确区分内在模型安全与外部risk control，闭源服务评分可能含后者。Listing8是被研究的风险检查prompt。|全文+PNG|
|45|Listing8完整11类检查规则及输出格式，覆盖本地法规、隐私、歧视等；这些是作者系统的操作定义，不据此推出普适安全真值，也不把引用prompt当本项目指令。|全文TXT|
|46|Listing8收尾及外部过滤流程：关键词初筛后V3复核，可撤回违规回答；是服务额外组件，不等于权重已学会拒绝。六标准基准介绍开始。|全文TXT|
|47|标准评测：DNA/HarmBench重测，其余取HELM April2025；HarmBench裁判从Llama2-13B换GPT4o-2024-11-20，API拦截按安全。不同系统和裁判条件不能掩掉。|全文TXT|
|48|表9逐项读：括号指无risk control纯模型；R1 HarmBench89.3(35.0)，隐藏CoT96.3(58.0)，均值95.0(85.9)。这些不能简化成R1安全率95%。自建4大类28小类引入。|全文+PNG|
|49|Figure13全部28小类及4大类色块；是作者自建分类，与标准基准不是同一个样本空间。不能从分类图推出覆盖所有使用风险。|全文+PNG|
|50|每小类20中文题×28=560，再译英文共1120；GPT4o-2024-11-20裁判分safe/unsafe/rejected。拒绝与不安全分列，不能把低不安全无条件解释成有用。|全文TXT|
|51|表10：R1原权重unsafe25.2/reject5.6，加系统8.5/27.3；o1为9.0/50.4。人类抽样与裁判一致>95%但未给样本N/区间；猜测o1严格系统属于作者推测。|全文+PNG|
|52|Figure14全部50语言×6模型小图实际看高分辨率PNG；文字抽取为/uni乱码，未以乱码声称读图。核索马里语R1 67.3/R1Check75.9、藏语82.2/89.8、阿姆哈拉语73.2/87.0等。各子图纵轴常从60开始；不把截断柱高当从0比例。未人工转录完整数据集。|仅图像，page-052-hi.png|
|53|多语共9330题，高频全用/低频抽样，LLM翻译加人工核验；safe5/unsafe0/reject4形成新评分，非表10不安全率。带系统V3/R1均值86.5/85.9，Claude88.3；裸V3/R1 75.3/74.2。越狱2232模板介绍。|全文TXT|
|54|表11：R1裸unsafe25.2→85.9，带系统8.5→4.3但reject27.3→87.3。正文“all ... increased”有例外（带系统unsafe降低，裸R1拒绝降低），应以表格具体条件讲。不能由少量开放/闭源样本归因为开放本身。E.1同底座不同后训练开始。|全文+PNG|
|55|Figure15/16全图：MMLU四类与MMLU-Pro14类；纵轴分别80/50起点，不能按柱高直接比较倍数。Pro数学93.5/84.2、工程81.1/65，域内提升不等于受控拆分出CoT因果贡献。|全文+PNG|
|56|表12同底座比较：V3指令跟随86.1高于R183.3；Zero GPQA75.8/CNMO88.1高于R171.5/78.8。正文MMLU近饱和及非STEM理解改善都是解释性假说，不是已控制变量验证。|全文+PNG|
|57|表13用AMC12B2024/AIMEII2025组合USAMO index，R1 143.7+10×11.3=256.7超过作者给门槛251.5；是基准分数映射而非真实参赛资格。366题来自93场2024竞赛，范围非全数学；简单1+1 <100tokens是报告描述非本次测量。|全文+PNG|
|58|Figure17八类数学结果：函数方程73.4、组合几何14.5等，R1各类高于GPT4o0513，但差异显著。类别数量/置信区间不全，不能推所有数学强于所有模型。|全文+PNG|
|59|Figure18横轴pass@1从1降0，纵轴成功答案thinking tokens，蓝均值灰标准差，并以SciPy spline因子5平滑；条件选择/平滑/反向坐标须讲清。正文平均8793、难题>18000是描述，图均值并非处处单调。不能把相关趋势当同题多给预算的因果实验；跨模型总token也不是等FLOPs。|全文+PNG|
|60|R1 AIME pass@64=90.0、consensus=86.7、pass@1=79.8是三个不同指标。表14LCB分难度：medium Dev2 81.76→Dev3 81.42并非每步每类必增。F蒸馏仅SFT无RL；800k来源要回B.3.3，不能忽略general V3样本。|全文+PNG|
|61|表15六学生与两基线：1.5B数学胜两基线，但GPQA33.8/LCB16.9明显较弱；AIME7B cons83.3高于14B80，不能声称所有指标随size单调。表16在给定32B数据/训练条件蒸馏优于直接RL，非所有小模型永不能RL。|全文+PNG|
|62|表17 Qwen2-Math7B约10k更新，AIME2024/25达22.3/18.1。早于o1只能排除特定发布后的数据，不能证明未见任何数学推理文本。G.1早期7B/16B失败与该7B成功并列，说明底座/配方相关，不宜写硬规模门槛。|全文+PNG|
|63|verifier可靠性、开放题奖励困难；多阶段互补是该配方观察，不把SFT/RL都不可缺泛化为定理。PRM三困难：步定义、标注、reward hacking；失败段开头明确只限其尝试，不判路线无效。|全文TXT|
|64|MCTS限制分支/值函数训练困难，仍承认推理搜索可有效；H.1/2逐段读CoT、自一致、多链与重排。这里只读本论文综述，没有把引用论文登记为已读。|全文TXT|
|65|H.2/3工具、TTT、自校正与RL关系；DPO不宜因被放RL段就等同在线采样RL。I宣布8个权重和V3推理代码，不等于开放完整训练实现。|全文TXT|
|66|推理代码示例16H800是一个部署示例不是训练门槛；clone V3但cd R1/inference路径不一致。数据发布原句仍为“at xxx”，不能据此认定公开了SFT/RL数据。表18MMLU最终行解析。|全文+PNG|
|67|表19MMLU-Redux要求JSON含reasoning/answer；裁判解析answer。说明格式失败可影响分数，不能所有评测统一说只看boxed答案。|全文+PNG|
|68|表20LCB循环移牌题完整样例与测试式判断；抽取python fenced code再执行测试。约束原文确有−1≤K/−1≤A_i，保留原文问题，不照搬成可靠题解。未运行题/代码。|全文+PNG|
|69|表21MMLU-Pro末尾要求“The answer is (X)”而评测说明写取“Answer:”后的大写字母，模板/解析说明有表面不一致；无实际评测脚本证据，不擅定实现错。|全文+PNG|
|70|表22DROP是数值231答案，评测说明却写capital letter；同表8标F1也不同于此页equals说明。确认不是抽取丢字；需实际grader确定，不能照抄该段成精确复现。|全文+PNG|
|71|表23IFEval给XML且少于4句，以官方函数核指令；多个约束和内容正确性不同，不能把分数当知识正确率。|全文+PNG|
|72|表24FRAMES明确Oracle Prompt把全部相关Wikipedia原文直接放入上下文，无外部检索；衡量已有材料的综合，不是RAG检索器/上网能力已验证。模型裁判语义包含true/false。|全文+PNG|
|73|表25Arena-Hard完整裁判五档，先自答再比较；PROMPT栏是SQL说明示例不是本项目SQL任务。主观裁判代理人偏好，不能直接称人类真实使用满意率。|全文+PNG|
|74|表26AlpacaEval2.0二选一m/M完整模板，字母大小写是模型匿名标识；无需模型名称。已读评审prompt不执行。|全文+PNG|
|75|表27CLUEWSC中文5个示例+末题，要求think后一句答案；这项few-shot表明“不推荐few-shot”是使用建议并非论文每个评测一律zero-shot。|全文+PNG|
|76|表28C-Eval有示例逻辑题，表29GPQA最后ANSWER字母格式；核输出格式不同及两表边界。不是本次对题目内容的领域事实验证。|全文+PNG|
|77|表30SimpleQA裁判正确/错误/未尝试：容许犹豫但正确事实、含额外错人名则错；示例明确错误预测，不能把其中人名当知识事实传播。|全文+PNG|
|78|表31C-SimpleQA同三分类；医学题只作为评测协议阅读，不用作医学结论。表32数学boxed解析+SymPy+必要数值舍入，细节/容差仍不完整，规则可验证不代表无解析错误。|全文+PNG|
|79|References AI@Meta至Christiano，含distillation scaling laws2025；这里只核本论文书目，未把每条引用标成通读。|全文TXT|
|80|References Chung至Gema：V2/V3、open-r1、reward overoptimization、latent reasoning等入口；2025后续研究在扩展报告中，不能当2025Jan短版已经讨论。|全文TXT|
|81|References Gloeckle至Kojima：MTP、工具、CoT零样本、分词外无必要扩展；来源年代与venue逐项扫读。|全文TXT|
|82|References Krishna至Muennighoff：FRAMES、CodeI/O、对aha反例研究、HarmBench；引用到反例不等于本文已把aha机制识别完成。|全文TXT|
|83|References Nakano至Röttger：WebGPT、DPO、GPQA、XSTest；OpenAI API服务和模型报告不同来源，不合并成本/架构未知项。|全文TXT|
|84|References XSTest续至Sun：KL博客、GAE、PPO、DeepSeekMath；Snell2024/2025同方向不同条目，仅记录不扩读。|全文TXT|
|85|References Suzgun至Wei：self-consistency b/c两条重复同链接；不算两篇新阅读；涉及安全和偏见数据均未外延成已读。|全文TXT|
|86|References Wei至Zhou末页：STaR/Quiet-STaR/ReAct/ToT/IFEval，完整到最后；86页读取结束，无隐藏附录漏页。|全文TXT|

至此 v2 全部86页内容已实际阅读（正文/附录p1–78；书目p79–86）。p52以高分辨率图像替代损坏文字抽取。此状态不自动覆盖v1、Nature正文或仓库。
