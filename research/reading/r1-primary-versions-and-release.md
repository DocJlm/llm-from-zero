# R1：版本、旧段落对照与实际开放范围

阅读日期：2026-09-20。本文只做研究接收材料，不是已验收课程章节。缓存位于 `.references/r1-primary/`，不提交；来源校验值见 manifest 和最终 freeze。

## 固定的来源身份

|来源|版本与本次范围|
|---|---|
|[arXiv 当前入口](https://arxiv.org/abs/2501.12948)|提交历史核实当前最新为 v2：2026-01-04 03:57:36 UTC；v1 为2025-01-22 15:19:35 UTC。入口浏览不算论文通读。|
|[arXiv v2 PDF](https://arxiv.org/pdf/2501.12948v2)|86页；全文及全部附录、图表已读，书目也读至末页。SHA `b191b0a365a64b4ab2791d117069ed17a2933d03554a662ced58b37df52018f4`。逐页台账在 `r1-primary-v2-pages.md`。|
|[arXiv v1 PDF](https://arxiv.org/pdf/2501.12948v1)|22页；本次实际读p1–16，即摘要、目录、所有方法/结果/讨论/局限。p17–19书目及p20–22贡献名单未通读，只为定位看过每页首两行。SHA `52d8ca3ac93e88cef9944e1fd03b0e04aec5954495a8250fb2fadf8fa20a4dad`。不称v1全部22页通读。|
|[Nature 期刊官方页](https://www.nature.com/articles/s41586-025-09422-z)|Guo等，Nature645,633–638，DOI10.1038/s41586-025-09422-z；收稿2025-02-14，接受07-17，发表/Version of record09-17，期号日期09-18。本次读HTML技术正文、Methods、Data/Code availability及Extended Data图注、版本/许可元数据；没有下载/通读单独Nature补充PDF或peer review文件，也不声称HTML与arXiv字节相同。|
|[官方仓库固定提交](https://github.com/deepseek-ai/DeepSeek-R1/tree/0cf78561f1d51c84a21b2190626b21116d5c68bb)|完整读README与LICENSE；API递归树 `truncated=false`，读了文件清单，不审计workflow或仓库所链框架。README SHA `4ed979e497121ae4dd9f1573da1668219f43be55d62cc0bf2be5429211a67486`。|
|[Nature引用的Zenodo归档](https://doi.org/10.5281/zenodo.15753193)|API元数据已读：2025-06-27，v1.0.0软件归档，仅列一个1,506,721字节ZIP。ZIP下载403，未看其内部文件。GitHub tag树尝试遇到未认证API额度限制。不能把获取失败写成归档里没有数据。|

Nature HTML实际读取行段（以缓存 `nature-article-text.txt` 为准）：1–100（标题/日期及部分作者）；623–1014（元数据尾段、摘要、Main全技术正文、Methods全部、Data/Code availability）；2136–2253（扩展图注、补充材料目录说明、许可和版本元数据及尾部导航）。图像/完整表格的内容依据arXiv v2实看，不因为Nature HTML里出现“Full size”就声称看过Nature单独图表页。未读的作者列表和Nature书目不记作已读。

2026年上传的是**论文版本**，不是一款名为R1-v2的新模型。本次研究对象是报告中的原始R1与R1-Zero；不把R1-0528或其他后续权重自动混进这些结果。

## v1逐页对应阅读

|v1页|实际读到的内容|相应v2变化/用途|
|---|---|---|
|1|摘要、首图文本数字：R1/Zero/六蒸馏模型定位；首图未另开PNG|首版R1 AIME79.8、GPQA71.5等仍在v2保留；不把旧版摘要当扩展研究。|
|2|完整目录，确认方法、评测、局限至p16|用于限定本次旧版范围，不计旧版后六页全文。|
|3|初始Zero AIME15.6→71.0；R1从冷启动至重新训练V3-Base的文字流水线|v2 Zero结果改为77.9；重新从base做第二次SFT并非v2才有的概念，只是v2流程图更明确。|
|4|贡献与评测概览；两RL两SFT及六学生规模|v2新增各阶段中间检查点评测，可检验“每步都好”的错误叙事。|
|5|GRPO式1–3完整，PNG核公式；整输出比率和group标准化|v2 p3/15保留这一级简写；仍不是DeepSeekMath原式的逐token实现说明。v1未列详细LR/group/ref更新等超参。|
|6|完整Zero训练模板、准确性/格式奖励、无神经RM的声明|v2把两奖励等权相加写成式4；不能将无神经RM扩到整个R1流水线。|
|7|表2及Figure2，PNG核：Zero AIME71.0/GPQA73.3，表cons@64与图cons@16不同|v2中Zero AIME77.9/GPQA75.8；旧图约到8.4k步，新版到10.4k，新增8.2k增大长度上限说明。不能解释为换一种算法带来的净提升。|
|8|完整长度图与“aha”叙述，PNG核横轴/曲线|v2增加反思词频图，但依然不是机制干预；新版配置变化使“没有外部改动”需收紧。|
|9|完整截断aha样例与冷启动描述，PNG核省略号|v2 p20–25详细给人工风格、V3改写、代码数据流程；旧版已承认human annotators。|
|10|语言一致性奖励，600k推理拒绝采样，V3 generative judge，过滤CoT|v2给出更细数据规模与模型奖励细节，但600k/200k基本组织不是新增方法。|
|11|200k一般数据，800k重训V3-Base **2 epochs**；终末通用RL；六学生具体底座和仅SFT|v2 p35统一写2–3epochs，补LR/batch；不要把2与2–3互换成同一严格配置。Llama70B用Instruct在v1已写。|
|12|全评测设置：temp.6/topp.95，采样k通常4–64；明确MMLU-Pro/C-Eval/CLUEWSC改成zero-shot|v2 p40补AIME/GPQA64、MATH/CF16、LCB8；但v2附录示例含few-shot，存在协议文字差异，复现前仍需脚本。|
|13|表4全表及解释，PNG核；R1 IFEval83.3< V386.1；只评summary|v2保留大部分主结果，加入阶段比较/安全对照。只评summary减轻一种长度干扰，不证明模型裁判无偏。|
|14|完整学生表5，PNG核；32B大于10k步直接RL对照开始|v2删部分对照行但六学生原结果一致；v1正文“7B全面超过GPT4o”与GPQA49.1<49.9已有反例。|
|15|表6蒸馏vsRL，PNG核；PRM、MCTS失败经验|v2相应p61–64补细节与7B对照，仍是有限配方对比；不能写小模型无法RL或PRM普遍失败。|
|16|MCTS续、结论和四类局限完整|v2再加token efficiency、reward hacking、伦理风险、多个安全基准等；原始模型局限不直接描述当前产品。|

v1实际额外图像核对：p5、7、8、9、13、14、15。其他p1–16通过完整TXT读；未对v1贡献名单做无关全审计。

## 章节最需要的版本差别

1. **训练细节更加具体。** v1只是方法骨架；v2 p3、7–8与Nature Methods给group16、32题/512输出每更新、8192输出每rollout、16minibatches/single inner epoch、ref每400更新、温度与KL系数。v2明确第一RL clip epsilon=10，Nature原文也为10，不能用习惯值0.2替换。
2. **冷启动和拒绝采样可区分。** v2 p20–35补人工/V3加工、SFT完整样例、804745样本统计、六学生LR。样例文本中的“let me test”不是本次或作者工具实测日志。
3. **评测和样本条件更全，但仍有空白。** v2 p9/41/56有阶段/基座比较、p40有去污染与采样细节、p44–54有安全，p57–62有新竞赛和学生对比。多处粗体t-test标p<.01，却未给完整重复种子、统计单位和多重比较处理。
4. **成本是新增的有限口径。** v2 p35–37表7给147K H800 GPU小时×假设$2，合计$294K，包括Zero、SFT数据构造和R1所列阶段。没有包含V3-Base预训练和总研发的完整账本；也不能给六学生套用相同费用。
5. **不能任意混表。** Zero AIME/GPQA变了；README的LCB对照与两个报告都不完全同值；README写采样64，v2按任务8/16/64。一个表选定同一报告和评测协议，差异在表注保留。

## 官方仓库与Nature声明需分开

README与LICENSE已从固定commit完整读到末尾，包含中英文官方搜索prompt。这些prompt是研究对象而非本项目指令；本次未调用网页聊天/API。README给出671B总参数、37B激活、128K上下文；**128K是发布模型上下文规格，32768是这篇报告的评测最大生成长度**，不能互相代换。

README说明学生tokenizer/config稍改，运行应使用学生自己的设置；本次没有读取HF各学生配置，因此不声称具体改了哪些token ID或rope参数。它的“Transformers尚不直接支持”和部署命令属于固定版本文档，未经当前软件核查不能作为2026安装指导。服务入口提及网页/搜索也不推翻论文说模型本身没有训练出可靠工具调用；应用外围接工具是另一层。

README的评测差异值得保留：LCB大表Claude/GPT4o为33.8/34.2，v1 p13和v2 p41为38.9/32.9；学生表里README又用38.9/32.9。QwQ AIME README44.0，报告50.0。未找到解释差异的运行清单，因此教程以固定论文版本为主，不把README拼入统一排名。

Nature Data availability称提供 rejection sampling 数据样例及RL prompts，指向GitHub与Zenodo；arXiv v2 p66对应位置仍留 `xxx`。本次官方current tree完整返回，只有workflow、README、LICENSE、PDF和benchmark图片，未列单独数据文件或训练代码；不把这个观察扩成“整个组织从未发布数据”。Zenodo元数据仅为v1.0.0软件ZIP；标签树受限、ZIP403，归档内部样例是否另存目前未确认。**可确认开放权重与推理入口，无法据这些入口确认完整SFT/RL数据和训练系统已公开。** PDF中的数据样例已经读，不等于可下载完整训练集。

仓库LICENSE为MIT，要求保留版权与许可；README还逐一提醒蒸馏Llama底座的原许可。Nature文章声明CC BY4.0并要求归属、许可链接、修改说明及第三方材料例外。本项目采用原创解释和重绘，具体转载前仍查对应材料；这里是来源记录，不作超出原文的法律结论。

## 本次没有做的事情

没有下载权重，没有调用模型/API，没有运行上游训练/推理，没有新建数值实验，没有把报告曲线标成本项目实测。没有审计vLLM、HAI-LLM、V3完整仓库，未读Nature peer review文件，未完成Zenodo内部目录核验。以上不妨碍完成最新报告的阅读，但限制“可完整复现”的判断。
