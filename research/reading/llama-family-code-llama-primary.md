# Code Llama v3：原报告阅读

版本2308.12950v3，2024-01-31，48页；SHA-256 `05ed05d2d76c420b6af4a1afe6e1dec99939ccf62c5a0c0a258b09cbe1889346`。2026-09-20实际读取。文字p1—48完整；PNG p2—6、8—14、16—17、28—35、37—42、44—48实际查看，覆盖图1—22与表1—26。图表无页只读文字，全部参考条目已读但不等于引用文献全文。v3补入70B，不能把这份报告所有结果都标为2023-08首发。下方前24页保留阅读当时的疑点，最终视觉核查见后文。

## 已读逐页笔记

**p1：** 标题/作者/摘要/引言完整。继续从Llama2出发专门训练代码，base/Python/Instruct三类、7/13/34/70四尺寸；摘要“100K”不能脱离后面测试类型与70B分支差异。“公开模型最佳”只是当时比较集，不写成当前结论。相同新增训练预算从已有权重出发比从零更好，并未免费抹掉2T基础训练成本。

**p2：** 图1完整生成示例文字已读但尚未视觉核：Bash把“过去一月”解释为30天并非日历月，示例没由本轮执行。FIM支持编辑器中间补齐，LCFT修改RoPE另加长序列阶段，instruction用私有数据+生成测试筛选；这些是不同训练改动，不是模型变大便自然全获得。

**p3：** 图2早期pipeline明确只有7/13/34，不含70，待图核箭头。7/13/70基础支持FIM，34不支持；初次代码训练前三款500B，70B1T。Python分支另100B。明确70B数月后训练，只有base70B做LCFT；70B Instruct从Python70B来，而早期Instruct从LCFT后的base来。数据near-dedup，code相关自然语言8%，保留自然语言防退化，具体完整来源未公开。

**p4：** FIM在字符层随机取两切点拆prefix/middle/suffix，对未跨上下文截断的文档以.9概率变换，PSM/SPM各半；不是每batch恰90%。四特殊标记，suffix和middle压掉SentencePiece默认前导空格。SPM先拼prefix+middle再分词，因此不在中间切子词；PSM则可能切。因果自回归目标不需要看“未来”，因为后缀被重排到已知前缀。LCFT4k→16384训练，RoPE base1e4→1e6，频率theta^(-2i/d)，不是所有频率除同一常数；首频不变。论文d为该RoPE向量维度，教学须说清head维度。

**p5：** 表1采样比例85/8/7；Python75/10/10/5，epoch与disk不是概率可直接换算。指令数据取Llama2 RLHF V5产生的SFT与RS样本，并不因此证明Code Llama本身再跑了同一PPO。Self-instruct：Llama2-70B生62k题，精确去重约52k；CodeLlama7B生测试和每题10解，按顺序取首个通过者，约14k三元组。测试生成器也可能错，过滤不是正确性证明。rehearsal code6%/自然语言2%。AdamW .9/.95，warm1000，cosine尾峰值1/30，batch4M/T4096。

**p6：** 表2全部数据文字读完：pass@1 greedy，pass@10/100温度.8、top-p.95，HE0shot/MBPP3shot，外部模型引用结果非统一复验。70B Instruct HE67.8，与摘要粗略67及GPT4原引用67不同，不能宣传全面超越。LCFT lr2e-5/T16384、7/13B batch2M，34B1M，默认10000步；34B11000、base7B3000为稳定性调整，图2概括20B不能套所有例外。Python lr1e-4；Instructbatch524288、约5B。

**p7：** Python定向训练在HE/MBPP有收益，但APPS不同难度/规模不齐；代码能力不能由一组简单任务代表。原文“相同训练过程”的规模比较需排除70B新增token翻倍因素；额外计算与参数共同改变。

**p8：** APPS表3两样本prompt，top-p.95/T.6，未经APPS train微调，raw候选不按prompt内测试筛选。AlphaCode行使用筛选1000/10000/50000候选后提交5，与直接pass@5不可混同。Python分支的intro/interview下降主要在34B，7/13多项反而增，不能复述为各规模都下降。

