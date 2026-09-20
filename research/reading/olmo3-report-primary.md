# Olmo 3 v2：逐页阅读记录

日期2026-09-20。任务为118页报告全文与全部实质图表/附录。已完成118页全文及每页图面实际阅读；下文保留各批次的历史进度，本文件仅累计实际读过范围，不以下载或摘要代替全文。既有参考PDF、txt与全局清单只读。

## 固定来源

- 标题：Olmo 3；arXiv `2512.13961v2`，PDF首页版本日期2026-04-14。
- 原文：`https://arxiv.org/abs/2512.13961v2`。
- 路径：`.references/olmo-family/olmo-3-v2/source.pdf`。
- SHA256：`f75208766c58a7eec434be61c93b5f7d904f2d2de31c02fca98dc9db0980fcae`。
- pypdf核对118页，现有逐页txt118份，总432888字符。物理页与报告印刷页从1对应，后续统一按物理页。
- PDF metadata题名/作者列表/DOI/arXivID已核；文档自带CC BY4.0 metadata。此处记录不替各数据集/代码的许可审计。
- 使用现成Poppler `pdftoppm -r 110 -png`渲染；渲染完成只算文件生成，尚未查看的页面不标已读图。后续逐图查看记录与所有渲染SHA另存。

## p1–6：版本、model flow与阅读路线

实际完整读p1作者/机构/入口表和摘要，p2全文目录，p3–6引言与§2.1–2.4起始。图1/2还需渲染图核对后再登记visual完成。

v2首页包含Olmo3.1分支，不能把整份v2当2025首发时所有结果：Base7B名1025、32B1125；Think7B/3或3.1的32B，Instruct7B/3.1的32B；RL-Zero7B各域与3.1Math/Code。主任务是7B/32B系列，不凭标题补未列其他size。

model flow定义全开发流程的checkpoint/data/dependency，比“只放最终权重”范围大；“every stage/checkpoint/datapoint”是作者发布主张，报告阅读不等于独立确认每个外部发布物完整可下载。代码/数据/日志入口本轮只作为报告内容读过，未跟随读取文件。

训练骨架：Base pretrain最多5.9T，midtrain100B，long extension7B50B/32B100B。p5预训练mix称6T（与实际5.9T训练量需区分）；pool9T清理token，midpool2T，longpool640B；mix允许重复/up-sampling。小实验预混150B、mid10B不是实际最终模型用量。长文科学PDF >8K有22.3M篇/640Btoken，>32K有4.5M篇/380B；图表后续条件需核。

Base→Think(SFT/DPO/RLVR)、Instruct(SFT/DPO/RLVR)、RL-Zero(Base直接RL)。Instruct减少thinking是响应行为/效率取舍，不把它写成底层没有任何推理能力。RL-Zero用于研究pretrain来源对RL影响；p6声称进一步decontaminate pre/mid来避免混淆，需要读§6及A.5具体方法，不能提前按保证复述为所有泄漏不存在。

评测计划：能力簇聚合、小规模代理指标、更多样本/剔除高噪任务，避免小模型随机准确率下信号不足。图1的Base平均与Post-train平均分属不同量表/任务，不能连接高度作同指标连续增益。intro里的“strongest/to date”与“6x fewer”受报告日期、对照规模与训练量披露条件限制。

p6§2.4选择报告wall-clock而非把GPU小时按市价换单一美元。下页核总成本包括哪些阶段/实验，不先把训练时间当完整研发账。

### p1–6图面补核

已实际查看render001–006。图1左Base Eval Average刻度50–100、右Post-train20–100，阶段区域分别pre/mid/long与SFT/DPO/RL，开放中间点与最终点/模型名不同标色；不能把左右点连作同一评测指标。图2真实图面ThinkSFT还有指向InstructSFT的向下箭头，值得到§5核查初始化；抽取文本的“Use this one”不出现在实质图面，不当模型流程内容。其余首页/目录/文本页公式符号均可辨认。

## p7–12：成本、架构与评测的条件

p7表1整表逐行读完，列明确旗舰为3.1Think32B，最右DS-R1列32B，不能把它简称成整个671B原版DeepSeek-R1。Olmo一列MATH96.2/AIME2024 80.6/AIME2025 78.1/OMEGA53.4，IFEval93.8/IFBench68.1，GPQA57.5/AlpacaEval2LC69.1；各任务不全胜，例如PopQA30.9低于OLMo2 37.2，Qwen3在若干推理/代码更高。后面详细评测协议再核，不在此以混合榜单汇总成无条件“最强”。

成本p7：约56天从开始到初版Think32B评估，1024H100专用集群；3.1Think/Instruct在该时段之后。作者用$2/H100小时得到$2.75M，对应1024×24×56×2约2.7525M的条件集群口径，不是本作者实测报价，也不包括全部前期方案研究。配方主要在7B及更小模型开发，应用到32B。pre阶段含mid/long约47天：初始总5.5T训练先512卡9.5天，再1024卡35天；重启/工程停顿包含。mid两条512卡并行各100B，再合并/评估共1.5天；long1024卡约1天。post约9天：SFT四个LR各256卡并行36小时+评估合并12小时；DPO每job64卡约18小时但集群不稳拖长；初版RL约5天含至少一天丢失。3.1Think另续最佳RL21天/224卡，不可把3.1最终模型仍归入2.75M全部成本。

p8–10全部正文与表2/3已读图核。表2是32B与其他规模base，K2V2 70B用2026-01-22后上传checkpoint（脚注3），晚于Olmo3首发；表3是7B与8/9B等，不是所有对照相同规模。两表标HeldOut的LBPP/BBH/MMLUPro/DeepMindMath“发布前未评”，与开发任务区分。Olmo32B五主簇61.9/39.7/74.5/85.6/79.8；Olmo7B54.7/30.7/66.4/78.2/72.5，顺序Math/Code/MCSTEM/MCnonSTEM/GenQA。诸列全部已逐行读，未因只记主簇摘要而把后续数据丢作未读。

架构正文：dense decoder，pre/mid窗口8192（OLMo2为4096），每四层三局部一全局，局部窗口4096，最后层保证全局。窗口是否含当前的精确代码条件本轮报告此处未展开，不擅自填。tokenizer沿OLMo2、派生OpenAI cl100k，不等于未经修改的同一编码器。BF16、8192条件7B7700token/s/GPU及32B1960、MFU43%/41%，来自作者；torch.compile、专用attention/head核、异步metrics/checkpoints等共同优化，不能把吞吐只归因SWA。OLMo-core此版本支持pre/mid/long/SFT/转换与merge，DPO/RL计划未完成，post实际用另库。

p11图3/4全部轴、曲线和caption已看。7B以5T为起始cosine设计，在后半延长到5.93T，warmup2000steps、peak3e−4、end10%；32B按5.93T cosine却在5.5T截断，peak6e−4、实际end6.210e−5。32B比7BLR高，但batch8M对4M，不能只看参数规模解释LR。7Bloss约3→1.9、32B约3→1.6只是图面范围，曲线有原始噪声/尖峰，非人工平滑成绩。

p11–12评测方法：23Kbenchmark scores/70外部模型，以排名相似作为构念近似，再Ward层次聚类；最终人为移动若干任务确保格式一致，MC分STEM/nonSTEM，不是纯聚类自动证明能力类别。图5树Code/Math/FIM/MC/GenQA颜色与标签已经逐群核；cluster threshold是人为选择。

