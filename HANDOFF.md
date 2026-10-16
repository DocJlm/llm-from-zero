# 《零基础入门大模型》换机交接

> **2026-10-16续作定位**：同一完整Goal保持active，本批承接cf10a1a0ea6203f6b33344236c5b99eb61fafb45，完成Lab103真实processor与输出截取23检查、截取→评分连接、CPU至多GPU完整实验设计，以及1607九节/六完整解答候选。下一步直接做完整候选的作者审校，从保存产物制作交互/静态数据并正式接入1607，再构建和浏览器验收。不要再从第8节续写，也不要重读已闭合CHAIR/POPE/HallusionBench或重跑旧24/8上游、Lab102的36/312/22/55、Lab103素材/69评分/23processor。真实预训练/GPU不是默认执行要求，实验设计已完成，不人为把未花GPU费用设为阻塞。
>
> 候选research/reading/multimodal-evidence-course-candidate.md64932B/SHA04c6c5809ef5ae6126743bd828b855203033fcc05e56b589d6122084d89da393，状态complete_candidate_unintegrated，导语/1—9/6完整details答案齐全、7显示公式、5一手来源项。第8节行/组/边/分类覆盖、来源族权重、相关样本/区间边界；第9节实际processor、批量截取、CPU/单卡/多卡及资源；补像素微扰实测。旧1—7候选身份不代表当前。交互、全章审校、正式docs和网站验收仍未完成，当前网站231+7未变。
>
> labs/103-visual-evidence/processor-spec-v1.json事前f72e97保存5453B/SHAf6393de8abfb969593372182b56e371561043f13a8661945f8185091b87492c4；再写processor_inputs.py和verify_processor.py。固定Qwen2-VL-2B-Instruct@895c3a49bc3fa70a340399125c650a463535e71c，复用Lab101 Backend c4d5738e与source manifest ab393935。c00b7a/47442a活核.venv-resolution实际载.venv-dense，Python3.13.7、Torch2.9.1+cpu/Torchvision0.24.1+cpu、Transformers4.57.3、tokenizers0.22.1、NumPy2.3.5、Pillow12.3.0/Jinja2 3.1.6。未安装/升级。Backend全文及实际smart_resize/processor展开/get_rope_index限定段复读；非新论文或Datawhale全文，源码7文件与11模型小文件由固定清单核，强制离线不载权重。
>
> 4e92d5启动session33901，导入阶段仍活时只观察/同句柄等待，没有重启；5e761e最终exit0，23/23。results/processor-v1/report.json60375B/SHA2822bb0972e138567dd98693f28fe28dd860d98f8056432361fa600a402af0cd。90默认solo长92—232，18无图；默认168×252/grid[1,12,18]/216patch/54视觉token，每图M-RoPE delta-45。中高预算仅S01/S04/S05各一道原图题共6例：364×504/936patch/234token/delta-216及476×644/1564patch/391token/delta-368。四行左pad93/163/223/223，统一223、五图1080patch，与solo IDs/位置/图像逐值一致。原图片数量不因重复去重。无图实际输出无视觉字段，传generate只IDs/mask；审查位置不直接传生成。
>
> S01 base/bytes全部数组同；S06换同尺寸图时IDs同、像素块反序且不同；重复A保留两块432patch；14答案变化边均有不同视觉数组。I09仅改原图一个像素红通道200→201，RGB不同而全部processor数组相同，不是语义金标改变或模型忽图结论。11截取fixture用真tokenizer拼作者序列：四行unknown/yes/12/12均从223截；64X无EOS为length；前缀/EOS尾/正文控制/早停/词表外/空后缀/行数/超限拒绝。没有模型实例、forward/generate。aa9970读完全部23摘要；220产物2,117,707B最大66,991B。
>
> 939cde先写processor-bridge-case-v1.json/SHA34aa2b63e021902864bc4d1cbda0e8f4860b2cf7a70a62eed6bd9d1ffc2ca15e；f56d14读取保存D02并核batch request hash后接严格评分器，4/90、86missing、0/18组、1/72边符合事前预期。results/decoder-bridge-v1/report.json5581B/SHAbaf96a5d5bb1691a36288b605ef5a8082c3b3cf817a17748c433dc7554a88dce。没有重跑processor或虚构模型输出。旧69评分和原素材freeze84c9f3cf完全不变。
>
> REAL_MODEL_PROTOCOL.md13483B/SHA4540a517193fe9dc10730dc90f45a34b68bab06a1db792b37d1641f2575325ed给固定任务/预算/贪心64、11小文件与2LFS分片身份、离线预训练连接、原始输出/终态/重试、CPU/单卡/多卡与测量设计；代码块只做AST，未加载/生成模型。GPU环境独立记录构建并读取已核CPU数组，不假称CPU封装直接兼容CUDA。4e6119以Fraction核来源族1019/1080、参数字节与KV28672×296。README/CONTRACT/EVALUATION均已接当前范围。阶段笔记research/reading/multimodal-evidence-processor-v1.md。
>
> 02e7da接收340当前文件/277绑定身份、原freeze、23结果、98保存编码NPZ逐数组shape/dtype/hash、4条bridge、2AST/4文档Python代码块、32相对链接和9节6解答7显示式。research/evidence-processor-acceptance-v1.json77306B/SHAb37b2cc0f682479a58dab601a5e102571631c13aabf09587cd3e7aef005b53e9。它是继续全章审校/接入的接收，不是网站或模型验收。所有句柄终态，33901已结束；无权重下载、随机/预训练模型、API/GPU/真实多卡、站点构建或浏览器，新Datawhale唯一全文0。15编独立审阅已完成、16编无新增代理范围。a4a240核原仓库PRIVATE/main，按授权持续commit/push并核HEAD==origin/main；全书17方向/家族/原文/实验/阅读与最终公开范围不变，完整首版前不公开/不上Pages，Goal未complete。下方保留历史迁移记录。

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
