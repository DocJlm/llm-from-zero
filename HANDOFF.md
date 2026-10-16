# 《零基础入门大模型》换机交接

> **2026-10-16续作定位**：完整Goal active。本批承接c8b9cc74e70d6e015a465500038f59a322647cac，完成EnCodec2022预印本19页文字/原页图阅读、十个固定源码文件全文核对、1608第6节八小节和Lab104另12组codec检查。当前候选仅导语/第1—6节，**第7—9节、六份完整答案、交互/正式接入未完成**；网站仍232内容页+7导航。下一步从第7节长度/padding/mask和第8节输入合同继续，随后第9节及练习；同时闭合Whisper剩余21页带读。EnCodec正式TMLR版本对照仍待办。全书17方向、后续语音/扩散/流匹配/图像视频、第17编、家族/原文/完整首版验收与公开范围不缩减。
>
> 先读research/reading/multimodal-audio-encodec-v1.md、同名JSONL/manifest、multimodal-audio-inputs-intake-design-v1.md及research/audio-inputs-codec-acceptance-v1.json。当前候选65092B/SHAb60fe61787789c16c362e341b427f7760a62946ba094d7e309b7ab4c6b7234ff；第6节区分连续位置/codec码/文字/时间戳，原创RVQ逐层例与反例、码率/多轴、实际整数打包/容器开销、熵编码、ST梯度、lossbalancer和实时性。8e186d静态198公式/46显示/6节及第6节8小节通过。d47e82先因检查脚本的substring split误匹配h3失败，改anchored h2后通过，非正文公式失败。不是完整章审校/构建/浏览器验收。a98a33核第1—5节正文未变。
>
> EnCodec arXiv2210.13438v1，2022-10-24，19页1217926B/SHAf307ade111fdaad081ac8092f4ab7543b9c925192159de5a1816dcf26a5129f7，**全文和19页原PNG均读完**，含图1—3/表1—5及A1—A4/式1—8、参考条目与附录A1—A4。被引作品不能据此算通读。正式TMLR09/2023入口openreview.net/pdf?id=ivCd8z8zR2，网页challenge/普通请求403；按公开API文档一次api2/pdf请求429后未重试。作者展示页仍只链arXiv。正式PDF没取得/未读，不能把预印本叫正式终版。原件/19对文本页图保留.references/multimodal-audio/encodec，忽略不提交。
>
> 最初tag v0.1.1→f1479a65的README166行全文读；LICENSE仅标题/部分输出，CC-BY-NC4.0，未采用其实现。另固定main0e2d0aed29362c8e8f52494baf3e6f99056b214f（2023-06-20），code-main README233/MIT21全文读；十源码全读：model324、compress211、binary153、vq116、core_vq367、seanet253、conv253、norm28、balancer143、msstftd147。不是整库，LSTM/Transformer/utils/distrib/ac等依赖未读。Issue25可见正文/讨论已读并保留HTML；展示音频/视频未听，README架构缩略图/外链文档未因此标读；权重未下载，不能推定MIT许可。
>
> 关键差异保留台账：p4码本数multipleof4与1.5kbps冲突，实际24k75Hz×2×10=1500；seanet残差kernel[3,1]不同于论文3/3；判别器正文3x8、图/代码3x9，代码默认3尺度不同于论文5。commitment归约论文sum、代码MSEmean后再层mean；vq.forward的bw字段注释kb/s但数值为bit/s。Issue25未修：局部ST和未detach残差让后续commitment到编码器路径导数0，和的ST仍I；只detach相减项又改总尺度。norm.py裸return只是静态疑点，非默认分支未执行。不能将旧推理实现包装成验证过的训练配方。正式终版是否修订这些问题未知。
>
> CODEC_SPEC_V1先落盘；5b2d31仅核已有binary.py/MIT，未执行新下载分支；d16f29一次运行codec_arithmetic.py exit0，**12预设检查命中**，d0ae6d全读report。Python3.13.7/NumPy1.26.4，只原binary标准库函数实际执行，余为作者数学/几何。Q01索引[1,2,1]、误差.32/.02/约零；Q02反例.04→.64；Q04八个10bit码实际10B hex00fcff3f000100f89f00、独立位参考/往返吻合；Q05帧1/2/75/76仅几何。Q06作者24k容器188B载荷+66B头=254B；Q07按两秒48k重叠规则303帧、1515B载荷+12Bscale+66B头=1593B。三个bin是作者码，不是压缩语音。Q08理想14/16bit、Q09梯度相消/滞后/Jacobian、Q10ST链不当作LM/autograd/训练。Q11拒绝/EOF/坏头/3bit尾填充；**Q12确认原_read_exactly短读缺陷：请求9B、每读最多3B，提前返回6B**，不是功能通过。正常路径仅BytesIO。无权重、神经codec、熵编码器、GPU/API、音频听感。
>
> 0947bb核17来源、19对页图/文本、20条有具体观察的阅读记录，旧A17/B62/Cwav2vec4冻结文件全部不变；原实验不重跑。新接收绑定本批当前文件；旧接收文档hash属历史版本。A层13WAV/10组，B层8重采样+13原Whisper前端+4保存输出桥接，Cwav2vec12组都已完成。wav2vec2正式12页+补充8页全文/页图已闭合，Fairseq2022限定范围在reading/wav2vec2-v1，不重读。注意float码向量不意味着连续取值；固定码本/投影的q仍有限。Whisper正式27页仍仅1—4/14/27读过，其他21页未闭合。Datawhale旧map-v2五件去重范围不变，本批新增唯一阅读0。
>
> 1607正式九节/六解答/七组件及本地验收已完成，见research/evidence-course-integration-v1.json；旧Lab102/103不动。15编已授权独审已完成，16编无新增代理。本批唯一采集session85220已8dfc0a exit0；所有命令终态，没有新预览或待轮询进程。4143a3活核DocJlm/llm-from-zero仍PRIVATE/main，按授权持续commit/push；完整首版前不公开/不上Pages。Goal不complete/paused/blocked；正式PDF访问问题不阻止独立内容推进。下方保留历史迁移记录。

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