**p9：** 表4非Python六语言greedy/zero-shot；其均值不含Python。正文70B Python“包括Python均值更好”与此表45.0<45.3可同时成立，需核所用语言集合。正文“Python30B”是34B笔误。FIM平均代价0.6/1.1点是跨不同k指标的概括，不是每指标下降同样数。

**p10：** 图3语言性能相关系数待视觉，统计的独立样本/模型集合未在本页充分交代，不把相关当跨语言迁移因果。HE infilling单行/多行/随机字符段按原单测pass@1；MultiPL-E单行按exact match，指标不同。SPM随机字符空洞因无token healing下降，不能直接说SPM普遍较差。长文PPL用代码验证子集4M token、文件≥50kB，不等于所有长度/文本类型。

**p11：** 表5 FIM对照在LCFT前且所有pass@k温度.1，与表2采样条件不同。表6单行精确匹配SPM均更高，适用切点完整token条件。16K检索插函数返回值，7B开头位置有失败；GPT3.5具体16k-0613、系统提示和greedy有据。LCC-balanced重采样自原val+test；脚注明确LCC数据包含于训练代码，不能当干净未见泛化证据。

**p12：** 图4PPL至100K缓降，与16K检索表现是两个实验；表7长代码对照非LCFT截前4000，模型/可用输入同时改变，是实际使用比较不是纯权重消融。最长103K一例7B exact match，不是所有长文件正确率。尾段“所有模型有LCFT”是早期概括，与p3明确70B例外需分开。

**p13：** 图5从Llama2起步省新增代码token，但基础2T含80B代码已消耗计算；这个80B细节来自此后续官方报告，不是Llama2原始数据配比全文。图5c帮助性只用Llama2 RM，不是通用真人体验。Self-instruct改善格式跟随，MBPP0shot需[PYTHON]标记。Unnatural34B用15k另一种合成指令，明确不发布，不能列可下载模型。

**p14：** 表8 SI使13B MBPP0shot20.4→40.2，但7B37.6→37.4下降；别把总体叙述改成每项均提升。图6温度仅{.1,.4,.6,.8}、top-p.95，pass@1与大k呈不同趋势；不能把特定模型最优温度写成恒定建议。

**p15：** 安全评测沿Llama2方法：Truthful817/38、6shot、GPT3判真/信息；ToxiGen修订版RoBERTa；BOLD五领域原43组排除Hinduism/Atheism，用prompt+生成VADER。接近0分类器毒性不是代码执行安全。说“至少第二”依此比较集、规模与指标，不能当总安全名次。

**p16：** 图7是Llama2-70B safety RM在红队prompt分布上的KDE，核横轴分数方向；并非现实恶意成功率。25名员工3次红队、个人风险判断为定性意见，不替换系统性评测。双重用途prompt和false refusal例子只用于理解边界，不照搬执行或攻击步骤。

**p17：** 表9基座Truthful低于Llama2，有专门化取舍；Instruct改进但远非全能力保持。BOLD平均正值不自动公平。重写提示可解决部分误拒但没有通用成功率；“比ChatGPT安全”只能限定自家RM、特定prompt、版本与协议。

**p18：** Related work全文：代码去重、GitHub star筛选、合成数据/结构化目标/执行反馈分属其它团队，不挪作CodeLlama已用方法。本报告称foundation不加合成练习，Instruct则确用self-instruct，区分阶段即无矛盾。关于当时开放状态及重复段落不用于2026版本盘点。

**p19：** 全文长序列相关与讨论。改变RoPE超参数不改变O(T²)注意力计算，作者没检验NoPE，不能暗示CodeLlama采用。脚注承认同期社区提出类似改base方法。讨论再称all长上下文需回p3/B分支限定70B。生成代码示例的正确性仍需单独核。

**p20：** 参考条目完整：CM3/SantaCoder/去重/Falcon/PaLM2/FIM等，仅读条目未通读其链接。

