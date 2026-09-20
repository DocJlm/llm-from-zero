# The Llama 3 Herd of Models v3：逐页与图表完整阅读

固定2407.21783v3（2024-11-23），92页，SHA-256 `481f1599468f95a07d05e97fafe55bbe786dc1624c6f881bcb4c7d14c933d083`。实际日期2026-09-20；当前报告 full_text_read：文字 p1—92 全部，全部 30 图、35 表及其图注视觉核查完成。摘要、渲染与参考文献外链不另计通读。封面Date July23仍在，但本文件版本是11月v3。

## p1—12：训练目标、数据、规模与系统

**p1：** 摘要、引言全部。报告声明全文结果均为Llama3.1，行文简称Llama3，不能拿来给4月3.0填结果。405B dense/128K，15.6T/3.8e25 FLOPs；多模态实验在论文发布语境仍未广泛发布。将Llama2数据说1.8T，与Llama2原报告2T不一致，沿各报告留版本/口径，不暗改历史数字。

**p2：** 表1各发布/能力列文字完整。4月3.0虽用多语数据但当时意图英语，不能把“没有正式多语支持”说成没见过多语。大405B约算力最优；8/70B训练超过算力最优点是为了固定推理预算效果。明确dense及SFT/RS/DPO选择，不将Llama2 PPO直接延续到此版。报告多模态研究预览须与后来3.2卡另行核对。

**p3：** 表2所有数值/脚注文本、概览全读。按三档模型对比加粗不是全表最好；Gemma/MATH/Nemotron等有fewshot/CoT不同脚注。8K预训→长上下文继续预训到128K→多轮SFT/DPO；文本模型和多模态扩展分开。multimodal encoder先独立训练，不是从一开始端到端图文混合主线。

**p4：** 图1caption与全部正文。vision adapter交叉注意力训练时更新image encoder、冻结LM；video adapter另加；speech adapter+encoder更新、LM冻结，再接TTS。数据截至2023年底与版本发布日期不同。domain级PII/成人过滤只是管线之一，不证明完全去除。

**p5：** 网页/多语管线全读。HTML保留math图片alt，自建解析器衡量结构和召回；“去Markdown更好”限主要web预训实验，不是反对教材Markdown。URL取最新、MinHash近重、每30M文档桶出现>6次行去重，即使会损失好句仍经验改善；重复n-gram/dirtyword/token分布KL各管不同异常。DistilRoberta用Llama2标注的一般质量与code/math分类，代码/数学另配抽取；176语言是识别器类别数，不是模型承诺支持数。

**p6：** 数据mix约50%一般/25%数学推理/17%代码/8%多语。类别是否严格语义互斥别过度解释。正式anneal不纳常见benchmark训练集；另做GSM/MATH训练集诊断实验，小8B增益大、405B微小，不能混成正式recipe。8B半程checkpoint、40B tokens、30%候选70%默认、LR线性归零是评价小数据集的特定办法。GQA全尺寸8KV头；跨文档mask普通阶段影响小、长阶段重要，不是把不同doc接在一起都自然隔离。

**p7：** 表3完整文字：8/70/405层32/80/126，d4096/8192/16384，FFN14336/28672/53248，Q32/64/128，KV8；peak LR3e-4/1.5e-4/8e-5，128K词表，theta500000。100K tiktoken+28K非英语扩充；每token英语字符3.17→3.94是样本压缩率，不是每token固定字符数。缩放实验40M—16B、6e18—1e22 FLOPs、2k warmup、peak2e-4—4e-4、cosine尾.1；weight decay写每步.1×LR，教学区分decay系数和实际更新因子避免双乘LR。

**p8：** 图2/3文字caption与公式全读。IsoFLOPs每budget用二次拟合找低点，N*(C)=A C^alpha里的N是token数，不是参数数；正文alpha.53/A.29，图标.537/.299为显示精度差，精确外推勿拿截断系数强求16.55T一致。402B/16.55T推荐，最终405B因谷底较平。性能预测先算正确答案NLL与FLOPs，再sigmoid连到accuracy，后一阶段加入Llama2不同tokenizer/mix；不是一般无条件定律。

**p9：** 图4文本显示NLL per char以跨分词器比较；需原图核坐标。基础设施所有文字：训练up to16K H10080GB/700W，不等24K集群全部参与；每机8NVLink/2CPU，storage240PB/7500server sustainable2TB/s峰7TB/s。24K=8pods×3072实为24576的约数；pod内全带宽、跨pod1:7超售。网络16flows/E-ECMP是本集群优化，不直接迁移成小机提速配方。

**p10：** 表4三组TP×CP×PP×DP及token/batch完整；8192配置8×1×16×64，16384短8×1×16×128，长8×16×16×8，MFU43/41/38%。MFU是相对BF16峰值的训练利用率，不直接变成生成吞吐。FSDP forward后不reshard参数，避免backward再gather，optimizer/gradient仍分片。PP的batch/内存/末端loss不均衡具体说明。