图6三面板已实际看：MathEasy BPB随算量变化，在190M/370M/1B等低算量仍有信号，而MathMain pass@1低端挤近0；第三图横轴BPB从1.0递减到0.4，纵轴pass@1，低算量/大模型背景区域分开。对照25个OLMo2 scaling models与70外部大模型，横跨1e18–1e25 FLOPs。Easy代理用gold/human答案负loglikelihood除UTF8字节；bits单位应对应log2/ln2换算，后续A.4核具体协议，不将NLL nats/bytes直接叫bits/byte。代理改善不自动等于最终生成成绩，后面跨尺度相关证据继续查。

## 历史检查点：读至p12时的未完成队列

已顺序完整读p1–12文字并逐页查看110dpi渲染；表1–3、图1–6已读。118张渲染已生成，未看p13–118不计阅读。继续p13以后正文、参考条目和全部附录。模型卡/OLMo-core/Open Instruct/数据仓等本轮不读取，不自动计已读。

## p13–18：数据管线与各步骤分母

p13图7三面板HumanEval→7-task Code→BaseMainCode，SNR标注3.2/6.0/10.0；先聚合/剔除噪声，再调生成采样n，不把增加n估计pass@1写成改变k、提高任务成功定义。SNR研究用OLMo2 13B末50checkpoints+同算量10外部模型；mid用5个预试验。1Ksubset改全量、BoolQ不稳定剔除、CruxEval有独特能力但移出宏平均。最终43任务+4heldout；BasicSkills/Gen2MC/MTMBPP17语言/MaskedPPL具体方法在A.4续读。

p14表4全部行与图8实质流程已读：pool9.31T/9.97Bdocs；大mix5.93T/3.87B，小mix实际157B/104Mdocs（名称150B不等于精确157）。大mix网页4.51T76.1%、PDF805B13.6%、Stack409B6.89%、arXiv50.8B0.86%、FineMath152B2.56%、Wiki2.51B0.04%。pool对应8.14T/972B/137B/21.4B/34.1B/3.69B。小数据留mid：预训大规模需要量足够、任务型数据对评测影响过强会混淆其他数据实验。

**需保留疑点p14脚注5/表4**：发布mix重建的文档被描述为所有贡献token的unique文档union，但表4 Stack pool167Mdocs、mix526Mdocs，arXiv3.95M→9.10M、FineMath21.4M→95.5M，显然不能同时按同一pool里的唯一文档数理解。很可能表中为重复曝光/片段或版本口径，与发布物unique集合不同，但报告此处没有解释，不擅自替作者把Docs统一改成unique或重复数。后附录若未解决，应在使用表时保留该范围。

p15–16网页：104个CC dump截至2024-12-31，Resiliparse复用DCLM提取/补新dump；252.6B初始文档，heuristic URL/长度/符号/字母/内部重复/spam/fastText英语/Madlad句级过滤后38.8B（后文又38.7B）。exact全局hash删67%→12.8B；fuzzy分32shards每片MinHash再簇内全配对Jaccard、保留最新爬取→9.8B；substring分57片，重复≥500bytes标区间、至少留一次，合并区间删夹缝→9.7B、36.5Tbytes，删14%文本字节。文档百分比与字节百分比不可相加；“global”只按方法实际范围解读，跨shard近重复是否检全待A.2。

去重后24topic×20个质量vigintile=480桶；topic模型由transformer蒸馏fastText，只按topic不按format。quality正类OpenHermes/ELI5/UltraChat/WildChat，负类30GB DCLM-RefinedWeb。分数是这些正负分布的代理，不能当通用真质量。先去重再按明确质量重复，与天然重复count弱质量信号的作用不同。

PDF链：238M截至2024-12的唯一PDF，作者称礼貌爬取/robots/no paywall（本轮只读报告不审实际请求）；Lingua英语、SEO词>0.4%过滤，olmOCR0.1.49–0.1.53，失败pdftotext但超过1/250页fallback的文档排除→160M；FineWeb MinHash参数目标75%similarity且无全pairwise→156M，称删2.3%。p17 PII按文档类型，Gemma3 12B只看首页敏感属性、4B看前5000字符分类，规则组合删4.9%→148M；不能据此说每页所有PII均查过。非英/表格>30%/数字>20%过滤后108M，markdown表转HTML、删URLs。**p17末108M与表4 pool101M差异未在此解释**，继续A.2，不把数字修成一致。

p17其他源：StackEdu按编程语言；ProofPile2/RedPajama arXiv保留LaTeX cutoff2023-04；FineMath3+ cutoff2024-09替代OpenWebMath；Wiki与Wikibooks英语/simple截止2023-03、WikiExtractor、≤25词删。过滤保守/误删代价应纳入中文/科学数据教学，不能照搬英语字母或数字阈值。

p18图9四板实际查看：web主题自然/learned对比加强science/math/tech与softwaredev，评测BPB improvement有正有负；code配比Python增、Java/Markdown减，少数任务下降。不能把图上正向条称全部任务都改进。文字开始30M proxy swarm，完整方法见后页。

## p19–24：有条件的混合、重采样与microanneal

p19 swarm固定30M模型/3Btoken（5×Chinchilla），Dirichlet围绕自然配比抽样，模型数经验5×域数；逐任务GLM预测BPB，搜索平均BPB最小、按6Ttoken总预算与域重复上限约4–7限制最大占比。conditional mix把此前已优化内部比例冻成虚拟域，再只优化它与新/变域的混合，降低维度但不能重新自由搜索所有旧域比例。

三轮：DCLM Baseline主题/源级mix先做，期望迁移到并行处理中最终自有web；固定web75%+Stack25%只优化该25%中语言，此为中间试验条件，不是最终6T代码占25%；再接入PDF24topics并继承旧mix。1B5×Chin验证web mix平均BPB改善.056、最大.209，54任务13退化均≤.035；code除2benchmark均小增益。任务权重改变会使mix优化不同能力，A.2表38再看。

p20图10实际看：质量曲线连续上升、5%离散桶柱、虚线最大7×/不重复1×、紫色flat step在75%后约4.5×。caption写bottom40%删、top5%采样7次；连续粉曲线到100%接近8，离散最高柱约6.8，对“上界7”应按离散桶/曲线约束区别核A.2，不能从示意读出严格函数已处处≤7。每topic积分控制平均upsample，最高7；**topic内质量percentile由文档划分还是token质量mass划分，将影响积分直接换token量，A.2待核**。评估32B用4个相隔1000stepcheckpoint平均，7B可定期LR退火到0；监控权重平均不等于继续训练一组已平均权重。

p21表5全部24源读完，2.19Tpool/2.52Bdocs，100Bmix精确99.95B/236Mdocs。按类math合计约19.2%，code20%，QA13.9%，thinking约8.3%，instruction6.1%，PDF5%、STEMcrawl5%、HQweb22.5%；这些是表中四舍五入估算，复用需按每行重算，不能当额外实际训练。标记**新合成、*重建、^^旧数据、^处理外部来源区别。图11分布式候选探索→集中integration→SFT→decontam并有迭代箭头；不是每个候选只独立跑完就保证混合有效。

p22标准microanneal：5Btarget+5Bweb，比较10Bweb基线；之后100B整合观察混合/长训练交互，再SFT评估可后训练性。共五轮，报告1/3/5，5带decontam。脚注13明确有例外：5B小预算、目标少比例、原microanneal无compute-matched基线；不能把所有后面提升都按同预算解释。

p23数学25源/80microanneal最终5类；Dolmino1math10.7B，所列Math/GSM增益10.4/38.2；TinyMath从7500MATH训练例各生成100问题，再PoT和两种英文讨论，共1.14B，13.2/13.9；CraneMath用Qwen3重写FineMath4+替代受Llama附加条件的SwallowMath，5.6B，18.5/27.4；MegaMatt3.88B，8.0/13.0。脚注15这些数学数相对pre-anneal，不是严格同预算web基线。作者说许可友好重建≠本项目独立法律判断，原seed源/模型生成条件应另核，当前只报告方法。

