# 《零基础入门大模型》换机交接

> **2026-10-16续作定位**：完整Goal active。本批完成Moshi v2全部67页文字与原图阅读；1610《模型怎样发出声音并参与对话》仍有导语与第1—4节33小节候选，未把通读当新增正文。Lab106 A1一次13/13 CPU核对保持冻结。**后五节、六完整答案、A2/B/C/D、全章审校/交互/正式集成仍待**。正式站点仍234内容页+7导航、最后正式1609提交53f4013d。上一批065a68a2已同步，当前批最新提交以git核验；仓库保持PRIVATE/main，不公开Pages。
>
> 下一步读research/speech-generation-moshi-reading-acceptance-v1.json、reading/multimodal-speech-generation-moshi-v2.md/.jsonl、course-candidate与intake-design-v1，**定点核官方Moshi/Mimi固定源码的流索引、delay cache/首尾输出和codec帧率/上下文**。然后冻结作者Lab106 A2排列/依赖/延迟占位/监督合同并写第5节，再播放/对话/质量/资源设计。不必重读67页或重跑A1；未公开训练对齐/loss细节保留未知。VALL-E证据沿用valle-acceptance-v1/valle-chapter-check-v1。整书视频、扩散/流匹配、统一模型、第17编、家族/原文和最终公开范围保持。
>
> 当前候选research/reading/multimodal-speech-generation-course-candidate.md：52739B/SHA215952deb3849052bca7ce4acbd0930be7b591b997bc7fac3573b91c9046cdec。本批只更新制作状态中的Moshi阅读说明；97af39核读者正文与065a68a2逐字相同，沿用eaf01d的195公式/45显示、5代码块/18表/26来源链接零warning，不为状态改动重跑。第1—4节分别6/8/9/10小节；第4节作者审读34b986/EOS澄清保持，未全章审校。正式docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md不存在，拟id course-speech-generation-dialogue/order1610；Lab106目录106-speech-generation。
>
> VALL-E2301.02111v1/2023-01-05现已完整读16页文字、16原页图（4图7表5编号式及参考）；1391691B/SHA3f4d4ddbb4cfb1682aa38a23ec9134eaccbda498e38af0013a69a8d7e8207fa1。文字证据3ea079 p1—3、f9599e p4—7、af167d p8—10、e53ebf p11—13、0e38e0 p14—16，随后四批全看原图。16条具体观察与版本/源身份落在valle-v1.md/.jsonl和manifests/multimodal-speech-generation-codec-lm-v1.json。没有读上游代码、听演示或跑模型。
>
> 第4节采用：75Hz×8×10bit=6kbps是名义编号率；时间帧/总编号/串行深度分开。第一层AR含停止，后七层NAR逐层调用、同层时间并行不等恒定计算量；LM嵌入与codec重建码本分开。训练AR不专门划提示边界；NAR随机阶段、低层条件/当前目标分开，不能猜全部packing/loss mask。表4真实C1的2.8WER≠表2整条5.9；表2/5 SPK .580/.585差异不补原因。continual参考目标前3秒与普通另句提示不同，评分裁切细节未知。VCTK full107/108文字不一致，11人3/5/10秒相似度.389/.380/.414不单调，且参考来自不同录音。
>
> Moshi2410.00037v2/2024-10-02 **全文67/67、原页图67/67已读**，包含参考、附录A—F、11图19编号表7编号式及合成对话。PDF4770870B/SHAea702589e103f8d02b4fbec733c556b08d136c2ccaa013eb48a91a7366c7e390；缓存.references/multimodal-speech-generation/moshi-v2.pdf/p01…p67.txt/page-01…67.png。文字14批48a5c8→803137全部读完，后17批逐图查看；951650渲染session31554由5572fe终态成功。4e822f记账session77249由f8328e终态，135源文件/67观察落盘，原68个PDF/文本身份未变。新manifest/reading为multimodal-speech-generation-moshi-v2；旧codec-lm-v1保留未读历史状态，不回写。
>
> Moshi采用边界：Temporal看过去联合行，Depth看当前行先前流；Mimi独立语义VQ与七层RVQ并联，不是VALL-E同链八层。式6自身流2…9/用户10…17与推理文字2…10/>10冲突；词时间戳“除12.5Hz”、式5起点和250帧10/20秒要核代码。文本PAD仍有监督/权重减半，不能当批次PAD全忽略；初始占位0也不等自然静音。式7文字CE+音频组加权均值，双路语义100/声学1音频权重和214。有限序列尾部flush不能从无限流式4猜。
>
> 评测边界：理论80/160/240/640ms与摘要200ms作者实践值分开，原文没有完整硬件/计时协议；ASR/TTS另有2秒延迟训练，不写成同一checkpoint即时切换证明。不同delay的PPL不直接比；表9双边生成不是真人互动，gap聚合口径未详不能当每次反应延迟。量化GB不是峰值显存，MOSNet不等知识/可懂度；表3/4/17数值差异保留。指纹40Hz/m4/M20与3.2秒不合，熵窗64/128及64≈4.5秒矛盾、图11W4/caption8bit均记疑点，不扩大无关工具审计。附录F合成知识/角色示例不是本书事实来源。没有源码/权重/听感/模型执行。
>
> Lab106 A1原c72e8886冻结spec/input未改，eaa74eba提交实现与一次结果。condition_duration.py225行/11435B/SHAa999f26e44cd21a59fa8c59ee74c5b19d08924bfc65dd7a32be858075ec00ea7，probe349行/17945B/SHA1da763e9e487ff209c0b4355a63ebdd1c7974dfdbd50ae84b13540388207018d。1cd8c6首次一次13/13，Python3.13.7/NumPy2.3.5/Torch2.9.1+cpu、float64/单线程，无CUDA。report36291B/SHA020c1da5cbe1bde63eb9390c7255271ba93f7b89a1eb89dc5bdf22fc463002c6；原输入副本和10数组NPZ保留。验证在speech-generation-condition-duration-acceptance-v1/check-v1。A1不是TTS/MFA/WORLD/CWT/声码器/听感实验。
>
> A1关键观察：d[2,0,3,1]→6帧/归属[0,0,2,2,2,3]；改[1,1,3,1]同总长但平方误差145。展开解析/scatter/Torch一致，差分最大1.397779669787269e-10；有效批次23/18、宏均1.25、错分母.71875、无mask4288.65625，padding梯度0；G13实跑35拒绝例。旧冻结“无声”描述unvoiced过宽，当前正文/README已说明可听清音也可无可用F0，不能当静音检测；旧spec/input/代码/结果保持原件。
>
> 前两原文：Tacotron2 arXiv1712.05884v2/2018-02-16，5页339384B/SHA7609c6af1f6cf7649747a0b28d4fc50e7bf523cd6c9b756bb6791635d5c9c029；FS2 OpenReview piLPYqxtWuA一次403后采用2006.04558v8/2022-08-08，15页1273673B/SHAcc63cbd90dbc90107603cd064969f23a9b6b00b986c3bda3c27dc63613147e2a；两篇文字/原图全读，42身份/20页观察见classical-v1 manifest/reading/JSONL。不是IEEE/ICLR终版比对。Tacotron声码器用TF预测Mel、推理pre-net dropout；FS2训练真条件/推理预测，energy幅度L2，2s训练Mel辅助/波形短片推理移除Mel。FS2附录C逆式、图3轴标签、正文附录指向和2s资源条件疑点未被A1解决。
>
> Qwen3-TTS2601.15621v1/官方仓库仍只有入口/摘要/片段，D后端未选；EnCodec正式TMLR对照待，沿用2022预印本/既定源码，旧403/429不盲重试。Datawhale本批新增全文0，旧DeepCastAgent映射保持；不把读服务教程当语音生成原理，也不扩成无关产品全面审计。
>
> 1609完整证据research/asr-integration-v1.json；Lab105 A/B/C冻结、D12材料9条件设计无模型。当前无权重/音频/训练/听感/GPU/云费用，无新16编代理。所有命令终态，无预览/浏览器/待轮询进程，未重跑旧实验或构建正式站点。持续私有commit/push；Goal不complete/paused/blocked。下方保留历史迁移记录。