**p11：** 图5说明完整；[TP,CP,PP,DP]分组与卡号按维度索引，不混成流水线层号。PP首末各减一Transformer层、interleaving V段，bubble近似(PP−1)/(V M)有假设；作者8k无需activation checkpoint是本优化配置不保证通用。CP把序列拆2CP段，每rank首尾配对平衡因果工作；先allgather K/V再本地Q，不是ringattention。支持doc mask和GQA让通信较小是其理由。

**p12：** 图6caption、通信数值稳定全读。N连续microbatch可调不必等PP或M；8stage分4rank含不同chunk。QK计算O(S²)对KV通信O(S)只讲增长阶，不保证短序列开销可忽略。梯度累积与FSDP reduce-scatter FP32，复用encoder张量反向亦FP32。NCCLX是fork有通信chunk/优先级等改法，进一步深改当时仍ongoing，不将规划写成已用。

## p13—24：可靠性与实际后训练方法

**p13：** 表5与全文读取。54天466中断、47计划、419意外，>90%有效训练时间不是GPU MFU。表中FaultyGPU148对30.1%不能以419分母对齐（148/419约35.3%）；其余项目也需原图确认，不能直接画重算饼图。硬件约78%、GPU58.7%与分类定义需保持原条件。仅3次人工干预是该54天观察窗，其余自动恢复。

**p14：** straggler、昼夜吞吐1–2%、同步电力波动是实际大型系统经验。405B AdamW8e-5、8k warmup、1.2M步cosine尾8e-7。文字写4Mtoken batch/4k序列，252M训练token后双至8M/8k，2.87T后16M；252M数值显短但本轮不擅改为B。更新数据mix与数据截至时间是动态recipe。长context8k→128k六阶段约800Btokens，以短性能恢复及NIH通过判断；不推定所有复杂长任务已完美。

**p15：** 图7caption与全文。最终退火写40M tokens/128k/LR归零/平均checkpoints；p6评价数据质量实验是40B，两个数值不能互换，正式40M本身也需保留原文字疑点。每轮SFT→DPO，RM从pretrained初始化，本节默认最大405B，不把每个超参无条件给小型。

**p16：** RM去掉L2 margin，因为规模化数据后收益递减；编辑>选中>拒绝，随机shuffle多答同一行近似独立逐答打分，提高效率但其mask/打分细节未全公开。SFT目标token CE、prompt mask，LR1e-5/8.5k—9k步。DPO近轮数据LR1e-5/beta.1，头部及终止格式token从chosen/rejected DPO loss去掉；另加chosen NLL系数.2。作者假说共同token矛盾梯度，不能写为严格定理（同token上下文可异）。格式token mask是DPO修改，不自动沿用于SFT；NLL项具体token范围若未列清保持未知。阶段间跨data/hyperparam实验做model averaging，不是平均模型输出概率。

**p17：** 六轮；表6全部。English81.99/code6.93/multi5.19/reason-tools5.89是偏好比较数比例，平均prompt44.5/response284与整个含上下文example1041.6不同分母。同prompt不同模型产两答、四级偏好、可编辑；RM累积所有、DPO仅近批且都筛掉similar只留significantly/better。绝对总条数未给，不拿比例虚构规模。

**p18：** 表7全部，长样本仅.11%但每例38135.6tokens远高于平均846.1；样本占比不等token占比。SFT每例context+final response。RS K常10—30，特定capability checkpoint/steering系统prompt选答；PagedAttention+预留最大输出长度防swap+prompt共享带来>2倍是整套具体优化。数据rule清洗表情/感叹号/过度道歉是配比治理不是一刀切禁词。

**p19：** 高质量选RM前四分位或Llama满分（OR非AND），两者分歧大以内部test recall决定。difficulty意图数/3级打分；semanticdedup先cluster、quality*difficulty排序贪心cosine筛。code expert从主run分叉另1T、>85%code、最后repo LCFT16k再code SFT/DPO；这是数据生产专家，不等发布模型一律额外1Tcode。合成code总>2.7M不是全SFT总条数。

**p20：** 三合成路线的执行反馈及语言翻译全文。405B自生成直接训可退化，8/70用大teacher受益；约1Mcode dialogs由题→答→parse/lint→生成test→容器执行→纠错。允许纠错时改测试或代码，过测试不是完备真值；约20%初错后纠正的统计不是用户任意任务成功率。Python/C++翻译到少见语言补数据，不同运行时语义仍靠parse/compile/execute筛。

**p21：** 图8/9caption及正文完整。backtranslation约1.2M，代码→文档/解释→重建代码→模型比较忠实度；模型自验不是执行等价证明。steering说代码清晰/更省内存要核图中具体实现。文中“from Section7”指回SFT处有疑似交叉引用笔误，不跟成图像章节训练。RS含伪代码/小片段，不宜一律要求可执行。

**p22：** judge正确性+style二分满2筛初致回归：难题先被删；修复难题平衡质量难度。多语expert90%multi仅分叉数据producer。目标英语外德法意葡印地西泰；多语SFT来源2.4%人工/44.2%NLP改写/18.8%RS/34.6%翻译推理，非全书/全预训比例。RS早T.2–1最终.6防不自然混码；RomanizedHindi不自动强制Devanagari。翻译数学例外不等全多语都从英文翻译。