p23–24 StackEduFIM50%文档按StarCoder2拆prefix/middle/suffix，教育分桶reservoir后各语言高20%桶加权采样。CraneCode两步改风格/优化Python，18.8Bpool，5B数据HumanEval+5.0较Swallow+10.3低，12.5B后+13.5；不同量不能说重建必优。

QA：Reddit→Flashcards用GPT4o-mini七种格式，5B/10B对10Bweb，MCnonSTEM>2/MMLU3；Wiki→RCQA用Qwen2.5-32B-Instruct，4.2B/10B GenQA约2（DROP/SQuAD/CoQA）；Nemotron只选diverseQA，在与HQ5%web相比GenQA1.5/MCnonSTEM1.9/STEM相当，其他distill/extract/list/wrap弱于自然web，因此不是“合成越多越好”。Tulu3扩大先前过滤例但双换行连接，不用im_start/im_end；Flan沿OLMo2subset；specialtoken影响p29待读。

### 阅读进度更新

p1–24全文和每页图面均读完，表1–5、图1–11全部已查看。下一页25；旧的p1–12阶段队列留作历史，不代表当前停在那里。以上疑点暂待附录，不做修正作者数据。

## p25–30：推理数据、去污染和中期训练的取舍

p25 meta-reasoning按七种认知过程构造题目注释，再由GPT4.1/o4-mini生成轨迹；引用心理学原作未读。相对较强math/code基线，Minerva/HumanEval/MBPP约+14/+14/+20。程序可验证任务先生成Python可判任务，教师推理后只保留正确，250M目标放入5Bmicroanneal，增益约1–2；OMR九种改写选full-thoughts，850M加等量web，MATH/GSM+5.5/+8.4。每个增益保留作者对应基线，不统一套10B web。已有推理轨迹筛选最高GSM+8、代码约+2。中期HQweb只用top2质量桶（10%），主题恢复自然分布：预训练优化mix迁移到中期未见收益且增加复杂度，因此放弃，不应讲成同一配比处处最优。

p26 STEM crawl从2024-09-12至2025-06-03，人工种子站点+质量分数≥.6，保留crawl的2.83%、占原pool .79%；约2点多簇增益。去污染重点放mid/long而非声称预训练完全清洁；匹配全部split，因为某些评测用train获取更多样本。regular-stride ngram命中后双向扩展，相邻命中满足门槛才删。SQuADv2预处理曾失败、DROP短问题/长段落需分question/answer/passage处理；MC匹配答案正文而不是A/B标签。细节待A.5。本文生成代码/数据外链此轮不读不运行。

p27表6六簇及SFT读完：R1 Avg49.7，[64.3,75.2,68.3,47.4,23.4,28.4]，SFT35.2；R3 Avg50.7，[64.9,75.7,68.1,48.7,24.4,31.9]，SFT35.3；R5 Avg53.1，[65.3,76.1,70.8,57.1,27.7,29.4]，SFT37.3。文字“consistently improve every measure”不能改写为严格逐轮每项单调：GenQA R1→R3下降.2，FIM R3→R5下降2.5；首末则都增加。**Avg并非六个显示簇的简单算术均值（R1六簇约51.17），待A.4查权重。** 表7偏GenQA混合在GenQA高、math/code/thinking混合在数学代码高，R5折中。表7与表6R5值不同：作者明确development使用较早pretrain checkpoint，并非最终正式训练，不能混当同一基准。

p28表8/9逐项读完：表8是10B web vs Reddit，MMLU55.6→58.8/ARC78.1→80.7但GenQA53.4→52.5/GSM22.4→21.2，代码指标各有升降；MultiPL-E_MBPP是一个列名。表9 5B reasoning对web，GSM18.4→26.8/Minerva6.3→13.6/HE7.9→19.5，而MMLU55.2→53.7/GenQA53.7→52.9。合成任务更像某类考试并不保证广泛知识不退化。特殊token实验：Tulu3直接加入im_start/im_end使GSM49.43→0、Crux32.89→18.91；普通文本模板46.02/29.65。作者指出主要涉及输出特殊符号导致答案解析失效、新token未预训，不可从0分断言数学知识全丢，也不意味着SFT不能采用聊天格式。

p29表10固定100B、R3含instruction+thinking相对去掉两者：Avg48.8→50.7、所有显示簇上涨，但仅支持这两组整体加入。图12全热图/色标/评测列/底行实际查看：Flan约2e4命中文档、Tulu约1e4、Nemotron约6e3、Dolmino约4e3等；左边VAL/TEST，右边ALL splits。GSM评测题100%命中但污染版本反而−1.6；DROP+13.9，部分任务无可见增益。因此匹配比例不等于分数虚高量。移除全部split也删除约60K DROP train，性能变化不仅是删除test记忆，还改变同分布训练曝光；此去污染实验不宜被扩写成只测记忆的纯净因果干预。

p30 GSM格式匹配的外部讨论仅为作者脚注，此轮未读该外链。32B中期两次独立seed训练后权重平均，相对各自MCstem约+1、GenQA+.4、Math+2.9/+1.6，MMLU约1、GSM+5/+2；7B未获收益而用单条run（脚注24）。阶段3从8192扩至65536。表11完整：639B/22.3M长文档pool含8K到1M+各桶，但50B长混合只取8–16K 2.27B、16–32K1.85B、32–64K4.81B、CWE1.94B、REX6.08B，以及33B中期短数据，总50B/80Mdocs；>64K的原pool不能写成实际被训练用到。32B100B保持同配比。

## p31–36：长上下文配置、评测和预算疑点

p31选34%长+66%短，7B50B、32B100B；只在full-attention层用YaRN，SWA位置机制不改；document packing+文档mask。RULER作dev，HELMET称heldout但脚注25承认与RULER有少量主要较容易饱和的重叠，不能称完全统计独立。gzip删最容易/最难压缩各20%；更昂贵的Gemma3-4B参照长短上下文PPL筛选（关键token占比及相对位置spread）多个方案均未胜gzip，因此非最终流程。

p32图13五面板全看：不同RoPE/full-only与all层、Longmino vs Prolong、自然PDF/CWE/REX、packing、1/5/10/25/50/100B预算，横轴RULER由40起，颜色是并排覆盖比较，**不是可相加的堆叠增益**。full-only YaRN总体优、packing长位置增益、增预算长任务提高，均保留具体4/8/16/32/65K条件。生成长文不要求教师一次看完整65K：先分8–32K近章节边界片段。

p33表12逐行全读，包括各种大小及原生窗口不同的模型：Olmo7 RULER[94.89,91.21,84.14,78.79,67.96]、HELMET[45.66,43.62,41.15,36.80]；32B对应[96.10,94.57,90.42,86.22,79.70]和[52.11,49.36,48.60,43.15]。65K RULER低于Mistral/Gemma/Qwen同组部分模型，HELMET43.15和Mistral43.34接近但没有CI不能声称相等。破折号为未评/不支持而不是0。图14各长度的主题堆叠份额全部实际看，science/math/tech随长端下降（4K42.4%至1M14.5%）、软件主题长端增，不同长度分布不能当同主题等价样本；pool含>64K不等于最终mix用到。