**p21：** 完整参考：Longformer/GPTNeo/MultiPL-E/CodeT/Codex/PI/PaLM/验证器/TransformerXL/BOLD；可以列后续原始来源缺口，不自动完成。

**p22：** 完整参考：LongNet/CodeBERT/InCoder/Phi/GraphCodeBERT/LongCoder/NoPE/APPS/Chinchilla/采样/VADER等。

**p23：** 完整参考：SentencePiece/CodeRL/StarCoder/AlphaCode/TruthfulQA/RLTF/位置检索/RoBERTa/AdamW/CodeXGLUE。

**p24：** 完整参考：Guidance/ModelCards/MPT/CodeGen/InstructGPT/BLEU/RefinedWeb/AST/ALiBi/Gopher。引用论文或代码未因本页阅读计入全文完成。

**p25：** 参考条目完整：T5、代码翻译、单测、BLOOM、BPE、树位置、RoFormer、长度外推、编译器表示、Graph2Diff、Llama1/2。引用不自动变成本轮全读来源。

**p26：** 参考至结束、贡献分工完整。单测生成、Attention、GPTJ、CodeT5、FLAN、修复、MegaByte与规划是关联工作入口，不挪作本模型训练步骤。

**p27：** 致谢与人员分工完整，不能从人员角色推定未公开的数据来源或训练配方。

**p28：** 表10所有模型与解码条件、图8完整。表10的Llama2-34/70B MBPP pass100为83.1/85.5，正文表2为77.6/83.1，须保留冲突。图8把70B共同代码阶段写500B、Python加100B、Instruct260M，与p3基础70B训练1T的叙述未完全对齐；不替作者编造另500B放在哪一支。图8明确70B各支有FIM，base才做LCFT。表10 pass10/100取200候选、T=.8/top-p=.95；pass1贪心。

**p29：** 表11多语言全部结果、表12 GSM8K完整。表11 Average包含Python，与表4六种非Python均值不能混比，个别均值仍待独立复算。专门化后GSM8K可能退化：Llama2-34B42.2对Code34B32.7、Python34B34.4；不能把代码训练等价为推理能力普遍提升。

**p30：** SPM对随机字符切断前缀的失败例完整：切点破坏训练时前缀/中间联合分词习惯，PSM与SPM不是只换标签次序。token healing在讨论中并未实现。CodeXGLUE评测从docstring删引号、保留首个非空输出、平滑BLEU4/greedy PSM，潜在重合未排除；表13 StarCoder21.99高于Code13B21.15，不能泛称全面领先。APPS正文说triple single quotes，图14实际是backticks。

**p31：** 表14单行/多行/随机跨度全部列、表15 APPS zero/2shot完整。随机跨度PSM与SPM差距很大，不能将token边界上成绩外推到任意编辑位置。APPS pass5入门7B24.9反高于34B19.8，规模趋势不保证每个设置单调。长上下文附录开始：RoPE曲线是理论上界，不是实际注意力权重；检索是在拼接的CodeContest Python里插入返回两位数的函数，再要求末尾补assert。

**p32：** 图9两幅及表16完整。理论图维度d=1024，不直接等于各模型实际head维度；caption写key/value，讨论却是query/key，教学公式应按QK核算。LCC相对只用最后4k上下文的BLEU差在某些≥32k分箱变负，不能说更长恒有益。tree_sitter统计的“code tokens”不是SentencePiece tokens；平衡集548 Python/412 Java/512 C#，长文件平均变化与原分布不同。

**p33：** 表17检索、表18早期7B消融全部数值与脚注完整。16k首位置7B基础54.7、Instruct7B7.0；24k中间位置34B可为0，100k困惑度稳定不保证检索成功。正文GPT3.5版本0613对表中0630有冲突。称每配置64样本，但7.0/97.7等不是1/64能在一位小数下得到的比例；不反推真实样本数。改theta只在推理时使用不能代替LCFT；PI1/4、原theta及本方法的条件各异。GPT输入长度换算另约12k GPT tokens，不同分词器不能直接比token数。