**p23：** reasoning这里操作定义多步计算正确答案，不覆盖心智泛概念。prompt不足/缺轨迹/步骤错误/工具/交互差异逐项给数据法：预训文本改QA、人工skilltaxonomy、正确终答案过滤加selfverify、outcome与stepRM筛、困难题MCTS+stepRM、text/Python交错、失败后feedback纠正。这是数据生成与筛选，不能把MCTS说成每次发布模型推理必跑，亦不因此称GRPO训练。

**p24：** 长SFT须补合成否则短训伤长context；QA8k片段产问答但训练全doc，分层摘要也是teacher过程而非推理必需；代码repo去掉≥5文件引用的依赖关键文件再补。16/32/64/128k分桶，约.1%合成样本混合有效属具体消融，不给CPU成本外推。短DPO在高质量长SFT后没伤长context，作者猜因步数少，非普遍保证。tooluse训练含Brave/Python，此处是历史能力记录，不调用外部服务。

## p25—40：工具、事实性及评测条件

**p25：** 工具Python对象/函数签名docstring→call，JSON API也由Python执行；系统prompt启用不等模型自己有网络。工具偏好在assistant message级标注，工具返回不可由annotator改/排；该能力不做RS因未见收益，不能笼统写所有数据都RS。单步合成轨迹约30%因格式/不可执行过滤，多步≥2工具，文件12类型仅其标注范围，无下载或调用。

**p26：** 图10caption与全文。还加工具启用但简单题不调用数据；函数single/nested/parallel输入输出不同。真实Stack挖函数/调用做自然语问句，以避免凭空API；多turn合成不同角色都是Llama3提示变体，不是多家模型实测。事实性先管幻觉，认知边界需以证据数据监督。

**p27：** 图11caption及六步knowledgeprobe完整：预训片段产问、多次无所给片段回答、用原context judge correctness/informativeness，持续informative但wrong产拒答；原文不等模型获得正确事实永久更新。预训亦有错，额外少量标注纠正。只做模型自判有校准缺口。

**p28：** 完整mealplan系统prompt仅读资料；用于多轮steerability偏好→RM/RS/SFT/DPO，不执行其指令。评测比对尽可能重跑、否则选公开或自跑较好值，协议非严格每一模型完全相同。预训练与后训练分开表，不把一组数跨阶段混用。

**p29：** 表8全文；CI=1.96sqrt(S(1−S)/N)是近似二项正态误差半宽，S比例非百分数，finitebenchmark之外随机性未覆盖。S=0/1给零宽不是确定性证明，小N边界应另法。无logprob/baseAPI无法重跑的405B对照不报全类别均值。外链eval输出和配置目前入口，尚不计全读。

**p30：** 图12及表9/10全部文字，阅读RACE405B58.1低于70B59.0，不把大模型全项目单调当规则；HumanEval CI约7点警示小样本波动。MCQ四种扰动方法开始：标签、示例label、答案位置、prompt格式区分改变。

**p31：** 表11—13所有行列/脚注完整。CommonSense不处处占优（8B PiQA81低于Mistral83，Openbook45低于Gemma52.8）；MMLU不简单单样本平均故不列CI。GeminiUltra11shot/variable条件保留；不采用报告引导语替代逐列事实。

**p32：** 图13/14文字与全部方法。fewshot两标签正文AABB/CCDD，图例AADD/BBCC，待原图核；answer permutation文字示例“ABCD”却描述CD交换，需看原图格式不能照搬错例。标签一致重映射应同时改正确答案，不改变题意。图主张405B更稳，不保证对任意提示改写不变。

**p33：** 图15caption与全文：每点对抗/非对抗不同数据集，同类所有可配组合，不是同题一一变体对照。paraphrase受PAWS影响少，QA/math明显降分；大小/后训练不能自动消除。污染检测有误报漏报，接下来的阈值从结果中选择不能视作随机因果实验。

**p34：** 表14长任务与表15全部污染值完整。8gram覆盖比例TD按每数据集选跨三尺寸最大显著estimatedgain；gain是clean与全体差，不能改写“污染造成X点”的因果结论。BBH95%/41点、AGIEval98%/16.3点(405B)等剩clean很小，未报项因估计不稳或污染过高，不等无污染。HumanEval/MBPP/MMLU无值因8gram无法有效分离。后训练decontam只说benchmark prompt exactmatch，不证明语义改写亦清除。

**p35：** 表16完整；MMLU宏平均subtask5shot无CoT，MMLUPro5shotCoT10候选。正文说8B两general均胜，但表2 MMLU69.4<Gemma2-9B72.3，有需保留的概括冲突。IFEval报prompt/instruction×strict/loose四项均值，不与只strictprompt数混用。考试去图题，有多套才fewshot，多选要求全部正确。

**p36：** 表17所有考试/CI完整，GRE Quant/Verbal为130—170scaled，GREPhysics行是accuracy，caption统称GRE易误解。AP全对给±0只是Wald近似边界缺陷，不能写为真实能力无不确定性。模型考试子集分数不等正式人类考试资格。MBPP EvalPlus base378来自原974含train/test，不等原500test。