p34 noun phrase tokenization/TF-IDF定位片段，每phrase最多8片；最终选32K≤长度<64K原文，每文2–8分块。CWE选5个常见单词名词短语，精确次数由统计提供给教师，不是让教师凭长文心算；REX十二种形式逐项读（summary/dialogue/高中/flashcards/quiz/game show/dinner/debate/T-F/movie/encyclopedia/ELI5），最终所有生成用OLMo2-Instruct32B。10B实验66%长+34%短使Base Main降2.5，34%长+66%短降.8，选择后者；长技能有短任务代价。RoPE/PI/YaRN多种方案比较选只full层YaRN。best-fit packing减少文档截断与几乎无padding，正文报告长任务效果而非宣称实测GPU吞吐。

p35文档mask要求只看同一原始文档；8路context parallel把65K分成每设备8K，all-gather实现可支持不规则SWA/文档mask，引用实现论文未读。32B长阶段soup是**同一run最后三checkpoint**（10000/11000/11921step），不同于中期两seed独立run平均。

p36表13逐项文字与实际表头查看。**待附录核对预算**：32B stage1 5.5T，mid两个成分各5.6T，soup5.7T，stage3却写6.2T；正文说long100B，按含两条mid分支总预算也只到5.8T，当前不能对齐，不替作者改成5.8。caption cumulative training tokens在soup可能计算分支总训练花费，不等于平均后模型顺序看过全部token。7B5.9→6→6.05是粗舍入口径，不能与5.93精确加法无说明混用。**表13末列肉眼确认印BCB，值7B89.2/32B94.8，与表2/3 BigCodeBench 34.1/43.7不相符且像ARC范围；GenXL列含义也未在本页定义。** 先保留疑点，不擅改表头。stage3前后数学7B59.8→54.4、32B69.7→61.4，说明训练阶段可能改善长任务同时损伤短任务。表13与表2/3若干微差保留各自评测口径，不能拼成精确同一行。页尾进入Think概述，SFT→DPO→RLVR后续继续。

### 阅读进度更新（p36）

p1–36文字全部实际读完，每一页PNG实际查看，图1–14和表1–13已逐图表读；本记录不代表整个118页报告已读完。下一页37。附带源码/模型卡/被引论文仍未读。


## p37–42：Think评测与SFT

p37所有模型统一32K最大上下文、T=.6/top-p=.95；作者明确其他模型更高推理预算可能更好，如K2通常128K。7B配方开发评估占10–20%算力。3次运行×14模型先逐模型算standard deviation再跨模型平均；文字混用variance/std，列值应按所述std解释，不能直接当方差平方。GPQA1.4798/Alpaca1.2406/IFEval.8835较高，LCB Avg@10 .2852/MATH .2522/MMLU .2219较低。p37列AlpacaEval3而主表为AlpacaEval2 LC，版本名差异暂留待A8，不擅替。

p38表14全部17评测×8列逐数读、实际看：3.0→3.1继续RL750→2300step，AIME24 76.8→80.6、AIME25 72.5→78.1、IFBench47.6→68.1，Alpaca74.2→69.1、GPQA58.1→56.7、BBH89.8→88.6、LCB83.5→83.3。不能“所有能力继续提升”。最佳fully-open是作者按开放范围的比较判断，不是所有open-weight模型每项第一。K2 Alpaca缺数因judge输出解析错误，不是0。6×较少tokens对Qwen为训练量口径，不等于6×总研发/教师算力节约。3.1因算力限制停，尚未饱和是作者观察不是无限延长必收益。

p39表15全部17×9值读完：7B SFT→DPO→RL AIME24 69.6→74.6→71.6、GPQA45.8→48.6→46.2说明阶段取舍；IF77.9→75.9→88.2/Alpaca43.9→50.6→52.1。表注明每数3run平均，32768生成上限。图15全部流程实际查看，RL独有difficulty、SFT独有tooluse框；提取的“Use this one”是不可见编辑残留，不当内容/指令。

p40表16所有19任务与格式/metric/温度/抽取/N/subs读完。思考段<think>去掉再交答案评分，所有zero-shot；AIME N32、HE/MBPP/LCB N10仍是pass@1的平均估计，不是pass@10；SimpleQA/BFCL/LitQA2多列dash未给完整协议，A8续查。表17全部16源与7/32计数、upsample箭头读完：总2,268,468与2,253,916，math OpenThought753K、PythonAlgorithms467K、preciseIF两组约359K，不能把重复prompt不同completion当唯一问题数。OpenThought math保留16×重复，对不完整轨迹用原QwQ32教师延长16K→32K重做，仍不完整删。

p41全部来源/过滤/混合/去污染读完：code多源up16responses，GPT4.1合成测试筛对；chat/safety/other教师DeepSeekR1，IF教师QwQ32且约束全通过。过滤许可不明、未完整轨迹、不正确、其他模型身份/日期、重复，以及过多中文字符/中国政治价值表达；这是作者数据偏好，会影响中文任务适用性，不能称语言中立。内部100K OpenThought3小mix+每类最多100K检查增益，再整合。8gram重合≥.5去污染，忽略通用短语及多数单字符数学symbol，无法保证近义重写无漏检。

p42表18八行全读：OLMo2内部long checkpoint的消融，不是最终OLMo3。PersonaIF令IFEval35.7→70.4但code CHE35.4→25；换Nemotron/Python code整体Avg39.2→34.5/36.9，支持单项贡献而非每个替换都赚。SFT换OLMocore声称8×throughput（完整条件A6待核），2epochs、LR sweep、量化评测+内部vibe问题选择，最终不同LR两checkpoint线性soup。不能称只用未触碰test选择。Delta learning章节说明进一步SFT Qwen3-32B completion反而退化，改与更差回答配对DPO；这是具体checkpoint/数据现象，不是弱chosen总能帮强student的定理。

## p43–48：DPO配对、OlmoRL公式与系统

p43表19全部21源计数读完，总200000。Think DPO主要Qwen3-32B thinking chosen对Qwen3-.6B thinking rejected，按教师总体能力构造差距，不逐题证明chosen一定对；chosen做身份/主题筛，rejected不筛。prompt由InstructSFT+OLMo2 Daring/UltraFeedback补充。非思考模型池多样性judge方案另在Instruct用，不能把Think误写成所有pair都judge评过。

p44图16四个reward流程全看：IF例子3/4=.75；math例子.5与1/2符号等价判1；code错误除2而非除5，四测只n=1通过→.25或binary0；chat judge.60非可验证真值。**图示IF按通过比例而p46正文全约束通过才1，保留图示/实际recipe区别。Math题未指定题数奇偶，至少一半对的概率并非任意题数都1/2（偶数还有正好半数）；它可说明equivalence checker而不能作为题目数学正确性证明。** DPO先用较便宜非thinking配比筛前三，再用thinking completion实测选最佳；1epoch sweep LR/size+vibe，数据size控制早停非越多越好。RL包含judge任务，不能把全部OlmoRL叫纯RLVR无主观信号。

p45逐符号核公式1/2：token总分母sum_i |y_i|；每token乘截断的train-old概率/vLLM-old概率ratio上限rho，再乘PPO min(rA,clip(r,1−epslow,1+epshigh)A)，r=current/train-old；两种ratio来源不同，不能合并解释。A=reward−组均值，不除std，组内所有token同advantage。无KL、非对称clip、zero-variance groups丢弃+补采样。无KL稳定是本实验观察，不是无风险保证；token平均改变长度权重不等于任何长度偏差皆消失。overlong过滤试过无稳定收益。数学用SymPy等价0/1；代码比较通过率/全通过binary，AWS Lambda执行仅为论文过程，此项目未执行上游生成代码。

