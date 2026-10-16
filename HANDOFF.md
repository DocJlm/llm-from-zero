# 《零基础入门大模型》换机交接

> **2026-10-16续作定位**：完整Goal active。本批承接afa5f3d800cd9a91b8d1ad0de972027d5d2bfb62，补齐1608第7—9节及六份完整解答，Whisper正式27页累计全文/原页图已读完，Lab104新增8组长度/输入合同检查。候选现在是**九节+六完整解答，尚未全章作者审校、交互、正式接入或浏览器验收**。站点仍232内容页+7导航。下一步从完整候选作者审校和交互实现推进，再正式接入/构建/浏览器验收；不要继续按旧“还缺第7—9节/Whisper余21页”定位。EnCodec正式TMLR终版对照仍待。全书17方向、后续语音/扩散/流匹配/图像视频、第17编、家族/原文/完整首版验收及公开范围不缩。
>
> 先读research/audio-inputs-length-contract-acceptance-v1.json、reading/multimodal-audio-inputs-intake-design-v1.md及新multimodal-audio-whisper-full-v1.md。当前候选research/reading/multimodal-audio-inputs-course-candidate.md为100792B/SHA7feef2fac850d66f8ad155443f309bf43d11d3d9833b486dcda3da4ea1e6ac24；第7节6小节，第8/9各5小节，六details完整解答。c552d6静态260公式/71显示/九编号节+练习共10h2/六答案通过，report static-v5；不是全章语义审校或网页验收。63f19d核第1—6节正文未变，frontmatter来源/目标和制作状态有更新。交互最低应覆盖采样时间轴、声道相消、窗口、连续/离散计数、长度链；沿用既有VitePress+Vue及已完成1607，不换平台/不建公开站。
>
> Whisper正式ICML2023 PDF27页823459B/SHA84496ed07ac01bf3d00866a1934f81173ddbba99f7488de59bb8ae3b28f0f85e。旧1—4/14/27已读，本批新读5—13/15—26共21页文字/原页图，**累计全部27页，图1—10/表1—18/附录A—H**闭合。fed091生成缺失21张140dpi原PNG，原六图hash未变；旧布局文本5—7合并输出a52100截断第6页，c9f47d按原生顺序补全并看5—7图，其余c5e717/4de4b3/573f06/6fdf6b/235139/390102/835c5b文字+原图全读。新reading.txt派生保留，不覆盖旧文本。full-v1 manifest绑定原PDF和27页对，JSONL有12条具体观察；初次whisper-v1仍是历史有限范围，不能倒填新证据。代码阅读仍原限定范围，未因此全读transcribe/tokenizer/normalizer或运行模型。
>
> 原文边界：zero-shot不等于无语音/翻译监督；图2单人、图7所选25条/转录服务不能推广所有人类。商业比较固定2022-09-01，非当前服务排名。表1 55.2是逐数据集RER均值，不是平均WER的RER；表6/7区分greedy与beam+fallback，LargeV2 clean2.7/2.5可有不同解码口径。文本标准化与模型共同开发有偏向风险，中日泰老缅按字符所以实质CER。表11 Javanese/V2为nan且原因未解释，不补0；错误率含插入可超过100%。第7页77.7/64.5写差13.6，显示值差13.2；第15页1.15与图7 8.81/7.61差1.20不一致，保留疑点不猜修订。图10三部分合计681070h，3.5的68000是限定翻译语言条件。被引作品/数据集/媒体未因论文全文阅读而标已读/已听。
>
> LENGTH_CONTRACT_SPEC_V1先落盘，73ddf7一次执行length_contract_probe.py exit0，8/8通过；ba66af完整读report。Python3.13.7/NumPy1.26.4，**只复读旧保存数据并执行新作者数学/合同**，不重跑前端/重采样。L01原F13mask100/97/102；L02局部支持集合：all-center48、all-whole47、any-center51，与简单前缀50及总shape1500分开；不是Attention后依赖。L03无mask14.451066/有keymask17.310586，无效query仍15，清零后池化总分母会得8.65529；L04where排无效NaN均值3，0*NaN仍NaN，空集合拒绝。L05核4份旧bridge NPZ/数组，导出4条saved-input-traces；保留有效16000/16001而不是补齐30s。L06四个规范波形接受/十类作者错误拒绝，合同不证明元数据真伪或信号质量。
>
> L07是明确标记author-scenario的记录，不是GPU实测：计划a/b/c/d1/2/4/8s，a成功、b1OOM/b2成功、c成功、d缺失；按同run/condition最新attempt成功3/4且7/15s覆盖，保留全部尝试。假定wall5s只演算1.4；拒重复item/attempt、未知item、混条件。L08给定错误数：macro31.25%/aggregate20%/含插入300%，无ASR/分词/编辑距离执行。results/length-contract-v1有3数据+report；新脚本/规格与数据SHA由报告绑定。正文练习4独立核算投影[5,5e-13]→输出[1.1747425010840047,-.8252574989159953]，练习6乙8000点mask50/47/52；另有research/audio-inputs-exercises-math-v1.json，不冒充学习模型实验。
>
> 63f19d核旧A17/B62/Cwav2vec4/codec8冻结文件不变、新脚本AST与输出身份、WhisperPDF/27页对。新接收绑定当前15文件，旧文档hash仍属历史。旧A13WAV/10组、B8重采样+13原前端+4桥接、Cwav2vec12、codec12都不重跑。wav2vec2正式12+8页全读，固定Fairseq2022限定源码，见reading/wav2vec2-v1。EnCodec2022预印本19页/明确十源码文件全读，采用MIT main0e2d0aed，不同于CC-BY-NC旧tag；正式OpenReview网页challenge/403、一次api2公共PDF429，尚未取得正式版，不反复请求。codec Q12是已确认短读缺陷(请求9B/每次3B/返回6B)，不是功能通过；Issue25训练梯度问题仍保留。细节见encodec-v1和codec-acceptance，不把整数bin当声音。
>
> 1607九节/六答案/七组件及本地验收已完成，旧Lab102/103不动；Datawhale map-v2五件去重范围不变，本批新增唯一全文0。15编授权独审已完成，16编无新代理。本批所有命令终态，无新预览/待轮询进程。80a8f2确认DocJlm/llm-from-zero仍PRIVATE/main，持续提交push备份，完整首版验收前不公开/不上Pages。Goal不complete/paused/blocked，完整后续章节和发布验收仍要继续。下方保留历史迁移记录。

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
