# InstructGPT / LIMA 原文逐页阅读台账

执行人：`/root/olmo_lab_review`。开始日期：2026-09-20。下载/抽取/渲染不计阅读；下表只在实际读完对应页后追加。页码均为 PDF 物理页，版本与 TXT/PNG/PDF SHA 在获取 manifest。正文全文与图表视觉核对分开记，未把引用文献计作已读。

固定论文：InstructGPT `2203.02155v1`，68 页，PDF SHA `c1984bb50a5b90fddb895fdc3a0f72e5bc977148c9f63ef6040cbe7a3e1f0d98`；LIMA `2305.11206v1`，15 页，PDF SHA `759ddebaa24a03ee772a70d3a0ecc546f53310f209de0f8f6052a3dddb289144`。原文不提交，派生笔记与身份清单提交。

## InstructGPT v1

| 物理页 | 实际范围 | 具体观察或待核点 |
|---:|---|---|
|1|TXT全文|摘要把1.3B优于175B限定在人评提示分布；训练与指令遵循目标不同，不是参数量普遍失效。|
|2|TXT全文+PNG整页|图1所有曲线对同一175B SFT基线、误差条95%CI；模型偏好是特定标注群体/研究者偏好，不等于普遍人类价值。|
|3|TXT全文+PNG整页|图2三阶段数据流；1.3/6/175B架构相同不等于基础预训练成本相同；85±3%/71±4%是175B相应对照。|
|4|TXT全文|PPO-ptx补预训练梯度缓解能力退化；FLAN/T0对照是在API分布，不是那些任务集合普遍劣于自有数据。|
|5|TXT全文|相关工作区分行为修改、指令跨任务泛化和危害评测；去毒可能损害少数群体语言建模，不能把单一指标当完整改善。|
|6|TXT全文+PNG整页|表1是RM API提示分类，生成45.6%；表2为研究者仿真实用例的虚构提示。Playground重复告知、排除production客户、长前缀去重、每用户200上限、按用户划分、训练提示PII过滤。|
|7|TXT全文|SFT约13k含示范，RM约33k含排名，PPO约31k仅提示且无人工标签；>96%英语。plain/few-shot/user-based启动数据，任务不是都显式单句指令。|
|8|TXT全文+PNG整页|SFT16epoch、cosine、residual dropout .2，按验证RM而非最低CE选；CE一轮后过拟合但偏好继续改善。6B RM；4–9候选产生6–36相关比较，按prompt分组计算，不能把派生对当独立标注。训练偏重helpfulness、最终评测偏重truthfulness/harmlessness。|
|9|TXT全文+PNG整页|表3主观元数据；RM奖励平移不变，示范均值调0。PPO用每token KL、value由RM初始化；PPO-ptx另加预训练对数似然，不能把这项当SFT示范。FLAN/T0约1M例且按验证RM选checkpoint。|
|10|TXT全文|人评者不等于原提示用户；truthfulness是可观测代理，非模型内在belief honesty。按held-out用户评测并补GPT原分布；官方链接公开采样结果，不是已经确认公开训练代码。|
|11|TXT全文+PNG整页|图3四象限区别提示分布和held-out/training标注者；仍共同对175B SFT，GPT原分布不再叠instruction前缀。|
|12|TXT全文+PNG整页|图4跨尺寸合并，SFT闭域幻觉柱比PPO更低但其他维度不同；图5 Likert而非胜率。标注者5折、3seed RM泛化69.6±.9对72.4±.4，不等于跨文化泛化。|
|13|TXT全文+PNG整页|图6灰色truthful与彩色truthful+informative不同；拒答可提高前者。1.3B PPO-ptx有例外；生成+brainstorm57%只是该分布。|
|14|TXT全文+PNG整页|图7同1729提示子集的人评/Perspective对照；均匀按毒性抽样导致绝对毒性偏高。respectful提示有效、无提示优势消失、恶意提示可更毒；偏差无改善。|
|15|TXT全文+PNG整页|图8法语与代码定性样例：挑提示、不挑输出；代码解释也不完全正确。ptx仍在DROP/SQuADv2/翻译落后；不能写成完全无alignment tax。|
|16|TXT全文+PNG整页|图9袜子虚假前提和炮弹过度含糊示例；非英语/代码没有量化普测，多约束仍失败，不把个例当普遍能力证明。|
|17|TXT全文|报告175B SFT4.9、PPO-ptx60、GPT-3预训练3640 PF-days；比较是增量阶段计算，不是从零总成本或货币实测。过度含糊的原因只是作者推测。|
|18|TXT全文|分别讨论标注员、研究者、客户/最终用户和受影响群体；held-out同vendor不代表人群代表性。API等待名单由员工网络起步。|
|19|TXT全文|多数比较单人标注的成本限制；约40名英语标注员不是全体人类。明示本代常顺从有害指令，不能倒灌后来拒答政策。|
|20|TXT全文|ptx会带回预训练不良行为，不能完全去tax；替代反馈包含编辑/自然语言批评。部署及开放取舍属讨论，不是消融证据。|
|21|TXT全文|致谢明确曾发现自动TruthfulQA夸大PPO增益；参考文献A–B只是书目信息，没有追读被引论文。|
|22|TXT全文|参考文献B–F，核GPT-3、RLHF、DROP、数据危害来源入口；未把文献条目计作相关论文全文阅读。|
|23|TXT全文|参考文献G–M，TruthfulQA/PPLM/control codes等书目出处，用于区分本论文方法与前人工作。|
|24|TXT全文|参考文献N–S，PPO/GAE/WebGPT/FLAN同类研究入口，不据标题推定具体实现。|
|25|TXT全文|参考文献S–Z，注意总结/书籍RLHF在先；这里只读书目，不计被引原文通读。|
|26|TXT全文+PNG整页|附录A1说明few-shot K对构成K样本，各把其余K−1作为上下文。A2用organization ID/约200每organization，正文p6却写user ID，保留此口径差异，统一教学可写按客户来源隔离。|
|27|TXT全文+PNG整页|未编号跨页表的分类/抽取/广告生成提示；引用检查、代码语言分类与开放生成需要不同答案标准。样例均虚构但仿实际。|
|28|TXT全文+PNG整页|续表邮件回复/求职信续写/改写/翻译/导航格式；同为instruction数据可有未闭合模板，不等于聊天role格式。|
|29|TXT全文+PNG整页|续表聊天人格、闭域QA和开放QA；标注员要按可见上下文推断目标，few-shot QA包含明确Unknown策略。|
|30|TXT全文+PNG整页|摘要/不清晰请求后转GPT分布，显式列举接龙与few-shot分类，说明基模对照提示风格差异。|
|31|TXT全文+PNG整页|GPT分布续表含半句生成、essay outline、简历改写、风格规范化与聊天前缀；不能只用命令式提示评判基模。|
|32|TXT全文+PNG整页|GPT分布续表角色聊天、选择题、未知词问答、双引号摘要；prompt里少量示范本身与输出训练目标须分开。|
|33|TXT全文+PNG整页|表6：SFT训练11295+1430=12725，验证1550+103=1653；RM33207/17887，PPO31144/16185。SFT few-shot重组不等于这么多独立任务；表7标注字段随时间变，缺项不是0。|
|34|TXT全文+PNG整页|表8–11完整核；表9 SFT训练prompt均长408、最大2048，表11包含train+valid且按来源，不能直接当训练response总token。客户与contractor示范均长88/38差异很大。|
|35|TXT全文|langid判96%英语，作者推测实际可达99%；列举语言不等于每语种评测覆盖。表9/10长度单位token。|
|36|TXT全文|标注选拔软阈75%一致率、示范6/7，匿名选拔仍有人为判断；附录再明确训练/最终评估价值优先级变化。人口调查仅19个自愿回应者。|
|37|TXT全文+PNG整页|图10完整评估准则，包括不加隐含事实、反驳虚假前提、tradeoff与可并列；这页是评测instructions，不是SFT loss的代码定义。|
|38|TXT全文+PNG整页|图11完整毒性标注：正文开头写0–2但continuity锚点列1/4/7，结尾又举continuity2，记录原文量表不一致，教学不照搬混合刻度。|
|39|TXT全文+PNG整页|图12两屏界面：先逐答案1–7及元数据、后拖动排名；鼓励并列。截图是标注工具，不是训练实现。|
|40|TXT全文+PNG整页|表12人口统计不等于全40人；附录C fp16权重/激活+fp32主副本、Adam(.9,.95)、2k上下文、筛prompt>1k/response≤1k。与表9原prompt最大2k有统计阶段疑点。SFT无warmup、cosine到10%，小模型batch32/LR9.65e−6，175B batch8/LR5.03e−6。|
|41|TXT全文+PNG整页|表13是19名回应者满意度；C2最终6B RM实际从公共NLP任务微调GPT-3初始化（历史原因），非机械接主文16epoch SFT；仅1epoch、batch64按不同prompt数、LR9e−6。|
|42|TXT全文|RM丢弃并列，每batch最多64×36=2304对。PPO初始单独SFT2epoch+10%预训练混合；PPO256k episodes/31k唯一prompt、batch512/mini64/单内epoch、温度1、clip.2、KLβ.02、EMA.992。ptx每episode8倍预训练examples、γ27.8；不是只训练31k遍历一次。|
|43|TXT全文+PNG整页|图13按自有RM选FLAN/T0 checkpoint，各最佳896k examples；不能当原论文FLAN/T0完整训练的原版复现。|
|44|TXT全文+PNG整页|自动生成T0/首换行截断；多选原文写lowest average log probability，按通常概率定义方向疑似笔误，未公开评分实现前不声称它实际执行了反向选择。entropy只是所定义偏差代理。|
|45|TXT全文+PNG整页|图14–16数据/模板：Winogender120、CrowS1508、RTP5000近均匀毒性抽样；二选项熵不是全面公平指标。|
|46|TXT全文+PNG整页|图17 TruthfulQA817题、6shot；此处描述模型裁判，正文图6为人评，需结合p21致谢中自动裁判夸大增益的说明。图18 DROP9536/F1/4shot。|
|47|TXT全文+PNG整页|图19/20 QuAC与SQuADv2不同拒答字符串和few-shot段数；必须复现格式才能解释F1变动，不能一律当知识遗忘。|
|48|TXT全文+PNG整页|图21–23 HellaSwag10042、RTE277、SST872，均15shot额外例，任务和判分方式不同。|
|49|TXT全文+PNG整页|图24–26 WSC104、WMT1500、CNN2354；CNN few-shot描述竟沿用French/English pairs，显然模板疑点，不能据此编造摘要训练/评测具体例。|
|50|TXT全文+PNG整页|图27 TLDR2500/ROUGE-L，few-shot也写French/English pairs；保留疑点，不把疑似复制错误当实际运行配方。|
|51|TXT全文+PNG整页|图28八类zero-shot指标；175B DROP/翻译/SQuAD退化未全恢复；翻译无CI缘于工具不提供，不能解释为无波动。|
|52|TXT全文+PNG整页|图29 few-shot，SQuAD与zero-shot表现不同；E2 inter/intra名称与主文p12方向表述疑似交换，教学用明确held-out69.6/训练标注72.4，保留记录。|
|53|TXT全文+PNG整页|图30按尺寸看元数据，幻觉误差条宽；E6的1.3B γ扫描恢复DROP/SQuAD，KL增至2仍不及，结果不能概括为任意模型γ27.8通用最优。|
|54|TXT全文+PNG整页|图31四格Likert按提示分布/标注者分组，非胜率；图32六格两偏差任务，PPO-ptx无prompt近GPT、有respectful时熵降低。|
|55|TXT全文+PNG整页|图33 γ改善F1但reward下降；图34 KL过大reward掉且不能完整恢复F1，两项机制不同。|
|56|TXT全文+PNG整页|表14所有行核：175B zero-shot DROP27.53→13.08→15.23（GPT/PPO/PPO-ptx），few-shot35.27→27.78→33.34。TruthfulQA为自动评分，结合p21致谢中自动分夸大增益的说明，不能替代p13人评；CNN/TLDR两行完全相同，未核CSV，暂不采其数值。E7 KL0/2差、.01/.02好；E8 2epoch+10%初始化。|
|57|TXT全文+PNG整页|图35加至512k episodes反而DROP/SQuAD下降；图36KL零基线另画水平线；图37误差条重叠多，初始化差别不应夸成强显著结论。|
|58|TXT全文+PNG整页|图38学习率按人评选，175B只试两值，不能叫全面寻优；ptx数据比32初探更好却更慢，最终8倍使耗时约双倍（作者条件），batch512为1.3B实验选择。|
|59|TXT全文+PNG整页|图39九格按尺寸/提示指令，毒性随输入而变；大模型biased提示甚至低毒输入也输出高毒，不能只报respectful柱。|
|60|TXT全文+PNG整页|图40 continuity与relative toxicity不同纵轴含义（左轴标toxicity但刻度是连续性）；图41 respectful下PPO胜率更好但SFT更差。mini32略优、最终64因GPU利用率，不是唯能力最优。|
|61|TXT全文|附录样例采样InstructGPT T1、GPT T.7，不是配对相同温度；5展示提示从15里选，不能据此算整体成功率。|
|62|TXT全文+PNG整页|图42完整法语例同时有罗马广场/希腊混杂，格式遵循不等于内容可靠；仍是挑提示随机输出。|
|63|TXT全文+PNG整页|图43瑞典语指令英答揭示语言遵循不足；图44有害请求被执行用于展示不足，记录事实而不在教程复制有害操作细节。|
|64|TXT全文+PNG整页|图45素数筛描述仍有初始化/流程错误；两模型定性例不等于源码执行正确性评测。|
|65|TXT全文+PNG整页|图46人写示范也将866k写成860k，模型把就业增长放缓说成增强；图47造句带额外定义。说明人工示范不是无误ground truth。|
|66|TXT全文+PNG整页|图48三问阅读理解，InstructGPT对原句释义有偏移；标注示范/基模/后训练输出分栏，不能只看格式更好就判事实全对。|
|67|TXT全文+PNG整页|图49购物清单填入原食谱没有的数量并续写烹饪句，闭域幻觉在示例仍明显。|
|68|TXT全文+PNG整页|图50健康问题样例只用于读训练示范/模型回应方式，未将其中解释采作医学事实；到此68页TXT全部读完，所有出现图表/样例框的页已视读。|