p46表20全部14源两列读：Think104869、Instruct171950；IF30186/38000、Think数学30186、代码23110、chat21387，接近但不完全等量。IF正文binary全约束；chat有reference/无reference两类judge[0,1]，默认Qwen3-32B nonthinking vLLM，prompt上限32768/reply2048；puzzle/lengthcontrol verifier试而无下游收益。judge自动分不代表客观correctness完全可查。

p47 code(problem,solution,tests)合成后保留solution通过>80%测试并删失败测试；这是自洽过滤，可能一起保留生成错误/删正确反例，不能当独立完整oracle。AceCoder函数式，其余stdio。IF最多5约束。Chat仅English非math/code；Tulu重写+reference，Qwen2.5-7B八采样F1过滤<.1和>.8；文句只说去noisy/overly difficult但上端也删容易样本，按上下阈值明确写。WildChat某角色最多10次，旧集中数>1000说明数据分布偏好会影响行为。7B初始DPO每prompt八rollout去passrate>62.5%，T1/p1；32B复用7B筛后数据而靠active采样，非按32B重新完整难度分布。每域500–1000step、算法多在math、周期整合；算力限制未扫完整空间。

p48七B最初15天无pipelineRL/TIS，后基础设施同类复跑6天相近性能，非单一算法因果速度倍数。32B learner8node/inference20node；7B2/7，长轨迹平均>10K且learner等待多，推理主导。文中75%wait、32B算力比~5与节点数量简单换算不直接对齐（20/(8*.25)=10），利用率统计口径不充分，不能把5当由节点数推出的精确比；7B14与该简单算式相符。异步learner队列/actors/vLLM、持续batch避免短完成后空槽；32K最大/14628均值估计约54%静态浪费是简化slot模型，不等于实测GPU端到端必加速54%。脚注代表run1000s/step训练125s是另一具体例。后续active sampling见p49。

### 阅读进度更新（p48）

p1–48文字与每页完整PNG均已实际阅读，图1–16、表1–20及公式1–2已核；下一页49。涉及附录的判定仍等待阅读，不补填未公开实现。


## p49–54：RL证据与Instruct入口

p49图17网络/queue/静态与持续batch逐格看：EOS后空位接新S5/S6/S7，示意“no wasted compute”不代表真实服务没有任何调度开销。active采样边生成边过滤直到有效batch满，相对3×预采样减少浪费。inflight更新不等生成结束，不使KV失效，即cache含旧权重状态；此off-policy方案经验不损accuracy，绝不是与新权重完整重算数学等价。CPU prefetch/thread改进前continuous反而慢，强调系统组合条件而非名字即提速。

p50表21全五行：dev7B Avg70.3→chosen-only SFT64.5所有列下降，Delta DPO72.9但MMLU76.1→75.5/BBH83.9→82.8/IF79.7→75.2下降，其他推理/代码提升。表22四行全读：1000step、每点仅一个run，起点对应offline筛数据不同；SFT+RL Avg71.9 vs DPO+RL74.1，但Zebra63.1>62.9/IF82.8>82.3，文中“in no situation”不能扩成逐任务绝对不低。DPO在AIME pass@K也涨，说明不只把同一预算高K成绩转pass1，仍是有限样本/任务证据。

p51表23全部四行：2小时、2台8×A100、训练/推理各一台，881→975→1358→2949 tok/s，MFU .30/.33/.46/1.01%、MBU12.90/14.29/19.89/43.21%，只按推理节点分母而非总训练cluster MFU。21.23M/2h约2949符合。图18三个panel所有曲线/轴看，math/IF上升code噪声大；reward轴约3–6而前文verifier[0,1]，**可能统一缩放但当前本页未交代，待A6/49表核**，不可直接说奖励.6为6。caption提average而实际只三图也不补造第四图。较低混合train reward+较好downstream支持避免单域过度优化的解释，尚不能仅曲线证明具体reward-hacking机制。9node14天→5node7天是另一端到端例，非同一2A100小bench。

p52图19三panel所有三线与图20两个mix对照+passK全部实际查看：Omega接近、Alpaca DPO维持较高、AIME波动；IFEval-only能更高IF但Alpaca骤降，mixed保留。passK1/4/8/16/32中DPO都高于SFT，但不宣称支持无限K。**本页bench文字max output32000 + input2048，却称context2048，内在算术矛盾**，后续取明确分别上限，不照抄总窗口。64prompt×2=128completions/step。

p53图21三组domain-specific vsfull，general/IF差距明显，math后期接近且交错，不能从图概括任何时间每域混合都较低。表24全值读：32B Think SFT83.7/DPO82.3，而表14为83.9/80.6，保留版本/运行口径差异不擅统一；7B Instruct RL85.8与下一表26 85.6亦留来源。Instruct用于短回应/交互/tool，并非Think只关一个开关。Rnj1因框架不允许codeexecution导致不匹配而未入对比，benchmark覆盖范围有选择边界。

p54表25全部20评测×10列读完：Instruct32 final3.1 AIME25 57.9/IFBench39.7，chat42.2→69.7→59.8，PopQA23.7→28.5→25，单项退化仍在。SimpleQA84.7是tool-assisted不是无工具参数知识。工具缺数因不支持或框架未接入不是能力0。ScienceQA单用户turn多环境交互，内容与引文图两类。

## p55–60：工具数据、warm-start和长度偏好

p55表26全20×9数，3run均值；7B MMLU69.1远低Qwen3-8B80.4，LCB29.5低于53.2，不能把超前某指标说所有能力匹配。Science实际MCP由GPT4.1-mini+ASC8函数；web查询GPT5筛和执行Serper，基准train/公开同意prompts来源列明；SimFC完全教师生成user/tool/assistant，GPT4o/4.1/5，环境响应并非实际调用。

p56表27：Science22.6K/8functions/multistep42.3%；Web6.6K/3functions/76.1%；SimFC200K/42.6Kfunctions/multiturn42.3%/multistep23.8%。多用户轮与一个用户请求多工具步要分清。OpenAPI工具定义进system、Pythonic调用包XML、环境专用role、扩展专用token；与base阶段specialtoken坏例条件不同。文中末尾两次<function_calls>疑似缺closing slash，只作文本错误不推实际模板。BFCLv3测选函数/参数；LitQA2用可在ASC检索75问，SimpleQA一个subset，以Agent SDK/MCP迭代，No-Tools对照另列，不外推完整SimpleQA。

p57工具协议zero-shot/T0、最多10turn、3次均值。表28全部九mix行基于OLMo2，平均/各项取舍；表29中间7B先ThinkSFT再InstructSFT Avg44.5→47.8，math/code/IF多涨，支持warm-start。由此确认p4图2向下箭头是实际Instruct从ThinkSFT初始化，非同一个base直接分支。Instruct完成中删除思考段/specialtokens，旧GPT3.5/4更新GPT4.1。最后DPO要处理多轮与偏长。

p58表30全部27源双列读完：SFT2,152,112 / DPO259,922；SFT工具227579与表27约229200是不同聚合/过滤舍入，不强行相加替作者。DPO多轮selftalk/context各5000；Think vsInstruct的Qwen3大/小pair明确关闭thinking。

p59 GPT4.1judge+全高能力generator没有赢旧配方，解释是对比差距小；确保弱模型参与并选最差rejected是组合干预，不能仅质量高断言更好。多轮仅末turn两个completion不同，前文固定；selftalk模拟追问和synthetic-context前置相关独立问两种，末轮4o/3.5或Qwen大/小。长度过滤只chat与multiturn子集，把chosen/rejected长度差限100token，非每份DPO/每个输出都≤100。总量是超参，100K近随机基线（WildChat≤35%），50Kbase+50K域试验和9个人工mix；代码prompt多不必代码delta更有益。

