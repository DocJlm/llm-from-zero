# 《零基础入门大模型》换机交接

> **2026-10-16续作定位**：完整Goal active。本批承接561291d1，继续1609《从声音帧到一段转写》/Lab105。候选现有导语及第1—6节共35小节；第7—9节、六完整解答、全章审校、交互和正式接入仍待。站点保持233内容页+7导航，候选/私有备份不等于网站验收。
>
> 下一步先读research/asr-decoding-rules-acceptance-v1.json、reading/multimodal-asr-whisper-code-v1.md及JSONL、intake-design-v1和course-candidate。先冻结B2长录音fallback/skip/seek/历史控制和C编辑距离/分母/覆盖规格，再写第7—9与D层完整资源/模型方案、六答案；随后整章作者审校和前端集成。采用源码已经读完本批11文件，不能再把它们笼统记作待读；完整transcribe/模型流程仍未执行，不能被B1规则结果替代。
>
> Whisper固定v20250625/31243bad24cc746f07d4c8bfdd2d974872cb1803，不称当前main。tokenizer395、decoding826、transcribe623、timing388、utils318、包入口161、version1、normalizers入口2/basic80/english550、pyproject54，11文件3398行本批完整阅读，逐份输出证据和具体观察在同名manifest/reading。旧LICENSE/audio/model全文复用且SHA核过；model62—253及论文物理第4页限定复读。正式27页论文旧全文不新增计数，Datawhale去重记录不变。
>
> 三数据文件不计人工逐项全文：english.json1739对仅查看5个拼写条目，两BPE表50257/50256条结构解析。ebccb7 strict Base64检查拒绝multilingual末项=，9b64db定位rank50256空bytes，7066db按未修改原loader兼容方式解析。上游17文件身份由manifest绑定，38d34d运行fetch_whisper_sources.py只检查已有缓存17项，缺文件网络下载分支未执行；原MIT文件保留，缓存不上Git。
>
> B1规格WHISPER_RULES_SPEC_V1由c3a294先冻结，e6b477 AST后session50736→48cab4一次运行exit0，012946/bf38d5完整读报告：14项功能检查、W11一项缺陷诊断确认、W16一项边界观察。manifest里not_yet_run_rule_probe是执行前快照，报告绑定SHA6a691c5f330594679bfe1f006400103e25a73bb799f2233e4ee05aabd4fa240e，不追改历史。原包未修改，仅调用真实tokenizer/过滤/选择/排序/NumbaCPU DTW/中值/normalizer/标点，以及原组装函数在作者SimpleNamespace状态上执行；无Whisper构造、load_model、完整decode/transcribe/find_alignment。
>
> W11作者矩阵[[0,0],[1,0]]：原CPU DTW路径(0,0)→(1,0)→(1,1)成本1，独立最短路成本0，conformance=false。严格平局比较问题在此反例确认，不算DTW功能通过，不猜真实语音受影响比例；GPU/Triton内核未读未跑。W16作者n_ctx20/sample_len10时prefix计算上限0，[-0:]实际保留7项，初始序列20；只是边界观察，无上下文预算保证。
>
> 其他B1要点：99语言zh任务前缀50258/50260/50359；100语言时间戳起点50365而99为50364。看看一token、页两token；普通decode丢时间戳而带戳解码保留。初始空格220/EOT50257屏蔽与CTCblank不同；两时间戳总.42可因大于最大单文字.30而屏蔽文字，虽低于文字总.58。温度2采样但累计未缩温度log分数；finalize追加EOT不计分；默认候选排序分母与CTC/报告avg_logprob不同。John's book→john is book及标点合并不重算词时间/prob均真实记录，尚不是WER/CER或词时间准确率评测。
>
> 新忽略环境.venv-asr只读复用.venv-dense的Torch/NumPy，新增四wheel，不升级旧环境。deaf58安装session17746→45949e exit0；1faa63保存runtime-v1：Python3.13.7/NumPy2.3.5/Torch2.9.1+cpu、tiktoken0.12.0、numba0.62.1、llvmlite0.45.1、more-itertools10.8.0、regex2026.9.29；CPU线程1。运行依赖及wheel官方URL/SHA已保存，依赖源码未全文读，无权重下载。
>
> A2规格CTC_DECODING_SPEC_V1先冻结80532e；2722a8一次6/6，d11fbc完整读report/关键trace。原创逐帧前缀log质量按blank/nonblank分开、合并后剪枝、不重新归一化，保留log域排序，不是原论文图2搜索程序复刻。旧27路径/9标签误差5.55e-17；两步.6/.4完整或beam2为看.64、beam1空.36；新表逐帧看书.32、beam1看.48、完整看.515，差.035来自已剪掉历史；还有重复最短长度、并列和宽度边界。A1旧12项未重跑。
>
> 候选现49781B/SHA4ab29306a788c3b45c789bab3fca3dbb968d645142cd4c172f41ac36f8bb1b65。第5节7小节讲路径/标签目标、双结尾前缀、有限beam、词典/LM条件与自回归beam区别；第6节7小节讲连续声音/cross-attention、真实token、teacher forcing/训练移位、推理历史、prompt/prefix和无语音/时间戳。论文第2.3只mask此前上下文文本、其余token训练预测；不得写成语言任务符号永不监督。本章移位例子为作者构造，未运行训练collator。
>
> e36a8e初静态140公式/44显示、6节35小节、32围栏、17表，参考二字放mathrm产生2警告；改为text后57d6d1同计数无warning，保存static-v3，v2保留初检查。0fb2bf核A1冻结7文件、新报告14绑定、上游17文件、五脚本AST；首四节正文原字节保持。无正式站点文件变更，不重跑已过的1608构建/浏览器或Lab104。
>
> CTC8页全文与CPU CTCLoss旧证据见asr-ctc-source-acceptance-v1。1608正式99426B/SHA38a08734adcf756a817818a7d1d5a013379fab65de6cf4cf1a5709055a395081、八交互/9WAV/265公式及桌面窄屏验收保持，见audio-inputs-integration-v1。维护文件更新使旧receipt中的HANDOFF/流水身份成为历史，不能据此否定冻结实验。EnCodec正式TMLR对照仍待，旧403/429不重复请求；语音生成/对话、视频、扩散/流匹配、统一模型、第17编、家族/原文全部范围保留。
>
> 02d284确认DocJlm/llm-from-zero仍PRIVATE/main，持续commit/push；完整首版前不公开/不上Pages。最新提交以git核验，本文不嵌入自身提交SHA。无16编新代理，15编已授权独审先前完成；无GPU、模型识别/训练或听感。当前所有命令终态，无预览/浏览器/待轮询进程。Goal不complete/paused/blocked。下方保留历史迁移记录。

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