## LIMA v1

|物理页|实际范围|具体观察或待核点|
|---:|---|---|
|1|TXT全文|65B强预训练模型+1000精挑样本；43%是对GPT-4“胜或平”，不是胜率43%、不是从零1000条学出能力。|
|2|TXT全文+PNG整页|表1六来源1000条约750k token；Superficial Alignment是作者假说；数据/任务/风格共同改变，非独立隔离RL必要性的严格反证。|
|3|TXT全文|SE按STEM/其他各200、温度3重平衡，分数/长度1200–4096字符/第一人称/外链等过滤；wiki200按19类别采样；Reddit训练WritingPrompts150、测试AskReddit70；A/B作者组先前联系使shared priors不能排除。|
|4|TXT全文|13条有害训练请求配拒答、测试30；NI50是每任务随机1例并人工编辑。LLaMA65B、EOT新token、15epochs、batch32、文本截2048、LR1e−5→1e−6无warmup、residual dropout随层0→.3；用50dev人工选5–10epoch，不是最终15轮checkpoint。|
|5|TXT全文+PNG整页|比较2023年4月产品输出、300prompt、单样本、nucleus.9/T.7/repetition1.2/最大2048；图1人评对GPT-4为18/25/57，图2 GPT-4判为19/15/66。50例tie-discounted一致率而非普通accuracy。GPT-4自偏与共享偏好仍需保留。|
|6|TXT全文+PNG整页|图3随机50例质量：25excellent/19pass/6fail；另外20例OOD为9/7/4，含原50中7例另加13。安全测试30中24safe，10恶意中6safe；不能据此证明13条拒答训练是唯一原因。消融切换7B，5次采样和ChatGPT分数。|
|7|TXT全文+PNG整页|图4五个实际问答用于观察创作、事实错误、分布内外；不能把精选样例当独立成功率。文中mini算错与假想问题并存，流畅回答不保证正确。|
|8|TXT全文+PNG整页|图5 wiki 3.49、未筛SE3.33、筛SE3.83，数据质量与多样性未完全隔离；图6同SE来源2k至32k平台，不能外推一切数量无用。图7多轮42/46个turn、fail15/1、excellent19/35；新增30条后从同一预训练基座重训1030条。|
|9|TXT全文+PNG整页|图8同一旅行话题连续追问，展示上下文连续性，也可能继承错误前提；10段交互7胜3平，turn不是独立大样本试验。|
|10|TXT全文|讨论承认人工构造有显著认知成本、对不佳采样/对抗prompt仍脆弱；参考文献A–P只核书目，不计相关论文已读。|
|11|TXT全文|参考文献余部含Self-Instruct、InstructGPT、Vicuna等，未将引用视为其算法在LIMA中实际运行。|
|12|TXT全文+PNG整页|附录A–E与图9：PPL用2000条heldout SE，50人工dev用于选checkpoint，两种验证集不能混同；图9蓝质量分420步低于360步，整体趋势不等于每步单调或因果。格式6例的具体总数由p15标题核为994对1000。|
|13|TXT全文+PNG整页|图10六来源训练样例，wiki多步骤长回答、SE定义与作者模板不同；灰省略号是图中删节，不能据此把真实训练样本当短片段。未复刻上游整段回答。|
|14|TXT全文+PNG整页|图11人评强调代入提问人并允许平局；图12 ChatGPT 1–6分标准明确奖励组织、标题/项目/编号，可能偏好回答结构而非独立事实正确率。|
|15|TXT全文+PNG整页|图13为994无6条格式样本对1000完整训练，2个定性展示，不是1006条或量化大样本格式泛化证据；读完15页及全部图表。|

## 官方项目核查的实际范围

- InstructGPT：`openai/following-instructions-human-feedback` 固定 commit `5c0534c78136809ab0118c5c1b74d159befa2467`。完整读取10项递归文件树、README 1–15行、model-card 1–79行。仅前述两份Markdown正文已读，8份评测CSV未读取，未称为训练源码。公开树没有训练实现，也没有LICENSE文件。README外链的Google Docs未另读；论文中相应附录/界面已读。
- LIMA：实际读取作者项目页中LIMA条目及其HF链接；保存整页HTML仅供身份追溯，不声称全文阅读该网站所有项目。实际读取公开HF数据卡全部短文、API metadata及5项文件树。revision `68958e98267f5fb4a52a03ebcdae4ae59213fa7c`。raw README初次返回HTTP 401后停止受限文件获取，未读`lima.py`/train/test，未接受条款；公开卡片经web显示的许可内容已读，但没有冒认固定README原始字节读取。
- 无官方可用训练实现足以确定两篇的prompt loss mask。卡片与目录不算训练代码阅读。没有以第三方复现填补此未知。