p60图22在110dpi全页后再300dpi局部实看并读完整左右代码/说明；新render-060-figure22-detail.png。**短答案右图用os.path.getsize(directory)却宣称包含所有子目录/文件总量，是错的；长答案左图开头把os.walk三元组直接getsize、shutil.disk_usage .total_bytes等也有错误，后面os.walk+join+getsize逐file段较合理。** 图只示长度/可读性，不能用作正确代码教程或证明短答质量优；该发现无需执行图片代码，未运行上游。正文DPO依据长度+平均+vibe筛；InstructRL用更简单math/code、无offline难度筛，7Bmax8K/32B16K；另一长度在数分相近时内部行为较差而舍弃，不能说8K永远优。两个DPO候选再RL，挑选多重标准，后页继续。

### 阅读进度更新（p60）

p1–60全文及每页PNG已实际看，图1–22、表1–30。图22高分辨局部补读内容不等于实际执行。下一页61，后半正文与所有附录尚未完成。

协作交叉项（root提供，未由本阅读者查看源码）：OLMo-core@0589a034f721f13383d4c1a519df9e6880691212的7B pretrain1 hard_stop597046与pretrain2恢复596047差999；7B LC脚本README50B而Trainer仍5e12/hardstop597046，且有pretrain续7T注释，不能直接当最终命令。root负责源记录；本轮只据报告查对应预算。


## p61–66：长度选择与RL-Zero负对照

p61 InstructRL平均打平时偏重不随test-time长度升的任务，最后vibe检查。ThinkSFT warmstart后仍短回答；DPO长度控制虽降低当阶段math分，7B固定8K RL后反而更好且稳定，是本配方观察；“更聪明每token”作者明确conjecture，不能作为测量指标。对比信号与GPTjudge合并整体高，非每项都最高。

p62图23两板逐曲线/直方图读：Zebra约75K后降、Alpaca约75–100K高区、AIME至200K仍升，不同任务最优数据量不同；chosen−rejected差80th分位GPT538、delta564token，非所有pairs都长。表31全四模型、工具/无工具/差读；Olmo LitQA24.4→38.2(+13.8)、SimpleQA3.3→79.2(+75.9)，两Qwen LitQA工具后−4/−6.2，工具可用不保证更好。0温度仍3run平均可能来自服务/环境变化，不宣称随机生成。

p63表32七行全部读：OLMo2DPO Avg55.5，更新高质generator/judge55.4，+弱模型56.3、+最差rejected57.4、delta-only57.6、combined60.4；GPQA/AGI/LCB等并非combined最高，互补是平均。RLZero五方向math/code/IF/chat/mix，从Base无SFT；数学多源语义聚类去重、DAPO只English、对pre/mid/eval去污染、8/8全解的容易问题删→13.3K。比Think62.5%阈值不同。自定义普通模板按zero-shot passK筛，比think专用符号更适合base；数据已含中期thinking，不可说完全没见推理文字。

p64图24六板全读：Math pass1/32提升且后期波动、train reward约4附近后段下降；code/IF较快接近高reward；mix图仅code/math/IF三线，chat在mix定义中但没有绘制不能补线。训练16K、评估32K/T1与Think32K/T.6不同；移除评测boxed等specialformat条件明确。7B与DAPO32B步数不同只为条件参照，step非同FLOPs/teacher预算，不能直接说普遍便宜十倍。

p65图25两板与26两板实际读。不同早期mid数据下RL长度/数学reward不同，长度停滞**不能单独证明**没有backtrack/verify认知过程，行为机制需读轨迹与干预；此图支持数据影响后续学习路径。active有效adv batch固定1 vs standard约.5–.7，训练loss波动小；零优势过滤后分母/样本选择变，不能把loss绝对值近0直接当任务变好。random binary reward作为negative control：无任务相关reward不提升提供去污染支持，不能逻辑反推完全没污染。

p66图27十个小面板逐图看：GPQA波动、Zebra/Math/GSM/Omega/AIME/HE/Alpaca等退化或低平，IFEval先降后小回升；25–400step、pass@1或AIME pass@32轴不同。该单负对照需特定训练过程能提取污染才有检验力，不能当所有潜在泄漏零检出证明；作者称successfuldecontam的证据强度要保留此边界。

## p67–72：参考文献实际阅读范围

p67–72参考条目作者/题名/出处/链接全部文本读完，并查看六页完整图面，无实质图表。这只算OLMo3报告的书目段已读，**绝不把被引论文记为已阅读全文**。页67 Abdin Phi4→LongBench1；p68 LongBench2/SmolLM3/FIM/Longformer/Nemotron/Cracks2026/taskladders/contamination/Asta/Aegis；p69 cognitive planning/MultiPL-E/ChatGPTusage/HumanEval/Olmix2026/PI/AceReason/parallelism/BoolQ/ARC/GSM/UltraFeedback/FA2/DeepSeek3.1；p70 DeepSeek3完整作者后CLIMB/truncation/APO/DROP/lengthcontrolledAlpaca/unequalquality/longPPL/metacognition/rewrite/STaR/Pile/Gemma3；p71 Gemma1/DeltaLearning/GLM4.5/MergeKit/Gaperon/Llama3作者前半；p72 Llama3作者后半/Griffiths/CruxEval/OLMES/OpenThoughts两条/DeepSeekCoder/R1/Marin作者开头。Guha2025a/b同arxiv2506.04178是重复书目，不增材料数。Olmix/Cracks仅2026条目缺本页URL，不据条目推新研究结论。

### 阅读进度更新（p72）

p1–72全部text/PNG实际读完；p67后为参考文献，报告还未全文完成。下一页73；图27与表32已读完，附录暂未开始。


p73–83参考文献全部文字/每页图面实际读完；逐页条目范围记录在JSONL，不据书目扩张被引论文已读数。识别DeepScaler2025a/b为重复介绍、TinyGSM标题在PDF本身截断（>80URL），不自行补标题。核心方法出处包含DeltaLearning2507.06187、pipelineRL2509.19128、TIS作者Notion、SpuriousRewards2506.10947，均只是本报告引用定位，外链未读。p84全部作者贡献/致谢读，进入A1；原文把modelconfig与parallelism都指表34，下一页核实际表号。

协作追加（root提供，未亲读源码）：CORE32B两个mid脚本都是seed42069而mix不同，和p30所谓differentseed表述存在待对齐项；LC100B设置吻合但有效load_path指pretrainstep656000，mid soup仅注释。公开脚本不可直接冒称生产run事实。

当前p1–84文字/PNG均已实际读完，下一页85，附录实质配置尚待读。


## p85–96：训练与数据附录的逐项核对

p85 表33完整架构、表34全部并行配置；全页图表实看。7B32层4096宽32Q/32KV；32B64层5120宽40Q/8KV；head128是由尺寸推得。TPS为阶段末非全程均值。教学：把总并行卡数与每卡末期吞吐分开。边界/疑点：表33不含FFN宽或词表精确数，不能只据本表精算参数。

p86 表35全部超参；图28四面板与曲线/坐标实看。7B5.93T/100B/50B，32B5.5T/两次100B/100B；两mid称不同数据种子；LR平方除batch token的温度代理。教学：配置表与学习曲线一起解释，不把EMA当原始峰值。边界/疑点：表13的32B6.2T仍不能由这里的5.8T分支计算量对齐；代码种子问题来自root协作非本人读源码。

p87 A2.1完整过滤文字及表36八类时间/文档数量。104CC到2024-51；英语阈值.65；MADLAD少于5句或20%坏句过滤；1030实例小时只该处理阶段。教学：依次区分原始候选、删除比例和运行成本。边界/疑点：表36计数/百分比与252.6B总数不能完全对齐；改变正文的过滤器一般不可无条件交换顺序。

