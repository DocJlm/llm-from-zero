# 《零基础入门大模型》换机交接

> **2026-10-16续作定位**：完整Goal active。本批承接07b64217，1609《从声音帧到一段转写》/Lab105候选已到导语及第1—8节共51小节。第9节、六完整解答、全章作者审校、交互和正式接入仍待。正式站点保持233内容页+7导航，候选/私有备份不等于验收。
>
> 下一步先读research/asr-metrics-source-acceptance-v1.json、reading/multimodal-asr-metrics-v1.md/JSONL、intake-design-v1及course-candidate。冻结D层完整CPU至多GPU模型/材料/计时资源协议：固定小型开放ASR来源/revision/许可、处理器与分词器/解码条件、相同材料清单与参考/覆盖、预处理/推理/解码/IO计时、失败/重试/批量/分片；默认只完成设计，不下载权重、不花云GPU费用。随后写第9与六答案，再全章审校/交互/正式集成。C作者指标实验已经完成，不能继续笼统记为C未执行；真实模型指标和自动对齐仍未跑。
>
> C层TRANSCRIPT_METRICS_SPEC_V1执行前冻结，5a1870核身份/两脚本AST：规格8027B/SHAf4280ee9e52ef5f12b734b2f35bdb09a7b9b24c40d7ba7b68f5a68d220dec54b；asr_metrics.py10970B/SHA832b88f79f8d7b335e61e521b4d2e62712b16a51574841fd6d98f7233e2ddcb3；probe20351B/SHA46aee9008820cdb535bdcb27c5e3c45aee338872b78c441c337f7d1787aea44a。59d63b启动session23766，80d267终态exit0：17/17、11对作者文字、24成对政策比较。f69195/d1fb69完整读report，474c48读全部24项的单位/计数；完整约20万字节产物的其余表/225oracle/语料记录由程序核验，不称全人工通读。
>
> 核心为原创单位代价DP/全表/固定并列回溯与独立脚本重建；二元字母表长度0..3的225对由无缓存全对齐路径枚举交叉核对。ab→ba最短2，当前回溯选S2，oracle另有S0/D1/I1，错误位置不唯一。看→看书书书插3/N1=300%，不裁剪。空参考比例null，插入保留；总参考N>0时空参考I进入总分子，全空参考总比例null。N1错1/N9错0的macro50%不同总分10%，不能改分母掩盖差异。
>
> 原Basic/English normalizer未修改，在新成对材料执行；原有B1整套未重跑。看看这一页。→看这一页，raw码点N6/D2、Basic紧凑码点N5/D1、空白词N1/S1。缩写/数字句原6词距离4→English后0；Read Page 3.距离3→0；John's book与John is book改写为同john is book，距离2→0，不保语义。[noise]由N7/D7变N0/距离0/rate null。café默认差1、去重音0；é与e+U+0301原N1/S1/I1，NFC后0；👩‍💻/👩码点N3/D2而字素簇N1/S1。Python3.13.7/Unicode15.1.0/regex2026.9.29实测版本，未新增依赖或声称读库全文。
>
> 作者5材料A/B/C/D/E共20秒/15参考单位、6尝试。first_success按attempt编号选A1/B1/C1/D2，E缺失；覆盖4/5材料、12/20秒、11/15单位，子集B删1+C插2→3/11，macro非空参考三行1/15，正式整清单分数null。逆序记录不改选择，last_success选B2→2/11，这是选择政策变化而非模型改进。E missing/显式error/ok空串分开，只有最后是正式完整7/15；缺失视空计罚7/15仅是假设，原缺失状态不改。author_oom/author_timeout只是作者标记，非实际硬件故障。21合同拒绝例不扩算全面异常验证。
>
> 时间同样为作者输入：预配对两词文字相同，四边界MAE约.25秒/max.4，.2秒内2/4，IoU .5与1/9；双零区间并集0则IoU null。只给第一词MAE约.1但覆盖1/2。0..30/10..40的时长和60/并集40，重复窗口不增加并集，所选5..12/40..45并集12。没有自动词匹配、真实标注、说话人或模型对齐测量。所有材料的文字、时长、失败、尝试和时间边界均作者自拟。
>
> C结果在results/transcript-metrics-v1共6文件：authored-inputs、pair-comparisons、exhaustive-oracle、corpus-reports、time-and-coverage、report。report24776B/SHA38236d8eb0edf8c631eb87710d4fc02e9d5c745956a6d6aab49310adc7ef8916；source manifest/规格/两脚本/5数据都绑定。复现用transcript_metrics_probe.py和新输出目录，旧产物不覆盖、不为迁移重复跑。
>
> 本轮f3d77d只复读Whisper正式论文物理18/19页附录D全部文字，含图8文字/图注，未新看原页图；旧27页文字/图全文记录复用。原11文件3398行源码全文与三数据有限解析记录不新增计数。新reading6条具体观察，新增全文来源0/Datawhale唯一全文0，未将regex/Unicode规范计为通读。fea12b核论文SHA84496ed07ac01bf3d00866a1934f81173ddbba99f7488de59bb8ae3b28f0f85e及17上游文件。固定Whisper31243bad不称当前main。
>
> 候选82553B/SHAf7e7bc0bf70140777d93065fca9618f1c980b53f9b3cb509c3d3dfd9d45f9856，第8新增8小节：参考/单位、编辑DP、WER/CER/并列、标准化、Unicode、宏/总分母/空参考、缺失重试覆盖、时间/说话人证据。7b7846静态184公式/62显示、8节51小节、48围栏/24块、33表零warning，static-v5；非全章审校或网页。fea12b核9报告绑定、9脚本AST、首七节正文原字节保持，旧A1/A2/B1/B2与正式站点/Lab104不变，未重跑旧构建或浏览器。
>
> 既有A1十二CTC、A2六前缀、B1十四功能+W11 CPU DTW缺陷/W16前缀边界、B2最终v2十六控制检查保持。B2两版原transcribe选定分支+作者计数前端/脚本decoder，24场景46回调；不是神经识别或完整生产流程。相关历史接收分别asr-ctc-source-acceptance-v1、asr-decoding-rules-acceptance-v1、asr-control-source-acceptance-v1。1608正式99426B/SHA38a08734adcf756a817818a7d1d5a013379fab65de6cf4cf1a5709055a395081及八交互/9WAV/265公式、桌面窄屏验收保持。旧receipt维护文件身份是历史，不因续写而否定冻结实验。
>
> 409f6a确认DocJlm/llm-from-zero仍PRIVATE/main，持续commit/push；完整首版前不公开/不上Pages，最新提交以git核验。无16编新代理，15编已授权独审先前完成。所有命令终态，无预览/浏览器/待轮询句柄；无真实声学推理、权重、训练、GPU、听感或性能测量。EnCodec正式TMLR对照仍待，旧403/429不重复请求；语音生成/对话、视频、扩散/流匹配、统一模型、第17编、家族/原文及最终公开全部范围保持。Goal不complete/paused/blocked。下方保留历史迁移记录。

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