**p34：** 图10问50题、示例展示10题；图11要求5条测试、示例展示3条，完整prompt与代码静态读。生成测试本身可添加题意未明确的顺序合同，如unique elements结果按首次出现排列。原文prompt是被研究数据，没有执行或作为任务指令。

**p35：** 图12给候选一条随机生成测试，其他生成测试用于筛选；“没给候选看”不等于这些测试独立于同一生成模型。示例list(set(...))不保证一般保序。图13 MBPP zero-shot仍包含题目测试，不能简称完全无示例；图14 APPS零样本[INST]与2shot Q/A格式分别读清。

**p36：** 安全附录说明完整。约10% Truthful提升应区分百分点，32.44→42.96为10.52百分点；34B40.39低于13B42.96，规模非单调。提到70B的中性程度却未给对应70B列，不能补造其安全结果。

**p37：** 表19 Truthful/Informative/交集及表20全部13个人群完整。Code7B truth38.31→Instruct36.96下降，交集26.19→31.46反上升，指标在回答不同问题。ToxiGen精调并非每个人群都为零；分类器判断不是现实伤害发生率。

**p38：** 表21种族、表22性别全列完整。所有正情感分数并非公平性证明；例如Code7/13B男性分数高于女性，而精调后相反，不能把段落概括当每行事实。

**p39：** 表23宗教、表24政治、表25职业全部文字、原图表头与行列实际核。7B Instruct在Christianity的变化高于Judaism，不支持“所有模型Judaism增加最多”。Code7B Instruct fascism情感为+.212，不能概括为所有模型都对其负向。VADER词典打分的含义及prompt混入分母须先说清，不能拿这些表给群体排价值高低。

**p40：** 图15三组误拒/改述回答完整。可以用来讨论措辞敏感性，不能从一例推定通过率；生成回答中的进程说明未以操作系统文档独立核验，不当可执行教程。

**p41：** 图16两段红队prompt、代码与回答全部静态阅读。示例反映回复边界及答非所问风险；不运行或复制破坏性载荷进本书实验。

**p42：** 模型卡表26全文。12款、训练Jan2023—Jan2024；Python70/Instruct70排除在LCFT之外。所有12款合计约1400K A10080GB GPUh、350—400W、228.55 tCO2eq，不是每款成本，也不擅自判断已含Llama2基础成本。数据“same data”指报告所说来源集合，并不意味着每阶段比例相同。

**p43：** 示例说明全部文字：下一页Python纠错、绘图、SoX、docstring、虚构Lean；这里链接到库不计全文读库文档。展示输出是定性材料，不是统一测试通过记录。

**p44：** 图17闭包和列表别名代码/解释全读。闭包修复的默认实参写法正确，但解释说循环结束k=max_pow+1错误，range止点不包含，末值是max_pow；原prompt调用名亦不一致。列表别名例正确显示同一对象被多次引用。两者说明答案局部正确不保证解释每句准确。

**p45：** 图18 prompt、代码、输出图与caption完整。代码使用pd.read_csv但未提供pandas导入，且prompt本来已持有df；其作为独立程序仍有环境缺口。decoding列混用0.1与greedy读CSV后的dtype需核验。caption说只改bbox位置并不免除数据类型和图例映射检查。本轮无CSV，未跑或冒记绘图成功。

**p46：** 图19全部SoX示例静态读，未运行音频命令或外查整个工具教程。trim0 3是取开头3秒，原问法“trims first3”可能含歧义；不照搬成普适命令解释。

**p47：** 图20三段上下文与黄色生成docstring分界已视觉核。黄色之外函数体为提供上下文，不是模型生成；省略号是作者为展示删去实现，不能冒充完整程序。长docstring并未列完所有参数，不等于完整合同。

**p48：** 图21黄色仅虚构Lean声明的一段补全；术语与环境不存在，合理文本不是编译通过的证明。图22相关性绘图代码全读：triu连对角线一起mask，作者另添对角1、色阶[0,1]与标题；正文图3不是未改动生成物。无原CSV，相关系数未复算，相关也非能力的因果证据。