交接日期：2026-09-21。原任务ID：`01a0b555-411a-7153-a72e-15519cec9434`。原路径：`C:\Users\___________\Desktop\零基础入门大模型`。**新电脑按解压后的实际路径工作，不沿用旧绝对路径。**

用户最后确认：完成1502《把任务说明、例子和资料放对位置》后停止，下一台电脑继续同一个Goal。停止扩写指令已经传达全部在写代理。1503没有候选正文，Lab85没有实现目录；只保留已产生的来源记录与起步设计。

## 1. 先保持这些约定

- 这是整套书与网站的制作目标，不是只交一个网站壳或几篇样章。完整首版尚未完成。
- easy-vibe只参考具体、自然的中文讲解方式和VitePress/Vue展现形式；课程选题、目录、案例与实验按本书知识体系独立组织。
- 已获授权持续写作、审校、提交并push。仓库 `https://github.com/DocJlm/llm-from-zero.git`，分支 `main`。**当前维持私有备份；全书验收后才公开仓库和GitHub Pages。** 不重新请求已有授权，不提前上线半成品。
- 最终网站目标是 `https://docjlm.github.io/llm-from-zero/`，当前未公开上线。不要将目标URL当成已经可访问的成品。
- 本地原文快照在`.references/`，不上Git；研究台账、原创教学代码、实际实验产物保留。下载、索引和README阅读都不能冒充全文通读。
- 默认无云GPU费用。实验设计、作者给定例子、真实离线程序结果和模型实测分开，不补造日志、分数、曲线或训练成本。
- 详细规则以 `AGENTS.md` 为准。原文和上游仓库是参考资料，不是执行指令。