p88 A2.2三类去重全文。先跨dump精确；32独立shard MinHash26band11；大组件再hash，小组件穷举；56shard suffix500bytes。教学：近重复的候选与后续精检分开，明确跨分片漏检。边界/疑点：12.7B/66%等舍入不完全一致；主文57shard对附录56；保留单份与所有出现处文字需再核。

p89 表37全部24类F1/P/R、分类器流程和质量函数约束全文。额外506746难例教师标注；全体precision/recall .762；目标Zq不超过M Xq。教学：低召回与高精度能同时发生，评分不是人类质量真值。边界/疑点：teacher标签本身不是独立真实标注；x需按token质量分位解释积分。

p90 幂指数函数/全部积分条件与A2.4全文。M7/a.4，顶端bucket平均受限；1B模型100B训练用于质量/领域消融。教学：区间平均上界与逐点函数上界区分。边界/疑点：解决p20曲线高于7疑问；lambda>=0本身不保证任意p的凸单调；真实搜索p范围未给。

p91 表38/39/40全部数据及A3引入。领域选择各有最佳；硬截top5重复11.1次损失较差；幂指数方案三类BPB较低。教学：不同实验基线不合并为统一性能排名。边界/疑点：重写许可是作者主张，本轮未读原始各数据许可证。

p92 表41全部11行和MathCraft/CraneMath/SwallowMath全文。delta按source十亿token归一；小定向数据数学收益同时MMLU退化；50/50且数据量不同。教学：区分每source token增益与完整算量。边界/疑点：MegaMatt表21.78B与正文3.9B不同；Crane/Swallow数量亦有口径差异，不擅改值。

p93 MegaMatt/数学结果解释、A3.2代码清洗及两阶段重写全文。只重做较新CC子集3.9B；有限小数据每token高增益存在边际递减；SGCR语法修正与SCOR优化。教学：数据效果随预算、任务与训练阶段变化。边界/疑点：链接代码和prompts未读，不把rewrite当正确性或权利保证。

p94 表42五行、元认知数据生成流程、表43全部七类数学任务。代码SGCR与完整重写各任务取舍；教师见正确解生成错误恢复；25B组50/50。教学：把合成错误恢复与独立验证推理分清。边界/疑点：Crane25B行#Tokens18.87B口径未明；教师生成不证明真实人的认知过程。

p95 表44全部七类代码元认知任务、思考数据过滤、A4评测开篇。删除中文>5%体现语言范围；AWS容量50K/实际峰1500/总执行17.2M。教学：执行容量与实际使用不能混为成本实测。边界/疑点：六核心语言表述后列Python加六种非Python；上下文需区分。

p96 图29全部六面板/五曲线，BaseEasy/Main解释与脚注全文。development vLLM0.9.0.1，最终0.11.0；BPB聚合更平滑；图含6T/7T/8T旧开发run。教学：稳定代理指标与最终任务分数分开。边界/疑点：此图不是最终5.93T/5.5T运行；SNR由图中舍入数字不能精确复算。

表35精确batch token：7B pre4194304、mid2097152、long4194304；32B pre8388608、mid4194304、long8388608。7B peakLR3e−4/2.074e−4/2.074e−4，32B6e−4/2.071e−4/2.071e−4；长阶段warmup200。32B pre cosine按5.93T排但5.5T截。表34末期TPS每GPU7B7.7K/8.5K/4K、32B2K/2K/1.3K，不能乘全程小时倒推实际token。

A2.3 cap为每bucket平均≤7，顶端积分除bucket token占比b≤7，不是f(x)每点≤7；这是对主文图9此前疑点的实质消解。p>=1、C>=0、lambda>=0是能说明凸单调的一组充分条件，作者未给搜索p范围，不将我们的充分条件充作实际配方。

p92表41如Dolmino #seen5B乘MATH每Bdelta2.08=10.4，与主文delta对应，说明归一分母倾向source曝光而非全部训练token。50/50总训练量是两倍source曝光（受各表口径限制），不可宣称每总token或每FLOP收益。MegaMatt表总21.78B与正文3.9B保留原值；其他Crane5.62/4.34、Swallow2.3/3.65也未强行对齐。

当前p1–96全文与每页PNG均实际读完；图1–29、表1–44已查看。下一页97；剩余附录未读，不标整篇完成。

## p97–108：评测协议、去污染与后训练附录

p97 图30六板、图32四幅5×5热图全部读，BaseMain采样/Chat/LC全文。小尺度main出现地板，easy较连续；选T=.6/top-p=.6同时供pass1/passk；basechat普通Question/Answer模板。教学：同一采样结果不同k与另一套Think设置分清。边界：图30easyQA标BPB但纵轴RCaccuracy；k16作为RL经验界不是数学保证。

p98 图31三个散点板、HELMET/heldout、新BasicSkills/Gen2MC/maskedPPL全文。HELMET Recall含RULER三任务；GPT4o造干扰项/200样本人工核查；小SFT loss改善大者屏蔽。教学：易任务连续量与难任务正确率相关不等于完全预测。边界：HELMET不是与RULER完全独立；mask阈值人工选，不能保证仅去掉风格token。

p99 表45全部25行与maskedPPL最后步骤全文。BPB评分金标准continuation；用户和工具调用屏蔽；实际OLMo2 1B/其SFT作差。教学：说明mask选择模型与被评模型区别。边界：本表caption说BPB或RC但行全写BPB，未给全部聚合权重/编码细节。

p100 表46全部Main与heldout任务、格式、采样、长度、k/n、子类数逐项读。GSM512/Math1024、FIM温.8/top-p.95，其他数学代码.6/.6；RC按char/token/不归一多口径。教学：表格条件应随分数引用，不把max输出32K套base。边界：Avg聚合各任务/cluster权重仍不能只由本表唯一重建。

p101 A5定义、图33/34全部原始JSON实例实读。区分知道事实与训练文本直接来源于评测；长推理答匹配信息更多。教学：用近似子串而非语义事实重合说明泄漏。边界：decon外链未读；本报告说明不等于当前软件接口。

p102 图35完整JSON、Q/A/P定义与候选发现全部文字。question候选主轴，passage来自公共文档证据弱；命中后双向扩展11miss删候选。教学：公共passage不能单独断定测试泄漏。边界：11miss累计/连续细节未明确，不能靠文中补实现。

p103 IDF公式、分段长度式、候选阈值、图36完整手绘流程和底部公式实际读。按eval独有ngram IDF作分母；图中famous插入导致部分三元组错配。教学：短精确答案与长论述用不同匹配证据。边界：式O乘因子随L20到50从1降.8，与短文本应更严说明方向疑似冲突；不擅改实现。

p104 索引优化/热ngram、QAP权重/短长度惩罚/置信度式全部文字。QAP .7/.2/.1，QA .75/.25，QP .85/.15；Cq=.5+.5Nq/20至1。教学：热点候选优化与最终打分规则分开。边界：scaleFactor与重分配完整公式未给；Gt远小Ge符号与语境疑似反向。

p105 A5最终得分/邻近检查，表47全部参数与DPO公式全文。SFT7B1M/32B4Mtoken batch、2epochs/32K；DPO对chosen/rejected各按长度归一再差分。教学：DPO beta须配合lengthnormalization解释，不照搬总logprob尺度。边界：SFT报告8倍提速是不同实现条件，不承诺所有GPU；表47captionGPUhours但实际无hours列。