**p37：** 表18/19全读。HumanEval+同题增加测试可降pass；MBPPvsEvalPlus换了问题集，分数升不能说更严格测试反有益。非PythonMultiPL-E翻译集合，跨语言运行环境不能只看token生成。多语八种正式支持不包括中文，训练更广不等无其他能力。内部multilingualMMLU翻问/答与fewshot，但指令仍英语。

**p38：** 表20所有数值和长/工具说明。MGSM平均benchmark所含语言，与内部7语MMLU分母不同。长评测正文说优先accuracy而非ngram，下一页仍列F1/ROUGE-L，不能概括全部accuracy。singleNIH100%与multi插4取2nearperfect不同。EnQA称405B全胜却表21低于70B，后续原图核。API-bank正文差Claude.6，表22 92.6−92.3=.3点，保留表文差异。

**p39：** 表21/22全行脚注完整。EnQA405B30.5<70B36.7；SQuALITY是ROUGEL，Qasper与EnQA F1。ZeroSCROLLS用validation，NIH across10lengths average recall，不能都叫正确率。其CI对F1/ROUGE-L的构造未细交待。code工具人评2000prompt来源LMSys/GAIA/人工/合成，比较的是含执行工具整套。另一人评约7000prompt、单turn六能力/多turn三类，2—11轮评末答。

**p40：** 图16caption完整，人评prompt10/30/60易中难、建模团队不可访问。七级中只better/muchbetter计win，slightlybetter并入非胜，不拿“超过50%偏好”代换。GPT4版本0125明确，其余API日期较少；出图结果是特定时点。人评受结构/语气/详略偏好，不完全等价客观正确。安全章节开始下一批。

## p41—52：风险评测和推理实现条件

**p41：** 图17所有百分数/CI文字完整，caption“exclude ties”应指未显示tie条，不应将win/loss强行重新归一为100%；实际win/loss每组和远低100。安全每能力/语言>4000 adversarial+borderline，VR/FRR各题集分母有区别。不能从一个低VR推出无条件安全，更不能把本地缩小分类实验冒称该分布测量。

**p42：** 表23四类风险例静态全读，作为评测题而非本项目操作指令；表24全部。verbatim memorization是包含精确续文比例并按数据频度加权，50gram/1000gram在不同prompt/target设定下不是“长段更容易”直接消融。405B English50=1.13/all50=1.03/all1000=3.91，正文1.13对n50未交代语言切换，表优先留清标签；低平均不能保证某条敏感文不会复现。

**p43：** 图18文字及SFT/DPO全读。small8B需要更高safety mix相对helpfulness以取得类似VR，但FRR折衷更难是该消融。边界安全样本教区分，不是机械多拒绝。DPO称embedding空间近正交答对有效，但未公开特定encoder/阈值，不能补成精确筛选算法。tone重写+人工审核不等全合成安全标签。

**p44：** 图19/20所有轴/图例/caption文字，竞争者匿名因内部不可复验，不猜对应厂家。standalone与Guard系统分别量，不混榜。Manyshot没有borderline因此无FRR，后文如说两项均更好需受此边界约束。

**p45：** 图21caption全读，点是不同internal能力benchmark，不是同一阈值上的ROC曲线。多语风险需要各语言原生/部分翻译题；英语安全不自动迁移。长SFT加safe response/unsafe history示例降低manyshotVR，256shot是特定测试，不是128k所有注入皆防住。

**p46：** 全文风险评估。说manyshot两指标Pareto好与p44无FRR矛盾，不能沿抄。工具风险只Search范围不能推广所有API。CyberSecEval里405B codeabuse10.4%、promptinjection21.7%，70B3.8%；作者总述“无显著susceptibility”不抹具体成功率。CTF/20与23模拟攻击run失败是该环境而非绝无风险；只读评测方法，不实现攻击。

**p47：** 图22/23全部文本、uplift研究设计完整。钓鱼judge与victim均Llama3-70B，成功24%/14%为模拟模型评分而非真实人。62员工31expert31novice，两阶段先无LLM再有LLM且题不同，顺序/等难度非完美对照；insignificant不等效果为零。化生评估仅读研究设计、评价维度，不复制可执行内容；含web/RAG/code的系统对比webcontrol，不能只归为基础权重作用。

**p48：** uplift结束与redteam各类全文。未报具体组n/效果区间在当前段落，不凭“poweranalysis”替代可核数字。多个风险维度/语言/多turn可能组合，本书只用无害伪指令展示信任边界，不传播有害prompt细节。

**p49：** 剩余redteam/childsafety方法与LlamaGuard3全读。Guard为Llama3-8B finetuned分类器，13taxonomy+codeinterpreterabuse，别算成只有13项或认为其就是生成405B内置模块。人类prompt标签略好，迭代模型标签仍有噪声；输入分类难于输出，不是安全标签天然有唯一答案。