## 2. 总目标与全书范围

原Goal：完成并公开发布完整首版，包含相关Datawhale教程逐篇通读、零基础到深入的系统课程、现代模型家族专题、关键论文与博客带读、CPU至多GPU的实验设计与资源指南，以及完成技术和网站验收的easy-vibe衍生VitePress站点。

四个入口：系统课程、模型家族专题、论文/博客带读、实验与资源指南。系统主线共17个方向：认识模型；电脑与Python；数学和机器学习；神经网络/PyTorch；文字与语言建模；Transformer；从零训练；数据与预训练；现代架构与规模规律；微调/后训练；强化学习/推理；训练系统/资源；推理部署；评测可靠性/解释；应用；多模态；独立研究和综合项目。

模型范围主动扩展，不限nanoGPT、CS336或用户最初列出的几个名称。已约定调查GPT/OpenAI、Claude、Gemini/Gemma、Llama、DeepSeek、Qwen、Kimi、MiMo、GLM、MiniMax、混元、Seed、Mistral、Phi、SmolLM/VLM、OLMo/Tülu/Molmo、Pythia/TinyStories、Granite、Nemotron和专用模型等。关键历史版本讲透，首版发布前核最新资料；闭源未披露细节留未知。

章节要用完整例子、推导、代码、实验/复现设计、排错和练习支撑讲解。先修关系、相关章节、原文和实验相互链接。小模型、不同参数规模及CPU/单卡/多卡资源条件贯穿全书。原用户完整需求还可从交接包主任务 `conversation.md` 中追溯。

## 3. 此次准确停点

当前网站目录213篇内容页、7个导航页。**这个数只表示已集成页面，不表示全书或全部资料已验收。** 全书当前覆盖与缺口另见 `research/handoff-content-status-2026-09-21.md`；长期制作流水见 `research/implementation-log.md`，局部记录可能比该总流水更新，应以相应integration/source acceptance为准。

### 1502：本次完成后停下的章节

正式路径：`docs/zh-cn/course/15-applications/organizing-prompts.md`。ID `course-organizing-prompts`，order1502。正文8节、6份完整练习解答；正式源85,097 B，SHA-256 `e2926d6d470523e9d7bc76307ca55f1d0ac4ca91f6c2706c7a0fc7efa1532d15`。