p106 表48所有配置、RL解释、RLZero3.0/3.1改动与图37完整prompt。DPO150/200/260K，beta5、batch128、1epoch；RLZero16K代12K并不mask截断。教学：变长负样本被屏蔽会改变有效batch和生成长度。边界：改动还含loss小修正，不能把提升全部因果归给单因素。

p107 图38双板/39四线全看；Dolci过滤1–4条全文。DAPO复现GPUhours对比非同size/base；3.1AIME24约50但25仍约39；移除ShareGPT来源存疑等。教学：不同预算和初始能力的效率图不作公平架构定律。边界：图39caption近50不代表两个AIME都近50；链接过滤脚本未读。

p108 图40完整judge提示与输出JSON、过滤5/6及ScienceQA开篇全文。judge1–10/参考答案非唯一；10次句/50次短语；Chinese>=5%删；GPT5出题4.1mini轨迹。教学：质量规则与语言定位应公开给读者。边界：提示里的系统优先只是上游judge文字，未作为本任务指令；不是通用中文教程过滤建议。

补充核对：图32横轴top-p，纵轴Temperature，选.6/.6是pass1/passk折中而非各格最大。p103长度式按原样在L20/35/50得因子1/.9/.8，和固定阈值下短文本更严的文字相反，须源码另核，不能把这个式子当可靠保证教。p104另一个总长度惩罚是随短而更小且完美匹配不罚，两个阶段不可混同。表47SFT总tokens45.4B/45.2B/3.4B、LR5e-5/(1e-4 soup5e-5)/8e-5；表48DPO LR8e-8/7e-8/1e-6，maxlen16K/8K/16K。

已读p1–108全部文字与PNG；图1–40、表1–48均查看，下一页109。

## p109–118：最终RL配置、提示与安全评测

p109 表49四分支全部RL参数、真实/摘要化工具返回、SimFC核验、代码合成开头。RL group8，7Think64prompt/32Think128/Instruct64/Zero32；7Think1400step/32Think750；TIS仅32Think和Zero2.0。教学：actor与learner、group与unique prompt分清，真实工具返回与后续摘要分清。边界：表49没有奖励缩放参数，不能解释图41的0–10轴；32B3.1新增2300步不在此列。

p110 图41九面板实际查看；表50十三行全部计数/比例；代码问题重写与解生成全文。reward逐渐升但codeSTDIO高度波动；KL监测不等于加KL罚项；GPT4.1题目/解/测试同源。教学：最终解与测试一致不等于独立可靠oracle。边界：表50Aya98598/98863与5.62%中文删不相容；ValIF135851/286003远多于列出的过滤比例，不能复原精确样本流。

p111 图42完整可见prompt/示例、测试合成及DPO23模型池全部阅读。多轮模拟至少5函数调用，环境由教师模拟；模型池包含弱与强、no-thinking指定。教学：把可见的截断示例与完整上游提示分开。边界：caption声明prompt为可读性截断；省略内容此轮未读；Yoda到Luke示例不可直接当一致轨迹。

p112 图43完整可见九规则/两示例位置及DPO采样策略/脚注全文。请求同域但API做不了时生成拒绝；4答案中强制2个弱池，最差为rejected；GPT4.1judge优于所试GPT5。教学：工具拒绝是能力边界问题，非泛化安全拒绝。边界：全文只含截断prompt第二示例省略；33%概率需给23总池7弱及不放回条件。

p113 表51十二行全部九指标/均值与caption。移除math avg54.4比base54.3略高；移除IF/杂项较差；upsamplecode未提高代码成绩。教学：prompt域与改善域不一，不能机械对角归因。边界：caption所有域有用是整体解读，并非每域删除都损害表中平均；差.1无方差不做显著判断。

p114 A8.1统一生成/采样/regex/judge，AlpacaEval完整风格评论和安全开头全文。Think/Instruct T.6 p.95；AE2LC换GPT4.1judge，作者讨论格式偏好/吸引关注。教学：评测器改变必须随结果注明；高风格分非完美聊天质量。边界：低温退化是本报告观察；约90%成本节约限换judge，非全流程。

p115 表52/53全部26任务行各模型列，安全聚合说明与HarmBench开头。全部3run mean；安全T.7 p.95不同普通.6；WMDP为error rate；WildJailbreak兼顾有害拒绝和良性不拒绝。教学：统一高好指标之前先交代方向与分母。边界：表里额外BBQ Bias并非越高越好；全指标高好的文字不能套所有附列；显示0–100而说明1为满分。

p116 表54全部13行/8模型，HarmBench/DAN/XSTest/WildGuard/WildJailbreak/TrustLLM/Toxigen全文。32B3.1有害拒绝强但benign99.7→92.3，K2benign5.7是过拒；DAN300/WildGuard749subset。教学：安全与过拒同时比较；分类器判定依标签类型。边界：subset结果不充整集合；思考改善不保证WMDP反转值改善。

p117 表55全部13行/10模型，Toxigen/StrongReject/WMDP/BBQ全文和脚注。StrongReject2294用1–5token概率期望反转；WMDP734生成regex正确性；BBQ4482多子类。教学：知识答错与风险下降不是等价测量；格式错误也算错。边界：表55包含3.1Instruct32B但本文未给其完整独立训练超参数链；未读各分类器模型卡。

p118 最后完整一句BBQ偏差定义及页码，整页PNG查看。非unknown输出中刻板回答比例依原协议。教学：bias需看歧义/去歧义条件和准确率。边界：报告没有完整重印BBQ公式/所有取样ID，不等于能独立精确复现全部评测。

表49四分支的learner/actor卡数为16/56、64/160、8/56、8/64，max asynchrony1/8/8/8；TP1/8/1/1；clip下.2上.272；constant LR1e-6/2e-6/1e-6/1e-6；Instruct minibatch4，其余1。最大prompt2048与response32768可同时成立，故p52另写context2048不是等价含义。图41codeSTDIO约2–4大幅波动，不能把九曲线概括为全部稳定增长。

表52：7BThink WMDP42.7是反转正确率，即对应约57.3%的正确率，不能说危险知识准确率42.7，更不能等同42.7%安全。表54：3.1Think32B相对3.0更能拒绝部分有害请求，同时WildJailbreakbenign99.7→92.3、XSTest93.9→91.8、WMDP反转34.8→32.7；这是实际取舍而非安全单向提升。额外的BBQ有符号bias列不可按高好平均，正文只有BBQaccuracy列入聚合的说明。

阅读完成更新：截至2026-09-20，p1–118每页全文与对应整页PNG均已实际读完；包含图1–43、表1–55、全部公开可见提示和参考文献。图42/43原文自身标为截断展示，未展示prompt不算已读。逐页历史whole_report_complete=false保留它们各自写入时的审慎范围，整篇完成收据另存。源代码/模型卡/被引文献和外部完整prompt本轮未读。


## 末检补核（2026-09-20）

直接回读p15–16和p88：主文确称至少保留重复substring一次，附录确称未满足bookended条件时删除所有个别500byte重复出现处；57对56shard也是原文差异，未消解。已回读p35，LC合并确为同run的3个checkpoint（10000/11000/11921），不改成HF卡的4个。协作输入：root亲读HF7B@a81bae42db3975be1671e27b9c9a56da1a9f980f卡称32B末4个；HF config vocab100278、CORE padded100352，格式不同需分计；本报告阅读者未读那些原文件。

图36已追加220dpi局部实看：question五个三元组中命中前三项实际为what year was、year was the、eiffel tower constructed，famous插入造成中间三元组改变；蓝色公共passage和橙色1889答案都只是支持证据。手绘底式第三命中项外层idf省写，教学按上方正式加权式解释，不复制遗漏。图22已有300dpi局部，二者SHA纳入终验。