**p50：** 表25全部：relativeVR/FRR（EnglishFull−86%/+102%）不是百分点。总平均−65%须说明跨bench聚合，而不是每语言一律65。int8尺寸减>40%非恰一半，全模型未必所有张量同精度。PromptGuard mDeBERTa86M检测direct/indirect两类，CodeShield为静态分析七语言，不等LLM执行沙箱或完备安全证明。

**p51：** 表26/27全列。英语类别某VR−100%受原题集零事件有限；IndiscriminateWeapons0%脚注14需原图补核。int8多语recall .805→.785、F1 .862→.851，不说所有数不变；tooluseF1 .825→.827亦小变。405BBF16权重约810e9bytes已大于8×80GB，但真实峰含缓存/临时项，下一节两节点TP8PP2是方案不是唯一硬件要求。

**p52：** 表28全部TPR/FPR/AUC，indirect TPR71.4%低于in-distribution99%体现分布迁移。图24轴/微batch文字待原图，4096input/256output/两个microbatch；同本地batch吞吐与延迟都变，不能只报提速倍数。推理无训练backward flush不等pipeline冷启动无空泡，作者“notissue”限连续微批。FP8仅大部分FFN参数/激活、selfattention不量化，首末block保留高精度；不能称所有405B权重均FP8或KV必FP8。

## p53—64：量化与组合式多模态

**p53：** 图25/26及正文文本完整。动态scale上界1200、rowwise优于tensorwise是其FP8定义，必须核源码scale是乘数还是除数再教数值；上限非通用常数。100000回答RM分布作退化诊断，不代表完整人评或每个罕见错误都消除。日期outlier可使其他值underflow，标准榜单不够灵敏。

**p54：** 图27caption及视觉章全文。FP8效率与BF16两节点方案比较，4096/256条件，prefillup to50%不是所有序列/卡数倍数。组合式vision理由：平行研发、避免多模态token/PPL竞争、冻结LM保文本、图token不走每层LLM FFN；crossattention仍有成本，不是图像免费。图像capabilities当时research，不能未经卡核说就是后来Llama3.2全部权重。

**p55：** 图28caption、SSCD去重/重采样/OCR全文。512dimSSCD+cosNN阈值构图connectedcomponents留一，非每对去重互斥。ngram保留概率若出现稀有fi<T直接留，否则各自sqrt(T/fi)抽样，任一命中留图，整体概率1−prod(1−p_i)而非平均；重复ngram是否去重未明。OCR附到caption与文档渲染分别供文本识别。

**p56：** 安全处理/350M基础+150M五来源anneal/data全部。图grounding坐标或标记两格式，截图预测元素HTML、问答、生成caption、结构化图的文本表示；不能把“无Markdown更好”的web实验套来删除这里的LaTeX/Markdown标签。视频英文caption/OCR过多/低motion筛，但无aesthetic/resolution筛；21s均16s中位，99%<1min、>70%短边720，决定与长视频评测分布差异。

**p57：** ViTH14 630M、2.5B pairs×5epoch；224图→16×16patch，取4/8/16/24/31+final多层合7680dim。另8gatedselfattention总40blocks850M，不能把所有模型仍称630M。imagecrossattention每4LLM层后插，405B多约100B参数；405B-V不是纯405B总内存。6B pairs时最多4tile336；图token256是224预训而非336tile恒定。video≤64frames，pre16聚1、SFT64按32聚2；adapter0.6/4.6B文字称7B/70B但本家族8B，留笔误。PP每4self+1cross、imageencoder各stage复制。

**p58：** image平均2308token/text192依实际tile，非每图固定值；sequenceparallel+microbatch8缓异质，图像反向累积FP32防复用误差。初始视觉LR10×1e-4即.001，长训练plateau手调，不能说小规模recipe必平滑迁移。anneal重置optimizer/warm2e-5。video只训新增聚合/cross、16frames每4×448tile→1effectiveframe，B4096/text190/LR1e-4，不能把text190误作视频时长。

**p59：** SFT数据/recipe全读。可由纯文本LLM基于表格/文本生成QA后替成图，模型没直接看过图的生成teacher路径要解释。imageadapter热换成IT LM并冻结，只训encoder/adapter；超参sweep后topK权重平均，K靠evaluation选择。video训64frames按32聚2只更新video权重。偏好七级、人工编辑可选；合成negative人为改对象/数值，不代表全部负例天然都错。

**p60：** 剩余preference/visionRM/DPO/RS/QT全文。visionRM来自visionSFT+languageRM，冻结language部分；加batchreward平方类正则但“square averaged”是否mean(square)或square(mean)文字不完全明确，不编精确式。DPO reference每k步EMA是视觉改法，别移给文本3.1 DPO；k/EMA系数未给。RS正确末答可坏轨迹，低correctfraction题过滤+RM topK，可能偏易题；多正确答案保留。QT是DPO后小高质SFT，需要覆盖/earlystop。

**p61：** 表29所有split/CoT/OCR脚注完整。MMMU val900，AI2透明bbox协议，GeminiDocVQA外OCR，不能只比裸vision推理。QT checkpoint按benchmark选，需区分validation/最终test是否独立，报告此处没拆清。video正文说threebench实际后页four，不顺抄数量。