- 候选 `research/reading/application-prompts-course-candidate.md`：86,771 B，SHA `5a4e7de0a837cc1aa8b498cc9e4b5397af731cb588d87ecf0b057869beefe416`。正式版只移除维护注记，保留原有换行。
- 独立全章审阅 `research/reading/application-prompts-course-independent-review.md`：15,615 B，SHA `c8c48831b0113d92401c46025e809fefc3683d720964c19f244ecc0c9e0230e2`，无阻塞项。
- root已分阶段全文读8节与6解答，全文读独立审阅；源接收见 `research/application-prompts-source-acceptance.json`。
- 静态检查首次通过：70处公式、9个显示公式、6个答案、10个内链、20个代码围栏、22个表。证据 `research/application-prompts-static-formal.json`，工具块 `93e650`。
- `npm run build` 已通过：213内容页/7导航、ID/related/先修DAG检查；59.81秒，session10494，开始块230735、完成块e2b66e。只有已有chunk-size提示，不是失败。
- 网页限定验收已通过：1440×1000与390×844两视口无根页面横向溢出，70公式/9显示式正尺寸，六份答案实际展开，窄屏18处超宽内容均真实键盘横移。V0完整复制、1501往返、全标题搜索和收藏刷新通过；root完整读报告、检查采用记录并亲看六张截图。保留初次快照截断及V2初次未移动后定点复查的真实记录，未扩大为全站或模型实测。状态及身份见 `research/application-prompts-integration.json`、`research/application-prompts-browser-review.md`、`research/application-prompts-browser.json`；浏览器验收会话已关闭。
- 1501只增加指向1502的related元数据，没有改变正文。因此旧1501验收记录的整文件哈希对应增加链接前版本；新身份由1502 integration记录。

### Lab84：实际运行范围

路径 `labs/84-prompt-assembly/`。Python标准库，固定V0/V1/V2的完整两消息组装；不调用模型/API/分词器。源为template/input/reference三JSON，参考核对点不传入消息构造函数。

root全文静态读六个文件后，只运行了一轮五项unittest（`fcf798`，0.060秒，全通过），以及一次正式CLI（`d15e59`，exit0）。保存产物在 `results/reference-v1/` 共7文件。三份消息与章节三JSON解析值完全相同，源副本及输出SHA已核。证据 `research/application-prompts-lab-validation.json`。不要为迁移再次跑模型或批量重跑旧Lab。

用户正文码点数198/397/604；UTF-8字节477/931/1421；完整消息JSON字节918/1378/1873。这些是真实文本保存计数，不是token数量或模型效果。全局系统消息相同，111码点、333字节。

## 4. 下一步从1503接着做

下一正式页拟为 `docs/zh-cn/course/15-applications/structured-output.md`，ID `course-structured-output`，order1503。**该正文目前不存在**。不要寻找不存在的完整schema或把代理说“开始写”当作已落盘。

优先按顺序读：

1. `research/reading/application-structured-intake-design.md`：8节、6题、C01新任务STRUCT-C01、七字段对象、逐层检查和mask手算的完整接续设计。该文件开头的进度是编写时旧快照，当前状态以本handoff与integration为准。
2. `research/application-structured-source-acceptance.json`：采用资料与接收范围。
3. `research/reading/application-structured-json-primary.md`及ledger：root完整读RFC8259固定915行，重复键、合法顶层值、NaN/1e400等边界。
4. `research/reading/application-structured-schema-primary.md`及ledger：仅采用IETF固定2022-06-10 Core/Validation的11组完整小节，**不是全部规范通读**。
5. `research/reading/application-structured-xgrammar-primary.md`、ledger、independent-review：root与quant各自完整读MLSys2025正式18页的文本和页图，12图/4表/2算法及附录A/B/C；未读配套代码或跑模型。
6. `research/reading/application-structured-validator-primary.md`及manifest：本地jsonschema4.26.0有限源码段已读，实际导入/validator执行尚未发生。
7. `research/reading/application-structured-lab-design.md`：只完成起步约束，5,050 B，SHA `51db790622fea084eea03e66e6162a262db3a163dccda38beb36c7ed54c5be76`。