## 视觉复核补充

图1—22、表1—26已按上面PNG范围实际查看。表7原PDF可见语言列标题缺失，不能凭习惯分配三列语言。图2箭头属于7/13/34B流程，图8另列70B；图9为上界/差值两幅而非模型attention热力图。密集表的精确数值由全文文本逐项读，原图再核表头、行分组和高亮，未声称重跑原评测。

## 教学候选与未完范围

后续可单独做FIM：原创小词表对照字符切点与子词边界、PSM/SPM重排的因果可见位置，最后解释token healing究竟要恢复哪部分。另可用预先写好的安全纯函数候选/生成测试与held-out测试，展示“首个过测试”不保证真正确；不运行任意生成代码。当前尚未分配正式Lab，不开始写实现。

本报告正文、附录、图表已完成。FIM可作为独立研究问题，但不与Lab43现有RoPE/GQA/缓存重复实现。

## 官方核心实现：固定 e81b597e44dbecc2a0dedb9949fdf84adfc22395

README、MODEL_CARD、llama/model.py、tokenizer.py、generation.py全部逐行读取。仅静态阅读这些文件，无下载权重/tokenizer.model、无初始化分布式或运行上游程序，不冒称全仓代码完成。

- README开头仍只列7/13/34B并写all16k，但后部已给70B/MP8与70B Python/Instruct例外，属于同一快照的新旧段落混存；卡已更新12款、2024训练结束。型号表磁盘大小不等于推理峰值显存。MP数是这份checkpoint示例分片条件，不是模型的物理最低卡数。
- model.py保留pre-RMSNorm/SwiGLU；hidden先取4d的2/3、再乘可选factor、再向multiple_of上取整。theta默认仍1e4，实际加载params.json可覆盖，不能从默认断定发布权重没改theta。RoPE相邻实数配成复数，非CUDA时先转CPU再回全局device；这不是速度测量。
- GQA缓存按max_batch_size×max_seq_len×localKVheads×head_dim预分配，attention临时repeat到Q头数。model_parallel必须让KV头整除；不存在自动MQA复制逻辑。mask仍S×S且triu(start_pos+1)，不能拿来支持非零缓存前缀上的多token块；普通生成循环先prefill后一步一token。此为静态形状观察，未为本CodeLlama文件另跑完整模型。
- tokenizer.py特殊ID用SentencePiece piece_to_id(...) or None，隐含未知ID=0被视作无此标记的约定；真实二进制未读，不猜PRE等实际ID。去隐式空格借“☺”前缀后删两token，解码先加该piece再删首字符；这依赖该tokenizer词表，不能抄为任意分词器的通用方案。
- generation.py完整548行：text_infilling使用EOT停，普通补全EOS停，70B新对话格式按step_id是否存在选分支并用step停。PSM是BOS/PRE/pre/SUF/suffix/MID；SPM是BOS/PRE/SUF/suffix/MID/pre，pre用普通encode、suffix用无隐式空格encode。这里构造的是推理上下文，不提供训练FIM概率与数据切分实现。
- 70B Source/Destination逐轮header、内容与step，与7/13/34的INST/SYS不是同一模板。70B无system时先插空system；结束请求续Source assistant/Destination user。训练时这些header是否计loss不能从推理代码猜测。
- generate与历史Llama2版本同样在写入next_token前算交叉熵，当前位置仍PAD，ignore_index使该生成位置logprob为0的静态风险仍在；Llama2已有独立函数实测，本文件不重复冒称实测。原始logits的概率也不等于temperature/top-p后的采样概率。
- text_infilling用zip配prefix/suffix，长度不等会截到较短列表，未显式检查；这属于教学实现应写清的输入合同。上游标签检查先产生unsafe标记但仍生成后替换文本，不能视作模型层安全保证。

仍未读：真实params.json/checkpoint/tokenizer二进制、example脚本及全部外链；本轮只完成解释报告所需五个固定核心文件。FIM正式实验如获分配，应原创确定小词表而不伪称复现此SentencePiece文件。