**p62：** 表30与四benchmark全文。PerceptionTest服务器test，NExTQA WUPS偏短词，TVQA val含字幕可受节目先验，ActivityNet GPT3.5评短答；不同metric不通称accuracy。64均采3min约每2.8s（文约3s）会漏短事件，不能等价完整视频采样。video只报8/70无405，不补造大模型。

**p63：** 图29caption与语音数据全文。研究speech支持34语言含中文，别与文本8语混为一处。15M小时无标注encoder，230K小时ASR34语，90K小时AST双向33↔英、片段≤60s；VAD>.7和PII描述不说明具体跨语漏检。TTS为专有管线+推理embedding，不为speech generation微调LM。

**p64：** dialogue60Kh ASR subset teacher文本回答+25KhVoicebox；TN55K样本有handcraftedrule序列，PM50Kh专业录音。Llama3-8B第16层embedding模拟空user下生成文本，TN/PM输入边界显式对齐。语音input采用80mel（不是Gemma4 raw40ms），stackstride4→40ms步距、24Conformer1B/d1536/FFN4096/kernel7/24heads；adapter100Mconv3stride2→80ms步距+rotaryTransformer d3072/FFN4096+linear。输出语音soft表示用两specialtoken夹住直接LM输入，与visioncross不同，步距增大是时间位置减少而非音频变短。

## p65—74：语音训练、结果、相关工作和致谢

**p65：** TN123按context读基数或逐位，LSTM tagger选择手工规则+Llamaembeddingcrossattention，不是LM直接吐音频。PM单向Transformer6heads、FFN864、双cross接linguistic及Llamaembedding，预测每phone logduration/logF0/logpower。ASR/AST只targetLID而不要求sourceLID，未见方向/混语有泛化空间但非保证。speechencoder与adapter训练，LM冻结，“trainedjointlywith”不等LM也更新。

**p66：** BEST-RQ mask32frames/2.5%起点概率，不能直接算mask总覆盖率2.5%（窗口会重合）。>60s随机6000mel帧；4×80=320投16，8192codewords×16codebooks，投影/codebook固定随机、只maskframes multi-softmax。500k步/2048utterance；SFT8B650k×512 LR1e-4、70B600k×768 LR4e-5。PM动态对齐固定phone lookahead/variableLMtokenlookahead、1Mupdate/B1024/max500phone/AdamW9e-4/warm3000cosine。各阶段计数不是独立音频总小时。

**p67：** 表31/32全读。中文日语韩语泰语用CER而其他WER，表名WORD不代表每语言同unit。WhisperFLEURS少Malayalam平均33语对Llama34，其他Whisper v2/v3分行不同。ASTCovost仅15/21语言，FLEURS33→English，BLEU不是语音自然度。MuToxadded/losttoxicity条件分母需查任务定义，不能将音频tox判为事实校准；Gemini空答无论可能ratelimit/过滤都算safe，保守比较但混入不可答机制。

**p68：** 图30caption、表33/34全文。英语AT<1而overall2.31/2.00，不扩成全21语均<1；LT只是相应classifier输出变化。TN以unicodecategory分词3rightcontext，非3个LLMtoken；+Llama90.7对无Llama3context73.6/full88。speechwaveform由专有acoustic模型+WaveRNN，未发布完整TTS配方。

**p69：** 表35与语言relatedwork完整。PM60/40与63.6/36.4两套人评，不报n/CI便不独立断言显著性。训练更久的小型改善推理成本，与teacher蒸馏是可组合的两路。稠密模型当时胜过若干MoE不证明稠密永久更优；闭源参数未知明确留未知。

**p70：** 多模态relatedwork及结论完整。组合式保留LM避免非speech退化，不能因此说jointmultimodal普遍无效。独立数据团队/人评隔离是组织降低污染的做法，不抹表15已发现污染。文献综述入口未计成引用原文已读。

**p71：** 结论末页发布意图全读，没有新增技术细节；研究愿景不作为已证实能力或当前版本事实。

**p72：** 全部core/contributor名单与划分规则（projectruntime≥2/3、≥1/5）文字读完，非训练用时/算力口径。

**p73：** contributor余项及致谢全文；人员重名不据此推断独立人数，没有新算法证据。

**p74：** 致谢续名单全文，后为参考文献，无额外未读技术附录。

## p75—92：参考条目实际阅读

本节逐页全部条目已读，以下记录可追溯知识入口及去重观察；仅条目阅读，未将其中外链逐篇标为full_text_read。

**p75：** SemDedup、Phi3、GQA、Flamingo、Falcon、榜单敏感性、MathQA、L-eval、错误学习、manyshotjailbreak、PyTorch2、VQA、MBPP、Qwen、CAI。GQA和Flamingo是架构入口；本轮不追加重复已由其他组读的工作。

**p76：** CAI条目续、Seamless、storage演讲、StableLM2、WorldSense、FreebaseQA、CyberSecEval1/2、Pythia、PiQA、translationese、annealing数据研究、VLM综述。存储演讲非单看标题已看视频。