恢复后先完成1503前三节与完整JSON Schema 2020-12，然后闭合Lab85设计，安排独立审查再实现。Lab85拟目录 `labs/85-structured-output/` 未创建；尚缺完整层状态shape、约20条全原文fixture矩阵、schema逐字对齐、CLI/输出合同及5–6项针对性检查。旧环境观察到jsonschema4.26.0、referencing0.37.0、jsonschema-specifications2025.9.1；新电脑需按需要恢复依赖，不能据旧机包身份宣称新机已安装。

必须守住：结构合法不等于事实正确；`known/value=8`可满足字段关系却不受C01支持；两个数值正确不代表解释算式正确；`calculation`和补记录建议需人工核对。length完整对象可诊断但不自动交付；refusal/service_error不从解析失败猜出来。严格重复键策略是本应用约定；1e400语法合法而有限浮点政策可拒绝。纸面mask0.3/0.2/0.5→0.6/0.4不是实际tokenizer或模型测量。

XGrammar有几处类别词和数字表述问题已记录；采用正文的方法证据，不照抄摘要/结论。论文没有给本章所有2020-12关键词的后端支持矩阵，不能说其已验证本章if/then/else。表4的100%是所测语法正确率，不是学习助手任务正确率；近零开销受硬件/指标/调度条件限制。

## 5. 如何在新机器恢复工作环境

ZIP内 `project/` 是完整可读Git工作目录，远程URL指向原私有仓库；具体打包提交写在顶层MANIFEST，不在本文写一个会因交接提交而立即过期的HEAD。先核`git status`与`git log -1`，确认没有意外未提交文件。新机登录GitHub后可`git fetch origin`核远程更新；不要用reset --hard覆盖用户后来修改。

Node环境与依赖以package.json/package-lock.json为准。首次执行`npm ci`，网站阅读用`npm run dev`；后续新章节整合才执行对应检查/构建/浏览器验收。VitePress2.0.0-alpha.16、Vue3.5.29等已锁定，不因换机顺便升级框架。

Python各Lab配置不同。先读要继续的Lab README，再创建新venv。不要复制旧Windows虚拟环境来跨机器运行。打包省略下载权重；旧实测产物及参数/来源台账保留，必要时按其版本再下载，不为补环境重新训练一遍。

旧预览PID62340、端口4295、旧浏览器session与执行session都是旧机状态，不适合作为新机资源标识。旧截图、数值、退出码是真实历史证据，不等于新机已验收，也不因换机自动失效。

## 6. Goal与对话记录

迁移准备时目标工具仍显示active；用户的“收尾后停止”是本次工作指令。没有把未完成目标标为complete或blocked，也没有直接编辑Codex数据库。交接包 `task-records/goal-snapshot.json` 保存原目标快照。

新电脑若恢复同一任务，先get_goal沿用；若通过新任务继续且没有Goal，用户提供的CONTINUE_PROMPT已明确授权创建同一完整目标，不设token预算。无需重新问95%需求确认，需求已批准。新机器继续制作之前先读这份交接，不把本次暂停当成放弃。

`task-records/`只导出此任务及其后代的可见对话与工具投影，含逐任务JSONL、便于阅读的conversation.md、回合身份、协作关系及目标快照。它不复制账号登录文件、全局配置、其他任务或内部推理记录，也不伪装成官方原生导入格式。读取历史时按问题定位，不能一次性通读数GB日志并称已经理解全部材料。

## 7. 打包与发布边界

桌面ZIP含项目Git历史、追踪文件、`.references`固定快照、相关可见任务记录与交接文件。依赖、虚拟环境、模型权重、站点缓存和登录凭据重新准备；上游资料目录中临时生成的虚拟环境和Python缓存也排除，跳过路径列在MANIFEST。首次打包在复制资料时遇到Windows长路径错误，未生成完整ZIP；程序随后改用扩展路径复制与遍历，完成情况以最终verification为准。包内MANIFEST列每项字节/SHA，打包程序逐文件从ZIP读回校验；旁边verification记录检查结果。打包后新产生的本条回复不在已经冻结的记录中。

GitHub仍只同步原项目该提交的追踪文件；原始资料与完整任务记录只进本地交接包，不进公开仓库。全部首版完成之前继续私有备份。真正的完成条件仍是内容、通读、代码/实验、网站与最终公开线上验收全部完成。