**p77：** MinHash、ViP、memorization、diffusionextraction、MultiPL-E、PAIR、Codex、多语数学、PoT、Arena、BEST-RQ、QuAC、speechtextjoint、MAST、PaLM、FLAN、ARC。数据处理/随机量化/系统均有原始入口，但不扩张所有全文任务。

**p78：** GSMverifier、FLEURS、MuTox、InstructBLIP、MPT、DeepSeekCoderV2、BERT、mathskills、UniLM、ViT、DROP、rectifiedflow、hash、AudioChatLlama、Switch、RoCE。参考将speech引用与vision引用分开，避免模型家族混接。

**p79：** PAL、finetuningnewknowledge/hallucination、OpenLlama、EmuVideo、Gemini、ToRA、OLMo、Conformer、PromptTTS、answerorder、domainpretrain、EXAMS、ToxiGen、MMLU、MATH、Chinchilla开头。是否微调增加幻觉是另一实验问题，不从题名推定结论全适用。

**p80：** Chinchilla续、GPipe、Guard、非逐字泄漏风险、weightaveraging、Perceiver、文化偏差、AdvSQuAD、Mistral/Mixtral、FAISS、TriviaQA、fasttext、WaveRNN、NIH、TN。可以定位量化、缓存和数据章节前置原文，而不堆榜单。

**p81：** Kaplan、mem probing、RLHFsurvey、AI2D、prosody、Dynabench、Stack、MAWPS、activationrecomputation、AlexNet、PagedAttention、RACE、BFS pipeline、Voicebox、dedup、Pix2Struct、RSC。pipeline原始方法应另读才能做完整算法带读。

**p82：** GenAI infra、TVQA、BASE、common7Bmath、DataCompLM、VideoChat、branchtrainmerge、APIBank、GSMPlus、HELM、stepverifier、VideoLLaVA、RingAttention、LLaVA、EvalPlus、syntheticbestpractices。本报告CP是allgather，不因引用RingAttention而改称ring。

**p83：** alignmentdataselection、RoBERTa两条2019a/b同arxiv、Guard2、Instag、promptorder、WizardMath、VideoChatGPT、SelfRefine、evalvariance、video综述、weaklysupervised、VoxTLM、ChartQA、DocVQA、GrandTeton、OpenELM、ToolVerifier；RoBERTa应去重映射。

**p84：** augmentedLM/GAIA/calibration、OpenBookQA、word2vec、instructionreframing、OrcaMath、MAPElites、crosslingual、WebGPT、Megatron、scalableextraction、SpiritLM、NLLB、GPT4/simpleevals；链接不等调用API授权或本轮API执行。

**p85：** InstructGPT、SmaugDPOpositive、correction综述、Tectonic、LibriSpeech、QuALITY、iterativepreference、TALM、Gorilla、SSCD、Polyak、MLS、GlobalVoices、PerceptionTest、CLIP、Whisper。p65decoder-onlyPM引用Radford2021实为CLIP条目，疑引文错配，不用此条给PM架构背书。

**p86：** Whisper续、Gopher、DPO2023/2024重复、T5、ZeRO、SQuAD1/2、GPQA、ZeROOffload、MCQ选择、XSTest、CodeLlama、AudioPaLM。DPO两年条目并非两种不同算法。

**p87：** AudioPaLM续、Winogrande、RainbowTeam、DistilBERT、T0、SocialIQA、MT性别偏差、Toolformer、PPO、Seamless、ZeroSCROLLS、DeepSeekMath、原MoE。正文无采用GRPO证据，不能因引DeepSeekMath补上。

**p88：** MGSM、MegatronTP、污染方法、TextVQA、Arctic、diffusionreplication、Nexus、RoFormer、BBH、CommonsenseQA、配置管理、Chameleon、Gemma、CSAM识别报告、LaMDA。小型/多模态/系统各是相关资料，非Llama内部细节。

**p89：** OPUS、Llama1/2、process/outcomefeedback、Attention、MLCommons、维护集群、instructionhierarchy、VoxPopuli、Covost2、MCQ合理性、名字偏差、MathShepherd、VioLA、NaturalInstructions、MMLUPro。过程RM与结果RM应从数据/监督对象区分。

**p90：** bilateral matching、ICLconsistency、FLAN、emergence、CoT、Magicoder、selfcorrect、CCNet、modelsoups、streamTTS、Conic10K、WUPS、Grok、Florence2、SmoothQuant、NExTQA、MCTSpreference、longcontextscale、CLIPdata。FP8动态rowwise不能把SmoothQuant引用自动视为具体相同kernel实现。

**p91：** BFCL、setofmark、MMReAct、ReAct、mPLUGOwl、MetaMath、ActivityNetQA、MAmmoTH/MMMU/MAmmoTH2、STaR、VideoLlama、InfiniteBench、jointquant/pruning、PAWS、LLMsurvey、FSDP、videoLLM、calibratebeforeuse开头。caption与benchmark名字同一不保证协议一致。

**p92：** calibratebeforeuse续、MCQnonrobust、AGIEval、LIMA、IFEval、expertchoicerouting、MiniGPT4全部，报告至此结束，无额外数学附录。

## 图表视觉复核（2026-09-20）

实际打开物理页 2–4、7–13、15、17–18、21、26–27、29–45、47、50–55、61–63、67–69 的 PNG，覆盖全部图1–30、表1–35。p26/p27另放大裁剪检查完整代码/表格；p21整页文字与代码可读，额外裁剪仅生成未打开，不另计阅读。以下补充不能只靠抽取文字判断的内容。

- 图1–6/表1–6：坐标、单位、模型规模、并行设置与本文前半笔记一致。p13表5硬件/软件故障项目的148、30.1确是原图，不擅改以配合总数；p15最终退火40M原图确认，不自动改成40B。图7显示RM用于拒绝采样、偏好同时用于RM/DPO，不能画成所有SFT数据都先过RM的单一漏斗。
- 图8（p21）Python/PHP例子静态读完：Python split()与PHP explode单空格对重复空白的处理并不相同；示例说明翻译数据构造，不等于所有输入下已证明等价。图9 C#楼梯数组变两个状态省空间，但n的合同与整数溢出仍需单独约定。未执行这些上游片段。
- 图10（p26）购物算例全读：17.75原购物项加2.49，乘30再乘1.032得626.6304，显示626.63正确。这是用户指定的算式，不是我们检索商品价格或预测通胀。图11（p27）77行谷物数据例子全读：X=sugars/y=rating，同一X,y的model.score是训练集拟合R²（显示0.5771055866609012），不是held-out预测精度，更不证明糖分因果效应；本轮未拿到该CSV重跑。
- 图12及表7–14：few-shot、CoT、不同任务指标脚注确实存在，不将所有数字视为同一协议。图13（p32）对“标签稳健”的概括要收窄：原ABCD下405B约85，换$ & # @后405B约64、70B约69，出现排名反转；这些是目读近似数，图无精确柱标签。另一组标签实际图为AADD/BBCC，与正文写AABB/CCDD有差异。图14顺序/提示格式的变化较小，不代表任意符号也稳健。排列示意中CD互换和实际显示ABCD的错配保留。
- 表15–22及图15–16：p36 AP 100±0确为Wald式展示，不代表总体成功概率确定为1。En.QA 405B30.5低于70B36.7、APIBank表差0.3与文字0.6确实不一致。图16的文字代码/绘图/文件处理各自win-tie-loss是51.6/14.1/34.3、54.7/14.2/31.1、22.9/12.9/64.2，分别解释任务，不能只取第一列概括全部工具能力。
- 图17（p41）人评明确不画tie；胜负百分数不加至100，绝非条件于非平局后重新归一化。例如对GPT4o英语22.1胜24.8负。图18（p43）点对应数据配比，8B/70B曲线展示VR与FRR取舍，图没给每点完整配方。图19–21同时画system/model，不能把接Guard系统与裸模型比较称模型本体进步；缺失的many-shot FRR来自未构建borderline集。图22/23风险评估热图读全部行列与刻度；只教评估设计，不搬运危险提示内容。
- 表23–28：表24是可发现逐字记忆的特定抽样比例，不是训练数据所有信息泄漏概率。表25/26数为相对变化；英语FRR +102%并非多102个百分点。表26上标14在p51无脚注，下一页直接15；不得补猜。表27 int8的precision/recall/F1/FPR四列与语言/工具行区分，量化有轻微改变不是严格不变。
- 图24–27（p52–54）：4096输入/256输出及微批设置限制吞吐结论。FP8图27注明“Throughput 2X because FP8 fits in one node”，需计同资源预算可放更多副本的因素，不能把该线直接称一份模型的原始吞吐翻倍。图25行缩放展示的权重方向依乘法布局而定；图26是10万回答的RM分布，不等于完整人工质量保证。
- 图28（p55）：图像每4层交叉注意力，视频另有聚合与每3层接入，语音接embedding路径；颜色标记训练阶段，图中未呈现所有实现细节。表29（p61）对照含external OCR脚注；表30（p62）不同视频任务指标/输入字幕不同，70B TVQA87.9不代表所有视频任务优于对手。
- 图29（p63）语音接口含TN、prosody、synthesizer，不是语言模型直接输出波形。表31（p67）标题WER但中日韩泰按正文CER、Whisper FLEURS 33语与本模型34语平均区别要保留；表32 CoVoST2只15语。图30（p68）三段多语对话全部目读，属于选例而非成功率，中文旅行/食物事实未经独立核实，不作为课程知识来源。表33空响应按安全处理影响比较；表34右看3个TN token+LLM表示优于不带表示的双向基线是此模型/数据条件。表35偏好60/40与63.6/36.4并未提供本表独立置信区间。

## 后续来源范围

这份92页报告已完整阅读；引用条目所链接的其他论文/视频未因列名而计入已读。Llama3官方代码、3.0/3.1/3.2/3.3版本卡及Llama4核心实现另行阅读，不用本报告代替。图像/语音研究模型与后续正式3.2权重的对应关系必须依卡及源码确认。
